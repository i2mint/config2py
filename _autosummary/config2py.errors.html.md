# config2py.errors

Error classes for config2py.

### Functions

| [`report_missing_config_file`](#config2py.errors.report_missing_config_file)(path, \*[, ...])   | Act on a config source `path` that is not an existing, readable file.                                                                    |
|------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| [`unusable_config_file_problem`](#config2py.errors.unusable_config_file_problem)(path)            | Why `path` can't be read as a config file, as `(error_class, errno, reason)`, or `None` if it is an existing, readable, non-folder path. |
| [`validate_on_missing`](#config2py.errors.validate_on_missing)(on_missing, \*[, name])   | Check that `on_missing` is one of `ON_MISSING_OPTIONS` and return it.                                                                    |

### Exceptions

| [`Config2PyError`](#config2py.errors.Config2PyError)              | Base class for config2py errors.                                                                                                                                                                                                                                                           |
|------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`Config2PyWarning`](#config2py.errors.Config2PyWarning)            | Warnings issued by config2py (e.g. permissions it could not tighten).                                                                                                                                                                                                                      |
| [`ConfigNotFound`](#config2py.errors.ConfigNotFound)              | Raised when a config file is not found.                                                                                                                                                                                                                                                    |
| [`InsecureConfigFolderWarning`](#config2py.errors.InsecureConfigFolderWarning) | A folder used to store config values (which may be secrets) is owned by another user or writable by others, who could plant a symlink or file there to redirect or read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)). |
| [`MissingConfigFileWarning`](#config2py.errors.MissingConfigFileWarning)    | A path given as a config source is not an existing, readable file (it is missing, a folder, or unreadable), so it was read as empty (see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).                                          |
| [`SymlinkFollowedWarning`](#config2py.errors.SymlinkFollowedWarning)      | A write went through a symlink because `follow_symlinks` was left at its default.                                                                                                                                                                                                          |
| [`UserInputUnavailable`](#config2py.errors.UserInputUnavailable)        | Raised when a value would be asked of the user but nobody can answer: stdin is closed, at end of file, or unreadable (cron, CI, a subprocess, pytest's output capture).                                                                                                                    |

### *exception* config2py.errors.Config2PyError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Base class for config2py errors.

### *exception* config2py.errors.Config2PyWarning

Bases: [`UserWarning`](https://docs.python.org/3/builtins/exceptions.html#UserWarning)

Warnings issued by config2py (e.g. permissions it could not tighten).

### *exception* config2py.errors.ConfigNotFound

Bases: [`Config2PyError`](#config2py.errors.Config2PyError)

Raised when a config file is not found.

### *exception* config2py.errors.InsecureConfigFolderWarning

Bases: [`Config2PyWarning`](#config2py.errors.Config2PyWarning)

A folder used to store config values (which may be secrets) is owned by another
user or writable by others, who could plant a symlink or file there to redirect or
read those values (see [https://github.com/i2mint/config2py/issues/45](https://github.com/i2mint/config2py/issues/45)).

### *exception* config2py.errors.MissingConfigFileWarning

Bases: [`Config2PyWarning`](#config2py.errors.Config2PyWarning)

A path given as a config source is not an existing, readable file (it is
missing, a folder, or unreadable), so it was read as empty
(see [https://github.com/i2mint/config2py/issues/27](https://github.com/i2mint/config2py/issues/27) and /43).

### *exception* config2py.errors.SymlinkFollowedWarning

Bases: [`Config2PyWarning`](#config2py.errors.Config2PyWarning), [`FutureWarning`](https://docs.python.org/3/builtins/exceptions.html#FutureWarning)

A write went through a symlink because `follow_symlinks` was left at its
default. The default will change to refuse symlinks (`follow_symlinks=False`) in a
future minor release: pass `follow_symlinks=True` to keep following them
(see [https://github.com/i2mint/config2py/issues/54](https://github.com/i2mint/config2py/issues/54)).

### *exception* config2py.errors.UserInputUnavailable

Bases: [`ConfigNotFound`](#config2py.errors.ConfigNotFound)

Raised when a value would be asked of the user but nobody can answer: stdin is
closed, at end of file, or unreadable (cron, CI, a subprocess, pytest’s output
capture). A `ConfigNotFound`, so `get_config` moves on to its next source or
returns its `default` (see [https://github.com/i2mint/config2py/issues/83](https://github.com/i2mint/config2py/issues/83)).

### config2py.errors.report_missing_config_file(path, `*`, on_missing='warn', stacklevel=2, resolved_path=None)

Act on a config source `path` that is not an existing, readable file.

The problem is told apart: missing, a directory, or unreadable (permission
denied). A path that exists, is readable and isn’t a folder (a device or a pipe) is
reported as not a regular file.

* **Parameters:**
  * **on_missing** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – `"warn"` issues a `MissingConfigFileWarning`,
    `"raise"` raises `FileNotFoundError` (`IsADirectoryError` for a folder,
    `PermissionError` for an unreadable file), `"ignore"` does nothing.
  * **stacklevel** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Passed to `warnings.warn`, so the warning points at the
    caller’s code (`2` is the caller of this function).
  * **resolved_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`PathLike`](https://docs.python.org/3/library/os.html#os.PathLike) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – What `path` resolves to (`~` expanded, …), when that is
    what was actually looked at. `path` is what the messages show.
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.errors.unusable_config_file_problem(path)

Why `path` can’t be read as a config file, as `(error_class, errno, reason)`,
or `None` if it is an existing, readable, non-folder path.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`type`](https://docs.python.org/3/builtins/functions.html#type)[[`OSError`](https://docs.python.org/3/builtins/exceptions.html#OSError)], [`int`](https://docs.python.org/3/builtins/functions.html#int), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### config2py.errors.validate_on_missing(on_missing, `*`, name='on_missing')

Check that `on_missing` is one of `ON_MISSING_OPTIONS` and return it.

`name` is the argument the error message names (`on_unsafe_folder` uses the
same three options).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
