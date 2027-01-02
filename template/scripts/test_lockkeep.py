"""Lockkeep: who reaches the gateway, who reads its keys, and what its routes serve."""

import re
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent))

from secret_map import ENTRIES

TEMPLATES = Path(__file__).resolve().parents[1] / "config/kubernetes/apps/lockkeep"

INTERNAL_GATEWAY = "10.10.10.252"  # public.toml
ENVOY = {
    "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "network"}},
    "podSelector": {
        "matchLabels": {
            "app.kubernetes.io/name": "envoy",
            "gateway.networking.k8s.io/gateway-name": "envoy-internal",
        }
    },
}


def pods(controller: str) -> dict:
    return {
        "matchLabels": {
            "app.kubernetes.io/name": "lockkeep",
            "app.kubernetes.io/controller": controller,
        }
    }


@pytest.fixture(scope="module")
def docs(public_docs):
    own = {"lockkeep", "claude-gateway", "console", "gateway", "coredns", "cliproxyapi"}
    return {
        (doc["kind"], doc["metadata"]["name"]): doc
        for doc in public_docs
        if "metadata" in doc
        and (doc["metadata"]["name"] in own or doc["metadata"]["name"].startswith("lockkeep-"))
    }


@pytest.mark.parametrize(("app", "peer"), [("gateway", "console"), ("console", "gateway")])
def test_only_envoy_and_the_other_half_connect(docs, app, peer):
    spec = docs["NetworkPolicy", f"lockkeep-{app}"]["spec"]
    assert spec["podSelector"] == pods(app)
    assert spec["policyTypes"] == ["Ingress", "Egress"]
    [rule] = spec["ingress"]
    assert rule["ports"] == [{"protocol": "TCP", "port": 8080}]
    assert rule["from"] == [ENVOY, {"podSelector": pods(peer)}]


@pytest.mark.parametrize("app", ["console", "gateway"])
def test_egress_never_opens_the_internet(docs, app):
    rules = docs["NetworkPolicy", f"lockkeep-{app}"]["spec"]["egress"]
    blocks = [peer["ipBlock"]["cidr"] for r in rules for peer in r["to"] if "ipBlock" in peer]
    assert blocks == [f"{INTERNAL_GATEWAY}/32"]


def test_only_the_gateway_reads_the_gateway_keys(docs):
    assert "lockkeep-gateway-keys" in yaml.dump(docs["Deployment", "gateway"])
    assert "lockkeep-gateway-keys" not in yaml.dump(docs["Deployment", "console"])
    shared = docs["ExternalSecret", "lockkeep"]["spec"]["target"]["template"]["data"]
    assert set(shared) == {"SESSION_SECRET_KEY", "CONTROL_PLANE_TOKEN", "SETUP_TOKEN"}


def test_secrets_check_knows_every_field_the_templates_read():
    # A field missing from the map is noticed only after the merge, when the sync fails.
    read = {
        field
        for path in TEMPLATES.rglob("*externalsecret.yaml.j2")
        for field in re.findall(r"\.([A-Z][A-Z_]+)\b", path.read_text())
    }
    assert read == {entry.field for entry in ENTRIES if entry.item == "lockkeep"}


def test_replicas_and_strategy(docs):
    console, gateway = (docs["Deployment", name]["spec"] for name in ("console", "gateway"))
    assert (console["replicas"], console["strategy"]) == (1, {"type": "Recreate"})
    assert gateway["replicas"] == 2
    assert gateway["strategy"]["rollingUpdate"] == {"maxSurge": 0, "maxUnavailable": 1}
    for spec in (console, gateway):
        assert spec["template"]["spec"]["enableServiceLinks"] is False


def test_the_gateway_restarts_only_for_a_new_database_ca(docs):
    annotations = docs["Deployment", "gateway"]["metadata"]["annotations"]
    assert annotations == {"secret.reloader.stakater.com/reload": "lockkeep-db-ca"}


@pytest.mark.parametrize("app", ["console", "gateway"])
def test_selectors_match_the_pods(docs, app):
    spec = docs["Deployment", app]["spec"]
    labels = pods(app)["matchLabels"]
    assert spec["template"]["metadata"]["labels"] == labels
    assert spec["selector"]["matchLabels"] == labels
    assert docs["Service", app]["spec"]["selector"] == labels
    if app == "gateway":
        assert docs["PodDisruptionBudget", app]["spec"]["selector"] == pods(app)
        [spread] = spec["template"]["spec"]["topologySpreadConstraints"]
        assert spread["labelSelector"] == pods(app)


@pytest.mark.parametrize("app", ["console", "gateway"])
def test_database_address_is_defined_before_it_is_used(docs, app):
    [container] = docs["Deployment", app]["spec"]["template"]["spec"]["containers"]
    names = [var["name"] for var in container["env"]]
    [user] = [var["name"] for var in container["env"] if "$(DB_URI)" in var.get("value", "")]
    # Kubernetes leaves $(DB_URI) as text when DB_URI comes later in the list.
    assert names.index("DB_URI") < names.index(user)


def test_routes_are_internal_and_internal_paths_are_refused(docs):
    for name in ("lockkeep", "claude-gateway"):
        parents = docs["HTTPRoute", name]["spec"]["parentRefs"]
        assert [parent["name"] for parent in parents] == ["envoy-internal"]
    first = docs["HTTPRoute", "lockkeep"]["spec"]["rules"][0]
    assert first["matches"] == [{"path": {"type": "PathPrefix", "value": "/internal"}}]
    assert first["filters"][0]["extensionRef"]["name"] == "lockkeep-not-found"
    assert ("HTTPRouteFilter", "lockkeep-not-found") in docs
    assert "backendRefs" not in first


def test_only_the_guarded_route_reaches_the_console(public_docs):
    # Another route would skip both the login and the 404 on /internal.
    routes = {
        doc["metadata"]["name"]
        for doc in public_docs
        if doc["kind"] == "HTTPRoute"
        for rule in doc["spec"].get("rules", [])
        for backend in rule.get("backendRefs", [])
        if backend["name"] == "console"
    }
    assert routes == {"lockkeep"}


def test_only_the_console_has_a_login_at_the_gateway(docs):
    policy = docs["SecurityPolicy", "lockkeep-console"]["spec"]
    # Claude Code can't pass a browser login, so the policy must not reach its route.
    assert [ref["name"] for ref in policy["targetRefs"]] == ["lockkeep"]
    assert policy["authorization"]["defaultAction"] == "Deny"
    # Without the audience, an ID token made for any other app passes as the cookie.
    assert policy["jwt"]["providers"][0]["audiences"] == ["fake-lockkeep"]
    [rule] = policy["authorization"]["rules"]
    assert rule["principal"]["jwt"]["claims"][0]["values"] == ["lockkeep_admins"]


def test_coredns_pins_the_proxy_name(docs):
    servers = docs["HelmRelease", "coredns"]["spec"]["values"]["servers"]
    [hosts] = [p for s in servers for p in s["plugins"] if p["name"] == "hosts"]
    assert f"{INTERNAL_GATEWAY} llms.${{SECRET_DOMAIN}}" in hosts["configBlock"]


def test_the_proxy_seed_knows_the_gateway_by_its_token_only(docs):
    proxy = docs["ExternalSecret", "cliproxyapi"]["spec"]
    # As a client key, it would count every request for itself and not for the person.
    assert "PROVIDER_PROXY_KEY" not in yaml.dump(proxy)
    entry = {"key": "lockkeep", "property": "CPA_GATEWAY_TOKEN"}
    assert {"secretKey": "CPA_GATEWAY_TOKEN", "remoteRef": entry} in proxy["data"]
    seed = yaml.safe_load(
        re.sub(r"(?m)^\s*\{\{-.*\}\}$", "", proxy["target"]["template"]["data"]["config.yaml"])
    )
    plugins = seed["plugins"]
    assert plugins["enabled"] is True
    assert plugins["configs"]["gateway-identity"] == {
        "enabled": True,
        "secret": "{{ .CPA_GATEWAY_TOKEN }}",
    }
    assert any("cpa-gateway-identity" in source for source in plugins["store-sources"])
    assert not [key for key in seed["access"]["api-keys"] if "GATEWAY" in key or "LOCKKEEP" in key]


def test_the_gateways_certificate_is_on_the_shared_listener(public_docs):
    # Browsers reuse the console's HTTP/2 connection for the gateway's sign-in page, because the
    # wildcard covers both hosts. A listener of its own has other routes and answers it with 404.
    named = {
        (doc["kind"], doc["metadata"].get("name")): doc["spec"]
        for doc in public_docs
        if doc["kind"] in ("Gateway", "Certificate", "ClusterIssuer")
    }
    listeners = named["Gateway", "envoy-internal"]["listeners"]
    [https] = [listener for listener in listeners if listener["port"] == 443]
    assert "hostname" not in https
    secrets = [ref["name"] for ref in https["tls"]["certificateRefs"]]
    assert secrets == ["${SECRET_DOMAIN/./-}-production-tls", "claude-gateway-tls"]
    certificate = named["Certificate", "claude-gateway"]
    assert certificate["secretName"] == "claude-gateway-tls"
    assert certificate["dnsNames"] == ["claude-gateway.${SECRET_DOMAIN}"]
    # Each renewal signs everybody out, so not the wildcard's 160 hours.
    assert "duration" not in certificate
    assert "profile" not in named["ClusterIssuer", certificate["issuerRef"]["name"]]["acme"]


def test_the_alerts_read_the_gateways_log(public_docs, docs):
    # The alerts find the log by these two names, so a rename would silence it without an error.
    [alerts] = [
        doc["spec"]["values"]["server"]["config"]["alerts"]
        for doc in public_docs
        if doc["kind"] == "HelmRelease" and doc["metadata"]["name"] == "vmalert"
    ]
    rules = {
        rule["alert"]: rule
        for group in alerts["groups"]
        for rule in group["rules"]
        if rule["alert"].startswith("Lockkeep")
    }
    assert set(rules) == {"LockkeepModelRefused", "LockkeepSpendBlocked"}
    [container] = docs["Deployment", "gateway"]["spec"]["template"]["spec"]["containers"]
    namespace = docs["Kustomization", "lockkeep"]["spec"]["targetNamespace"]
    name = container["name"]
    stream = f'{{kubernetes.pod_namespace="{namespace}",kubernetes.container_name="{name}"}}'
    for rule in rules.values():
        assert stream in rule["expr"]
        # vmalert prints a label that the query doesn't return as an empty text.
        [grouped] = re.findall(r"stats by \((.+?)\)", rule["expr"])
        printed = re.findall(r"\$labels\.(\w+)", str(rule["annotations"]))
        assert set(printed) <= set(grouped.split(", "))
