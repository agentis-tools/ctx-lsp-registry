#!/usr/bin/env python3
"""Validate ctx-lsp-registry manifest files.

Stdlib-only (requires Python >= 3.11 for tomllib). Exits 1 with per-file
errors on any violation, 0 when everything is valid.

Usage:
    python3 scripts/validate.py              # validate the repository
    python3 scripts/validate.py --self-test  # run against known-bad fixtures
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

SCHEMA_VERSION = 1
REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_ENTRY_KEYS = {"schema_version", "language", "extensions", "root_markers", "servers"}
REQUIRED_SERVER_KEYS = {"name", "recommended", "command", "args", "capabilities", "homepage", "install"}
OPTIONAL_SERVER_KEYS = {"notes"}
KNOWN_CAPABILITIES = {
    "documentSymbol",
    "definition",
    "references",
    "callHierarchy",
    "implementation",
    "typeDefinition",
    "workspaceSymbol",
}
INSTALL_OS_KEYS = {"default", "macos", "linux", "windows"}


def err(errors: list[str], path: Path, msg: str) -> None:
    errors.append(f"{path.relative_to(REPO_ROOT)}: {msg}")


def load_toml(path: Path, errors: list[str]) -> dict | None:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        err(errors, path, f"failed to parse: {exc}")
        return None


def is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def validate_entry(path: Path, data: dict, errors: list[str]) -> None:
    missing = REQUIRED_ENTRY_KEYS - data.keys()
    if missing:
        err(errors, path, f"missing required keys: {', '.join(sorted(missing))}")
        return

    if data["schema_version"] != SCHEMA_VERSION:
        err(errors, path, f"schema_version must be {SCHEMA_VERSION}, got {data['schema_version']!r}")

    lang = data["language"]
    if not isinstance(lang, str) or not lang:
        err(errors, path, "language must be a non-empty string")
    elif path.stem != lang:
        err(errors, path, f"filename {path.name} does not match language {lang!r}")

    if not is_str_list(data["extensions"]) or not data["extensions"]:
        err(errors, path, "extensions must be a non-empty list of strings")
    else:
        for ext in data["extensions"]:
            if ext != ext.lower() or ext.startswith("."):
                err(errors, path, f"extension {ext!r} must be lowercase without a leading dot")

    if not is_str_list(data["root_markers"]) or not data["root_markers"]:
        err(errors, path, "root_markers must be a non-empty list of strings")

    servers = data["servers"]
    if not isinstance(servers, list) or not servers:
        err(errors, path, "servers must be a non-empty array of tables")
        return

    recommended = 0
    seen_names: set[str] = set()
    for i, server in enumerate(servers):
        where = f"servers[{i}]"
        if not isinstance(server, dict):
            err(errors, path, f"{where} must be a table")
            continue
        missing = REQUIRED_SERVER_KEYS - server.keys()
        if missing:
            err(errors, path, f"{where} missing required keys: {', '.join(sorted(missing))}")
            continue
        unknown = server.keys() - REQUIRED_SERVER_KEYS - OPTIONAL_SERVER_KEYS
        if unknown:
            err(errors, path, f"{where} has unknown keys: {', '.join(sorted(unknown))}")

        name = server["name"]
        if not isinstance(name, str) or not name:
            err(errors, path, f"{where} name must be a non-empty string")
        elif name in seen_names:
            err(errors, path, f"{where} duplicate server name {name!r}")
        else:
            seen_names.add(name)

        if server["recommended"] is True:
            recommended += 1
        elif server["recommended"] is not False:
            err(errors, path, f"{where} recommended must be a boolean")

        if not isinstance(server["command"], str) or not server["command"].strip():
            err(errors, path, f"{where} command must be a non-empty string")
        if not is_str_list(server["args"]):
            err(errors, path, f"{where} args must be a list of strings")
        if not is_str_list(server["capabilities"]) or not server["capabilities"]:
            err(errors, path, f"{where} capabilities must be a non-empty list of strings")
        else:
            for cap in server["capabilities"]:
                if cap not in KNOWN_CAPABILITIES:
                    err(errors, path, f"{where} unknown capability {cap!r}")

        homepage = server["homepage"]
        if not isinstance(homepage, str) or not homepage.startswith("https://"):
            err(errors, path, f"{where} homepage must be an https:// URL")

        install = server["install"]
        if not isinstance(install, dict) or "default" not in install:
            err(errors, path, f"{where} install must be a table with at least a 'default' key")
        else:
            unknown = install.keys() - INSTALL_OS_KEYS
            if unknown:
                err(errors, path, f"{where} install has unknown keys: {', '.join(sorted(unknown))}")
            for key, value in install.items():
                if not isinstance(value, str) or not value.strip():
                    err(errors, path, f"{where} install.{key} must be a non-empty string")

    if recommended != 1:
        err(errors, path, f"exactly one server must have recommended = true (found {recommended})")


def validate_index(path: Path, data: dict, entry_files: dict[str, dict], errors: list[str]) -> None:
    if data.get("schema_version") != SCHEMA_VERSION:
        err(errors, path, f"schema_version must be {SCHEMA_VERSION}, got {data.get('schema_version')!r}")

    languages = data.get("languages")
    if not isinstance(languages, dict) or not languages:
        err(errors, path, "languages must be a non-empty table")
        return

    for lang, meta in languages.items():
        if lang not in entry_files:
            err(errors, path, f"language {lang!r} listed in index but registry/{lang}.toml is missing")
            continue
        if not isinstance(meta, dict):
            err(errors, path, f"languages.{lang} must be a table")
            continue
        servers = meta.get("servers")
        recommended = meta.get("recommended")
        if not is_str_list(servers) or not servers:
            err(errors, path, f"languages.{lang}.servers must be a non-empty list of strings")
            continue
        if not isinstance(recommended, str) or recommended not in servers:
            err(errors, path, f"languages.{lang}.recommended must be one of its servers")
        entry_names = {s.get("name") for s in entry_files[lang].get("servers", []) if isinstance(s, dict)}
        if set(servers) != entry_names:
            err(errors, path, f"languages.{lang}.servers {sorted(servers)} does not match registry/{lang}.toml servers {sorted(str(n) for n in entry_names)}")

    for lang in entry_files:
        if lang not in languages:
            err(errors, path, f"registry/{lang}.toml exists but {lang!r} is not listed in the index")


def validate_repo(root: Path) -> list[str]:
    errors: list[str] = []
    index_path = root / "index.toml"
    registry_dir = root / "registry"

    entry_files: dict[str, dict] = {}
    if registry_dir.is_dir():
        for path in sorted(registry_dir.glob("*.toml")):
            data = load_toml(path, errors)
            if data is not None:
                validate_entry(path, data, errors)
                entry_files[path.stem] = data
    else:
        errors.append("registry/ directory is missing")

    if index_path.is_file():
        index = load_toml(index_path, errors)
        if index is not None:
            validate_index(index_path, index, entry_files, errors)
    else:
        errors.append("index.toml is missing")

    return errors


def self_test() -> int:
    testdata = REPO_ROOT / "scripts" / "testdata"
    failures = []

    good_errors = validate_repo(REPO_ROOT)
    if good_errors:
        failures.append("repository entries should validate cleanly:\n  " + "\n  ".join(good_errors))

    for bad in sorted(testdata.glob("bad_*")):
        errors = validate_repo(bad)
        if not errors:
            failures.append(f"{bad.name}: expected validation errors, got none")

    if failures:
        print("SELF-TEST FAILED", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    print("self-test OK")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="run validator against known-bad fixtures")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    errors = validate_repo(REPO_ROOT)
    if errors:
        print(f"FAILED: {len(errors)} error(s)", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("all registry entries valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
