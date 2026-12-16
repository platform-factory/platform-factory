# Choose a private build signer

A platform administrator selects the signing provider and verifies the protected enrollment. Product teams keep the same reviewed build and promotion process. The installer requires [protected private branches](github.md) and enforces the selected provider without fallback.

| Provider | GitHub plan for private repositories | What the administrator operates |
| --- | --- | --- |
| `gcp-kms` | Team or higher | A platform signing service with a dedicated Cloud KMS key in the artifact project |
| `openbao` | Team or higher | A platform signing service with a dedicated OpenBao Transit key |
| `github-native` | Enterprise Cloud | GitHub's [private artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) |

## Update the installation profile

In your private copy of [installation.json](example.json), supply exactly one top-level `signing` object. The sample selects `gcp-kms` with null details for a local forecast. An earlier profile without the object stops with a migration message. Choose an explicit provider, review the new plan and stage a fresh directory. Keep the original profile, installation, verifier keys and evidence for rollback.

For a separate signer, use the HTTPS address of the platform signing service. Do not use a cloud API or OpenBao address directly. Specify a lowercase fully qualified DNS host and the literal path `/v1/sign` without credentials, port, fragment or query. Supply the lowercase SHA-256 of the independently reviewed ECDSA P-256 public key encoded as DER SubjectPublicKeyInfo. The provider must match the reference scheme.

For Cloud KMS, pin a numeric key version. Replace the example project with the exact value of `gcp.artifactProject`. Replace the null fingerprint before enrollment.

```json
{
  "provider": "gcp-kms",
  "endpoint": "https://sign.example.org/v1/sign",
  "keyRef": "gcpkms://projects/sample-images/locations/us-central1/keyRings/builds/cryptoKeys/publisher/versions/1",
  "keySHA256": null
}
```

For OpenBao, specify the Transit key name. Replace the null fingerprint before enrollment. The fingerprint changes when the key rotates even if the name stays the same.

```json
{
  "provider": "openbao",
  "endpoint": "https://sign.example.org/v1/sign",
  "keyRef": "openbao://build-signer",
  "keySHA256": null
}
```

To calculate the fingerprint from a public PEM file obtained independently from the key administrator, run this in the [installer Python environment](README.md#1-start-with-an-unchanged-release).

```sh
python3 -I -B - "$PUBLIC_KEY_PEM" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys
from cryptography.hazmat.primitives import serialization as fmt
from cryptography.hazmat.primitives.asymmetric import ec

key = fmt.load_pem_public_key(Path(sys.argv[1]).read_bytes())
if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1):
    raise SystemExit("Expected a P-256 public key")
print(sha256(key.public_bytes(fmt.Encoding.DER, fmt.PublicFormat.SubjectPublicKeyInfo)).hexdigest())
PY
```

For GitHub native, leave all three external signer details null. A Team account cannot pass this provider's private attestation check.

```json
{
  "provider": "github-native",
  "endpoint": null,
  "keyRef": null,
  "keySHA256": null
}
```

## Bind the policy to the protected revision

1. Resolve the private workloads through the [trusted registry reader](README.md#2-describe-your-installation). Select the complete set of workloads to enroll. Keep the approved registry revision and resolved rows in the installation profile. Empty, extra or missing enrollments block this check.
2. Write the signing object to a file outside Git for the registrar. For example, use `jq -e '.signing' "$PF_CONFIG" > "$INSTALL/signing.json"` in a new private installation directory. Verify the service address, provider, key reference and fingerprint independently. Never put private keys, tokens, service credentials or the full installation profile into the registration.
3. Follow [managed enrollment](../../platform-workflows/MANAGED.md) with the reviewed signing object. Have the registrar sign the exact enrollment and have the trust administrator compare the registrar public key out of band. Protect `platform-workflows` main and pin the resulting commit in the caller, federation policy and signing service. The unmodified release ships with an empty enrollment.
4. Keep an independently verified copy of the registrar's `registrar.allowed_signers` file outside all Git checkouts. Its contents must match the protected copy byte for byte. Set `PF_REGISTRAR_SIGNERS` to its absolute physical path without symlinks. Disallow group and other writes. Never establish trust solely from the checkout being verified.
5. For Cloud KMS or OpenBao, set up the signing service, independent custody and trusted verifier keys as described in the [signing service and custody guide](../../platform-workflows/SIGNING.md). Separate the signing role from the image publisher, promotion identity and key administrator. Preserve approved versions and recovery procedures. Confirm the service has a protected audit ledger before deploying.

## Check the signer

Run from the guide checkout on the approved registry reader with `gh`, Git, OpenSSH with `ssh-keygen -Y verify`, Helm and the installer dependencies. Use reviewed local paths. Set `PF_CONFIG` to the private installation profile.

```sh
export PF_REGISTRY_CHECKOUT=/absolute/path/to/private-registry
export PF_REGISTRY_LEDGER=/absolute/path/to/worker/bindings.sqlite
export PF_REGISTRAR_SIGNERS=/absolute/path/to/trust/registrar.allowed_signers
./pf plan
./pf doctor --live --component signing
```

This scope checks the subscription, private domains and workflow repositories, actual branch controls, executable pins, successful checks, registry records, signature, expiry, signed provider and workload set. It skips GCP queries, controller Apps and live signing. For GitHub native this completes the prerequisite check. For external signers the command returns 3 until the service check is enabled.

After confirming the registered service address, explicitly allow one read per invocation.

```sh
PF_VERIFY_SIGNER=1 ./pf doctor --live --component signing
```

The installer queries `GET /v1/health` on the enrolled host only after the preceding checks pass. All resolved addresses must be publicly routable. The request uses a checked address, TLS 1.2 or later with certificate and hostname verification, and no application credentials, proxy forwarding, redirects or alternate services. A private-network-only endpoint remains unverified by this probe. The operator must have run a successful signing probe in the last 15 minutes. The service must report readiness, the exact provider, key reference, public fingerprint, numeric owner and workflow repository IDs and current protected workflow commit. The installer checks main again for drift. No health response can authorize a release.

For the full report, keep the same settings when running `./pf doctor --live`. A missing approval, stale enrollment, different protected revision or unavailable service blocks full readiness. The management identity check can proceed independently of build signing.

Before approving a real promotion, verify a private registered build, independent evidence retention, rejection of a mismatched caller and rollback from retained evidence. Repeat after a key or provider change with a newly reviewed enrollment, caller and federation pins and a fresh local bundle. Keep the previous trust material available for authorized historical verification and apply the compromise policy to any revoked keys.
