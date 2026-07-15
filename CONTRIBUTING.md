# Contributing to ctx-lsp-registry

Adding a language (or an alternative server for an existing language) is one TOML file
plus one index entry — no ctx code changes.

## Adding a language

1. Create `registry/<language>.toml` following the [schema](schema/SCHEMA.md). Start from
   an existing entry, e.g. [registry/python.toml](registry/python.toml).
2. Add the language to `index.toml` (`recommended` + `servers` must exactly match the
   server names in your entry file).
3. Validate locally:
   ```bash
   python3 scripts/validate.py
   ```
4. Open a PR and fill in the checklist.

## Adding an alternative server for an existing language

Append a `[[servers]]` table to the language's file and list its name in `index.toml`.
Leave `recommended = true` on the existing default unless there's consensus to switch —
changing the recommended server affects what every `ctx lsp add` user gets.

## Requirements for every entry

- **Official server only.** `homepage` must point to the server's upstream project.
  Forks and wrappers need a good reason.
- **stdio.** The `command` + `args` must start a server speaking LSP over stdin/stdout.
- **Tested.** You've run the exact command locally against a real project.
  Say which server version you tested in the PR description.
- **Useful capabilities.** List only capabilities the server actually supports;
  ctx uses `documentSymbol` (symbols), `definition` (call resolution), and
  `callHierarchy`/`references`/`implementation` (edges) when available.
- **Working install hints.** `install.default` is required; add `macos`/`linux`/`windows`
  variants when they differ.

## Review policy

Maintainers review every PR before merge — this registry configures what ctx users
launch on their machines, so entries are held to a curation bar: official upstream,
sane launch command, no suspicious flags (network exfiltration, shell wrappers, etc.).
CI (`scripts/validate.py`) enforces the schema; reviewers enforce the trust bar.

The `v1` branch is what released ctx binaries consume. It's kept in sync with `main`
after review; never force-push it.
