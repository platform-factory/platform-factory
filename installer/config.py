"""One non-secret document, strict validation and no implicit cloud target."""

import math
import os
import re
from datetime import date, datetime
from pathlib import Path

from .release import HERE, Problem, encoded, outside, read, require


def validate(config):
    from jsonschema import Draft202012Validator

    require(
        isinstance(config, dict) and "signing" in config,
        "Choose a signing provider explicitly. Copy the signing section from installer/example.json and follow installer/signing.md.",
    )
    validator = Draft202012Validator(read(HERE / "installation.schema.json"))
    error = next(validator.iter_errors(config), None)
    if error:
        # Never echo unknown field names or values such as pasted tokens.
        where = ".".join(str(i) for i in list(error.absolute_path)[:2]) or "root"
        raise Problem(
            f"Invalid field at {where} ({error.validator}). Compare installer/example.json and installation.schema.json."
        )
    require(
        config["version"] == 1 and type(config["version"]) is int,
        "Unsupported configuration version.",
    )
    require(b"\\n" not in encoded(config), "Control characters are not supported.")
    git, cloud = config["github"], config["gcp"]
    signing = config["signing"]
    if signing["provider"] == "gcp-kms" and signing["keyRef"]:
        require(
            signing["keyRef"].startswith(
                f"gcpkms://projects/{cloud['artifactProject']}/"
            ),
            "The pinned Cloud KMS key must belong to the artifact project.",
        )
    require(
        "--" not in git["owner"] and git["owner"] != "platform-factory",
        "Use an adopter-controlled GitHub organization.",
    )
    require(not cloud["folderId"] or len(cloud["folderId"]) >= 5, "Invalid folder ID.")
    require(
        not cloud["billingLinkLimit"] or type(cloud["billingLinkLimit"]) is int,
        "Billing capacity must be a whole number.",
    )
    for label in cloud["domain"].split("."):
        require(
            re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", label), "Invalid GCP domain."
        )
    require(
        cloud["stateBucket"] == cloud["managementProject"] + "-state",
        "Use the dedicated <managementProject>-state bucket.",
    )
    require(
        cloud["managementProject"] != cloud["artifactProject"]
        and "platform-factory-ref"
        not in (cloud["managementProject"], cloud["artifactProject"]),
        "Use separate management and artifact projects outside the reference installation.",
    )

    def unique(vals, what):
        ids = [v for v in vals if v is not None]
        require(len(ids) == len(set(ids)), f"Use distinct {what}.")

    unique(git["repositories"].values(), "repository IDs")
    for key in ("appId", "installationId", "secretName"):
        unique(
            [app[key] for app in git["apps"].values()], key + " values per controller"
        )
    unique(config["clusters"].values(), "cluster IDs")
    unique(config["groups"].values(), "team email addresses")
    registry = config["registry"]
    require(
        not registry["bindings"] or registry["revision"],
        "Pin the registry before supplying workload bindings.",
    )
    owners = {v["ownerGroup"] for v in registry["domains"]}
    require(
        set(config["groups"]) <= owners
        and all(x.endswith("@" + cloud["domain"]) for x in config["groups"].values()),
        "Group mappings must use declared owners and the selected directory.",
    )
    require(
        len({v["name"] for v in registry["domains"]}) == len(registry["domains"]),
        "Duplicate domain.",
    )
    require(
        all(
            b["domain"] in {v["name"] for v in registry["domains"]}
            for b in registry["bindings"]
        ),
        "Undeclared workload domain.",
    )
    require(
        set(config["environments"])
        <= set().union(*(d["environments"] for d in registry["domains"])),
        "Every requested environment needs a domain.",
    )
    budget = config["budget"]
    require(type(budget["hours"]) is int, "Use whole hours for the cost estimate.")
    for v in [
        *budget["usd"].values(),
        budget["hours"],
        budget["variableAllowanceUSD"],
        budget["limitUSD"] or 0,
    ]:
        require(math.isfinite(v), "Use finite rates.")
    try:
        for value in (cloud["billingLimitAsOf"], budget["rateDate"]):
            if value:
                date.fromisoformat(value)
        if budget["stopAtUTC"]:
            datetime.strptime(budget["stopAtUTC"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise Problem("Supply valid calendar dates and UTC stop time.") from None
    return config


def initialize(path, source=None):
    target = outside(path)
    cfg = validate(read(source or HERE / "example.json"))
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        with target.open("xb") as file:
            os.fchmod(file.fileno(), 0o600)
            file.write(encoded(cfg))
    except FileExistsError:
        raise Problem(
            "Configuration already exists. Edit the existing file or use a new path."
        ) from None
    return target


def load(path):
    require(
        path.is_file() and not path.is_symlink(),
        "Run pf init or select an existing installation file with --config.",
    )
    return validate(read(Path(path)))
