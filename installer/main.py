"""Administrator interface, independent of the domain developer CLI."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036 - diagnose unsupported interpreters before importing UTC
    print('{"error":"Use Python 3.11 or newer. Set PF_PYTHON to that interpreter."}')
    sys.exit(2)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from installer import config, controller, dispatch, doctor, planning, release
from installer.release import Problem, require


def parser():
    p = argparse.ArgumentParser(
        prog="pf", description="Plan and verify Platform Factory installations."
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        type=Path,
        default=Path(
            os.environ.get("PF_CONFIG", "~/.config/platform-factory/installation.json")
        ).expanduser(),
    )
    common.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable result without provider logs.",
    )
    commands = p.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser(
        "init", parents=[common], help="Write private installation inputs once."
    )
    initialize.add_argument(
        "--from",
        dest="template",
        type=Path,
        help="Start from a reviewed file instead of the example.",
    )
    for operation, description in {
        "baseline": "Capture a local baseline for a disposable management run.",
        "access": "Inspect, plan or reconcile temporary management grants.",
        "retire": "Plan or resume retirement of a disposable management run.",
    }.items():
        cmd = commands.add_parser(
            operation, parents=[common], help=description, allow_abbrev=False
        )
        cmd.add_argument(
            "--live",
            required=True,
            action="store_true",
            help="Read current GitHub and Google Cloud resources.",
        )
        cmd.add_argument(
            "--run-dir",
            type=Path,
            required=True,
            help="Private directory for baseline and operation receipts.",
        )
        if operation != "baseline":
            cmd.add_argument(
                "--approve",
                metavar="SHA256",
                help="Authorize this exact plan. Omit to inspect only.",
            )
        if operation == "access":
            cmd.add_argument(
                "--stage",
                required=True,
                choices=["identities", "core", "gitops", "off", "status"],
            )
        if operation == "retire":
            cmd.add_argument(
                "--state",
                required=True,
                choices=["archive", "retain"],
                help="Archive current generations or leave stale state live for operator review. History is preserved.",
            )
    for key, title in {
        "doctor": "Check installation requirements and report remedies.",
        "plan": "Calculate projects, capacity, cost and approval fingerprint.",
        "install": "Install a local bundle or execute a specifically approved management step.",
        "verify": "Rebuild and compare the bundle, or inspect a live Argo CD root.",
    }.items():
        cmd = commands.add_parser(key, parents=[common], help=title)
        if key != "plan":
            cmd.add_argument(
                "--live",
                action="store_true",
                help="Use current provider data. Hosted installation requires explicit approval.",
            )
        if key in ("install", "verify"):
            cmd.add_argument(
                "--directory",
                type=Path,
                help="Staged bundle directory. Defaults to CONFIG's directory / installation.",
            )
        if key in ("doctor", "plan", "install"):
            cmd.add_argument(
                "--component",
                default="all",
                choices=["all", *dispatch.COMPONENTS, "source", "source-check"]
                + (["signing"] if key == "doctor" else []),
            )
        cmd.add_argument(
            "--target", default="management", choices=list(planning.TARGETS)
        )
        if key == "verify":
            cmd.add_argument(
                "--synced",
                action="store_true",
                help="Also require an applied, healthy live root.",
            )
        if key in ("install", "plan"):
            cmd.add_argument(
                "--apply",
                action="store_true",
                help="Select a Terraform apply instead of its hosted preview.",
            )
        if key == "install":
            cmd.add_argument(
                "--approve",
                metavar="SHA256",
                help="Exact action digest reported by plan.",
            )
    return p


def approval(info, component, target, apply):
    return release.digest(
        release.encoded([info["planSHA256"], component, target, apply])
    )


def local_tools():
    require(
        shutil.which("git"),
        "Install Git and add it to PATH before checking the release.",
    )
    try:
        version = subprocess.run(
            [os.environ.get("HELM", "helm"), "version", "--template", "{{.Version}}"],
            text=True,
            check=True,
            capture_output=True,
            timeout=10,
            env={"PATH": os.environ["PATH"], "KUBECONFIG": os.devnull},
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        version = ""
    require(
        re.fullmatch(r"v3\.\d+\.\d+", version),
        "Use Helm 3.19.4. Add it to PATH or set HELM to the executable.",
    )
    return doctor.result(
        "local.tools",
        "pass" if version == "v3.19.4" else "warn",
        f"Git available, Python {sys.version.split()[0]}, Helm {version}.",
        ""
        if version == "v3.19.4"
        else "Use Helm 3.19.4 to reproduce the tested release.",
    )


def execution(args):
    os.umask(0o077)
    if args.command == "init":
        return {
            "operation": "initialized",
            "configuration": str(config.initialize(args.config, args.template)),
            "next": "Review the JSON fields before running pf plan.",
        }, 0
    tool_check = local_tools()
    settings = config.load(args.config)
    pins = release.pins()
    try:
        info, roots = planning.build(settings, pins)
    except Problem:
        raise
    except (ValueError, TypeError, KeyError) as exc:
        raise Problem(
            "Planner rejected the installation. Check domain ownership, registry pins, group emails, environment selection and project lengths."
        ) from exc
    if args.command in {"baseline", "access", "retire"}:
        from installer.lifecycle import execute

        return execute(args, settings, info, roots), 0
    target = args.target
    component = getattr(args, "component", "verify")
    apply = getattr(args, "apply", False)
    require(
        component in ("verify", "source", "source-check") or target == "management",
        "Select source or source-check for an environment target.",
    )
    require(
        target == "management" or target in info["hosts"],
        "Target absent from the plan.",
    )
    require(
        not apply or component in dispatch.COMPONENTS and component != "identity",
        "--apply requires a Terraform or pilot pull component.",
    )
    if component in ("dev-pull", "staging-pull"):
        required = "development" if component == "dev-pull" else "staging"
        require(
            required in info["hosts"],
            "Pilot pull target not included in the selected environments.",
        )
    token = approval(info, component, target, apply)
    if args.command == "plan":
        return {
            **info,
            "approval": token if component != "all" else None,
            "component": component,
            "target": target,
            "apply": apply,
        }, 0
    if args.command == "doctor":
        report = doctor.assess(settings, info, args.live, component, target)
        report["checks"].insert(0, {**tool_check, "blocking": False})
        return report, 0 if report["ready"] else 3
    path = getattr(args, "directory", None) or args.config.parent / "installation"
    bundle = planning.contents(info, roots)
    if not args.live:
        require(
            not getattr(args, "approve", None)
            and not apply
            and not getattr(args, "synced", False)
            and target == "management"
            and component in ("all", "verify"),
            "Hosted actions require --live. No hosted operation was attempted.",
        )
        op = (
            planning.install_bundle
            if args.command == "install"
            else planning.verify_bundle
        )
        return {
            "operation": op(path, bundle),
            "scope": "local bundle only",
            "directory": str(path),
            "planSHA256": info["planSHA256"],
            "hostedChanges": False,
        }, 0
    if args.command == "install":
        require(
            component != "all", "Select one reviewed component for a live operation."
        )
        require(
            args.approve == token,
            "Review pf plan for this exact component, target and apply mode. Supply its --approve digest.",
        )
    planning.verify_bundle(path, bundle)
    report = doctor.assess(settings, info, True, component, target)
    if not report["ready"]:
        return report, 3
    require(
        release.pins() == pins and config.load(args.config) == settings,
        "Source or configuration changed during verification.",
    )
    if component == "source-check":
        from installer.temporary_source import verify

        return verify(settings, info, roots, target), 0
    if component in ("source", "verify"):
        return controller.controller(
            settings,
            info,
            roots,
            target,
            install=component == "source",
            synced=getattr(args, "synced", False),
        ), 0
    return dispatch.dispatch(settings, info, component, apply), 0


def explain(data):
    if data.get("operation") in {"baseline", "access", "retire"}:
        return json.dumps(data, indent=2, sort_keys=True)
    if "checks" in data:
        lines = [
            f"Installation readiness · {data['scope']} · {data['component']} · {data['target']}"
        ]
        for row in data["checks"]:
            marker = "BLOCK" if row["blocking"] else row["status"].upper()
            category = " (" + row["status"] + ")" if row["blocking"] else ""
            lines.append(f"{marker:7} {row['id']}{category}  {row['detail']}")
            if row["remedy"] and row["status"] != "pass":
                lines.append("        " + row["remedy"])
        lines.append(
            "Ready for the selected scope."
            if data["ready"]
            else f"Hosted installation blocked · {data['blockers']} blocking findings. No install was dispatched."
        )
        return "\n".join(lines)
    if "cost" in data:
        c = data["cost"]
        signer = data["signing"]
        requirement = (
            "GitHub Enterprise Cloud"
            if signer["provider"] == "github-native"
            else "GitHub Team or higher"
        )
        lines = [
            f"{data['github']} · {data['region']} · {len(data['projects'])} projects · {data['clusterCount']} clusters",
            f"Build signing  {signer['provider']} · {requirement}",
            "Projects  " + ", ".join(data["projects"]),
        ]
        if signer["provider"] != "github-native":
            lines.append(
                f"Signer  {signer['endpoint']} · {signer['keyRef']} · public key SHA-256 {signer['keySHA256']}"
                if all(signer.values())
                else "Signer details incomplete · managed publication blocked"
            )
        for name, env in data["environments"].items():
            lines.append(
                f"{name} · {env['plannedObjects']} planned objects · {', '.join(env['domains'])}"
                + (" · plan only" if env["planOnly"] else "")
            )
        lines.extend(
            [
                f"{c['hours']} h · USD {c['oneNodePerCluster']} to {c['twoNodesPerCluster']} with 1–2 nodes per cluster",
                c["assumptions"],
                "Excluded  " + c["exclusions"],
                "Cleanup",
                *["  " + v for v in data["cleanup"]],
                "Plan SHA-256  " + data["planSHA256"],
            ]
        )
        if data["approval"]:
            lines.append(
                f"{data['component']} {data['target']} apply={data['apply']}  --approve "
                + data["approval"]
            )
        return "\n".join(lines)
    return "\n".join(f"{k}  {v}" for k, v in data.items())


def main():
    args = parser().parse_args()
    try:
        result, status = execution(args)
    except Problem as error:
        result, status = {"error": str(error)}, 2
    except ModuleNotFoundError:
        result, status = (
            {
                "error": "Install installer/requirements.txt in the selected Python environment."
            },
            2,
        )
    except Exception:  # noqa: BLE001 - provider errors can contain private arguments
        result, status = (
            {
                "error": "Installation stopped. Check release files, tool versions, configuration and access. No success recorded."
            },
            2,
        )
    print(
        json.dumps(result, indent=2, sort_keys=True) if args.json else explain(result)
    )
    return status


if __name__ == "__main__":
    sys.exit(main())
