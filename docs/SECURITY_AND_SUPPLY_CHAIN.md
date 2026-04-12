# Security & Supply Chain

> For vulnerability reporting, see [SECURITY.md](../SECURITY.md).

## CI Pipeline (16 jobs on typical PR/push; Docker/SBOM on `main` only)

| Category | Tools |
|----------|-------|
| **Code Quality** | SonarCloud (bugs, code smells, duplication), Ruff (lint + format), mypy (type checking) |
| **Test Coverage** | pytest-cov → Codecov + SonarCloud (~55% line coverage on `src/`; target is to raise over time) |
| **SAST** | Bandit (Python), Semgrep (multi-language), CodeQL (GitHub) |
| **Secret Scanning** | gitleaks (pre-commit + CI) |
| **SCA** | pip-audit (Python), npm audit (JavaScript) |
| **Container Security** | Trivy (image + filesystem scan) |
| **License Compliance** | pip-licenses (Apache/MIT/BSD allowlist) |
| **SBOM** | CycloneDX (JSON, attached to every release) |

## Supply Chain Security

Every layer of the build and release process is hardened against supply chain attacks:

**Build Integrity**
- All 102 GitHub Actions references are **pinned to commit SHAs**, not mutable version tags. This prevents attacks where a compromised upstream action pushes malicious code through a tag update.
- [StepSecurity Harden Runner](https://github.com/step-security/harden-runner) runs on every CI job, auditing all outbound network calls. Unexpected egress is flagged.
- [Dependabot](https://docs.github.com/en/code-security/dependabot) monitors 4 ecosystems (pip, npm, GitHub Actions, Docker) for vulnerable dependencies and opens automated PRs.

**Container Provenance**
- Docker images published to GHCR include [GitHub artifact attestations](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/using-artifact-attestations-to-establish-provenance-for-builds) providing **SLSA Build Level 3 provenance**. You can cryptographically verify that any image was built from this repository's source code.
- Released images are signed with [cosign/Sigstore](https://www.sigstore.dev/) for tamper-evident distribution.

**Verify a container image:**
```bash
# Verify cosign signature
cosign verify ghcr.io/ashish-mishra-ai/anvaya-ai:v0.3.1 \
  --certificate-identity-regexp="github.com/ashish-mishra-ai/anvaya-ai" \
  --certificate-oidc-issuer="https://token.actions.githubusercontent.com"

# Verify SLSA provenance
gh attestation verify oci://ghcr.io/ashish-mishra-ai/anvaya-ai:v0.3.1 \
  --owner ashish-mishra-ai
```

**Scorecard**
- [OpenSSF Scorecard](https://scorecard.dev/viewer/?uri=github.com/ashish-mishra-ai/anvaya-ai) evaluates the repository against security best practices (branch protection, dependency updates, CI tests, code review, signed releases).

## Release Pipeline (9 stages, triggered by version tags)

Releases are triggered by pushing a `v*` tag (e.g., `git tag v0.3.1 && git push origin v0.3.1`).

```
Stage 1: Unit + Integration Tests (130+ tests; run `pytest` for current count)
Stage 2: Build Frontend | Build Python Package | Generate SBOM + Licenses
Stage 3: Docker Build (slim + allinone, multi-arch linux/amd64 + linux/arm64)
Stage 4: E2E Smoke Tests (against the actual published container)
Stage 5: Trivy Security Scan (CRITICAL + HIGH on both image variants)
Stage 6: cosign Image Signing (Sigstore keyless)
Stage 7: GitHub Release (changelog, Python wheel, SBOM, Trivy reports, coverage)
```

**E2E smoke tests** run against the real Docker container (launched as a GitHub Actions service). They verify:
- Application boots and passes health checks
- Full CRUD cycle (create, read, update, delete notes)
- Search returns results
- Knowledge graph endpoint responds
- Frontend serves HTML with script tags
- Stats endpoint returns valid JSON

The LLM is not required for these tests — they validate application correctness, not AI output quality. AI-specific features are tested in unit tests with deterministic mocked responses.

## Testing Strategy

| Layer | What | LLM Required? | When |
|-------|------|---------------|------|
| **Unit tests** | AI pipeline modules under `src/ai/`, RAG, entities, temporal, memory, communities, MCP helpers, etc. | No (mocked) | Every commit |
| **Integration tests** | Full API CRUD, search, graph, auth, database | No | Every commit |
| **E2E smoke tests** | Real Docker container: boot, health, CRUD, search, frontend | No | Every release |
| **AI integration tests** | Prompt quality, RAG relevance, entity extraction accuracy | Yes (Groq free tier) | Planned for release pipeline |

## Quality Dashboards

- [SonarCloud](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai) — Quality Gate, coverage, security hotspots, code smells
- [Codecov](https://codecov.io/gh/ashish-mishra-ai/anvaya-ai) — Line and branch coverage with PR annotations
- [OpenSSF Scorecard](https://scorecard.dev/viewer/?uri=github.com/ashish-mishra-ai/anvaya-ai) — Repository security posture
