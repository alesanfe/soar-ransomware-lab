---
id: SEC-IMAGE-SIGNING
title: "Image signing and provenance verification (SUP-02 / SC2)"
description: "(TheHive, Cortex, MISP, Grafana, Shuffle upstream, Orborus base) are"
type: explanation
subtype: security
audience: [maintainer, reviewer]
owner: security-team
status: active
criticality: critical
language: en
created: 2026-11-09
last_reviewed: 2026-12-02
next_review: 2027-03-02
review_cycle_days: 90
related: [SEC-README, SEC-ASVS-L2-MAPPING, SEC-SSO-OVERLAY, SEC-WEBHOOK-EVIDENCE-MATRIX, IMG-INV-001]
tags: [explanation, security]
---

# Image signing and provenance verification (SUP-02 / SC2)

## Índice

- [Verifying a release image (consumers)](#verifying-a-release-image-consumers)
- [Scope and honest limits](#scope-and-honest-limits)

## Verifying a release image (consumers)

```bash
# 1. Resolve the digest (never verify a mutable tag)
DIGEST=$(docker buildx imagetools inspect \
  ghcr.io/<owner>/soar-api:1.4.0 --format '{{.Manifest.Digest}}')

# 2. Verify the cosign signature — proves the image was built by the
#    release workflow of this repository on GitHub-hosted runners
cosign verify "ghcr.io/<owner>/soar-api@${DIGEST}" \
  --certificate-identity-regexp \
    "https://github.com/<owner>/<repo>/.github/workflows/release.yml@.*" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"

# 3. Inspect SLSA provenance (source repo, workflow, materials)
cosign verify-attestation --type slsaprovenance \
  --certificate-identity-regexp \
    "https://github.com/<owner>/<repo>/.github/workflows/release.yml@.*" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  "ghcr.io/<owner>/soar-api@${DIGEST}" | jq '.payload' -r | base64 -d | jq

# 4. Inspect the CycloneDX SBOM for Python dependencies (uploaded as
#    release artifact `sbom-<tag>` for soar-api)
cosign verify-attestation --type spdxjson ... # buildkit SBOM attestation
```

## Scope and honest limits

- Signing covers **project-built images only**. Third-party bases
  (TheHive, Cortex, MISP, Grafana, Shuffle upstream, Orborus base) are
  pinned by tag/digest in compose files but are upstream-signed or
  unsigned — not covered by our cosign signature.
- A signature proves *who built it and from which workflow*, not that
  the image is free of vulnerabilities — pair with `pip-audit` over
  `requirements.lock` and the Trivy/Grype scan results in CI.
- Keyless signing relies on Sigstore transparency (Rekor). Air-gapped
  verification requires exporting the Rekor bundle (`cosign sign --bundle`).
- Until the first `v*.*.*` tag is pushed, this pipeline is **verified by
  review and self-check design, not by execution evidence** — see the
  SUP-02 row in `docs/17-technical-backlog-9of10.md` for the residual.