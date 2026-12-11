# CLAUDE.md

Guidance for Claude Code in this repository. Keep it under 200 lines and do not
repeat what README, `docs/` or the ADRs say: link to them.

## What this is

`ingot-settings`: an addon of [Ingots](https://github.com/ak-ingots/ingots)
with sources and formats for the settings of `ingots.defaults` beyond the
standard library.
A library (ADR 0003), Python >= 3.14, part of the
[ak-ingots](https://github.com/ak-ingots) ecosystem; the meta repository
`ingots-libs` holds the ecosystem-wide decisions in `docs/adr/`.

## Layout

- Every integration is a unit of its own behind an extra (ADR 0004).
  `yaml/` (extra `yaml`, on PyYAML) holds `YamlSettingsUnit` in its
  `__init__.py` and `YamlFileLoader` with `YamlFormat` in `loaders.py`, the
  only module importing PyYAML, at the top: importing the unit without the
  extra fails at once.
- The package root imports no unit and exports nothing; an application
  joins the units it installed with its own settings.
- `make wheel-test` installs every extra (`EXTRAS`), and a test hides PyYAML
  to check the message without it.

## Commands

Everything goes through `make` (run `make` alone for the target list); uv
provides the environments and interpreters.

```bash
make check        # what CI runs: lint, test, coverage, wheel-test, cl-check
make lint         # black --check, isort --check, flake8, mypy --strict
make test         # unittest on the working tree
make coverage     # the same under coverage; fails below 99%
make wheel-test   # unittest on the built wheel, PYTHONS="3.14 3.15"
make format       # isort, black
```

One test: `uv run python -m unittest tests.test_canary.CanaryTestCase`.

## Rules

The rules of every package, the commits, GitHub, the releases, the code
and the comments, are in the `CLAUDE.md` of the meta repository
(`ingots-libs`, next to this one) and in its `docs/adr/`. Of this package:

- The supported interpreters are listed in three places with nothing linking
  them: `PYTHONS` in the Makefile, the classifiers and the `wheel` matrix in
  `.github/workflows/ci.yml`. Change them together.
- A unit's class names take its prefix (`Yaml`), and so do the members it
  adds (`yaml_format`).

## Design

The settings it extends are documented in `ingots`:
`docs/defaults/settings.md` and `docs/defaults/addon.md`.
