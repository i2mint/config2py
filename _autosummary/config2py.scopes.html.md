# config2py.scopes

Where an app’s folders go, by deployment shape.

`config2py.util.get_app_folder` answers for one shape: a per-user app (XDG on
Linux and macOS, `%APPDATA%` and friends on Windows). A package can also ship as a
**system daemon**, whose folders belong to the system rather than to whoever runs it,
or live inside a **project** (a repo), or be told where to go by its caller. This
module routes by that *scope*, and `AppData(..., scope=...)` uses it:

On macOS the system scope is under `/Library` and on Windows under `%PROGRAMDATA%`;
other platforms have no system layout here (`NotImplementedError`). Under systemd,
the variables it sets for a service (`$CONFIGURATION_DIRECTORY`, `$STATE_DIRECTORY`
for data, `$LOGS_DIRECTORY` for state, `$CACHE_DIRECTORY`, `$RUNTIME_DIRECTORY`)
are honoured first, so a unit’s `StateDirectory=` and friends decide. An `env_override` (the name of an environment variable holding an absolute path, e.g.
set by a systemd unit) beats every scope: the kinds are then `<that path>/<kind>`.

`native=True` asks [platformdirs](https://pypi.org/project/platformdirs/) for the
*user* folders instead, which puts them where the platform’s own conventions say
(`~/Library/Application Support` on macOS). It is opt-in and platformdirs is an
optional dependency (the `native` extra): the default layout is unchanged, so
existing apps keep finding their files, and nothing new is required.

```pycon
>>> scoped_app_folder("demo", "state", scope="system", platform="linux")
'/var/log/demo'
>>> scoped_app_folder("demo", "data", scope="project", root=".").endswith(
...     os.path.join(".demo", "data"))
True
```

### Module Attributes

| [`SYSTEMD_VARS`](#config2py.scopes.SYSTEMD_VARS)   | The variables systemd sets from `ConfigurationDirectory=`, `StateDirectory=`...   |
|-----------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`SYSTEM_FOLDERS`](#config2py.scopes.SYSTEM_FOLDERS) | `{platform: {kind: path template}}`; `{app}` is the app name.                     |

### Functions

| [`ensure_folder`](#config2py.scopes.ensure_folder)(folder, \*[, scope, env_override])   | Create `folder` the way its scope calls for.                                   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`override_base`](#config2py.scopes.override_base)(env_override)                        | The folder `env_override` (an environment variable's name) points at, if set.  |
| [`scoped_app_folder`](#config2py.scopes.scoped_app_folder)(app_name[, folder_kind, ...])    | The folder of `app_name` for `folder_kind` under `scope` (see the module doc). |

### config2py.scopes.SYSTEMD_VARS *= {'cache': 'CACHE_DIRECTORY', 'config': 'CONFIGURATION_DIRECTORY', 'data': 'STATE_DIRECTORY', 'runtime': 'RUNTIME_DIRECTORY', 'state': 'LOGS_DIRECTORY'}*

The variables systemd sets from `ConfigurationDirectory=`, `StateDirectory=`…

### config2py.scopes.SYSTEM_FOLDERS *= {'darwin': {'cache': '/Library/Caches/{app}', 'config': '/Library/Application Support/{app}/config', 'data': '/Library/Application Support/{app}/data', 'runtime': '/var/run/{app}', 'state': '/Library/Logs/{app}'}, 'linux': {'cache': '/var/cache/{app}', 'config': '/etc/{app}', 'data': '/var/lib/{app}', 'runtime': '/run/{app}', 'state': '/var/log/{app}'}}*

`{platform: {kind: path template}}`;
`{app}` is the app name. Windows’ root is `%PROGRAMDATA%` (see the function).

* **Type:**
  The system folder of each kind, by platform

### config2py.scopes.ensure_folder(folder, `*`, scope='user', env_override=None)

Create `folder` the way its scope calls for.

A per-user folder, or one an `env_override` names, is the user’s own: created 0700
(`secure_makedirs`). A project folder also gets its parent `.<app>` 0700 and a
`.gitignore` of `*`, so config and secrets seeded there are never committed. A
system folder is made as it is (a daemon’s folders are set up by its packaging or
by systemd, with the owner and mode it needs) and never re-tightened; refused, it
says how to get it made.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.scopes.override_base(env_override)

The folder `env_override` (an environment variable’s name) points at, if set.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.scopes.scoped_app_folder(app_name, folder_kind='data', `*`, scope='user', root=None, env_override=None, native=False, platform=None)

The folder of `app_name` for `folder_kind` under `scope` (see the module doc).

Nothing is created. `root` is required for `scope="project"`. `platform` is
for asking as another platform would answer (`sys.platform` by default).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
