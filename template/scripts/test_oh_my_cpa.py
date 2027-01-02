"""Oh-My-CPA: the console's Pocket ID sign-in renders whole, or not at all."""

import pytest
import yaml
from conftest import render

OIDC_ENV = {
    "OMCPA_OIDC_ISSUER": "https://auth.${SECRET_DOMAIN}",
    "OMCPA_OIDC_CLIENT_ID": "fake-ohmycpa",
    "OMCPA_OIDC_SCOPES": "openid profile email groups",
    "OMCPA_OIDC_ADMIN_GROUPS": "ohmycpa_admins",
}
OIDC_SECRET = {"OMCPA_OIDC_CLIENT_SECRET": "{{ .OHMYCPA_OIDC_CLIENT_SECRET }}"}


@pytest.mark.parametrize(
    ("fixture", "env", "secret"),
    [
        ("public", OIDC_ENV, OIDC_SECRET),
        # A field the vault lacks stops the whole Secret from syncing.
        ("career-ops-proxy", {}, {}),
    ],
)
def test_pocket_id_sign_in_follows_the_client_id(tmp_path, fixture, env, secret):
    app = render(fixture, tmp_path) / "llms/oh-my-cpa/app"
    release = yaml.safe_load((app / "helmrelease.yaml").read_text())
    container = release["spec"]["values"]["controllers"]["oh-my-cpa"]["containers"]["app"]
    external = yaml.safe_load((app / "externalsecret.yaml").read_text())
    data = external["spec"]["target"]["template"]["data"]
    assert {k: v for k, v in container["env"].items() if k.startswith("OMCPA_OIDC_")} == env
    assert {k: v for k, v in data.items() if k.startswith("OMCPA_OIDC_")} == secret
