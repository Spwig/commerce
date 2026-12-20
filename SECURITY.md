# Security Policy

## Reporting a vulnerability

If you believe you've found a security issue in Spwig — the core platform, an
official theme, an official integration, or one of the SDKs — please report it
privately.

**Email:** support@spwig.com

Please do **not** open a public GitHub issue for security reports.

Include enough detail for us to reproduce the issue:

- Affected repo(s) and version(s)
- Reproduction steps or proof-of-concept
- Expected vs. actual behaviour
- Any log excerpts, screenshots, or scripts that help
- Your assessment of the impact
- Whether you'd like credit in the disclosure

If your report involves a live installation on Spwig-hosted infrastructure
(e.g. a merchant on `*.myspwig.com`), please make that clear so we can
coordinate patching there in parallel with the OSS fix.

## What to expect from us

- **A reply within 72 hours if your finding is new.** We don't reply to
  reports of issues we already know about, have already fixed, or that are
  out of scope.
- **For new findings, triage within 5 business days** — we'll confirm the
  issue, ask any clarifying questions, and give you a rough severity
  assessment
- **Coordinated disclosure timeline** — we aim to ship a patched release
  within 90 days of confirmation for most issues; critical issues we treat as
  a drop-everything priority. We'll agree the exact timeline with you.
- **Credit for new findings** in the release notes and CVE (if applicable),
  unless you ask to remain anonymous

## No bounty

Spwig is an open-source, community-driven project. As such, there is no bug
bounty and we don't pay rewards for reports. Please don't ask for one as a
condition of sharing a finding.

## Scope

**In scope:**
- `Spwig/commerce` — the core Django platform (this repo)
- `Spwig/components` — themes, admin utilities, provider integrations
- `Spwig/theme-sdk`, `Spwig/headless-sdk`, `Spwig/react`, `Spwig/provider-sdks`
- Any Spwig-hosted service reachable at `*.spwig.com` (`geoip.spwig.com`,
  `geocoder.spwig.com`, `updates.spwig.com`, `push.spwig.com`,
  `sso.spwig.com`, and any live subdomain merchants can hit)
- The Spwig-hosted merchant fleet at `*.myspwig.com`

**Out of scope:**
- Denial-of-service attacks against Spwig-hosted infrastructure
- Reports from automated scanners or AI tools without a working
  proof-of-concept against the current release
- Third-party components we depend on (e.g. Django itself, PostgreSQL, Redis) —
  please report those upstream. If a Spwig-specific misconfiguration
  makes an upstream issue exploitable, that's in scope.
- Merchant-specific configuration issues (e.g. a merchant using weak passwords)

## Safe-harbour

If you make a good-faith effort to comply with this policy, we will not
pursue legal action against you or ask law enforcement to investigate you.
Good faith means:

- You gave us a reasonable window to respond before disclosing publicly
- You only accessed data or systems as much as needed to demonstrate the issue
- You didn't degrade the service or exfiltrate data beyond what's needed to prove impact
- You didn't extort us or a merchant using the finding

## Supported versions

We patch security issues on the current stable release and one release back.
Older releases receive security patches only for critical issues on a
best-effort basis.

## PGP

If you'd like to encrypt your report, ask via email first and we'll share a
current PGP key.
