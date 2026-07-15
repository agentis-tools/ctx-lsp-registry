# Security policy

Registry entries tell ctx what executable to configure for a language. ctx only writes
configuration after showing the user the exact command and getting explicit confirmation,
and only spawns the server during indexing — but a malicious or compromised entry is
still a real risk we take seriously.

## Reporting

If you believe an entry is malicious, points at a compromised upstream, or an install
hint is unsafe:

- Use [GitHub private vulnerability reporting](../../security/advisories/new) on this
  repository, or
- If that's unavailable, open an issue titled "security: <language>" **without**
  exploit details and a maintainer will follow up privately.

Please include the entry file, what you observed, and the server version involved.

## Scope

- Manifest entries (`registry/*.toml`, `index.toml`) and install hints.
- The validation tooling (`scripts/validate.py`, CI workflow).

Vulnerabilities in ctx itself belong in the
[ctx repository](https://github.com/agentis-tools/ctx).
