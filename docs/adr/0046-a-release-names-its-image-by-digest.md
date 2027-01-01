# ADR-0046 · A release names its image by digest

Status: Accepted · January 1, 2027 · uses [ADR-0032](0032-one-chart-and-separate-environments.md) and [ADR-0041](0041-tools-as-ordinary-services.md)

## Decision

**A web service or worker names its image with a tag and a digest.** The tag is for people. The digest is for the cluster.

```yaml
image:
  repository: REGISTRY/SERVICE
  tag: a1b2c3d4e5f6-20260101T090000Z
  digest: sha256:0000000000000000000000000000000000000000000000000000000000000000
```

- **The [workload chart](https://github.com/platform-factory/platform-blueprints) writes them as `REPOSITORY:TAG@DIGEST`**, from version 1.3.0.
- **Every cluster refuses a service's tag without a digest.** It also refuses a digest without a tag, a tag in another format, and an image from another path.
- **A job or scheduled job names a digest alone**, as before.
- **The [publish workflows](https://github.com/platform-factory/platform-workflows) report both values for every image.** Hello World's bot writes both to development in one commit. Every other release copies both lines in a pull request.

## Why

**A tag is a name, and a name can point somewhere else.** Until now, the cluster checked the image's path and the tag's format. The registry refuses a change to a tag, but that's one setting, and a registry administrator can turn it off. Then the same tag in Git could start a different image.

**A digest comes from the image's own contents.** It's `sha256:` and 64 characters, and no other image has it. When an image name holds both a tag and a digest, [Kubernetes pulls by the digest](https://kubernetes.io/docs/concepts/containers/images/#image-names). So the image that starts is the one that Git names, whatever the registry says about the tag.

**We kept the tag, because people can't read a digest.** The tag holds the source commit and the build time, so a person can see which release runs.

**It needs no new tool.** The chart, the cluster rule, and the release step each changed by a few lines. A checker in the cluster that verifies who built an image is a separate decision, and we haven't made it.

## Consequences

- **Nothing checks that the tag and the digest name the same image.** The cluster runs the digest. If someone copies one line without the other, the tag that people read is wrong. Always copy both lines from the same publish run.
- **A release changes two lines instead of one.** To roll back, put the earlier tag and digest back.
- **An older chart can't release a web service or worker.** Versions before 1.3.0 write the tag alone, and the clusters refuse that. A service moves to chart 1.3.0 before its next release.
- **Whoever can change a service's `main` branch still chooses what runs.** The cluster checks that `main` names one exact image from the service's own path. It doesn't check who built that image. A person still [verifies the signature](../security.md#review-releases-and-their-origin).

## How we moved

The change reached the clusters in three steps, so that the rule never refused a running service. Each step went to development and `shared-nonprod` before the environments after them:

1. The clusters accepted a tag with or without a digest.
2. Each service moved to chart 1.3.0 and added its digest, one environment at a time. Each restarted once. A service with a disk was away for a few minutes, because its disk moves to the new pod.
3. The clusters began to refuse a tag without a digest.

After the last step, we asked each cluster to accept eight image names without applying them. Each cluster accepted the tag with its digest and refused the other seven. Two of the seven were the tag alone and the digest alone.
