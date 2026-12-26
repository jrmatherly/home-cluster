"""Routes with a policy that lets Envoy retry only what never reached the app.

The route cliproxyapi-cowork also carries model calls, but has no such policy: it follows the
gateway's `reset`, which replays a sent request.
"""

import pytest

SENT_ONCE = {"claude-gateway", "cliproxyapi", "cowork-mcp-tools"}


@pytest.mark.parametrize("route", sorted(SENT_ONCE))
def test_a_sent_request_is_never_retried(public_docs, route):
    [spec] = [
        doc["spec"]
        for doc in public_docs
        if doc["kind"] == "BackendTrafficPolicy"
        for ref in doc["spec"].get("targetRefs", [])
        if (ref["kind"], ref["name"]) == ("HTTPRoute", route)
    ]
    assert spec["mergeType"] == "JSONMerge"
    assert spec["retry"]["retryOn"]["triggers"] == [
        "connect-failure",
        "refused-stream",
        "reset-before-request",
    ]


@pytest.mark.parametrize(
    ("host", "route"),
    [("llms", "cliproxyapi"), ("claude-gateway", "claude-gateway"), ("lockkeep", "lockkeep")],
)
def test_no_other_route_serves_the_host(public_docs, host, route):
    # A renamed or second route on this host would miss the policies that target this one.
    names = [
        doc["metadata"]["name"]
        for doc in public_docs
        if doc["kind"] == "HTTPRoute"
        and f"{host}.${{SECRET_DOMAIN}}" in doc["spec"].get("hostnames", [])
    ]
    assert names == [route]
