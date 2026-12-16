"""Bind the reviewed installation to a protected dispatch and observe completion."""

import json
import os
import secrets
import subprocess
import time

from . import github
from .release import ROOT, Problem, digest, require

WORKFLOW = "management.yml"
REPO = "platform-bootstrap"
COMPONENTS = (
    "identity",
    "core-identities",
    "core",
    "gitops",
    "dev-pull",
    "staging-pull",
)


def settings(config, pins, *, workflow_state="active", project_number=None):
    gcp, gh = config["gcp"], config["github"]
    project = gcp["managementProject"]
    number = subprocess.check_output(
        [
            "gcloud",
            "projects",
            "describe",
            project,
            "--quiet",
            "--format=value(projectNumber)",
        ],
        text=True,
        stderr=subprocess.DEVNULL,
        timeout=30,
    ).strip()
    require(
        number.isdigit()
        and int(number) > 0
        and (project_number is None or project_number == number),
        "Missing GCP project number.",
    )
    expected = {
        "GCP_PROJECT": project,
        "GCP_DEPLOYER": f"pf-deployer@{project}.iam.gserviceaccount.com",
        "GCP_STATE_BUCKET": gcp["stateBucket"],
        "MANAGEMENT_REVISION": pins["platform-management"],
        "GCP_PROVIDER": f"projects/{number}/locations/global/workloadIdentityPools/pf-github/providers/bootstrap",
    }
    path = f"repos/{gh['owner']}/{REPO}"
    workflow = github.gh(path + "/actions/workflows/" + WORKFLOW)
    require(
        workflow.get("state") == workflow_state
        and workflow.get("path") == ".github/workflows/" + WORKFLOW,
        "Expected management workflow state: " + workflow_state,
    )
    rows = github.gh(path + "/actions/variables?per_page=100")
    require(
        rows["total_count"] == len(rows["variables"]), "Incomplete workflow settings."
    )
    values = {r["name"]: r["value"] for r in rows["variables"]}
    require(
        all(values.get(k) == v for k, v in expected.items())
        and values.get("MANAGEMENT_AUTO_SYNC") == "false",
        "Management variables do not match reviewed configuration. Set MANAGEMENT_AUTO_SYNC explicitly to false.",
    )
    subprocess.run(
        [
            "bash",
            str(ROOT / REPO / "management/access/check.sh"),
            "bootstrap",
            project,
            gh["ownerId"],
            gh["repositories"][REPO],
        ],
        env=dict(
            os.environ,
            TF_VAR_github_owner=gh["owner"],
            CLOUDSDK_CORE_DISABLE_PROMPTS="1",
        ),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=120,
        check=True,
    )
    return expected


def target(config, settings, component, apply, expires):
    gh = config["github"]
    parts = [
        gh["ownerId"],
        gh["repositories"][REPO],
        settings["GCP_PROJECT"],
        settings["GCP_STATE_BUCKET"],
        settings["GCP_DEPLOYER"],
        settings["GCP_PROVIDER"],
        settings["MANAGEMENT_REVISION"],
        "false",
        component,
        str(apply).lower(),
        expires,
    ]
    return digest(("".join(p + "\n" for p in parts)).encode())


def dispatch(config, info, component, apply, *, wait=2250):
    require(
        component in COMPONENTS and not (component == "identity" and apply),
        "Invalid management operation.",
    )
    gh = config["github"]
    owner = gh["owner"]
    repo = f"{owner}/{REPO}"
    path = f"repos/{repo}/actions/workflows/{WORKFLOW}"
    request = secrets.token_hex(16)
    try:
        variables = settings(config, info["revisions"])
        head = github.main_head(config, REPO, info["revisions"])
        expiry = int(time.time()) + 1800
        if component != "identity":
            from datetime import datetime

            expiry = min(
                expiry,
                int(datetime.fromisoformat(config["budget"]["stopAtUTC"]).timestamp()),
            )
        require(expiry > time.time(), "Installation window expired.")
        body = {
            "ref": "main",
            "inputs": {
                "component": component,
                "apply": str(apply).lower(),
                "expected_head": head,
                "expected_target": target(
                    config, variables, component, apply, str(expiry)
                ),
                "expires": str(expiry),
                "request_id": request,
            },
        }
        # Never retry a write on an ambiguous response.
        subprocess.run(
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "POST",
                path + "/dispatches",
                "--input",
                "-",
            ],
            input=json.dumps(body),
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )
        title = f"Management {component} {request}"
        end = time.monotonic() + wait
        while time.monotonic() < end:
            found = [
                r
                for r in github.gh(
                    path + "/runs?branch=main&event=workflow_dispatch&per_page=100"
                )["workflow_runs"]
                if r["display_title"] == title
            ]
            require(
                len(found) <= 1,
                "Ambiguous workflow run. Inspect GitHub before retrying.",
            )
            if found:
                run = found[0]
                require(
                    run["head_sha"] == head
                    and run["head_branch"] == "main"
                    and run["event"] == "workflow_dispatch"
                    and run["repository"]["full_name"] == repo
                    and str(run["repository"]["id"]) == gh["repositories"][REPO]
                    and run["run_attempt"] == 1
                    and type(run["id"]) is int,
                    "Unexpected run identity, commit or replay.",
                )
                if run["status"] == "completed":
                    url = f"https://github.com/{repo}/actions/runs/{run['id']}"
                    require(
                        run["conclusion"] == "success",
                        f"The managed workflow did not succeed. Inspect {url}",
                    )
                    return {
                        "operation": "applied"
                        if apply
                        else "identity checked"
                        if component == "identity"
                        else "previewed",
                        "component": component,
                        "head": head,
                        "run": url,
                        "planSHA256": info["planSHA256"],
                    }
            time.sleep(10)
    except Problem:
        raise
    except Exception as exc:
        raise Problem(
            f"Dispatch or observation failed. Check GitHub for request {request} before retrying."
        ) from exc
    raise Problem(
        f"Completion not verified. Check GitHub for request {request} before retrying."
    )
