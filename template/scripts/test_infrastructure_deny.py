"""Pods can't reach the Proxmox hosts or the router's admin ports, except the few that must."""

import pytest

# The `network` namespace also holds the tunnel and the gateways, so deny-router exempts apps.
EXEMPT = {
    "deny-proxmox-hosts": ("k8s:io.kubernetes.pod.namespace", {"observability"}),
    "deny-router": ("k8s:app.kubernetes.io/instance", {"unifi-dns", "network-optimizer"}),
}


@pytest.fixture
def policies(public_docs):
    return {
        doc["metadata"]["name"]: doc["spec"]
        for doc in public_docs
        if doc["kind"] == "CiliumClusterwideNetworkPolicy"
    }


@pytest.mark.parametrize("name", sorted(EXEMPT))
def test_only_the_named_workloads_are_exempt(policies, name):
    key, exempt = EXEMPT[name]
    [rule] = policies[name]["endpointSelector"]["matchExpressions"]
    assert (rule["key"], rule["operator"]) == (key, "NotIn")
    assert set(rule["values"]) == exempt


def test_router_exemptions_are_release_names(public_docs):
    # Helm puts the release name in app.kubernetes.io/instance, so a renamed release loses its access.
    releases = {
        doc["spec"].get("releaseName", doc["metadata"]["name"])
        for doc in public_docs
        if doc["kind"] == "HelmRelease"
    }
    assert EXEMPT["deny-router"][1] <= releases


@pytest.mark.parametrize("name", sorted(EXEMPT))
def test_the_deny_does_not_cut_other_egress(policies, name):
    assert policies[name]["enableDefaultDeny"] == {"egress": False, "ingress": False}
    assert "egress" not in policies[name]


def test_every_proxmox_host_is_denied_on_every_port(policies):
    [rule] = policies["deny-proxmox-hosts"]["egressDeny"]
    assert rule == {"toCIDR": ["10.10.10.2/32", "10.10.10.3/32"]}


def test_the_router_still_answers_dns(policies):
    [rule] = policies["deny-router"]["egressDeny"]
    assert rule["toCIDR"] == ["10.10.1.1/32", "192.0.2.1/32"]
    [ports] = rule["toPorts"]
    assert {(p["port"], p["protocol"]) for p in ports["ports"]} == {
        ("22", "TCP"),
        ("80", "TCP"),
        ("443", "TCP"),
        ("8443", "TCP"),
    }
