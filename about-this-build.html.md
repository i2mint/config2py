# About this build

This documentation was built on **2026-12-24 02:28 UTC** from commit c4396d0 on branch master, for **config2py 0.1.91** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.91) is behind the latest release on PyPI (0.1.92): `pip install config2py` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | c4396d089105670ffe9710b2b1046464e6d7285a |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/config2py      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/config2py                                                              |
| Run          | 51491432349                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | c4396d089105670ffe9710b2b1046464e6d7285a (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #723e8a                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.92, newer than the documented version (0.1.91).

## Reproduce

```bash
git clone https://github.com/i2mint/config2py && cd config2py
git checkout c4396d089105670ffe9710b2b1046464e6d7285a
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
