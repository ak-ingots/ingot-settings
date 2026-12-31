# ingot-settings Changelog

<!-- towncrier release notes start -->

## [0.13.0] - 2026-12-31
### Changed
- Moved on to ingots 0.43.

## [0.12.0] - 2026-12-26
### Changed
- Moved on to ingots 0.42: a value of an INI file is read as it is written, a `%`
  in it included.

### Fixed
- A YAML file nested too deep is a problem of the file as any other: it stopped
  the run with a `RecursionError`.

### Security
- A malformed YAML file is told by the line and the column: the warning and the
  `ConfigsError` quoted the line, a secret in it included.

## [0.11.0] - 2026-12-24
### Changed
- On ingots 0.40.

## [0.10.0] - 2026-12-05
### Changed
- On ingots 0.39: the anonymous caller `ANONYMOUS`, with no permissions,
  in place of the provider of the callers; the base of the commands
  running an operation in `ingots.defaults.cli`.

## [0.9.0] - 2026-11-27
### Changed
- On ingots 0.38: the command line a domain of the defaults, its runner
  imported from `ingots.defaults.cli`; the configs printed on configuring
  only when `IS_PRINT_CONFIGS` is on, to the standard error.

## [0.8.0] - 2026-11-24
### Changed
- Moved on to ingots 0.37.

## [0.7.0] - 2026-11-20
### Changed
- Moved on to ingots 0.36.

## [0.6.0] - 2026-11-17
### Changed
- Moved on to ingots 0.35.

## [0.5.0] - 2026-11-14
### Changed
- Moved on to ingots 0.34.

## [0.4.0] - 2026-11-10
### Changed
- Moved on to ingots 0.33. `YamlSettings` is `YamlSettingsUnit`, a settings
  unit named by its kind as ADR 0014 of the ecosystem says, joined with
  `SettingsUnit` of ingots and the settings units of the other addons.

## [0.3.0] - 2026-11-01
### Changed
- Moved on to ingots 0.32.

## [0.2.0] - 2026-10-24
### Added
- Added YAML files, the unit `ingot_settings.yaml` behind the `yaml` extra (`pip install "ingot-settings[yaml]"`, on PyYAML): `YamlSettings`, joined with an application's settings, read `--configs-file` in `.yaml` and `.yml` too, a mapping of config names to values. The base loader resolves no types: a scalar is a string its config converts, as from an environment variable; a tag, a key given twice and an alias of anything but a scalar are errors. Importing the unit without the extra fails, naming it.

### Changed
- Moved on to ingots 0.31 (`>=0.31.0,<0.32`): joined settings must list the loaders of all their bases, and the formats of a file loader may not share an extension.

### Removed
- Removed `Project`, `Settings`, `FileLoader` and `python -m ingot_settings`: nothing is wired in by default any more, an application joins the units of the extras it installed with its own settings.

## [0.1.0] - 2026-10-22
### Added
- Started ingot-settings, an addon of Ingots for the sources and formats of the settings beyond the standard library, for `ingots` 0.30.1 and later 0.30 releases. Its skeleton: `Project`, the project of the defaults with the addon's `Settings`, whose `FileLoader` will take the addon's formats as slots, with those of the defaults for now (INI, JSON); `python -m ingot_settings` runs it on its own. The development automation of the ecosystem comes with it: `make check` (lint, tests on the working tree and on the built wheel for every supported Python, coverage, changelog check), towncrier news fragments, and the `ci` and `release` workflows.
