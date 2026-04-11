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
