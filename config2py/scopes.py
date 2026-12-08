"""Where an app's folders go, by deployment shape.

``config2py.util.get_app_folder`` answers for one shape: a per-user app (XDG on
Linux and macOS, ``%APPDATA%`` and friends on Windows). A package can also ship as a
**system daemon**, whose folders belong to the system rather than to whoever runs it,
or live inside a **project** (a repo), or be told where to go by its caller. This
module routes by that *scope*, and ``AppData(..., scope=...)`` uses it:

======== ============ =============== =============== ================ ============
scope    config       data            state           cache            runtime
======== ============ =============== =============== ================ ============
user     as before: ``get_app_folder`` (XDG; Windows env vars); the default
system   /etc/app     /var/lib/app    /var/log/app    /var/cache/app   /run/app
project  ``<root>/.app/<kind>`` for every kind (one folder to gitignore)
======== ============ =============== =============== ================ ============

On macOS the system scope is under ``/Library`` and on Windows under ``%PROGRAMDATA%``;
other platforms have no system layout here (``NotImplementedError``). Under systemd,
the variables it sets for a service (``$CONFIGURATION_DIRECTORY``, ``$STATE_DIRECTORY``
for data, ``$LOGS_DIRECTORY`` for state, ``$CACHE_DIRECTORY``, ``$RUNTIME_DIRECTORY``)
are honoured first, so a unit's ``StateDirectory=`` and friends decide. An ``env_override`` (the name of an environment variable holding an absolute path, e.g.
set by a systemd unit) beats every scope: the kinds are then ``<that path>/<kind>``.

``native=True`` asks `platformdirs <https://pypi.org/project/platformdirs/>`_ for the
*user* folders instead, which puts them where the platform's own conventions say
(``~/Library/Application Support`` on macOS). It is opt-in and platformdirs is an
optional dependency (the ``native`` extra): the default layout is unchanged, so
existing apps keep finding their files, and nothing new is required.

>>> scoped_app_folder("demo", "state", scope="system", platform="linux")
'/var/log/demo'
>>> scoped_app_folder("demo", "data", scope="project", root=".").endswith(
...     os.path.join(".demo", "data"))
True
"""

from __future__ import annotations

import ntpath
import os
import posixpath
import sys
from typing import Literal

#: The variables systemd sets from ``ConfigurationDirectory=``, ``StateDirectory=``...
SYSTEMD_VARS = {
    "config": "CONFIGURATION_DIRECTORY",
    "data": "STATE_DIRECTORY",
    "state": "LOGS_DIRECTORY",
    "cache": "CACHE_DIRECTORY",
    "runtime": "RUNTIME_DIRECTORY",
}

Scope = Literal["user", "system", "project"]
SCOPES = ("user", "system", "project")
KINDS = ("config", "data", "cache", "state", "runtime")

#: The system folder of each kind, by platform: ``{platform: {kind: path template}}``;
#: ``{app}`` is the app name. Windows' root is ``%PROGRAMDATA%`` (see the function).
SYSTEM_FOLDERS = {
    "linux": {
        "config": "/etc/{app}",
        "data": "/var/lib/{app}",
        "state": "/var/log/{app}",
        "cache": "/var/cache/{app}",
        "runtime": "/run/{app}",
    },
    "darwin": {
        "config": "/Library/Application Support/{app}/config",
        "data": "/Library/Application Support/{app}/data",
        "state": "/Library/Logs/{app}",
        "cache": "/Library/Caches/{app}",
        "runtime": "/var/run/{app}",
    },
}


def _platform(platform: str | None) -> str:
    platform = platform or sys.platform
    if platform.startswith("win"):
        return "win32"
    if platform == "darwin":
        return "darwin"
    if platform.startswith("linux"):
        return "linux"
    raise NotImplementedError(
        f"no system-scope layout for {platform!r}: use env_override= or scope='project'"
    )


def _absolute_env(name: str) -> str | None:
    """The absolute path in env var ``name`` (``~`` expanded), else ``None``; a blank or
    relative value counts as unset (and the latter warns), as for the XDG variables."""
    from config2py.util import _absolute_path_from_env

    value = _absolute_path_from_env(name)
    return os.path.expanduser(value) if value else None


def _systemd_folder(folder_kind: str, app_name: str) -> str | None:
    """The folder systemd gave ``app_name`` for ``folder_kind``, if any.

    The variable is a colon-separated list of absolute paths, one per directory the
    service asked for: the entry named after the app, else the first (so two apps of one
    service, each named in the list, never share a folder).

    >>> import os
    >>> os.environ["STATE_DIRECTORY"] = "/var/lib/svc-a:/var/lib/svc-b"
    >>> _systemd_folder("data", "svc-b"), _systemd_folder("data", "other")
    ('/var/lib/svc-b', '/var/lib/svc-a')
    >>> del os.environ["STATE_DIRECTORY"]
    """
    raw = os.environ.get(SYSTEMD_VARS[folder_kind]) or ""
    entries = [e.strip() for e in raw.split(":") if posixpath.isabs(e.strip())]
    named = [e for e in entries if posixpath.basename(e.rstrip("/")) == app_name]
    return (named or entries or [None])[0]


def override_base(env_override: str | None) -> str | None:
    """The folder ``env_override`` (an environment variable's name) points at, if set."""
    return _absolute_env(env_override) if env_override else None


def scoped_app_folder(
    app_name: str,
    folder_kind: str = "data",
    *,
    scope: Scope = "user",
    root: str | os.PathLike | None = None,
    env_override: str | None = None,
    native: bool = False,
    platform: str | None = None,
) -> str:
    """The folder of ``app_name`` for ``folder_kind`` under ``scope`` (see the module doc).

    Nothing is created. ``root`` is required for ``scope="project"``. ``platform`` is
    for asking as another platform would answer (``sys.platform`` by default).
    """
    if folder_kind not in KINDS:
        raise ValueError(f"folder_kind must be one of {KINDS}, not {folder_kind!r}")
    if scope not in SCOPES:
        raise ValueError(f"scope must be one of {SCOPES}, not {scope!r}")
    if base := override_base(env_override):
        return os.path.join(base, folder_kind)
    if scope == "project":
        if root is None:
            raise ValueError('scope="project" needs root=<the project folder>')
        return os.path.join(
            os.path.abspath(os.fspath(root)), f".{app_name}", folder_kind
        )
    if scope == "system":
        plat = _platform(platform)
        if plat != "win32" and (given := _systemd_folder(folder_kind, app_name)):
            return given
        if plat == "win32":
            given = (os.environ.get("PROGRAMDATA") or "").strip()
            program_data = given if ntpath.isabs(given) else r"C:\ProgramData"
            return ntpath.join(program_data, app_name, folder_kind)
        return SYSTEM_FOLDERS[plat][folder_kind].format(app=app_name)
    if native:
        return _native_user_folder(app_name, folder_kind)
    from config2py.util import get_app_folder

    return get_app_folder(app_name, folder_kind=folder_kind)


def _native_user_folder(app_name: str, folder_kind: str) -> str:
    """The per-user folder where platformdirs puts it (the platform's own convention)."""
    try:
        import platformdirs
    except ImportError as e:
        raise ImportError(
            "native=True needs platformdirs: install the 'native' extra of this package"
        ) from e
    dirs = platformdirs.PlatformDirs(appname=app_name, appauthor=False)
    try:
        folders = {k: str(getattr(dirs, f"user_{k}_dir")) for k in KINDS}
    except AttributeError as e:  # platformdirs before 4 lacks state and runtime
        raise ImportError("native=True needs platformdirs>=4") from e
    if len(set(folders.values())) < len(folders):
        # macOS and Windows put several kinds in one folder: keep them apart
        return os.path.join(folders[folder_kind], folder_kind)
    return folders[folder_kind]


def ensure_folder(
    folder: str | os.PathLike,
    *,
    scope: Scope = "user",
    env_override: str | None = None,
) -> None:
    """Create ``folder`` the way its scope calls for.

    A per-user folder, or one an ``env_override`` names, is the user's own: created 0700
    (``secure_makedirs``). A project folder also gets its parent ``.<app>`` 0700 and a
    ``.gitignore`` of ``*``, so config and secrets seeded there are never committed. A
    system folder is made as it is (a daemon's folders are set up by its packaging or
    by systemd, with the owner and mode it needs) and never re-tightened; refused, it
    says how to get it made.
    """
    from config2py.util import secure_makedirs

    folder = os.fspath(folder)
    if override_base(env_override) or scope == "user":
        return secure_makedirs(folder)
    if scope == "project":
        app_dir = os.path.dirname(folder)
        secure_makedirs(app_dir)
        gitignore = os.path.join(app_dir, ".gitignore")
        if not os.path.exists(gitignore):
            with open(gitignore, "w", encoding="utf-8") as f:
                f.write("*\n")
        return secure_makedirs(folder)
    try:
        os.makedirs(folder, exist_ok=True)
    except PermissionError as e:
        raise PermissionError(
            f"cannot create {folder}: a system folder is made by the service's packaging "
            "or by systemd (StateDirectory=, LogsDirectory=, RuntimeDirectory=, "
            "ConfigurationDirectory=), or point the app elsewhere with env_override="
        ) from e
