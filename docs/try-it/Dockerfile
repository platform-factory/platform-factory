# The toolbox for docs/TRY-IT.md: everything the offline checks need, in one
# image, so the only thing a visitor installs is Docker.
#
#   Python 3.12 + PyYAML 6.0.3   the pull-request checkers (bash is what
#                                cycle.sh's tests call; git, openssl and shasum
#                                served a step TRY-IT no longer has, and stay
#                                so this is the image its results came from)
#   Helm 3.19.4                  the Helm that Argo CD v3.4.6 bundles, and the
#                                one platform-config's CI installs; Helm 4
#                                fails platform-config's version check
#
# Native on amd64 and arm64: Docker sets TARGETARCH to the machine's own
# architecture, and the Helm tarball is checked against the checksum
# get.helm.sh publishes for that architecture (the amd64 one is also pinned in
# platform-config's .github/workflows/charts.yml).
FROM python:3.12.12-alpine3.22

RUN apk add --no-cache bash git openssl perl-utils \
 && pip install --no-cache-dir --root-user-action=ignore --disable-pip-version-check pyyaml==6.0.3

ARG TARGETARCH
ARG HELM_VERSION=v3.19.4
RUN case "$TARGETARCH" in \
      amd64) sum=759c656fbd9c11e6a47784ecbeac6ad1eb16a9e76d202e51163ab78504848862 ;; \
      arm64) sum=9e1064f5de43745bdedbff2722a1674d0397bc4b4d8d8196d52a2b730909fe62 ;; \
      *) echo "no Helm checksum pinned for '$TARGETARCH'" >&2; exit 1 ;; \
    esac \
 && wget -qO /tmp/helm.tar.gz "https://get.helm.sh/helm-${HELM_VERSION}-linux-${TARGETARCH}.tar.gz" \
 && echo "$sum  /tmp/helm.tar.gz" | sha256sum -c - \
 && tar -xzf /tmp/helm.tar.gz -C /usr/local/bin --strip-components=1 "linux-${TARGETARCH}/helm" \
 && rm /tmp/helm.tar.gz \
 && helm version --short

WORKDIR /w
