"""The YAML files: what a text gives, what is refused, the unit in a project."""

import contextlib
import importlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import typing as t
import unittest
from unittest import mock

from ingots.defaults import Project as DefaultsProject
from ingots.defaults.cli import CommandRunner
from ingots.defaults.settings import SettingsUnit
from ingots.defaults.settings.configs import BoolConfig, Configs, IntConfig, StrConfig
from ingots.defaults.settings.loaders import FileLoader, JsonFormat
from ingots.puer import Project, Slot, create_entity

from ingot_settings.yaml import YamlFileLoader, YamlFormat, YamlSettingsUnit


class YamlFormatTestCase(unittest.TestCase):
    @t.override
    def setUp(self) -> None:
        self.project = Project()
        self.format = create_entity(YamlFormat, self.project)

    def assert_refused(self, message: str, *texts: str) -> None:
        for text in texts:
            with self.subTest(text), self.assertRaisesRegex(ValueError, message):
                self.format.parse(text)

    def test_every_scalar_is_a_string(self) -> None:
        text = "A: yes\nB: 010\nC: 22:22\nD: 2026-10-23\nE: ~\nF:\nG: [1, {H: 1e3}]\n"
        self.assertEqual(
            self.format.parse(text),
            {
                "A": "yes",
                "B": "010",
                "C": "22:22",
                "D": "2026-10-23",
                "E": "~",
                "F": "",
                "G": ["1", {"H": "1e3"}],
            },
        )

    def test_an_empty_file_has_no_overrides(self) -> None:
        for text in ("", "# nothing\n"):
            with self.subTest(text):
                self.assertEqual(self.format.parse(text), {})

    def test_a_file_that_is_no_mapping_is_refused(self) -> None:
        self.assert_refused("^not a YAML mapping but list$", "- a\n- b\n")
        self.assert_refused("^not a YAML mapping but str$", "HTTP_PORT=80\n")

    def test_a_file_that_is_no_yaml_is_refused(self) -> None:
        self.assert_refused("while parsing", "HTTP_PORT: [9090\n")
        self.assert_refused("found unhashable key", "? [a, b]\n: 1\n")

    def test_a_key_given_twice_is_refused(self) -> None:
        self.assert_refused("found the key 'A' twice", "A: 1\nB: 2\nA: 3\n")
        self.assert_refused("found the key 'C' twice", "A: {C: 1, C: 2}\n")

    def test_a_tag_is_refused(self) -> None:
        self.assert_refused(
            "found the tag",
            "X: !!python/object/apply:os.system [echo]\n",
            "X: !!int 1\n",
            "X: !local value\n",
            "X: !!str [a]\n",
        )

    def test_a_tag_that_changes_nothing_is_taken(self) -> None:
        self.assertEqual(
            self.format.parse("X: !!str 1\nY: ! 2\n"), {"X": "1", "Y": "2"}
        )

    def test_an_alias_of_a_collection_is_refused(self) -> None:
        self.assert_refused(
            "of a sequence or a mapping",
            "A: &a [x, y]\nB: *a\n",
            "A: &a {x: y}\nB: *a\n",
            "A: &a [*a]\n",  # recursive
        )

    def test_an_undefined_alias_is_refused(self) -> None:
        self.assert_refused("found undefined alias", "A: *a\n")

    def test_the_aliases_repeat_at_most_the_length_of_the_file(self) -> None:
        value = "x" * 100
        self.assertEqual(
            self.format.parse(f"A: &a {value}\nB: *a\n"), {"A": value, "B": value}
        )
        self.assert_refused(
            "the aliases repeat too much", f"A: &a {value}\nB: [*a, *a]\n"
        )

    def test_an_error_tells_the_line_not_what_is_on_it(self) -> None:
        for line in (
            "HTTP_TOKEN: s3cret: x",
            "HTTP_TOKEN: @s3cret",
            "HTTP_TOKEN: 's3cret",
            "HTTP_TOKEN: *s3cret",
            "HTTP_TOKEN: !s3cret",
            "HTTP_TOKEN: !s3cret!x",
            "HTTP_TOKEN: [&s3cret a, &s3cret b]",
            "HTTP_TOKEN s3cret",
        ):
            with self.subTest(line):
                with self.assertRaises(ValueError) as caught:
                    self.format.parse(f"HTTP_PORT: 1\n{line}\n")
                self.assertIn("line 2", str(caught.exception))
                self.assertNotIn("s3cret", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            self.format.parse("HTTP_TOKEN: s3cret\nHTTP_TOKEN: s3cret\n")
        self.assertNotIn("s3cret", str(caught.exception))

    def test_a_file_nested_too_deep_is_refused(self) -> None:
        self.assert_refused("nested too deep", "A: " + "[" * 5000 + "]" * 5000)


class HttpConfigs(Configs):
    HTTP_HOST = StrConfig("localhost")
    HTTP_PORT = IntConfig(80)
    HTTP_IS_DEBUG = BoolConfig(True)


class HttpSettingsUnit(SettingsUnit):
    """The settings of another addon, with configs of its own."""

    configs = Slot(HttpConfigs)


class JsoncFormat(JsonFormat):
    EXTENSIONS = frozenset({".jsonc"})


class JsoncFileLoader(FileLoader):
    """The file loader of another addon, with a format of its own."""

    jsonc_format = Slot(JsoncFormat)


class JsoncSettingsUnit(SettingsUnit):
    file_loader = Slot(JsoncFileLoader)


class YamlSettingsTestCase(unittest.TestCase):
    @t.override
    def setUp(self) -> None:
        self.tmp = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.dict(os.environ, clear=True))

    def list_settings(
        self, unit: type[SettingsUnit], name: str, text: str
    ) -> list[str]:
        """The lines of ``settings list`` with ``text`` in the file ``name``."""

        class AppProject(DefaultsProject):
            settings = Slot(unit)

        path = self.tmp / name
        path.write_text(text)
        out = io.StringIO()
        argv = ["--config", "IS_CONFIGURE_LOGGING=off", "--configs-file", str(path)]
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            code = CommandRunner(AppProject, [*argv, "settings", "list"]).run()
        self.assertEqual(code, 0)
        return out.getvalue().splitlines()

    def test_a_file_is_read_into_the_configs_of_the_settings_joined(self) -> None:
        class AppSettingsUnit(HttpSettingsUnit, YamlSettingsUnit):
            pass

        yaml = "HTTP_HOST: NO\nHTTP_PORT: 010\nHTTP_IS_DEBUG: NO\n"
        for name, text in (
            ("configs.yaml", yaml),
            ("configs.yml", yaml),
            ("configs.YML", yaml),
            ("configs.ini", "HTTP_HOST=NO\nHTTP_PORT=10\nHTTP_IS_DEBUG=NO\n"),
            (
                "configs.json",
                '{"HTTP_HOST": "NO", "HTTP_PORT": 10, "HTTP_IS_DEBUG": false}',
            ),
        ):
            with self.subTest(name):
                lines = self.list_settings(AppSettingsUnit, name, text)
                self.assertIn("HTTP_HOST = NO", lines)
                self.assertIn("HTTP_PORT = 10", lines)
                self.assertIn("HTTP_IS_DEBUG = False", lines)

    def test_file_loaders_join_in_a_class_extending_both(self) -> None:
        class AppFileLoader(YamlFileLoader, JsoncFileLoader):
            pass

        class AppSettingsUnit(YamlSettingsUnit, JsoncSettingsUnit):
            file_loader = Slot(AppFileLoader)

        for name, text in (
            ("configs.yaml", "IS_STRICT_CONFIGS: on\n"),
            ("configs.jsonc", '{"IS_STRICT_CONFIGS": true}'),
        ):
            with self.subTest(name):
                self.assertIn(
                    "IS_STRICT_CONFIGS = True",
                    self.list_settings(AppSettingsUnit, name, text),
                )

    def test_a_collection_its_config_does_not_convert_is_wrong(self) -> None:
        class AppSettingsUnit(HttpSettingsUnit, YamlSettingsUnit):
            pass

        with self.assertLogs("ingots.defaults.settings", "WARNING") as logs:
            lines = self.list_settings(
                AppSettingsUnit, "configs.yaml", "HTTP_PORT: {a: 1}\nHTTP_HOST: [b]\n"
            )
        self.assertIn("HTTP_PORT: cannot convert dict {'a': '1'}", logs.output[0])
        self.assertIn("HTTP_HOST: cannot convert list ['b']", logs.output[1])
        self.assertIn("HTTP_PORT = 80", lines)
        self.assertIn("HTTP_HOST = localhost", lines)


class ExtraTestCase(unittest.TestCase):
    def test_the_package_imports_no_unit(self) -> None:
        code = "import sys, ingot_settings; print('yaml' in sys.modules)"
        done = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )
        self.assertEqual(done.stdout, "False\n")

    def test_the_unit_without_its_extra_names_it(self) -> None:
        with mock.patch.dict(sys.modules, {"yaml": None}):  # import yaml fails
            for name in [name for name in sys.modules if "ingot_settings." in name]:
                del sys.modules[name]  # restored on exit
            with self.assertRaisesRegex(
                ImportError,
                r"^ingot_settings.yaml needs PyYAML: "
                r'pip install "ingot-settings\[yaml\]"$',
            ):
                importlib.import_module("ingot_settings.yaml")
