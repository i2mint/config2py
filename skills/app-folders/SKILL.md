---
name: app-folders
description: >-
  Decide where a Python package keeps its config, data, state and cache folders, by
  deployment shape (per-user app, system daemon, project-local, caller-chosen), and
  whether to use platformdirs directly or config2py's AppData. Use when asked
  "where should this package put its files", "config dir", "data dir", "log dir",
  "platformdirs", "XDG", or when setting up an app folder for a package.
metadata:
  author: config2py
---

# App folders for a Python package

1. **Pick the shape first.**

| Shape | Where | How |
|---|---|---|
| CLI, library or GUI run by a user | per-user config, data, state, cache | `platformdirs.PlatformDirs("pkg")` or `AppData("pkg")` |
| Daemon (systemd, root or a service user) | `/etc/pkg`, `/var/lib/pkg`, `/var/log/pkg`, `/var/cache/pkg` | `AppData("pkg", scope="system")`, or let the unit file set a variable and use `env_override` |
| Tool tied to a repo | `<repo>/.pkg/<kind>` (gitignored) | `AppData("pkg", scope="project", root=repo)` |
| A library | none: take the folder as an argument, default to the per-user one | do not decide for the caller |

2. **Pick the kind.** config = settings the user edits; data = what they would be sad to lose; state = logs, history, journals (append-only runtime artifacts, not cache); cache = regenerable. Never put an append-only log in data.

3. **Pick the tool.** Three paths and nothing else: `platformdirs` (one dependency, native per OS: `user_config_dir`, `user_data_dir`, `user_state_dir`, `user_cache_dir`). Seed files copied from the package on first use, artifact folders, `*_DIR` overrides, private folder modes, scopes: `config2py.AppData`. `AppData(..., native=True)` uses platformdirs' locations (macOS: `~/Library/Application Support`) and needs the `native` extra; the default layout is XDG and Windows environment variables, unchanged so existing apps keep their files.

4. **Always allow one override** (a variable naming an absolute path); a relative one is ignored.
