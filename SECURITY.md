# Security

bodhirax runs entirely on your machine. The backend binds to `127.0.0.1` by default and only talks to the network when it's calling a model provider you configured — your prompts, test data, and API keys don't go anywhere else. Keys live in `~/.bodhirax/config.json` with `0600` permissions and are never logged or returned by any API response.

We don't defend against a fully compromised host — if an attacker already has code execution on your machine, this doesn't help. The threat model is leaked keys, exfiltrated data, accidental network exposure, and malicious model output, not a fully owned system.

## Reporting a vulnerability

Open a [private security advisory](https://github.com/Kunal-Somani/bodhirax/security/advisories/new) on GitHub, or email kunal120222@gmail.com if you'd rather not use GitHub. Include what you found, how to reproduce it, and what you think the impact is.

Don't open a public issue for anything that could be exploited before a fix ships.

## Response

We'll acknowledge a report within 5 business days and aim to have a fix or a mitigation plan within 30 days, depending on severity. If it's a real vulnerability, you'll get credit in the fix's commit message and release notes, unless you'd rather stay anonymous — just say so in your report.
