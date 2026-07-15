# ctx-lsp-registry

Community-curated [Language Server Protocol](https://microsoft.github.io/language-server-protocol/)
configurations for [ctx](https://github.com/agentis-tools/ctx), the context layer for coding agents.

ctx indexes code with fast built-in tree-sitter parsers, and can **augment or replace** them with
any LSP language server for compiler-grade symbols and call resolution. This registry is how new
languages reach ctx users without anyone writing Rust: each entry describes a recommended language
server — how to launch it, what it can do, and how to install it.

## Using the registry

With ctx installed:

```bash
ctx lsp list --available   # what the registry offers
ctx lsp add python         # review + confirm, writes [lsp.python] to .ctx/config.toml
ctx lsp update             # refresh registry-sourced entries
```

`ctx lsp add` never executes anything: it shows the exact server command and only writes
configuration after you confirm. Servers are spawned during indexing, and a missing or crashing
server falls back to ctx's built-in parsers with a warning.

ctx binaries fetch from the **`v1` branch** of this repository, which always contains manifests
with `schema_version = 1`. Future incompatible schema changes will live on a `v2` branch, so
released binaries never break.

## Languages

| Language | Recommended server | Entry |
|---|---|---|
| Python | pyright | [registry/python.toml](registry/python.toml) |
| TypeScript / JavaScript | typescript-language-server | [registry/typescript.toml](registry/typescript.toml) |
| Go | gopls | [registry/go.toml](registry/go.toml) |
| Rust | rust-analyzer | [registry/rust.toml](registry/rust.toml) |
| Solidity | nomicfoundation-solidity-language-server | [registry/solidity.toml](registry/solidity.toml) |
| Java | jdtls | [registry/java.toml](registry/java.toml) |
| C / C++ | clangd | [registry/cpp.toml](registry/cpp.toml) |

Your language missing? [Add it](CONTRIBUTING.md) — it's one TOML file.

## Repository layout

- `index.toml` — catalogue of all languages and their servers
- `registry/<language>.toml` — one manifest per language ([schema](schema/SCHEMA.md))
- `scripts/validate.py` — CI validation, stdlib-only Python

## Trust

Entries are curated: every PR is reviewed for an official upstream homepage and a sane launch
command before merging (see [CONTRIBUTING.md](CONTRIBUTING.md)). If you believe an entry is
malicious or compromised, see [SECURITY.md](SECURITY.md).

## License

Dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), matching ctx.
