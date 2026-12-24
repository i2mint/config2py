# About this build

This documentation was built on **2026-12-24 02:30 UTC** from commit df19d16 on branch master, for **config2py 0.1.92** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | df19d16790a9ea12d38af9f0fc31c632827dc323 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/config2py      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/config2py                                                              |
| Run          | 51491861492                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | df19d16790a9ea12d38af9f0fc31c632827dc323 (in the history of the built commit) |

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

Latest release: 0.1.92, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/config2py && cd config2py
git checkout df19d16790a9ea12d38af9f0fc31c632827dc323
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
