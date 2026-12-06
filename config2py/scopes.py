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

On macOS the system scope is under ``/Library`` and on Windows under ``%PROGRAMDATA%``.
An ``env_override`` (the name of an environment variable holding an absolute path, e.g.
set by a systemd unit) beats every scope: the kinds are then ``<that path>/<kind>``.

``native=True`` asks `platformdirs <https://pypi.org/project/platformdirs/>`_ for the
*user* folders instead, which puts them where the platform's own conventions say
(``~/Library/Application Support`` on macOS). It is opt-in and platformdirs is an
optional dependency (the ``native`` extra): the default layout is unchanged, so
existing apps keep finding their files, and nothing new is required.

>>> scoped_app_folder("demo", "state", scope="system", platform="linux")
'/var/log/demo'
>>> scoped_app_folder("demo", "data", scope="project", root="/work/repo")
'/work/repo/.demo/data'
"""

from __future__ import annotations

import os
import sys
from typing import Literal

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
    return "darwin" if platform == "darwin" else "linux"


def _absolute_env(name: str) -> str | None:
    value = (os.environ.get(name) or "").strip()
    if value and os.path.isabs(os.path.expanduser(value)):
        return os.path.expanduser(value)
    return None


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
    if env_override and (base := _absolute_env(env_override)):
        return os.path.join(base, folder_kind)
    if scope == "project":
        if root is None:
            raise ValueError('scope="project" needs root=<the project folder>')
        return os.path.join(os.fspath(root), f".{app_name}", folder_kind)
    if scope == "system":
        plat = _platform(platform)
        if plat == "win32":
            program_data = os.environ.get("PROGRAMDATA", r"C:\ProgramData")
            return os.path.join(program_data, app_name, folder_kind)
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
    return str(getattr(dirs, f"user_{folder_kind}_dir"))
