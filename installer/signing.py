"""Check a protected enrollment before contacting its independent signing service."""

import base64
import http.client
import ipaddress
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import github, release

REPO = "platform-workflows"
PROVIDERS = ("gcp-kms", "openbao", "github-native")


def get_file(path, name, head):
    content = github.gh(f"{path}/contents/{name}?ref={head}")
    github.require(
        content["type"] == "file"
        and content["path"] == name
        and content["encoding"] == "base64"
        and 0 < content["size"] <= 1 << 20
    )
    raw = base64.b64decode(content["content"].replace("\n", ""), validate=True)
    github.require(len(raw) == content["size"])
    return raw


def registrar():
    """The independently verified registrar public key is kept outside all checkouts."""
    path = Path(os.environ["PF_REGISTRAR_SIGNERS"])
    github.require(
        path.is_absolute()
        and path.resolve(strict=True) == path
        and path.is_file()
        and all(not (p / ".git").exists() for p in path.parents)
        and not path.stat().st_mode & 0o022
        and 0 < path.stat().st_size <= 16384
    )
    return path.read_bytes()


def enrollment(cfg, pins):
    # Only the pinned, locally verified reader parses the adopter's signed data.
    root = release.ROOT / REPO
    sys.path.insert(0, str(root))
    try:
        from trusted_build import managed
    finally:
        sys.path.pop(0)
    github.require(
        Path(managed.__file__).resolve() == root / "trusted_build/managed.py"
    )
    approved = registrar()
    owner = cfg["github"]
    path = f"repos/{owner['owner']}/{REPO}"
    head = github.main_head(cfg, REPO, pins)
    github.require(head != pins[REPO])  # The published tree contains no enrollments.
    github.require(get_file(path, "registrar.allowed_signers", head) == approved)
    raw = get_file(path, "registrations.json", head)
    sig = get_file(path, "registrations.json.sig", head)
    with tempfile.TemporaryDirectory() as tmp:
        signers = Path(tmp) / "registrar"
        signature = Path(tmp) / "signature"
        signers.write_bytes(approved)
        signature.write_bytes(sig)
        result = subprocess.run(
            [
                "ssh-keygen",
                "-Y",
                "verify",
                "-f",
                str(signers),
                "-I",
                "pf-registrar",
                "-n",
                managed.PURPOSE,
                "-s",
                str(signature),
            ],
            input=raw,
            capture_output=True,
            timeout=10,
            check=False,
        )
        github.require(result.returncode == 0)
    body = json.loads(raw, object_pairs_hook=release.distinct)
    managed.validate(body, datetime.now(UTC))
    github.require(
        body["workflowRepositoryId"] == owner["repositories"][REPO]
        and body["signing"] == cfg["signing"]
        and body["registrations"]
    )
    bindings = {row["repositoryId"]: row for row in cfg["registry"]["bindings"]}
    by_id = {row["repositoryId"]: row for row in body["registrations"]}
    github.require(set(by_id) == set(bindings))
    for key, binding in bindings.items():
        row = by_id[key]
        github.require(
            row["ownerId"] == owner["ownerId"]
            and row["project"] == cfg["gcp"]["artifactProject"]
            and row["registryRevision"] == cfg["registry"]["revision"]
            and all(row[field] == binding[field] for field in managed.BINDING)
        )
    return head


def health(endpoint):
    """One unauthenticated GET. Pin a globally routable address and verify TLS by DNS name."""
    host = urlsplit(endpoint).hostname
    addresses = socket.getaddrinfo(
        host + ".", 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP
    )
    github.require(addresses)
    for family, _, _, _, addr in addresses:
        ip = ipaddress.ip_address(addr[0])
        github.require(
            family in (socket.AF_INET, socket.AF_INET6)
            and ip.is_global
            and not ip.is_multicast
            and not ip.is_reserved
            and not ip.is_loopback
            and not ip.is_link_local
            and (
                ip.version == 4
                or not (ip.ipv4_mapped or ip.sixtofour or ip.teredo or ip.is_site_local)
            )
        )
    # Use a preconnected TLS socket to avoid re-resolution, proxies, ambient
    # credentials, redirects, and any HTTP client retry to a different address.
    family, kind, proto, _, address = addresses[0]
    with socket.socket(family, kind, proto) as raw:
        raw.settimeout(10)
        raw.connect(address)
        conn = http.client.HTTPConnection(host, 443)
        conn.auto_open = False
        try:
            tls = ssl.create_default_context()
            # Declare the protocol floor on every path before the handshake.
            system_floor = tls.minimum_version
            tls.minimum_version = ssl.TLSVersion.TLSv1_2
            if system_floor > tls.minimum_version:
                tls.minimum_version = system_floor
            conn.sock = tls.wrap_socket(raw, server_hostname=host)
            conn.request(
                "GET",
                "/v1/health",
                headers={"Accept": "application/json", "Cache-Control": "no-cache"},
            )
            response = conn.getresponse()
            github.require(
                response.status == 200
                and response.headers.get_content_type() == "application/json"
            )
            data = response.read(4097)
            github.require(len(data) <= 4096)
            return json.loads(data, object_pairs_hook=release.distinct)
        finally:
            conn.close()


def check_health(cfg, head):
    signer = cfg["signing"]
    org = cfg["github"]
    result = health(signer["endpoint"])
    github.require(
        isinstance(result, dict)
        and type(result.get("version")) is int
        and result.get("ready") is True
        and result
        == {
            "version": 1,
            "provider": signer["provider"],
            "keySHA256": signer["keySHA256"],
            "keyRef": signer["keyRef"],
            "workflowSHA": head,
            "ownerId": org["ownerId"],
            "workflowRepositoryId": org["repositories"][REPO],
            "ready": True,
        }
    )


def head_unchanged(cfg, head):
    path = f"repos/{cfg['github']['owner']}/{REPO}/branches/main"
    current = github.gh(path)
    github.require(current["protected"] is True and current["commit"]["sha"] == head)
