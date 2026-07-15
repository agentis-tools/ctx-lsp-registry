# ctx-lsp-registry manifest schema (v1)

Every manifest file in this repository carries `schema_version = 1`. ctx binaries
validate this after fetching; a bumped major schema lives on a new branch (`v2`, ...)
so existing binaries keep working against their pinned branch.

## `index.toml`

Top-level catalogue of every language in the registry.

| Key | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | integer | yes | Always `1` on this branch. |
| `languages.<lang>` | table | yes (≥1) | One entry per language, keyed by the language name. |
| `languages.<lang>.recommended` | string | yes | Name of the recommended server. Must appear in `servers`. |
| `languages.<lang>.servers` | array of strings | yes | Every server name defined in `registry/<lang>.toml`, exact match. |

## `registry/<lang>.toml`

One file per language. The filename (without `.toml`) must equal the `language` key.

| Key | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | integer | yes | Always `1` on this branch. |
| `language` | string | yes | Language name; becomes the `[lsp.<language>]` table key in `.ctx/config.toml`. |
| `extensions` | array of strings | yes | File extensions, lowercase, no leading dot (e.g. `["py", "pyi"]`). |
| `root_markers` | array of strings | yes | Files/directories whose presence marks a workspace root (e.g. `["pyproject.toml", ".git"]`). |
| `[[servers]]` | array of tables | yes (≥1) | Available servers. Exactly one must set `recommended = true`. |

### `[[servers]]`

| Key | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | Unique server identifier within the file (used by `ctx lsp add <lang> --server <name>`). |
| `recommended` | boolean | yes | Exactly one server per language is `true`. |
| `command` | string | yes | Executable to spawn. Must speak LSP over stdio. |
| `args` | array of strings | yes | Arguments (may be empty). |
| `capabilities` | array of strings | yes | LSP capabilities ctx may use. Known values: `documentSymbol`, `definition`, `references`, `callHierarchy`, `implementation`, `typeDefinition`, `workspaceSymbol`. |
| `homepage` | string | yes | Official upstream project URL, `https://` only. |
| `notes` | string | no | Free-form guidance shown to users. |
| `[servers.install]` | table | yes | Install hints. `default` is required; `macos`, `linux`, `windows` optional. |

## What ctx does with an entry

`ctx lsp add <language>` fetches `registry/<language>.toml`, picks the recommended
(or `--server`-named) server, shows the exact command it would configure, and — after
explicit confirmation — writes:

```toml
[lsp.<language>]
command = "<command>"
args = [...]
extensions = [...]
root_markers = [...]
capabilities = [...]
backend = "hybrid"          # ctx-side default, not a registry field
source = "registry"         # provenance, lets `ctx lsp update` refresh the entry
source_server = "<name>"
```

ctx never executes anything at `add` time. The configured server is only spawned
during indexing, and a missing or crashing server falls back to ctx's built-in
tree-sitter support with a warning.

## Validation

`scripts/validate.py` (stdlib-only, Python ≥ 3.11) enforces this schema in CI on
every pull request. Run it locally before opening a PR:

```
python3 scripts/validate.py
python3 scripts/validate.py --self-test
```
