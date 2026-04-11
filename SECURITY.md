# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| **0.3.x** | ✅ Current release line |
| 0.2.x, 0.1.x | ⚠️ Best-effort / upgrade recommended |

## Reporting a Vulnerability

We take security seriously. If you discover a vulnerability, please report it responsibly.

### How to Report

**DO NOT** open a public GitHub issue for security vulnerabilities.

Instead, please email: **ashish.mishra.ai+security@icloud.com**

Include:
- Description of the vulnerability
- Steps to reproduce
- Impact assessment
- Any suggested fixes

### What to Expect

- **Acknowledgment** within 48 hours
- **Assessment** within 7 days
- **Fix timeline** communicated within 14 days
- **Public disclosure** coordinated after fix is released

### Scope

The following are in scope:
- Anvaya backend (Python/FastAPI)
- Anvaya frontend (React)
- Docker images
- CI/CD pipeline security
- Dependency vulnerabilities

### Operational risks (self-hosted)

These behaviors are **by design** for a local-first app; tighten them for shared or internet-facing deployments.

| Topic | Risk | Mitigation |
| ----- | ---- | ---------- |
| **MCP over SSE** | Tools and `anvaya://graph/viz` can read note text and create notes. Binding SSE to `0.0.0.0` without auth exposes that to the network. | Default bind is **127.0.0.1**. Set **`ANVAYA_MCP_TOKEN`** and send header **`Authorization: Bearer`** plus that secret from clients, or expose MCP only via **SSH tunnel** / VPN. Binding to all interfaces **without** a token requires **`ANVAYA_MCP_INSECURE_PUBLIC_BIND=1`** (explicit opt-in to an insecure configuration). |
| **Entity resolution** | Near-duplicate merging can call your configured LLM with short note snippets in the background, not only on explicit chat. | Set **`features.entity_resolution_llm: false`** in `config.yaml` or **`ANVAYA_ENTITY_RESOLUTION_LLM=0`** to use heuristics only (no LLM calls for dedupe). |
| **Meeting transcribe** | Large uploads can stress CPU/memory (Whisper). | **`ANVAYA_MEETING_MAX_UPLOAD_BYTES`** caps body size (default 25 MiB). Prefer **ingress limits** at your reverse proxy as well. |
| **Telegram / Discord bridge** | Error text to users is generic by default; enable **`ANVAYA_BRIDGE_VERBOSE_ERRORS=1`** only for debugging. | See `services/bridge.py`. |

### Security Measures

Anvaya employs:
- **SAST**: CodeQL + Semgrep + Bandit on every PR
- **SCA**: pip-audit (Python) + npm audit (frontend) in CI; Dependabot PRs for updates
- **Container Scanning**: Trivy on Docker images
- **Secret Scanning**: GitHub secret scanning + gitleaks in pre-commit
- **Dependencies**: Semver ranges in `pyproject.toml` / `package.json`; lockfiles where applicable; Dependabot + CI audits
- **SBOM**: CycloneDX SBOM generated on every release
- **OpenSSF Scorecard**: Automated security assessment

### Hall of Fame

We gratefully acknowledge security researchers who help keep Anvaya safe. Contributors will be listed here (with permission).
