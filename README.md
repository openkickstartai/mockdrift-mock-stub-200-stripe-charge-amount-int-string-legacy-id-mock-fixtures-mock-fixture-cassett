# MockDrift — Mock/Stub Drift Detection Engine

> Your 200 unit tests are green. Production is on fire. Because Stripe changed `charge.amount` from `int` to `string` three months ago and your mock fixtures are still frozen in time.

**MockDrift** detects schema drift between your mock fixtures and real API responses before it reaches production.

## 🚀 Quick Start

```bash
pip install -r requirements.txt

# Compare two JSON files for schema drift
python cli.py diff tests/fixtures/stripe_charge_old.json tests/fixtures/stripe_charge_new.json

# Scan all fixtures in a directory
python cli.py scan tests/fixtures/

# Check fixture against live API endpoint [PRO]
python cli.py check tests/fixtures/stripe_charge.json https://api.stripe.com/v1/charges/ch_test -H "Authorization:Bearer sk_test_xxx"

# CI gate — exit code 1 if drift detected
python cli.py diff old.json new.json --fail-on-drift
```

## 📊 Why Pay for MockDrift?

| Pain | Cost Without MockDrift | Cost With MockDrift |
|------|----------------------|--------------------|
| Stripe field type change breaks checkout | 4h incident + revenue loss | Caught in CI, 0 downtime |
| Internal service removes field silently | 2-day debugging across teams | PR comment in 30 seconds |
| VCR cassettes 6 months stale | False confidence, prod failures | Automated staleness alerts |

**Average cost of one mock-drift incident: $5,000–$50,000.**
**MockDrift Pro: $49/month.**

## 💰 Pricing

| Feature | Free | Pro ($49/mo) | Enterprise ($399/mo) |
|---------|------|-------------|---------------------|
| Local file diff | ✅ | ✅ | ✅ |
| Directory scan | ✅ | ✅ | ✅ |
| Health score | ✅ | ✅ | ✅ |
| JSON output | ✅ | ✅ | ✅ |
| CI gate (--fail-on-drift) | ✅ | ✅ | ✅ |
| Live API probing | 3/day | Unlimited | Unlimited |
| Batch check (config file) | ❌ | ✅ | ✅ |
| GitHub Action PR comments | ❌ | ✅ | ✅ |
| Slack/Teams notifications | ❌ | ✅ | ✅ |
| Trend dashboard (SaaS) | ❌ | ✅ | ✅ |
| SSO / SAML | ❌ | ❌ | ✅ |
| Audit trail (SOC2/HIPAA) | ❌ | ❌ | ✅ |
| Self-hosted deployment | ❌ | ❌ | ✅ |
| SLA + priority support | ❌ | ❌ | ✅ |

## 🔒 Security-First Design

- **Zero third-party HTTP dependencies** in core — uses Python stdlib only
- File size limits enforced (10MB max) to prevent resource exhaustion
- URL scheme validation before any network request
- TLS verification enabled by default on all outbound connections
- No credentials stored — all auth via CLI flags or env vars

## 🏗️ How It Works

1. **Extract** — Recursively infer type schema from JSON fixture data
2. **Diff** — Compare fixture schema vs live/updated schema
3. **Score** — Compute health score (0–100) based on drift severity
4. **Gate** — Block CI pipeline if critical drift detected

## License

BSL 1.1 — Free for teams ≤5. Commercial license required for larger teams.
