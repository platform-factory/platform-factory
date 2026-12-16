"""Verify proposed domains and workload assignments against protected evidence."""

import os
import sys
from pathlib import Path

from . import github, release


def records(cfg, pins):
    """Import only the pinned reader. Read adopter Git objects as data."""
    data = cfg["registry"]
    gh = cfg["github"]
    pin = data["revision"]
    github.require(pin and github.main_head(cfg, "platform-domains", pins) == pin)
    path = Path(os.environ["PF_REGISTRY_CHECKOUT"])
    github.require(path.is_absolute() and path.is_dir() and not path.is_symlink())
    checkout = release.outside(path)
    github.require(
        (checkout / ".git").is_dir() and not (checkout / ".git").is_symlink()
    )
    if any(
        k.startswith("GIT_")
        and k not in {"GIT_TERMINAL_PROMPT", "GIT_OPTIONAL_LOCKS", "GIT_NO_LAZY_FETCH"}
        for k in os.environ
    ):
        raise ValueError("Unexpected Git overrides.")
    reader = release.ROOT / "platform-domains"
    sys.path.insert(0, str(reader))
    try:
        from registry import model, ownership
    finally:
        sys.path.pop(0)
    for source in (model, ownership):
        github.require(Path(source.__file__).resolve().parent == reader / "registry")

    catalog = ownership._read(checkout, pin, "catalog.yaml")
    for domain in data["domains"]:
        name = model.slug(domain["name"])
        actual = ownership._read(checkout, pin, f"domains/{name}/domain.yaml")
        model.team_for(name, actual, catalog)
        github.require(actual == domain)
    if data["bindings"]:
        ledger = Path(os.environ["PF_REGISTRY_LEDGER"])
        github.require(
            ledger.is_absolute() and ledger.is_file() and not ledger.is_symlink()
        )
        ledger = release.outside(ledger)
        github.require(not ledger.is_relative_to(checkout))
        for binding in data["bindings"]:
            observed = github.gh(f"repos/{gh['owner']}/{binding['name']}")
            github.require(observed["fork"] is False and observed["disabled"] is False)
            bound = ownership.resolve(
                checkout,
                pin,
                ledger,
                binding["domain"],
                binding["name"],
                organization=gh["owner"],
                owner_id=int(gh["ownerId"]),
                observed=observed,
            )
            github.require(bound == binding)
    github.require(
        github.gh(f"repos/{gh['owner']}/platform-domains/branches/main")["commit"][
            "sha"
        ]
        == pin
    )


def verify(cfg, pins):
    row = {
        "id": "environment.registry",
        "status": "unknown",
        "detail": "Could not verify the protected registry snapshot.",
        "remedy": "Match protected main, PF_REGISTRY_CHECKOUT, PF_REGISTRY_LEDGER and current private repository identities.",
    }
    try:
        records(cfg, pins)
    except github.Mismatch:
        row.update(
            status="fail",
            detail="Declared data differs from the approved registry or live repository.",
        )
    except Exception:  # noqa: BLE001 - keep private paths, ledger data and provider errors out of diagnostics
        return row
    else:
        data = cfg["registry"]
        row.update(
            status="pass",
            detail=f"Verified {len(data['domains'])} selected domains and {len(data['bindings'])} workload bindings at protected main.",
            remedy="",
        )
    return row
