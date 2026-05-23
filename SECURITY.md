# Security Policy

## Data & PII

- **All data in `data/` is 100% synthetic** — generated entirely by Faker and NumPy.
- The `data/` directory is **gitignored in its entirety** and must never be committed.
- Advisor names, emails, phone numbers, customer names, and pitch bodies exist only at runtime.
- The `DataGovernancePolicy` class enforces PII pseudonymisation via SHA-256 and purpose-limited access.

## Secrets

- API keys and credentials are loaded from `.env` (gitignored).
- `.env.example` is the only credentials file in version control — it contains **no real values**.
- Never commit `.env`, `*_credentials.json`, or any file containing real tokens.

## Reporting a Vulnerability

Please open a private GitHub Security Advisory rather than a public issue.

## Dependency Scanning

Run `pip audit` regularly to check for known CVEs in dependencies.
