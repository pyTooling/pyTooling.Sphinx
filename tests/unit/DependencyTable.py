# ==================================================================================================================== #
#             _____           _ _               ____        _     _                                                    #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___| _ __ | |__ (_)_ __ __  __                                        #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | \___ \| '_ \| '_ \| | '_ \\ \/ /                                        #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_ ___) | |_) | | | | | | | |>  <                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____/| .__/|_| |_|_|_| |_/_/\_\                                        #
# |_|    |___/                          |___/        |_|                                                               #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Unit tests for :mod:`pyTooling.Sphinx.DependencyTable`: the entrypoints, the version constraints and formats, and the
report of unresolved licenses.
"""
from html                             import escape as html_escape
from pathlib                          import Path
from sys                              import intern as sys_intern, platform as sys_platform
from tempfile                         import TemporaryDirectory
from textwrap                         import dedent
from types                            import SimpleNamespace
from typing                           import Any, Optional as Nullable
from unittest.mock                    import patch

from docutils                         import nodes
from docutils.utils                   import new_document
from sphinx                           import addnodes
from packaging.requirements           import Requirement
from packaging.specifiers             import SpecifierSet
from pytest                           import mark

from pyTooling.Dependency             import BrokenRequirementWarning, DependencyError, UnknownLicenseWarning, \
                                             UnsupportedVersionWarning
from pyTooling.Dependency.Python      import SHARED_PACKAGE_OVERRIDES_URL, LicenseOverrides
from pyTooling.Dependency.Resolver    import Resolution, ResolutionStatus, Resolver
from pyTooling.Exceptions             import MissingDependencyError
from pyTooling.Licensing              import BaseLicense, LicenseExpression
from pyTooling.Versioning             import SemanticVersion
from pyTooling.Warning                import Warning
from pyTooling.Sphinx                 import SphinxExtensionError
from pyTooling.Sphinx.DependencyTable import DependencyFormat, DependencyTable, VersionFormat, \
                                             formatUnresolvedLicenses, DependencyCollector, prepareEntrypoints, \
                                             readEntrypoints, DuplicateFormat, DuplicateMatch, \
                                             ReplaceFoldedDependencies, ReplaceOverrideNotes, \
                                             reportBuildTime, _COLLECTORS, _MergeRequirements, _WarningSubtype
from pyTooling.Sphinx.HTML            import depart_LicenseFinding, depart_OverrideJustification, \
                                             visit_LicenseFinding, visit_OverrideJustification
from pyTooling.Sphinx.Node            import FoldedDependencies, LicenseFinding, LineBreak, OverrideJustification
from pyTooling.Testing                import Testcase, testsuite, testcase

from tests.unit.Extension             import Project


#: Name of the logger :mod:`pyTooling.Sphinx.DependencyTable` reports through, as Sphinx prefixes it.
LOGGER_NAME = "sphinx.pyTooling.Sphinx.DependencyTable"

#: Name of the logger the converter of the notes' Markdown warns with, as Sphinx prefixes it.
MARKDOWN_LOGGER_NAME = "sphinx.pyTooling.Sphinx.Markdown"

#: A directive of a test project: a table of one cell holding a license and a note, whose text is the content.
NOTE_TABLE_DIRECTIVE = dedent("""\
	from docutils                         import nodes
	from docutils.parsers.rst             import directives
	from sphinx.util.docutils             import SphinxDirective

	from pyTooling.Sphinx.DependencyTable import DependencyTable
	from pyTooling.Sphinx.Node            import LicenseFinding, OverrideJustification


	class NoteTable(SphinxDirective):
		has_content = True
		option_spec = {"finding": directives.flag}

		def run(self):
			text = "\\n".join(self.content)
			if "finding" in self.options:
				note = DependencyTable._CreateNote(LicenseFinding, "\u26a0", text, "colorama", self.get_location())
			else:
				note = DependencyTable._CreateNote(OverrideJustification, "\u270e", text, "colorama", self.get_location())

			tableGroup = nodes.tgroup(cols=1)
			tableGroup += nodes.colspec(colwidth=1)
			tableGroup += nodes.tbody("", nodes.row("", nodes.entry("", nodes.paragraph("", "BSD-3-Clause ", note))))
			return [nodes.table("", tableGroup)]


	def setup(app):
		app.add_directive("note-table", NoteTable)
""")


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("License overrides")
class PackageOverrides(Testcase):
	"""
	``pyTooling_Dependency_PackageOverrides`` is read while :file:`conf.py` is processed; its errors end the build.

	No testcase reaches the network: the shared overrides are replaced, or the HTTP session fails.
	"""

	@staticmethod
	def _Shared() -> LicenseOverrides:
		return LicenseOverrides.FromDictionary({
			"alabaster": {"license": "BSD-3-Clause"},
			"colorama":  {"license": "BSD-3-Clause"}
		})

	@staticmethod
	def _WriteOwnFile(directory: Path) -> None:
		(directory / "Dependency.PackageOverrides.yaml").write_text(dedent("""\
			version: "0.1"
			analysedAt: 2026-12-05T12:00:00+00:00
			packages:
			  colorama:
			    license: MIT
			  lxml:
			    license: BSD-3-Clause
		"""), encoding="utf-8")

	@staticmethod
	def _Overrides(confDirectory: Path, setting: Any, shared: LicenseOverrides) -> tuple[LicenseOverrides, int]:
		sphinx = SimpleNamespace(confdir=str(confDirectory), events=object())
		config = SimpleNamespace(pyTooling_Dependency_Requirements={"package": {"package": "pyTooling"}})
		if setting is not None:
			config.pyTooling_Dependency_PackageOverrides = setting

		with patch.object(LicenseOverrides, "FromSharedFile", return_value=shared) as fetch:
			prepareEntrypoints(sphinx, config)

		return _COLLECTORS.pop(id(sphinx.events))._overrides, fetch.call_count

	@testcase("Unset")
	def Unset(self) -> None:
		"""
		Without the configuration value, the shared overrides are used, fetched once.

		Prepares the entrypoints without 'pyTooling_Dependency_PackageOverrides' and checks the shared statements answer.
		"""
		with TemporaryDirectory() as directory:
			overrides, fetches = self._Overrides(Path(directory), None, self._Shared())

		self.assertEqual(1, fetches)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("alabaster"))
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))

	@testcase("One file")
	def String(self) -> None:
		"""
		A single path names the shared overrides, then that file: the file wins a package both state.

		Writes a file stating 'colorama' and 'lxml', names it as a string, and checks each package's license.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._WriteOwnFile(root)

			overrides, fetches = self._Overrides(root, "Dependency.PackageOverrides.yaml", self._Shared())

		self.assertEqual(1, fetches)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("alabaster"))
		self.assertEqual("MIT", overrides.LicenseOf("colorama"))
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("lxml"))

	@testcase("List with the shared overrides last")
	def List_SharedLast(self) -> None:
		"""
		A list names the sources in order, a later source winning: the shared overrides after the file win.

		Names the file, then 'pyTooling', and checks 'colorama' is answered by the shared overrides.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._WriteOwnFile(root)

			overrides, fetches = self._Overrides(root, ["Dependency.PackageOverrides.yaml", "pyTooling"], self._Shared())

		self.assertEqual(1, fetches)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("colorama"))
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("lxml"))

	@testcase("List without the shared overrides")
	def List_WithoutShared(self) -> None:
		"""
		A list not naming 'pyTooling' uses no shared overrides, and nothing is fetched.

		Names the file alone, as a tuple, and checks 'alabaster' isn't overridden.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			self._WriteOwnFile(root)

			overrides, fetches = self._Overrides(root, ("Dependency.PackageOverrides.yaml",), self._Shared())

		self.assertEqual(0, fetches)
		self.assertIsNone(overrides.LicenseOf("alabaster"))
		self.assertEqual("MIT", overrides.LicenseOf("colorama"))

	@testcase("Shared overrides named twice")
	def List_SharedTwice(self) -> None:
		"""
		The shared overrides are fetched once per build, however often the list names them.

		Names 'pyTooling' twice and checks one fetch.
		"""
		with TemporaryDirectory() as directory:
			overrides, fetches = self._Overrides(Path(directory), ["pyTooling", "pyTooling"], self._Shared())

		self.assertEqual(1, fetches)
		self.assertEqual("BSD-3-Clause", overrides.LicenseOf("alabaster"))

	@testcase("Empty list")
	def List_Empty(self) -> None:
		"""
		An empty list names no source: no overrides, and nothing is fetched.

		Prepares the entrypoints with an empty list and checks no package is overridden.
		"""
		with TemporaryDirectory() as directory:
			overrides, fetches = self._Overrides(Path(directory), [], self._Shared())

		self.assertEqual(0, fetches)
		self.assertIsNone(overrides.LicenseOf("alabaster"))

	@testcase("Missing file")
	def MissingFile(self) -> None:
		"""
		A file that doesn't exist ends the build with a message naming it.

		Names a file in a list and checks the SphinxExtensionError's message names its path.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory)
			with self.assertRaises(SphinxExtensionError) as context:
				self._Overrides(root, ["pyTooling", "Missing.yaml"], self._Shared())

		self.assertEqual(
			f"conf.py: pyTooling_Dependency_PackageOverrides: Override file '{root / 'Missing.yaml'}' can't be read: "
			f"License override file '{root / 'Missing.yaml'}' not found.",
			str(context.exception)
		)

	@testcase("Wrong type")
	def WrongType(self) -> None:
		"""
		A value that is neither a path nor a list of them ends the build.

		Configures an integer and checks the message names its type.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			self._Overrides(Path("."), 5, self._Shared())

		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Expected None, a string, a path or a list of them, got 'int'.",
			str(context.exception)
		)

	@testcase("Wrong source type")
	def WrongSourceType(self) -> None:
		"""
		A source in a list that is neither a string nor a path ends the build.

		Configures a list holding an integer and checks the message names its type.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			self._Overrides(Path("."), [5], self._Shared())

		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Expected strings or paths, got 'int'.",
			str(context.exception)
		)

	@testcase("Empty path")
	def EmptyPath(self) -> None:
		"""
		An empty string names no file and ends the build.

		Configures an empty string and checks the message.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			self._Overrides(Path("."), "", self._Shared())

		self.assertEqual("conf.py: pyTooling_Dependency_PackageOverrides: Path is empty.", str(context.exception))

	@testcase("Fetch failed")
	def FetchFailed(self) -> None:
		"""
		A failed fetch of the shared overrides is reported as a Sphinx warning, and the shipped copy is used.

		Lets the HTTP request fail, prepares the entrypoints, and checks the warning's message, note, cause, type and
		subtype, and that the shipped copy answers.
		"""
		class FailingSession:
			def __enter__(self) -> "FailingSession":
				return self

			def __exit__(self, *arguments: Any) -> None:
				return None

			def get(self, url: str, timeout: float) -> None:
				raise ConnectionError("No route to host.")

		sphinx = SimpleNamespace(confdir=".", events=object())
		config = SimpleNamespace(pyTooling_Dependency_Requirements={"package": {"package": "pyTooling"}})

		with patch("pyTooling.Dependency.Python.Session", FailingSession):
			with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
				prepareEntrypoints(sphinx, config)

		overrides = _COLLECTORS.pop(id(sphinx.events))._overrides

		self.assertEqual(1, len(logCapture.records))
		record = logCapture.records[0]
		lines =  record.getMessage().split("\n")
		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Shared package overrides couldn't be read from "
			f"'{SHARED_PACKAGE_OVERRIDES_URL}'.",
			lines[0]
		)
		self.assertTrue(lines[1].startswith("  Read the copy shipped with pyTooling instead: '"))
		self.assertEqual("  Caused by: No route to host.", lines[2])
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("package_overrides", record.subtype)
		self.assertIsNotNone(overrides.LicenseURLOf("alabaster"))

	@testcase("Shipped copy unreadable")
	def SharedUnreadable(self) -> None:
		"""
		Shared overrides that can't be read at all end the build with a message.

		Lets reading the shared overrides raise a DependencyError and checks the SphinxExtensionError's message and cause.
		"""
		sphinx = SimpleNamespace(confdir=".", events=object())
		config = SimpleNamespace(pyTooling_Dependency_Requirements={"package": {"package": "pyTooling"}})
		broken = DependencyError("License override file 'PackageOverrides.yaml' states no 'version'.")

		with patch.object(LicenseOverrides, "FromSharedFile", side_effect=broken):
			with self.assertRaises(SphinxExtensionError) as context:
				prepareEntrypoints(sphinx, config)

		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Shared overrides can't be read: "
			"License override file 'PackageOverrides.yaml' states no 'version'.",
			str(context.exception)
		)
		self.assertIs(broken, context.exception.__cause__)

	@testcase("YAML extra missing")
	def YAMLExtraMissing(self) -> None:
		"""
		An override file without pyTooling's 'yaml' extra ends the build with a message naming the extra.

		Lets reading the override file raise the MissingDependencyError pyTooling raises without ruamel.yaml and checks the
		SphinxExtensionError's message and cause.
		"""
		sphinx = SimpleNamespace(confdir=".", events=object())
		config = SimpleNamespace(
			pyTooling_Dependency_Requirements={"unittest": {"file": "requirements.txt"}},
			pyTooling_Dependency_PackageOverrides=["Dependency.PackageOverrides.yaml"]
		)
		missing = MissingDependencyError(dependency="ruamel.yaml", extra="yaml")

		with patch.object(LicenseOverrides, "FromFile", side_effect=missing):
			with self.assertRaises(SphinxExtensionError) as context:
				prepareEntrypoints(sphinx, config)

		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Reading the override file needs the 'yaml' extra: "
			"pip install pyTooling[yaml]",
			str(context.exception)
		)
		self.assertIs(missing, context.exception.__cause__)

	@testcase("YAML extra missing for the shared overrides")
	def YAMLExtraMissing_Shared(self) -> None:
		"""
		Shared overrides without pyTooling's 'yaml' extra end the build with a message naming the extra.

		Lets reading the shared overrides raise the MissingDependencyError and checks the SphinxExtensionError's message
		and cause.
		"""
		sphinx =  SimpleNamespace(confdir=".", events=object())
		config =  SimpleNamespace(pyTooling_Dependency_Requirements={"package": {"package": "pyTooling"}})
		missing = MissingDependencyError(dependency="ruamel.yaml", extra="yaml")

		with patch.object(LicenseOverrides, "FromSharedFile", side_effect=missing):
			with self.assertRaises(SphinxExtensionError) as context:
				prepareEntrypoints(sphinx, config)

		self.assertEqual(
			"conf.py: pyTooling_Dependency_PackageOverrides: Reading the shared overrides needs the 'yaml' extra: "
			"pip install pyTooling[yaml]",
			str(context.exception)
		)
		self.assertIs(missing, context.exception.__cause__)


@testsuite("Dependency entrypoints")
class Entrypoints(Testcase):
	"""``pyTooling_Dependency_Requirements`` is read while :file:`conf.py` is processed, so its errors end the build."""

	@staticmethod
	def _write(directory: Path, name: str, content: str) -> Path:
		path = directory / name
		path.write_text(dedent(content).lstrip(), encoding="utf-8")

		return path

	@testcase("Requirements file")
	def File(self) -> None:
		"""
		A file entrypoint is read when the configuration is read, not when a table is built.

		Writes a requirements file of two packages, reads the entrypoint, and checks both requirements and the file path
		are known right away.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "requirements.txt", """
				pytest ~= 9.1
				colorama ~= 0.4.6
			""")

			entrypoints = readEntrypoints({"unittest": {"file": "requirements.txt"}}, root, root)

		self.assertEqual({"colorama", "pytest"}, set(entrypoints["unittest"].Requirements))
		self.assertEqual((root / "requirements.txt",), entrypoints["unittest"].Files)

	@testcase("Included requirements file")
	def File_Included(self) -> None:
		"""
		A file included with '-r' is listed with the file including it.

		Writes a file including 'base.txt', reads the entrypoint, and checks both paths are listed, the including one
		first.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "base.txt", "colorama ~= 0.4.6\n")
			self._write(root, "requirements.txt", """
				-r base.txt
				pytest ~= 9.1
			""")

			entrypoints = readEntrypoints({"unittest": {"file": "requirements.txt"}}, root, root)

		self.assertEqual([root / "requirements.txt", root / "base.txt"], list(entrypoints["unittest"].Files))

	@testcase("Path spelled one way")
	@mark.skipif(sys_platform == "win32", reason="Creating a symbolic link needs a privilege Windows doesn't grant.")
	def File_SymbolicLink(self) -> None:
		"""
		A file and its includes are listed under one spelling of their directory.

		Reads the entrypoint through a symbolic link to the directory, as macOS' '/var' and Windows' short names hand a
		build, and checks both files are listed under the real path. Skipped on Windows, where a link needs a privilege.
		"""
		with TemporaryDirectory() as directory:
			real = Path(directory).resolve() / "real"
			real.mkdir()
			self._write(real, "base.txt", "colorama ~= 0.4.6\n")
			self._write(real, "requirements.txt", """
				-r base.txt
				pytest ~= 9.1
			""")

			link = Path(directory).resolve() / "link"
			link.symlink_to(real)

			files = readEntrypoints({"unittest": {"file": "requirements.txt"}}, link, link)["unittest"].Files

		self.assertEqual([real / "requirements.txt", real / "base.txt"], list(files))

	@testcase("Broken requirement line")
	def File_BrokenRequirement(self) -> None:
		"""
		A line that can't be parsed is reported as a Sphinx warning; the other requirements are read.

		Writes a file of two packages with a broken line between them, reads the entrypoint, and checks the warning
		names the entrypoint, the file and the line, and both packages are known.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "requirements.txt", """
				pytest ~= 9.1
				not a requirement
				colorama ~= 0.4.6
			""")

			with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
				entrypoints = readEntrypoints({"unittest": {"file": "requirements.txt"}}, root, root)

		self.assertEqual(1, len(logCapture.records))
		record =  logCapture.records[0]
		message = record.getMessage()
		self.assertIn("[unittest].file:", message)
		self.assertIn(f"Requirement 'not a requirement' in '{root / 'requirements.txt'}' line 2", message)
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("unparsable_requirement", record.subtype)
		self.assertEqual({"colorama", "pytest"}, set(entrypoints["unittest"].Requirements))

	@testcase("Broken requirement line in an included file")
	def File_Included_BrokenRequirement(self) -> None:
		"""
		A broken line in a file included with '-r' is reported with the included file's path.

		Writes 'base.txt' with a broken line, includes it, and checks the warning names 'base.txt' and the package
		before the broken line is known.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "base.txt", "colorama ~= 0.4.6\nnot a requirement\n")
			self._write(root, "requirements.txt", """
				-r base.txt
				pytest ~= 9.1
			""")

			with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
				entrypoints = readEntrypoints({"unittest": {"file": "requirements.txt"}}, root, root)

		self.assertEqual(1, len(logCapture.records))
		self.assertIn(f"in '{root / 'base.txt'}' line 2", logCapture.records[0].getMessage())
		self.assertEqual({"colorama", "pytest"}, set(entrypoints["unittest"].Requirements))

	@testcase("Package entrypoint")
	def Package(self) -> None:
		"""
		A package entrypoint keeps its name and extra and is resolved later.

		Reads 'pyTooling[yaml]' and checks the package is ('pyTooling', 'yaml') and no requirements are known yet.
		"""
		entrypoints = readEntrypoints({"yaml": {"package": "pyTooling[yaml]"}}, Path("."), Path("."))

		self.assertEqual((("pyTooling", "yaml"),), entrypoints["yaml"].Packages)
		self.assertIsNone(entrypoints["yaml"].Requirements)

	@testcase("Package without extra")
	def Package_WithoutExtra(self) -> None:
		"""
		A package without an extra has None as its extra.

		Reads 'pyTooling' and checks the package is ('pyTooling', None).
		"""
		entrypoints = readEntrypoints({"package": {"package": "pyTooling"}}, Path("."), Path("."))

		self.assertEqual((("pyTooling", None),), entrypoints["package"].Packages)

	@testcase("Several packages")
	def Packages(self) -> None:
		"""
		The plural field 'packages' declares several packages.

		Reads a tuple of two packages and a list of one, and checks both declarations.
		"""
		entrypoints = readEntrypoints({
			"tuple": {"packages": ("pyTooling[yaml]", "pyTooling[terminal]")},
			"list":  {"packages": ["pyTooling", ]}
		}, Path("."), Path("."))

		self.assertEqual((("pyTooling", "yaml"), ("pyTooling", "terminal")), entrypoints["tuple"].Packages)
		self.assertEqual((("pyTooling", None),), entrypoints["list"].Packages)

	@testcase("Packages from any iterable")
	def Packages_Iterable(self) -> None:
		"""
		The plural field takes any iterable, not only a tuple or list.

		Reads the packages from a generator and from a set, and checks both declarations.
		"""
		entrypoints = readEntrypoints({
			"generator": {"packages": (name for name in ("pyTooling[yaml]", "pyTooling[terminal]"))},
			"set":       {"packages": {"pyTooling"}}
		}, Path("."), Path("."))

		self.assertEqual((("pyTooling", "yaml"), ("pyTooling", "terminal")), entrypoints["generator"].Packages)
		self.assertEqual((("pyTooling", None),), entrypoints["set"].Packages)

	@testcase("Several files")
	def Files(self) -> None:
		"""
		The plural field 'files' reads several files in order; a later statement wins.

		Writes two files constraining 'pytest' differently, reads both, and checks the union of packages, the second
		file's constraint and the order of the paths.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "first.txt", "pytest ~= 8.0\ncolorama ~= 0.4.6\n")
			self._write(root, "second.txt", "pytest ~= 9.1\n")

			entrypoints = readEntrypoints({"both": {"files": ["first.txt", "second.txt"]}}, root, root)

		requirements = entrypoints["both"].Requirements
		self.assertEqual({"colorama", "pytest"}, set(requirements))
		self.assertEqual("~=9.1", str(requirements["pytest"].specifier))
		self.assertEqual([root / "first.txt", root / "second.txt"], list(entrypoints["both"].Files))

	@testcase("Plural field with a string")
	def Files_String(self) -> None:
		"""
		The plural field rejects a bare string, which would otherwise be read as one path per character.

		Declares 'files' as a string and checks the error suggests 'file'.
		"""
		with self.assertRaises(SphinxExtensionError) as exceptionCapture:
			readEntrypoints({"unittest": {"files": "requirements.txt"}}, Path("."), Path("."))

		self.assertIn("Use 'file'", str(exceptionCapture.exception))

	@testcase("Singular field with a list")
	def File_Iterable(self) -> None:
		"""
		The singular field rejects an iterable.

		Declares 'file' as a list and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints({"unittest": {"file": ["requirements.txt"]}}, Path("."), Path("."))

	@testcase("Missing requirements file")
	def File_Missing(self) -> None:
		"""
		A missing file is reported with the entrypoint's identifier.

		Declares a file that doesn't exist and checks the error names '[unittest]'.
		"""
		with TemporaryDirectory() as directory:
			with self.assertRaises(SphinxExtensionError) as exceptionCapture:
				readEntrypoints({"unittest": {"file": "nothing.txt"}}, Path(directory), Path(directory))

		self.assertIn("[unittest]", str(exceptionCapture.exception))

	@testcase("pyproject.toml file")
	def PyProject(self) -> None:
		"""
		A pyproject entrypoint is read when the configuration is read: the build requirements and the file path.

		Writes a 'pyproject.toml' file with two build requirements, reads the entrypoint, and checks both requirements by
		their canonical name and the file path are known right away.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "pyproject.toml", """
				[build-system]
				requires = [
				  "setuptools >= 84.2.1",
				  "pyTooling >= 10.1.0, < 11.0"
				]
				build-backend = "setuptools.build_meta"
			""")

			entrypoints = readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		requirements = entrypoints["packaging"].Requirements
		self.assertEqual({"pytooling", "setuptools"}, set(requirements))
		self.assertEqual("<11.0,>=10.1.0", str(requirements["pytooling"].specifier))
		self.assertEqual((root / "pyproject.toml",), entrypoints["packaging"].Files)
		self.assertEqual((), entrypoints["packaging"].Packages)

	@testcase("pyproject.toml file without build-system table")
	def PyProject_NoBuildSystem(self) -> None:
		"""
		A 'pyproject.toml' file without a '[build-system]' table has no build requirements.

		Writes a file with a '[tool.pytest]' table only, reads the entrypoint, and checks its requirements are empty.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "pyproject.toml", """
				[tool.pytest]
				junit_xml = "report/unit/unittest.xml"
			""")

			entrypoints = readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		self.assertEqual({}, entrypoints["packaging"].Requirements)

	@testcase("Unparsable build requirement")
	def PyProject_UnparsableRequirement(self) -> None:
		"""
		A build requirement that can't be parsed is reported as a Sphinx warning; the other requirements are read.

		Writes a file of two build requirements with a broken one between them, reads the entrypoint, and checks the
		warning names the entrypoint, the requirement and the file, and both packages are known.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "pyproject.toml", """
				[build-system]
				requires = ["setuptools >= 84.2.1", "not a requirement", "pyTooling >= 10.1.0"]
			""")

			with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
				entrypoints = readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		self.assertEqual(1, len(logCapture.records))
		record =  logCapture.records[0]
		message = record.getMessage()
		self.assertIn("[packaging].pyproject:", message)
		self.assertIn(f"Build requirement 'not a requirement' in '{root / 'pyproject.toml'}' can't be parsed.", message)
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("unparsable_requirement", record.subtype)
		self.assertEqual({"pytooling", "setuptools"}, set(entrypoints["packaging"].Requirements))

	@testcase("Missing pyproject.toml file")
	def PyProject_Missing(self) -> None:
		"""
		A missing 'pyproject.toml' file is reported with the entrypoint's identifier and the path.

		Declares a file that doesn't exist and checks the error names '[packaging].pyproject' and the path, and is caused
		by pyTooling's PyProjectFileNotFoundError.
		"""
		from pyTooling.Dependency import PyProjectFileNotFoundError

		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			with self.assertRaises(SphinxExtensionError) as exceptionCapture:
				readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		message = str(exceptionCapture.exception)
		self.assertIn("[packaging].pyproject: Project file", message)
		self.assertIn(str(root / "pyproject.toml"), message)
		self.assertIsInstance(exceptionCapture.exception.__cause__, PyProjectFileNotFoundError)

	@testcase("Invalid pyproject.toml file")
	def PyProject_InvalidTOML(self) -> None:
		"""
		A 'pyproject.toml' file that isn't valid TOML ends the build with a message naming the entrypoint.

		Writes a file with an unterminated table header and checks the SphinxExtensionError names '[packaging]'.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "pyproject.toml", "[build-system\n")

			with self.assertRaises(SphinxExtensionError) as exceptionCapture:
				readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		self.assertIn("[packaging].pyproject:", str(exceptionCapture.exception))
		self.assertIn("is not valid TOML.", str(exceptionCapture.exception))

	@testcase("build-system table without requires")
	def PyProject_NoRequires(self) -> None:
		"""
		A '[build-system]' table without the key 'requires' ends the build, as PEP 518 makes the key mandatory.

		Writes a table with 'build-backend' only and checks the SphinxExtensionError names the missing key.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			self._write(root, "pyproject.toml", """
				[build-system]
				build-backend = "setuptools.build_meta"
			""")

			with self.assertRaises(SphinxExtensionError) as exceptionCapture:
				readEntrypoints({"packaging": {"pyproject": "pyproject.toml"}}, root, root)

		self.assertIn("has no key 'requires'.", str(exceptionCapture.exception))

	@testcase("pyproject field with a list")
	def PyProject_Iterable(self) -> None:
		"""
		The field 'pyproject' takes one path; it has no plural form and rejects an iterable.

		Declares 'pyproject' as a list and checks the error names what is expected.
		"""
		with self.assertRaises(SphinxExtensionError) as exceptionCapture:
			readEntrypoints({"packaging": {"pyproject": ["pyproject.toml"]}}, Path("."), Path("."))

		self.assertEqual(
			"conf.py: pyTooling_Dependency_Requirements:[packaging].pyproject: Expected None, True or a string, got "
			"'list'.",
			str(exceptionCapture.exception)
		)

	@testcase("pyproject.toml file in the project root")
	def PyProject_True(self) -> None:
		"""
		True reads 'pyproject.toml' in the project's root directory, not next to conf.py.

		Writes a file into the project root and none into the conf.py directory 'doc', reads the entrypoint with True,
		and checks the root's file was read.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			(root / "doc").mkdir()
			self._write(root, "pyproject.toml", """
				[build-system]
				requires = ["setuptools >= 84.2.1"]
			""")

			entrypoints = readEntrypoints({"packaging": {"pyproject": True}}, root / "doc", root)

		self.assertEqual({"setuptools"}, set(entrypoints["packaging"].Requirements))
		self.assertEqual((root / "pyproject.toml",), entrypoints["packaging"].Files)

	@testcase("pyproject.toml file below the project root")
	def PyProject_Subdirectory(self) -> None:
		"""
		A relative path is relative to the project's root directory.

		Writes 'package/pyproject.toml', reads it as 'package/pyproject.toml' with conf.py in 'doc', and checks the file
		below the root was read.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			(root / "doc").mkdir()
			(root / "package").mkdir()
			self._write(root / "package", "pyproject.toml", """
				[build-system]
				requires = ["hatchling"]
			""")

			entrypoints = readEntrypoints({"packaging": {"pyproject": "package/pyproject.toml"}}, root / "doc", root)

		self.assertEqual({"hatchling"}, set(entrypoints["packaging"].Requirements))
		self.assertEqual((root / "package" / "pyproject.toml",), entrypoints["packaging"].Files)

	@testcase("Absolute path of a pyproject.toml file")
	def PyProject_Absolute(self) -> None:
		"""
		An absolute path is read as it is, whatever the project root.

		Writes a file into a directory and declares its absolute path with an unrelated project root, and checks the
		file was read.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			file = self._write(root, "pyproject.toml", """
				[build-system]
				requires = ["setuptools >= 84.2.1"]
			""")

			entrypoints = readEntrypoints({"packaging": {"pyproject": str(file)}}, Path("."), root / "elsewhere")

		self.assertEqual((file,), entrypoints["packaging"].Files)

	@testcase("Project without pyproject.toml file")
	def PyProject_None(self) -> None:
		"""
		None declares a project without a 'pyproject.toml' file: nothing is read, and there are no build requirements.

		Reads the entrypoint with None in a directory without any file and checks it has no requirements and no files.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			entrypoints = readEntrypoints({"packaging": {"pyproject": None}}, root, root)

		self.assertEqual({}, entrypoints["packaging"].Requirements)
		self.assertEqual((), entrypoints["packaging"].Files)

	@testcase("pyproject field set to False")
	def PyProject_False(self) -> None:
		"""
		False is no allowed value; a project without the file declares None.

		Declares 'pyproject' as False and checks the error names what is expected.
		"""
		with self.assertRaises(SphinxExtensionError) as exceptionCapture:
			readEntrypoints({"packaging": {"pyproject": False}}, Path("."), Path("."))

		self.assertIn("Expected None, True or a string, got 'bool'.", str(exceptionCapture.exception))

	@testcase("pyproject field with an empty path")
	def PyProject_Empty(self) -> None:
		"""
		An empty path is rejected instead of naming the project root directory.

		Declares 'pyproject' as an empty string and checks the error suggests True.
		"""
		with self.assertRaises(SphinxExtensionError) as exceptionCapture:
			readEntrypoints({"packaging": {"pyproject": ""}}, Path("."), Path("."))

		self.assertEqual(
			"conf.py: pyTooling_Dependency_Requirements:[packaging].pyproject: Path is empty. Use True for the project "
			"root's file.",
			str(exceptionCapture.exception)
		)

	@testcase("Neither file nor package")
	def NoField(self) -> None:
		"""
		A declaration without a field is rejected.

		Declares an empty dictionary and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints({"unittest": {}}, Path("."), Path("."))

	@testcase("Both file and package")
	def FileAndPackage(self) -> None:
		"""
		A declaration with a file and a package is rejected.

		Declares both fields and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints({"unittest": {"file": "requirements.txt", "package": "pyTooling"}}, Path("."), Path("."))

	@testcase("Singular and plural field")
	def FileAndFiles(self) -> None:
		"""
		A declaration with a singular field and its plural is rejected.

		Declares 'file' and 'files' and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints({"unittest": {"file": "a.txt", "files": ["b.txt"]}}, Path("."), Path("."))

	@testcase("Unknown field")
	def UnknownField(self) -> None:
		"""
		A misspelt field is reported, not ignored.

		Declares the misspelt field 'fiel' and checks the error names it as unknown.
		"""
		with self.assertRaises(SphinxExtensionError) as exceptionCapture:
			readEntrypoints({"unittest": {"fiel": "requirements.txt"}}, Path("."), Path("."))

		self.assertIn("Unknown field(s): fiel.", str(exceptionCapture.exception))

	@testcase("Declaration not a dictionary")
	def Declaration_NoDictionary(self) -> None:
		"""
		A declaration that is no dictionary is rejected.

		Declares an entrypoint as a string and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints({"unittest": "requirements.txt"}, Path("."), Path("."))

	@testcase("Configuration not a dictionary")
	def Configuration_NoDictionary(self) -> None:
		"""
		A configuration value that is no dictionary is rejected.

		Passes a list as the configuration and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			readEntrypoints(["requirements.txt"], Path("."), Path("."))


@testsuite("Project root")
class ProjectRoot(Testcase):
	"""``pyTooling_ProjectRoot`` says where a ``pyproject`` entrypoint's path starts; unset, it's conf.py's parent."""

	@staticmethod
	def _Files(confDirectory: Path, projectRoot: Nullable[str]) -> tuple[Path, ...]:
		sphinx = SimpleNamespace(confdir=str(confDirectory), events=object())
		config = SimpleNamespace(
			pyTooling_Dependency_Requirements={"packaging": {"pyproject": True}},
			pyTooling_Dependency_PackageOverrides=[]
		)
		if projectRoot is not None:
			config.pyTooling_ProjectRoot = projectRoot

		prepareEntrypoints(sphinx, config)

		return _COLLECTORS.pop(id(sphinx.events)).Entrypoints["packaging"].Files

	@testcase("Default project root")
	def Default(self) -> None:
		"""
		Without pyTooling_ProjectRoot, the project root is the parent of conf.py's directory.

		Writes 'pyproject.toml' next to 'doc', prepares the entrypoints with conf.py in 'doc', and checks the file in the
		parent directory was read.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			(root / "doc").mkdir()
			(root / "pyproject.toml").write_text("[build-system]\nrequires = []\n", encoding="utf-8")

			files = self._Files(root / "doc", None)

		self.assertEqual((root / "pyproject.toml",), files)

	@testcase("Project root set")
	def Set(self) -> None:
		"""
		pyTooling_ProjectRoot is relative to conf.py's directory.

		Writes 'pyproject.toml' two levels above 'docs/sphinx', sets the root to '../..', and checks that file was read.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			(root / "docs" / "sphinx").mkdir(parents=True)
			(root / "pyproject.toml").write_text("[build-system]\nrequires = []\n", encoding="utf-8")

			files = self._Files(root / "docs" / "sphinx", "../..")

		self.assertEqual((root / "docs" / "sphinx" / ".." / ".." / "pyproject.toml",), files)


@testsuite("Version constraints")
class VersionConstraints(Testcase):
	"""A dependency table prints a constraint for a reader, not for an installer."""

	@staticmethod
	def _format(specifier: str, simplify: bool = True, versionFormat: Nullable["VersionFormat"] = None) -> str:
		if versionFormat is None:
			versionFormat = VersionFormat.All

		return DependencyTable._FormatSpecifier(SpecifierSet(specifier), simplify, versionFormat)

	@testcase("No constraint")
	def Any(self) -> None:
		"""
		A requirement without a constraint is printed as 'any'.

		Formats an empty specifier set.
		"""
		self.assertEqual("any", self._format(""))

	@testcase("Operator symbols")
	def Operators(self) -> None:
		"""
		Comparison operators are printed as their typographic symbols.

		Formats '>=', '<=', '!=' and '==' and checks '≥', '≤', '≠' and '='.
		"""
		self.assertEqual("≥3.12", self._format(">=3.12"))
		self.assertEqual("≤2.0", self._format("<=2.0", simplify=False))
		self.assertEqual("≠2.0", self._format("!=2.0", simplify=False))
		self.assertEqual("=1.2.3", self._format("==1.2.3"))

	@testcase("Compatible release")
	def CompatibleRelease(self) -> None:
		"""
		A compatible release '~=' is printed as its lower bound.

		Formats '~=0.4.6' and checks '≥0.4.6'.
		"""
		self.assertEqual("≥0.4.6", self._format("~=0.4.6"))

	@testcase("Upper bound dropped")
	def UpperBound(self) -> None:
		"""
		Simplifying drops an upper bound next to a lower bound.

		Formats '<4.0,>=3.0' and checks '≥3.0'.
		"""
		self.assertEqual("≥3.0", self._format("<4.0,>=3.0"))

	@testcase("Exclusion dropped")
	def Exclusion(self) -> None:
		"""
		Simplifying drops an excluded version.

		Formats '!=2.0,>=1.0' and checks '≥1.0'.
		"""
		self.assertEqual("≥1.0", self._format("!=2.0,>=1.0"))

	@testcase("Upper bound alone")
	def UpperBound_Alone(self) -> None:
		"""
		An upper bound without a lower bound is kept.

		Formats '<4.0' and checks it isn't simplified away.
		"""
		self.assertEqual("<4.0", self._format("<4.0"))

	@testcase("Full constraint")
	def Full(self) -> None:
		"""
		Without simplifying, every part of a constraint is printed.

		Formats '<4.0,>=3.0' and '~=0.4.6' unsimplified and checks both parts and the '~=' are kept.
		"""
		self.assertEqual("≥3.0, <4.0", self._format("<4.0,>=3.0", simplify=False))
		self.assertEqual("~=0.4.6", self._format("~=0.4.6", simplify=False))


@testsuite("Version formats")
class VersionFormats(Testcase):
	"""A dependency table prints as much of a version as a reader needs, which is rarely all of it."""

	@staticmethod
	def _format(specifier: str, versionFormat: "VersionFormat") -> str:
		return DependencyTable._FormatSpecifier(SpecifierSet(specifier), True, versionFormat)

	@testcase("Default version format")
	def Default(self) -> None:
		"""
		The default version format is 'MajorMinor'.

		Parses the option without a value and checks the member.
		"""
		self.assertIs(VersionFormat.MajorMinor, VersionFormat.Parse(None))

	@testcase("Version parts per format")
	def Formats(self) -> None:
		"""
		Each version format keeps its number of parts.

		Formats '~=0.4.6' with every format and checks '≥0', '≥0.4' and twice '≥0.4.6'.
		"""
		self.assertEqual("≥0", self._format("~=0.4.6", VersionFormat.Major))
		self.assertEqual("≥0.4", self._format("~=0.4.6", VersionFormat.MajorMinor))
		self.assertEqual("≥0.4.6", self._format("~=0.4.6", VersionFormat.MajorMinorPatch))
		self.assertEqual("≥0.4.6", self._format("~=0.4.6", VersionFormat.All))

	@testcase("All parts")
	def All(self) -> None:
		"""
		'All' keeps the pre- and dev-release parts the other formats drop.

		Formats '==9.1.2.dev3' with 'All' and with 'MajorMinorPatch'.
		"""
		self.assertEqual("=9.1.2.dev3", self._format("==9.1.2.dev3", VersionFormat.All))
		self.assertEqual("=9.1.2", self._format("==9.1.2.dev3", VersionFormat.MajorMinorPatch))

	@testcase("Short version not padded")
	def ShortVersion(self) -> None:
		"""
		A version shorter than the format isn't padded with zeros.

		Formats '>=9' with 'MajorMinorPatch' and checks '≥9'.
		"""
		self.assertEqual("≥9", self._format(">=9", VersionFormat.MajorMinorPatch))

	@testcase("No duplicate statements")
	def Duplicates(self) -> None:
		"""
		Two constraints that become equal when shortened are printed once.

		Formats '>=1.2.3,>=1.2.9' with 'MajorMinor' and checks '≥1.2'.
		"""
		self.assertEqual("≥1.2", self._format(">=1.2.3,>=1.2.9", VersionFormat.MajorMinor))


@testsuite("Dependency formats")
class DependencyFormats(Testcase):
	"""What a line of a dependency tree states is the document's choice."""

	@testcase("Default dependency format")
	def Default(self) -> None:
		"""
		The default dependency format states package, version and license.

		Parses the option without a value and checks the member.
		"""
		self.assertIs(DependencyFormat.PackageVersionLicense, DependencyFormat.Parse(None))

	@testcase("Content per format")
	def Formats(self) -> None:
		"""
		Each dependency format says whether it shows the version and the license.

		Checks 'ShowsVersion' and 'ShowsLicense' of all four members.
		"""
		self.assertEqual(
			[(False, False), (True, False), (False, True), (True, True)],
			[(member.ShowsVersion, member.ShowsLicense) for member in DependencyFormat]
		)

	@testcase("Option values")
	def Values(self) -> None:
		"""
		A document writes a format in lower case with dashes; the member's spelling is rejected, naming the values.

		Parses 'package-version' and 'major-minor-patch', and checks 'PackageVersionLicense' is rejected.
		"""
		self.assertIs(DependencyFormat.PackageVersion, DependencyFormat.Parse("package-version"))
		self.assertIs(VersionFormat.MajorMinorPatch, VersionFormat.Parse("major-minor-patch"))
		with self.assertRaises(ValueError) as exceptionCapture:
			DependencyFormat.Parse("PackageVersionLicense")

		self.assertEqual(
			["Allowed values: package, package-version, package-license, package-version-license."],
			exceptionCapture.exception.__notes__
		)


class _Resolved:
	"""
	A requirement as the resolver hands it over: the index doesn't know the project, and the package's name - or the
	name given as release - stands in for its release, interned, so two lines of the same release share one object.
	"""

	def __init__(
		self,
		name: str,
		status: ResolutionStatus,
		*dependencies: "_Resolved",
		release: Nullable[str] = None
	) -> None:
		self.Requirement =  Requirement(name)
		self.Status =       status
		self.Project =      None
		self.Release =      sys_intern(self.Requirement.name if release is None else release)
		self.Dependencies = dependencies


class _TreeTable(DependencyTable):
	"""A table rendering a package as its name, with its extras."""

	def __init__(
		self,
		duplicateFormat: DuplicateFormat = DuplicateFormat.Expanded,
		duplicateMatch: DuplicateMatch = DuplicateMatch.Subset
	) -> None:
		self._duplicateFormat =   duplicateFormat
		self._duplicateMatch =    duplicateMatch
		self._identifier =        "documentation"
		self._duplicateOf =       {}
		self._originals =         set()
		self._anchors =           {}
		self._pendingReferences = []
		self.state =              SimpleNamespace(document=new_document("<test>"))

	def _RequirementParagraph(self, requirement: Requirement, project: None, release: str) -> nodes.paragraph:
		return nodes.paragraph(text=f"{requirement.name}{self._ExtrasText(requirement)}")


@testsuite("Dependency trees")
class DependencyTrees(Testcase):
	"""
	A dependency tree is rendered as the resolver resolved it, and says where the depth limit cut it off.

	The trees are 'a -> b -> c, d; c -> e -> a', as the resolver returns them for each limit.
	"""

	@staticmethod
	def _render(root: _Resolved) -> list[str]:
		bulletList = _TreeTable()._CreateBulletList([root])

		return [node.astext() for node in bulletList.findall(nodes.paragraph)]

	@testcase("Unlimited")
	def Unlimited(self) -> None:
		"""
		Without a limit, a tree is rendered until it ends; a cycle ends at a package already on the path.

		Renders a tree whose 'a' below 'e' closes a cycle and checks every package is listed once and nothing is marked.
		"""
		tree = _Resolved("a", ResolutionStatus.Resolved,
			_Resolved("b", ResolutionStatus.Resolved,
				_Resolved("c", ResolutionStatus.Resolved,
					_Resolved("e", ResolutionStatus.Resolved, _Resolved("a", ResolutionStatus.Cycle))
				),
				_Resolved("d", ResolutionStatus.Resolved)
			)
		)

		self.assertEqual(["a", "b", "c", "e", "d"], self._render(tree))

	@testcase("Limited")
	def Limited(self) -> None:
		"""
		A package whose dependencies the limit cuts off says how many weren't expanded.

		Renders a tree whose dependencies of 'b' reached the limit and checks 'b' is followed by the marker for its two.
		"""
		tree = _Resolved("a", ResolutionStatus.Resolved,
			_Resolved("b", ResolutionStatus.Resolved,
				_Resolved("c", ResolutionStatus.LimitReached),
				_Resolved("d", ResolutionStatus.LimitReached)
			)
		)

		self.assertEqual(["a", "b", "… 2 more dependencies not expanded"], self._render(tree))

	@testcase("Limited, one dependency")
	def Limited_One(self) -> None:
		"""
		The marker counts a single dependency in the singular.

		Renders a tree whose 'e' below 'c' reached the limit and checks the marker of 'c'.
		"""
		tree = _Resolved("a", ResolutionStatus.Resolved,
			_Resolved("b", ResolutionStatus.Resolved,
				_Resolved("c", ResolutionStatus.Resolved, _Resolved("e", ResolutionStatus.LimitReached)),
				_Resolved("d", ResolutionStatus.Resolved)
			)
		)

		self.assertEqual(["a", "b", "c", "… 1 more dependency not expanded", "d"], self._render(tree))

	@testcase("Limited, leaf")
	def Limited_Leaf(self) -> None:
		"""
		A package without dependencies gets no marker, even at the limit; neither does a cycle back into the path.

		Renders a tree whose 'e' requires only 'a', which closes a cycle, and checks 'e' and 'd' are unmarked.
		"""
		tree = _Resolved("a", ResolutionStatus.Resolved,
			_Resolved("b", ResolutionStatus.Resolved,
				_Resolved("c", ResolutionStatus.Resolved,
					_Resolved("e", ResolutionStatus.Resolved, _Resolved("a", ResolutionStatus.Cycle))
				),
				_Resolved("d", ResolutionStatus.Resolved)
			)
		)

		self.assertEqual(["a", "b", "c", "e", "d"], self._render(tree))

	@testcase("Not resolved")
	def NotResolved(self) -> None:
		"""
		A row whose package wasn't resolved to a release says its dependencies weren't evaluated.

		Renders the dependencies entry of a package the index doesn't know and checks the text.
		"""
		entry = _TreeTable()._DependenciesEntry(_Resolved("ghost", ResolutionStatus.UnknownProject))

		self.assertEqual("not evaluated", entry.astext())


@testsuite("Duplicate dependencies")
class Duplicates(Testcase):
	"""
	A line whose dependencies an earlier line of the table shows is a duplicate.

	Its dependencies are folded or replaced by a link to that line. Every first-level row is an original before any
	line of a tree.
	"""

	@staticmethod
	def _Table(
		rows: tuple[_Resolved, ...],
		duplicateFormat: DuplicateFormat = DuplicateFormat.Collapsed,
		duplicateMatch: DuplicateMatch = DuplicateMatch.Subset
	) -> _TreeTable:
		table = _TreeTable(duplicateFormat, duplicateMatch)
		table._duplicateOf = table._FindDuplicates(SimpleNamespace(Requirements=rows))
		table._originals =   set(table._duplicateOf.values())

		return table

	@staticmethod
	def _Lines(table: _TreeTable, row: _Resolved) -> list[str]:
		bulletList = table._CreateBulletList(list(row.Dependencies))

		return [node.astext() for node in bulletList.findall(nodes.paragraph)]

	@staticmethod
	def _Sphinx() -> tuple[_Resolved, _Resolved]:
		"""The rows 'autodoc -> sphinx -> docutils' and 'sphinx -> docutils', as the resolver returns them."""
		return (
			_Resolved("autodoc", ResolutionStatus.Resolved,
				_Resolved("sphinx", ResolutionStatus.Resolved, _Resolved("docutils", ResolutionStatus.Resolved))
			),
			_Resolved("sphinx", ResolutionStatus.Resolved, _Resolved("docutils", ResolutionStatus.Resolved))
		)

	@testcase("Defaults")
	def Defaults(self) -> None:
		"""
		Duplicates are collapsed and matched by subset when the document doesn't say.

		Parses both options without a value and checks the members.
		"""
		self.assertIs(DuplicateFormat.Collapsed, DuplicateFormat.Parse(None))
		self.assertIs(DuplicateMatch.Subset, DuplicateMatch.Parse(None))

	@testcase("Option values")
	def Values(self) -> None:
		"""
		The options take their members' values; another value is rejected with the values allowed.

		Parses 'reference' and 'name', and checks 'Collapsed' is rejected, as values are lower case.
		"""
		self.assertIs(DuplicateFormat.Reference, DuplicateFormat.Parse("reference"))
		self.assertIs(DuplicateMatch.Name, DuplicateMatch.Parse("name"))
		with self.assertRaises(ValueError) as exceptionCapture:
			DuplicateFormat.Parse("Collapsed")

		self.assertEqual(["Allowed values: expanded, collapsed, reference."], exceptionCapture.exception.__notes__)

	@testcase("Compact lists")
	def Compact(self) -> None:
		"""
		Every list of a tree is compact, also one holding folded dependencies, so HTML spaces its lines alike.

		Renders the tree of 'autodoc' collapsed and checks every bullet list carries the class 'compact'.
		"""
		rows = self._Sphinx()
		bulletList = self._Table(rows)._CreateBulletList(list(rows[0].Dependencies))

		self.assertTrue(all("compact" in node["classes"] for node in bulletList.findall(nodes.bullet_list)))

	@testcase("Expanded")
	def Expanded(self) -> None:
		"""
		Expanded duplicates are no duplicates: every tree is shown in full.

		Finds the duplicates of the 'sphinx' rows with 'Expanded' and checks there are none and the tree is complete.
		"""
		rows = self._Sphinx()
		table = self._Table(rows, DuplicateFormat.Expanded)

		self.assertEqual({}, table._duplicateOf)
		self.assertEqual(["sphinx", "docutils"], self._Lines(table, rows[0]))

	@testcase("Collapsed duplicate of a row")
	def Collapsed(self) -> None:
		"""
		A dependency the table lists in a row of its own is a duplicate of that row, even if the row is further down.

		Renders the tree of 'autodoc', whose 'sphinx' is a row below it, and checks the marker follows 'sphinx' and the
		folded 'docutils' is still there, inside a FoldedDependencies node.
		"""
		rows = self._Sphinx()
		table = self._Table(rows)

		self.assertIs(rows[1], table._duplicateOf[rows[0].Dependencies[0]])
		self.assertEqual(
			["sphinx", "… same 1 dependency as listed at sphinx", "docutils"],
			self._Lines(table, rows[0])
		)
		bulletList = table._CreateBulletList(list(rows[0].Dependencies))
		self.assertEqual(1, len(list(bulletList.findall(FoldedDependencies))))

	@testcase("Referenced duplicate of a row")
	def Reference(self) -> None:
		"""
		A referenced duplicate gets the marker alone; its dependencies aren't rendered.

		Renders the tree of 'autodoc' with 'Reference' and checks 'docutils' is missing and nothing is folded.
		"""
		rows = self._Sphinx()
		table = self._Table(rows, DuplicateFormat.Reference)

		self.assertEqual(["sphinx", "… same 1 dependency as listed at sphinx"], self._Lines(table, rows[0]))
		bulletList = table._CreateBulletList(list(rows[0].Dependencies))
		self.assertEqual(0, len(list(bulletList.findall(FoldedDependencies))))

	@testcase("Shared dependency of two trees")
	def Shared(self) -> None:
		"""
		A package two trees share is shown at its first line; the second line links to it.

		Builds rows 'a -> x -> pydantic -> core' and 'b -> y -> pydantic -> core', renders both trees, and checks the
		first 'pydantic' is shown, the second links to it, and the link's target is the first line's ID.
		"""
		first =  _Resolved("pydantic", ResolutionStatus.Resolved, _Resolved("core", ResolutionStatus.Resolved))
		second = _Resolved("pydantic", ResolutionStatus.Resolved, _Resolved("core", ResolutionStatus.Resolved))
		rows = (
			_Resolved("a", ResolutionStatus.Resolved, _Resolved("x", ResolutionStatus.Resolved, first)),
			_Resolved("b", ResolutionStatus.Resolved, _Resolved("y", ResolutionStatus.Resolved, second))
		)
		table = self._Table(rows, DuplicateFormat.Reference)

		self.assertEqual({second: first}, table._duplicateOf)
		self.assertEqual(["x", "pydantic", "core"], self._Lines(table, rows[0]))
		self.assertEqual(["y", "pydantic", "… same 1 dependency as listed at pydantic"], self._Lines(table, rows[1]))

		[(reference, original)] = table._pendingReferences
		self.assertIs(first, original)
		self.assertEqual("dependency-documentation-pydantic", table._anchors[first])
		self.assertIn(table._anchors[first], table.state.document.ids)

	@testcase("Readable anchors")
	def Anchors(self) -> None:
		"""
		An original's list item gets an ID naming the entrypoint, the package and its extras; a second one a number.

		Sets the anchors of 'pyTooling[yaml]' and of two 'requests' and checks the IDs, that they are on the items and
		registered with the document.
		"""
		table = _TreeTable()
		items = [nodes.list_item() for _ in range(3)]
		lines = [_Resolved(name, ResolutionStatus.Resolved) for name in ("pyTooling[yaml]", "requests", "requests")]

		for item, line in zip(items, lines):
			table._SetAnchor(item, line)

		self.assertEqual(
			["dependency-documentation-pytooling-yaml", "dependency-documentation-requests",
			 "dependency-documentation-requests-2"],
			[table._anchors[line] for line in lines]
		)
		for item, line in zip(items, lines):
			self.assertEqual([table._anchors[line]], item["ids"])
			self.assertIs(item, table.state.document.ids[table._anchors[line]])

	@testcase("Subset of the extras")
	def Subset(self) -> None:
		"""
		With 'Subset', a line requiring the original's extras or fewer is a duplicate; one requiring more is not.

		Builds the row 'pyTooling[dependencies]' and the tree 'reports -> pyTooling, pyTooling[yaml]', and checks plain
		'pyTooling' is a duplicate of the row, 'pyTooling[yaml]' is not.
		"""
		resolved = ResolutionStatus.Resolved
		plain =    _Resolved("pyTooling", resolved, _Resolved("colorama", resolved))
		yaml =     _Resolved("pyTooling[yaml]", resolved, _Resolved("ruamel.yaml", resolved))
		row =      _Resolved("pyTooling[dependencies]", resolved, _Resolved("aiohttp", resolved))
		table =    self._Table((_Resolved("reports", resolved, plain, yaml), row))

		self.assertEqual({plain: row}, table._duplicateOf)

	@testcase("Exact extras")
	def Exact(self) -> None:
		"""
		With 'Exact', a line is a duplicate only with the original's extras.

		Builds the row 'pyTooling[dependencies]' and the tree 'reports -> pyTooling, pyTooling[dependencies]', and checks
		only the line with the same extra is a duplicate.
		"""
		resolved = ResolutionStatus.Resolved
		plain =    _Resolved("pyTooling", resolved, _Resolved("colorama", resolved))
		same =     _Resolved("pyTooling[dependencies]", resolved, _Resolved("aiohttp", resolved))
		row =      _Resolved("pyTooling[dependencies]", resolved, _Resolved("aiohttp", resolved))
		table =    self._Table((_Resolved("reports", resolved, plain, same), row), duplicateMatch=DuplicateMatch.Exact)

		self.assertEqual({same: row}, table._duplicateOf)

	@testcase("Other release")
	def OtherRelease(self) -> None:
		"""
		A line of another release is no duplicate, unless duplicates are matched by name.

		Builds the row 'sphinx' and the tree 'autodoc -> sphinx' of another release, and checks it is a duplicate with
		'Name' only.
		"""
		resolved = ResolutionStatus.Resolved
		older =    _Resolved("sphinx", resolved, _Resolved("docutils", resolved), release="8.2")
		rows = (
			_Resolved("autodoc", resolved, older),
			_Resolved("sphinx", resolved, _Resolved("docutils", resolved), release="9.1")
		)

		self.assertEqual({}, self._Table(rows)._duplicateOf)
		self.assertEqual({older: rows[1]}, self._Table(rows, duplicateMatch=DuplicateMatch.Name)._duplicateOf)

	@testcase("Original cut off by the depth limit")
	def Limited(self) -> None:
		"""
		A line whose dependencies the depth limit cut off is no original; the next full line is.

		Builds 'a -> x -> pydantic (limit reached)', 'b -> pydantic -> core' and 'c -> pydantic -> core', and checks the
		line below 'b' is the original of the one below 'c', not the cut-off line below 'a'.
		"""
		cut =    _Resolved("pydantic", ResolutionStatus.Resolved, _Resolved("core", ResolutionStatus.LimitReached))
		full =   _Resolved("pydantic", ResolutionStatus.Resolved, _Resolved("core", ResolutionStatus.Resolved))
		second = _Resolved("pydantic", ResolutionStatus.Resolved, _Resolved("core", ResolutionStatus.Resolved))
		rows = (
			_Resolved("a", ResolutionStatus.Resolved, _Resolved("x", ResolutionStatus.Resolved, cut)),
			_Resolved("b", ResolutionStatus.Resolved, full),
			_Resolved("c", ResolutionStatus.Resolved, second)
		)

		self.assertEqual({second: full}, self._Table(rows)._duplicateOf)

	@testcase("Without dependencies")
	def Leaf(self) -> None:
		"""
		A line without dependencies is never a duplicate: there is nothing to fold.

		Builds the row 'docutils' and the tree 'sphinx -> docutils', and checks no duplicate is found.
		"""
		rows = (
			_Resolved("sphinx", ResolutionStatus.Resolved, _Resolved("docutils", ResolutionStatus.Resolved)),
			_Resolved("docutils", ResolutionStatus.Resolved)
		)

		self.assertEqual({}, self._Table(rows)._duplicateOf)

	@testcase("Output formats without folding")
	def NoFolding(self) -> None:
		"""
		LaTeX, text, manual pages and Texinfo get the marker alone, its link as text.

		Renders the tree of 'autodoc' collapsed into a document, runs ReplaceFoldedDependencies, and checks nothing is
		folded, 'docutils' is gone, and the marker holds no reference.
		"""
		rows = self._Sphinx()
		table = self._Table(rows)
		document = table.state.document
		document += table._CreateBulletList(list(rows[0].Dependencies))

		ReplaceFoldedDependencies(document).run()

		self.assertEqual(0, len(list(document.findall(FoldedDependencies))))
		self.assertEqual(0, len(list(document.findall(nodes.reference))))
		self.assertEqual(
			["sphinx", "… same 1 dependency as listed at sphinx"],
			[node.astext() for node in document.findall(nodes.paragraph)]
		)
		self.assertEqual(("latex", "text", "man", "texinfo"), ReplaceFoldedDependencies.formats)


@testsuite("Extras")
class Extras(Testcase):
	"""A requirement's extras are shown behind the package's name, and several statements of a package merge them."""

	@testcase("No extras")
	def None_(self) -> None:
		"""
		A requirement without extras adds nothing to the name.

		Checks the text of 'pyTooling >= 10.1' is empty.
		"""
		self.assertEqual("", DependencyTable._ExtrasText(Requirement("pyTooling >= 10.1")))

	@testcase("Sorted extras")
	def Sorted(self) -> None:
		"""
		Several extras are shown sorted, in one pair of brackets.

		Checks the text of 'pyTooling[yaml,packaging,console]'.
		"""
		requirement = Requirement("pyTooling[yaml,packaging,console]")

		self.assertEqual("[console,packaging,yaml]", DependencyTable._ExtrasText(requirement))

	@testcase("Later statement keeps earlier extras")
	def Merge(self) -> None:
		"""
		A later statement of a package wins, with the extras of the earlier one added; the given requirements stay as
		they are.

		Merges 'pyTooling[yaml] >= 9.0' and 'pyTooling >= 10.1', and checks the result and both inputs.
		"""
		earlier = Requirement("pyTooling[yaml] >= 9.0")
		later =   Requirement("pyTooling >= 10.1")

		merged = _MergeRequirements([earlier, later])

		self.assertEqual("pyTooling[yaml]>=10.1", str(merged["pytooling"]))
		self.assertEqual(set(), later.extras)
		self.assertEqual("pyTooling[yaml]>=9.0", str(earlier))

	@testcase("Later statement with all extras")
	def Merge_Contained(self) -> None:
		"""
		A later statement naming the earlier extras already is taken as it is.

		Merges 'pyTooling[yaml]' and 'pyTooling[dependencies,yaml]', and checks the second statement is the result.
		"""
		later = Requirement("pyTooling[dependencies,yaml]")

		self.assertIs(later, _MergeRequirements([Requirement("pyTooling[yaml]"), later])["pytooling"])

	@testcase("Extras across requirements files")
	def Files(self) -> None:
		"""
		A file entrypoint of several files merges the extras of a package stated in two of them.

		Writes 'pyTooling[yaml]' into the first file and 'pyTooling ~= 10.1' into the second, reads both, and checks the
		merged requirement.
		"""
		with TemporaryDirectory() as directory:
			root = Path(directory).resolve()
			(root / "first.txt").write_text("pyTooling[yaml] >= 9.0\n", encoding="utf-8")
			(root / "second.txt").write_text("pyTooling ~= 10.1\n", encoding="utf-8")

			entrypoints = readEntrypoints({"both": {"files": ["first.txt", "second.txt"]}}, root, root)

		self.assertEqual("pyTooling[yaml]~=10.1", str(entrypoints["both"].Requirements["pytooling"]))


def _licenseWarning(name: str) -> UnknownLicenseWarning:
	warning = UnknownLicenseWarning(
		f"License of '{name}' 1.0 couldn't be resolved.",
		projectName=name,
		version=SemanticVersion(1, 0)
	)
	warning.add_note("license: BSD")

	return warning


def _releaseWithFinding(
	finding:       Nullable[str],
	justification: Nullable[str] = None,
	expression:    str = "BSD-3-Clause"
) -> SimpleNamespace:
	"""
	Return a stand-in for a release whose license resolved, with a finding or without.

	:param finding:       The finding, or ``None``.
	:param justification: Optional, the justification of a license stated by hand, or ``None``.
	:param expression:    Optional, the SPDX license expression of the release. Default: ``BSD-3-Clause``.
	:returns:             The stand-in, answering what the License column reads.
	"""
	licenseExpression = LicenseExpression.Parse(expression)

	return SimpleNamespace(
		LicenseExpression=licenseExpression,
		Licenses=tuple(node for node in licenseExpression.IterateExpression() if isinstance(node, BaseLicense)),
		LicenseURL="https://github.com/tartley/colorama/blob/master/LICENSE.txt",
		LicenseJustification=justification,
		Finding=finding
	)


def _projectWithRepository(justification: Nullable[str], documentationURL: Nullable[str] = None) -> SimpleNamespace:
	"""
	Return a stand-in for a project whose repository is known, stated by hand or published.

	:param justification:    The justification of a repository stated by hand, or ``None``.
	:param documentationURL: Optional, the URL of the documentation, or ``None``.
	:returns:                The stand-in, answering what the Package column reads.
	"""
	return SimpleNamespace(
		Name="colorama",
		DocumentationURL=documentationURL,
		RepositoryURL="https://github.com/tartley/colorama",
		RepositoryJustification=justification,
		URL="https://pypi.org/project/colorama/"
	)


def _htmlTranslator() -> SimpleNamespace:
	"""
	Return a stand-in for an HTML translator, which writes a text node as escaped text.

	:returns: The stand-in, collecting what is written in ``body``.
	"""
	translator = SimpleNamespace(
		body=[],
		document=new_document("<test>"),
		encode=html_escape,
		starttag=lambda node, tag, suffix, **attributes: (
			f"<{tag} " + " ".join(f'{name.lower()}="{value}"' for name, value in attributes.items()) + ">"
		),
		dispatch_departure=lambda node: None
	)
	translator.dispatch_visit = lambda node: translator.body.append(html_escape(node.astext()))

	return translator


@testsuite("License terms")
class LicenseTerms(Testcase):
	"""A release under several licenses gets one line per license it is under together with the others."""

	@testcase("One line per operand of AND")
	def Lines(self) -> None:
		"""
		An expression combining licenses by AND gets one line per operand, separated by line breaks in the link.

		Renders the License column of a release under setuptools' expression and checks the link's text and line
		breaks: four lines, the choice (OR) on one line, the license repeated by the choice named on its own line too.
		"""
		entry = DependencyTable._LicenseEntry(
			_releaseWithFinding(None, None, "MIT AND Apache-2.0 AND (Apache-2.0 OR BSD-2-Clause) AND LGPL-3.0-only"),
			"setuptools",
			None
		)

		reference = entry[0][0]
		self.assertIsInstance(reference, nodes.reference)
		self.assertEqual(3, len(list(reference.findall(LineBreak))))
		self.assertEqual(
			[
				"MIT License",
				"Apache License 2.0",
				"Apache License 2.0 or BSD 2-Clause Simplified License",
				"GNU Lesser General Public License v3.0 only"
			],
			[child.astext() for child in reference.children if isinstance(child, nodes.Text)]
		)

	@testcase("A single license, no line break")
	def Single(self) -> None:
		"""A release under one license gets its name alone, without a line break."""
		entry = DependencyTable._LicenseEntry(_releaseWithFinding(None), "colorama", None)

		self.assertEqual(0, len(list(entry.findall(LineBreak))))
		self.assertEqual("BSD 3-Clause Revised License", entry.astext())

	@testcase("A choice of licenses")
	def Choice(self) -> None:
		"""A choice (OR) is one term, its licenses joined by 'or'."""
		terms = DependencyTable._LicenseTerms(_releaseWithFinding(None, None, "Apache-2.0 OR BSD-2-Clause OR MIT"))

		self.assertEqual(["Apache License 2.0 or BSD 2-Clause Simplified License or MIT License"], terms)

	@testcase("A license with an exception")
	def Exception(self) -> None:
		"""A license with an exception (WITH) is named with the exception's identifier."""
		terms = DependencyTable._LicenseTerms(_releaseWithFinding(None, None, "Apache-2.0 WITH LLVM-exception AND MIT"))

		self.assertEqual(["Apache License 2.0 with LLVM-exception", "MIT License"], terms)

	@testcase("A combination inside a choice")
	def Nested(self) -> None:
		"""A combination (AND) inside a choice is one term, the combination in parentheses."""
		terms = DependencyTable._LicenseTerms(_releaseWithFinding(None, None, "(MIT AND BSD-3-Clause) OR Apache-2.0"))

		self.assertEqual(["(MIT License and BSD 3-Clause Revised License) or Apache License 2.0"], terms)

	@testcase("A repeated license, named once")
	def Repeated(self) -> None:
		"""A license the expression combines with itself is one term."""
		terms = DependencyTable._LicenseTerms(_releaseWithFinding(None, None, "MIT AND MIT"))

		self.assertEqual(["MIT License"], terms)


@testsuite("License findings")
class LicenseFindings(Testcase):
	"""A caveat on a license is a warning sign in HTML and a footnote in the formats without a hover."""

	@testcase("Warning sign after the license")
	def Sign(self) -> None:
		"""
		A release with a finding gets a LicenseFinding after the linked license name.

		Renders the License column of a release with a finding and checks the paragraph: the link, a space, the sign
		holding the finding.
		"""
		entry = DependencyTable._LicenseEntry(
			_releaseWithFinding("LICENSE.txt rewords the third clause."), "colorama", None
		)

		paragraph = entry[0]
		self.assertIsInstance(paragraph[0], nodes.reference)
		self.assertIsInstance(paragraph[2], LicenseFinding)
		self.assertEqual("\u26a0", paragraph[2][0].astext())
		self.assertEqual("LICENSE.txt rewords the third clause.", paragraph[2][1].astext())

	@testcase("No finding, no sign")
	def NoFinding(self) -> None:
		"""
		A release without a finding gets the license alone.

		Renders the License column of a release without a finding and checks no LicenseFinding is in it.
		"""
		entry = DependencyTable._LicenseEntry(_releaseWithFinding(None), "colorama", None)

		self.assertEqual(0, len(list(entry.findall(LicenseFinding))))
		self.assertEqual("BSD 3-Clause Revised License", entry.astext())

	@testcase("HTML: a box on hover")
	def HTML(self) -> None:
		"""
		HTML writes the sign in a focusable span, followed by the box: a title bar with the sign and the label, then the
		escaped finding as a paragraph.

		Writes a finding with the visit and depart functions into a stand-in translator and checks the markup.
		"""
		finding =    DependencyTable._CreateNote(LicenseFinding, "\u26a0", "Clause 3 says &lt;those&gt;.", "colorama", None)
		translator = _htmlTranslator()

		with self.assertRaises(nodes.SkipChildren):
			visit_LicenseFinding(translator, finding)
		depart_LicenseFinding(translator, finding)

		self.assertEqual(
			'<span class="pytooling-finding" tabindex="0" role="note" aria-label="Finding">\u26a0'
			'<span class="pytooling-finding-box" role="tooltip"><span class="pytooling-note-title">'
			'<span class="pytooling-note-sign" aria-hidden="true">\u26a0</span>Finding</span>'
			'<span class="pytooling-note-paragraph">Clause 3 says &lt;those&gt;.</span></span></span>',
			"".join(translator.body)
		)

	@testcase("Footnotes of an assembled LaTeX document")
	def AssembledDocument(self) -> None:
		"""
		In a tree assembling several documents, a finding is numbered within the document it was written in.

		Builds a tree of two documents, 'index' with a footnote numbered 1 and 'usage' holding a table with a finding,
		runs ReplaceOverrideNotes, and checks the footnote is 'usage''s number 1.
		"""
		document =              new_document("<test>")
		document.settings.env = SimpleNamespace(docname="index")
		document += nodes.footnote("", nodes.label(text="1"), nodes.paragraph(text="The page's footnote."), docname="index")
		document += (usage := addnodes.start_of_file(docname="usage"))
		usage += nodes.table("", nodes.tgroup("", nodes.tbody("", nodes.row("", nodes.entry(
			"", DependencyTable._LicenseEntry(_releaseWithFinding("A finding."), "colorama", None)[0]
		)))))

		ReplaceOverrideNotes(document).run()

		reference = next(iter(document.findall(nodes.footnote_reference)))
		self.assertEqual("1", reference.astext())
		self.assertEqual("usage", reference["docname"])
		self.assertEqual(["index", "usage"], [footnote["docname"] for footnote in document.findall(nodes.footnote)])

	@testcase("Footnotes in the formats without a hover")
	def Footnotes(self) -> None:
		"""
		LaTeX, text, manual pages and Texinfo get a footnote reference in place of each sign, the footnotes after the
		table, numbered on from the document's footnotes.

		Builds a table of two rows with a finding each after a footnote numbered 1, runs ReplaceOverrideNotes, and
		checks references, footnotes, numbers, labels and links.
		"""
		document =              new_document("<test>")
		document.settings.env = SimpleNamespace(docname="index")
		document += nodes.footnote("", nodes.label(text="1"), nodes.paragraph(text="The page's footnote."), docname="index")

		tableBody = nodes.tbody()
		for finding in ("First finding.", "Second finding."):
			tableBody += nodes.row("", nodes.entry("", DependencyTable._LicenseEntry(
				_releaseWithFinding(finding), "colorama", None
			)[0]))
		document += nodes.table("", nodes.tgroup("", tableBody))
		document += nodes.paragraph(text="After the table.")

		ReplaceOverrideNotes(document).run()

		references = list(document.findall(nodes.footnote_reference))
		footnotes =  [node for node in document.children if isinstance(node, nodes.footnote)][1:]

		self.assertEqual(0, len(list(document.findall(LicenseFinding))))
		self.assertEqual(["2", "3"], [reference.astext() for reference in references])
		self.assertEqual(["2", "3"], [footnote[0].astext() for footnote in footnotes])
		self.assertEqual(
			["Finding: First finding.", "Finding: Second finding."], [footnote[1].astext() for footnote in footnotes]
		)
		self.assertEqual(["Finding:", "Finding:"], [footnote[1][0].astext() for footnote in footnotes])
		self.assertEqual([nodes.strong, nodes.strong], [type(footnote[1][0]) for footnote in footnotes])
		self.assertEqual([footnote["ids"][0] for footnote in footnotes], [reference["refid"] for reference in references])
		self.assertEqual(
			[[reference["ids"][0]] for reference in references], [footnote["backrefs"] for footnote in footnotes]
		)
		self.assertEqual(["index", "index"], [footnote["docname"] for footnote in footnotes])
		self.assertEqual(
			[nodes.footnote, nodes.table, nodes.footnote, nodes.footnote, nodes.paragraph],
			[type(node) for node in document.children]
		)
		self.assertEqual(("latex", "text", "man", "texinfo"), ReplaceOverrideNotes.formats)


@testsuite("Override justifications")
class OverrideJustifications(Testcase):
	"""A license or repository link stated by hand is marked by a pencil in HTML and a footnote without a hover."""

	@testcase("Pencil after the license")
	def License(self) -> None:
		"""
		A release whose license is stated by hand gets an OverrideJustification after the linked license name.

		Renders the License column of a release with a justification and checks the paragraph: the link, a space, the
		pencil holding the justification.
		"""
		entry = DependencyTable._LicenseEntry(
			_releaseWithFinding(None, "Only the classifier 'BSD License'."), "colorama", None
		)

		paragraph = entry[0]
		self.assertEqual(3, len(paragraph))
		self.assertIsInstance(paragraph[0], nodes.reference)
		self.assertEqual(" ", paragraph[1].astext())
		self.assertIsInstance(paragraph[2], OverrideJustification)
		self.assertEqual("\u270e", paragraph[2][0].astext())
		self.assertEqual("Only the classifier 'BSD License'.", paragraph[2][1].astext())

	@testcase("Pencil, then warning sign")
	def LicenseAndFinding(self) -> None:
		"""
		A license stated by hand with a finding gets both signs, the pencil first.

		Renders the License column of a release with a justification and a finding and checks the order of the paragraph's
		children.
		"""
		entry = DependencyTable._LicenseEntry(
			_releaseWithFinding("A finding.", "A justification."), "colorama", None
		)

		paragraph = entry[0]
		self.assertEqual(5, len(paragraph))
		self.assertIsInstance(paragraph[2], OverrideJustification)
		self.assertIsInstance(paragraph[4], LicenseFinding)
		self.assertEqual("A justification.", paragraph[2][1].astext())
		self.assertEqual("A finding.", paragraph[4][1].astext())

	@testcase("No justification, no pencil")
	def NoLicenseJustification(self) -> None:
		"""
		A release whose license isn't stated by hand gets the license alone.

		Renders the License column of a release without a justification and checks no OverrideJustification is in it.
		"""
		entry = DependencyTable._LicenseEntry(_releaseWithFinding(None, None), "colorama", None)

		self.assertEqual(0, len(list(entry.findall(OverrideJustification))))
		self.assertEqual("BSD 3-Clause Revised License", entry.astext())

	@testcase("Pencil after the name linked to the repository")
	def Repository(self) -> None:
		"""
		A name linked to a repository stated by hand gets an OverrideJustification after the name and its extras.

		Renders the Package column of a project without documentation, whose repository has a justification, and checks
		the paragraph: the link to the repository, the extras, a space, the pencil holding the justification.
		"""
		project = _projectWithRepository("PyPI names the homepage only.")
		entry =   DependencyTable._PackageEntry(Requirement("colorama[test]"), project, None, None)

		paragraph = entry[0]
		self.assertEqual(4, len(paragraph))
		self.assertIsInstance(paragraph[0], nodes.reference)
		self.assertEqual("https://github.com/tartley/colorama", paragraph[0]["refuri"])
		self.assertEqual("[test]", paragraph[1].astext())
		self.assertEqual(" ", paragraph[2].astext())
		self.assertIsInstance(paragraph[3], OverrideJustification)
		self.assertEqual("\u270e", paragraph[3][0].astext())
		self.assertEqual("PyPI names the homepage only.", paragraph[3][1].astext())

	@testcase("Links of the selected release")
	def SelectedRelease(self) -> None:
		"""
		A name is linked to the page the selected release states, as the details of a newer release aren't loaded.

		Renders the Package column of a project without links, whose selected release has a repository stated by hand and a
		documentation, or the repository only. Checks the links and the pencil, and the link to the package index for a
		requirement without a selected release.
		"""
		repository = "https://github.com/tartley/colorama"
		project =    SimpleNamespace(
			Name="colorama", DocumentationURL=None, RepositoryURL=None, RepositoryJustification=None,
			URL="https://pypi.org/project/colorama/"
		)
		for documentation, url, notes in ((f"{repository}#readme", f"{repository}#readme", 0), (None, repository, 1)):
			with self.subTest(documentation=documentation):
				release = _projectWithRepository("PyPI names the homepage only.", documentation)
				entry =   DependencyTable._PackageEntry(Requirement("colorama"), project, release, None)

				self.assertEqual(url, entry[0][0]["refuri"])
				self.assertEqual(notes, len(list(entry.findall(OverrideJustification))))

		entry = DependencyTable._PackageEntry(Requirement("colorama"), project, None, None)
		self.assertEqual("https://pypi.org/project/colorama/", entry[0][0]["refuri"])

	@testcase("No pencil after a name linked to the documentation")
	def RepositoryNotLinked(self) -> None:
		"""
		A name linked to the documentation doesn't show the repository, so the repository's justification isn't shown.

		Renders the Package column of a project with documentation, whose repository has a justification, and checks no
		OverrideJustification is in it.
		"""
		project = _projectWithRepository("PyPI names the homepage only.", "https://github.com/tartley/colorama#readme")
		entry =   DependencyTable._PackageEntry(Requirement("colorama"), project, None, None)

		self.assertEqual("https://github.com/tartley/colorama#readme", entry[0][0]["refuri"])
		self.assertEqual(0, len(list(entry.findall(OverrideJustification))))

	@testcase("No justification, no pencil after the name")
	def NoRepositoryJustification(self) -> None:
		"""
		A name linked to a published repository gets the name alone; so does a package the index doesn't know.

		Renders the Package column of a project whose repository has no justification, and of an unknown project, and
		checks no OverrideJustification is in either.
		"""
		published = DependencyTable._PackageEntry(Requirement("colorama"), _projectWithRepository(None), None, None)
		unknown =   DependencyTable._PackageEntry(Requirement("colorama"), None, None, None)

		self.assertEqual(0, len(list(published.findall(OverrideJustification))))
		self.assertEqual(0, len(list(unknown.findall(OverrideJustification))))
		self.assertEqual("colorama", published.astext())
		self.assertEqual("colorama", unknown.astext())

	@testcase("HTML: a box on hover")
	def HTML(self) -> None:
		"""
		HTML writes the pencil in a focusable span, followed by the box: a title bar with the pencil and the label, then
		the escaped justification as paragraphs.

		Writes a justification of two paragraphs with the visit and depart functions into a stand-in translator and checks
		the markup.
		"""
		justification = DependencyTable._CreateNote(
			OverrideJustification, "\u270e", "Only the classifier &lt;BSD License&gt;.\n\nNo license file.", "colorama", None
		)
		translator =    _htmlTranslator()

		with self.assertRaises(nodes.SkipChildren):
			visit_OverrideJustification(translator, justification)
		depart_OverrideJustification(translator, justification)

		self.assertEqual(
			'<span class="pytooling-justification" tabindex="0" role="note" aria-label="Stated by hand">\u270e'
			'<span class="pytooling-justification-box" role="tooltip"><span class="pytooling-note-title">'
			'<span class="pytooling-note-sign" aria-hidden="true">\u270e</span>Stated by hand</span>'
			'<span class="pytooling-note-paragraph">Only the classifier &lt;BSD License&gt;.</span>'
			'<span class="pytooling-note-paragraph">No license file.</span></span></span>',
			"".join(translator.body)
		)

	@testcase("Footnotes of both kinds")
	def Footnotes(self) -> None:
		"""
		Without a hover, a license's justification and finding share one footnote, each opening with its label; a
		repository's justification gets its own.

		Builds a table of one row whose license has a justification and a finding, and a row whose name links to a
		repository stated by hand, runs ReplaceOverrideNotes, and checks the license cell, references, numbers and
		footnote texts.
		"""
		document =              new_document("<test>")
		document.settings.env = SimpleNamespace(docname="index")

		tableBody = nodes.tbody()
		tableBody += nodes.row("", nodes.entry("", DependencyTable._LicenseEntry(
			_releaseWithFinding("A finding.", "A justification."), "colorama", None
		)[0]))
		tableBody += nodes.row("", nodes.entry("", DependencyTable._PackageEntry(
			Requirement("colorama"), _projectWithRepository("PyPI names the homepage only."), None, None
		)[0]))
		document += nodes.table("", nodes.tgroup("", tableBody))

		ReplaceOverrideNotes(document).run()

		licenseParagraph = tableBody[0][0][0]
		references =       list(document.findall(nodes.footnote_reference))
		footnotes =        [node for node in document.children if isinstance(node, nodes.footnote)]

		self.assertEqual(0, len(list(document.findall(OverrideJustification))))
		self.assertEqual(0, len(list(document.findall(LicenseFinding))))
		self.assertEqual(3, len(licenseParagraph))
		self.assertEqual(" ", licenseParagraph[1].astext())
		self.assertIsInstance(licenseParagraph[2], nodes.footnote_reference)
		self.assertEqual(["1", "2"], [reference.astext() for reference in references])
		self.assertEqual(["1", "2"], [footnote[0].astext() for footnote in footnotes])
		self.assertEqual(
			["Stated by hand: A justification.", "Finding: A finding."],
			[paragraph.astext() for paragraph in footnotes[0][1:]]
		)
		self.assertEqual(
			["Stated by hand: PyPI names the homepage only."],
			[paragraph.astext() for paragraph in footnotes[1][1:]]
		)
		self.assertEqual([footnote["ids"][0] for footnote in footnotes], [reference["refid"] for reference in references])


def _note(text: str) -> OverrideJustification:
	"""
	Create a justification of package ``colorama`` from a text.

	:param text: The justification's Markdown.
	:returns:    The note.
	"""
	return DependencyTable._CreateNote(OverrideJustification, "\u270e", text, "colorama", None)


@testsuite("Note texts")
class NoteTexts(Testcase):
	"""A note's text is Markdown of a subset: paragraphs, bullet lists, inline code, emphasis, strong emphasis, links."""

	@testcase("Plain text")
	def PlainText(self) -> None:
		"""
		A text without Markdown is one paragraph holding the text, without a warning.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("Only the classifier 'BSD License', which names three licenses.")

		self.assertEqual(2, len(note))
		self.assertEqual("\u270e", note[0].astext())
		self.assertIsInstance(note[1], nodes.paragraph)
		self.assertEqual("Only the classifier 'BSD License', which names three licenses.", note[1].astext())

	@testcase("Paragraphs")
	def Paragraphs(self) -> None:
		"""
		A line break in a paragraph is a space; an empty line starts the next paragraph.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("The index publishes\nonly the classifier.\n\nLICENSE.txt carries three clauses.")

		self.assertEqual(3, len(note))
		self.assertIsInstance(note[1], nodes.paragraph)
		self.assertIsInstance(note[2], nodes.paragraph)
		self.assertEqual("The index publishes only the classifier.", note[1].astext())
		self.assertEqual("LICENSE.txt carries three clauses.", note[2].astext())

	@testcase("Inline markup")
	def InlineMarkup(self) -> None:
		"""
		Inline code, emphasis, strong emphasis and links become a literal, emphasis, strong and a reference.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("`BSD-3-Clause`, *ambiguous*, **reworded**, [SPDX](https://spdx.org/licenses/).")

		paragraph = note[1]
		self.assertIsInstance(paragraph[0], nodes.literal)
		self.assertEqual("BSD-3-Clause", paragraph[0].astext())
		self.assertIsInstance(paragraph[2], nodes.emphasis)
		self.assertEqual("ambiguous", paragraph[2].astext())
		self.assertIsInstance(paragraph[4], nodes.strong)
		self.assertEqual("reworded", paragraph[4].astext())
		self.assertIsInstance(paragraph[6], nodes.reference)
		self.assertEqual("SPDX", paragraph[6].astext())
		self.assertEqual("https://spdx.org/licenses/", paragraph[6]["refuri"])
		self.assertEqual("BSD-3-Clause, ambiguous, reworded, SPDX.", paragraph.astext())

	@testcase("Bullet lists")
	def BulletLists(self) -> None:
		"""
		A bullet list follows a paragraph; an item holds a paragraph, and a nested bullet list.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("The wheel vendors:\n\n- `packaging`\n- `zipp`, *MIT*\n  - `more`")

		self.assertEqual(3, len(note))
		self.assertIsInstance(note[2], nodes.bullet_list)

		items = note[2].children
		self.assertEqual(2, len(items))
		for item in items:
			self.assertIsInstance(item, nodes.list_item)
			self.assertIsInstance(item[0], nodes.paragraph)

		self.assertEqual(["packaging", "zipp, MIT"], [item[0].astext() for item in items])
		self.assertIsInstance(items[0][0][0], nodes.literal)
		self.assertIsInstance(items[1][1], nodes.bullet_list)
		self.assertEqual("more", items[1][1][0].astext())

	@testcase("Ordered lists")
	def OrderedLists(self) -> None:
		"""
		An ordered list is an enumerated list; one not starting at 1 keeps its start, and its items hold paragraphs.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("Conditions:\n\n1. `first`\n2. second\n\n3) third")

		self.assertEqual(4, len(note))
		self.assertIsInstance(note[2], nodes.enumerated_list)
		self.assertIsInstance(note[3], nodes.enumerated_list)
		self.assertNotIn("start", note[2])
		self.assertEqual(3, note[3]["start"])
		self.assertEqual(")", note[3]["suffix"])
		self.assertEqual(["first", "second"], [item[0].astext() for item in note[2].children])
		self.assertIsInstance(note[2][0][0][0], nodes.literal)

	@testcase("Block quotes")
	def BlockQuotes(self) -> None:
		"""
		A block quote holds paragraphs and lists, e.g. a cited license clause.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("The third clause reads:\n\n> Neither the name nor\n> the names of its contributors.\n>\n> - item")

		self.assertEqual(3, len(note))
		quote = note[2]
		self.assertIsInstance(quote, nodes.block_quote)
		self.assertIsInstance(quote[0], nodes.paragraph)
		self.assertEqual("Neither the name nor the names of its contributors.", quote[0].astext())
		self.assertIsInstance(quote[1], nodes.bullet_list)

	@testcase("Hard line breaks")
	def HardLineBreaks(self) -> None:
		"""
		A backslash at the end of a line breaks the line within the paragraph.
		"""
		with self.assertNoLogs(MARKDOWN_LOGGER_NAME):
			note = _note("first line\\\nsecond line")

		self.assertEqual(2, len(note))
		paragraph = note[1]
		self.assertEqual(1, len(list(paragraph.findall(LineBreak))))
		self.assertEqual(
			["first line", "second line"], [child.astext() for child in paragraph.children if isinstance(child, nodes.Text)]
		)

	@testcase("Block constructs outside the subset")
	def RejectedBlocks(self) -> None:
		"""
		Each block construct outside the subset is warned about and kept as its Markdown lines.

		Converts a heading, a table, a code block, raw HTML and a horizontal rule, and
		checks the warnings - naming the package, the note and the Markdown line - and the paragraphs.
		"""
		text = dedent("""\
			# Heading

			| a | b |
			|---|---|
			| 1 | 2 |

			```
			code
			```

			<div>raw</div>

			---
		""")
		with self.assertLogs(MARKDOWN_LOGGER_NAME, "WARNING") as logs:
			note = _note(text)

		self.assertEqual(
			[
				"Package 'colorama', note 'Stated by hand', Markdown line 1: heading not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 3: table not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 7: code block not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 11: raw HTML not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 13: horizontal rule not supported; kept as plain "
				"text.",
			],
			[record.getMessage() for record in logs.records]
		)
		for paragraph in note.children[1:]:
			self.assertIsInstance(paragraph, nodes.paragraph)
			self.assertIsInstance(paragraph[0], nodes.Text)

		self.assertEqual(
			[
				"# Heading", "| a | b |\n|---|---|\n| 1 | 2 |", "```\ncode\n```", "<div>raw</div>", "---"
			],
			[paragraph.astext() for paragraph in note.children[1:]]
		)

	@testcase("Inline constructs outside the subset")
	def RejectedInlines(self) -> None:
		"""
		Each inline construct outside the subset is warned about and kept as its text.

		Converts an image, raw HTML and strikethrough, and checks the warnings and the text: the image's alternative
		text, the HTML as written, the struck-through text.
		"""
		with self.assertLogs(MARKDOWN_LOGGER_NAME, "WARNING") as logs:
			note = _note("A ![logo](logo.png) and <b>bold</b>\nnext ~~old~~ text.")

		self.assertEqual(
			[
				"Package 'colorama', note 'Stated by hand', Markdown line 1: image not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 1: raw HTML not supported; kept as plain text.",
				"Package 'colorama', note 'Stated by hand', Markdown line 2: strikethrough not supported; kept as plain "
				"text.",
			],
			[record.getMessage() for record in logs.records]
		)
		self.assertEqual(2, len(note))
		self.assertEqual("A logo and <b>bold</b> next old text.", note[1].astext())
		self.assertEqual(0, len(list(note.findall(nodes.image))))

	@testcase("Constructs outside the subset in a list item")
	def RejectedInListItem(self) -> None:
		"""
		A construct outside the subset in a list item is kept in the item, without the item's indentation.
		"""
		with self.assertLogs(MARKDOWN_LOGGER_NAME, "WARNING") as logs:
			note = _note("- item\n\n      code line\n- next")

		self.assertEqual(
			["Package 'colorama', note 'Stated by hand', Markdown line 3: code block not supported; kept as plain text."],
			[record.getMessage() for record in logs.records]
		)
		self.assertEqual(["item", "code line"], [paragraph.astext() for paragraph in note[1][0].children])

	@testcase("Warning subtype")
	def WarningSubtype(self) -> None:
		"""
		A construct outside the subset is a warning of type 'pyTooling' and subtype 'unsupported_markdown'.
		"""
		with self.assertLogs(MARKDOWN_LOGGER_NAME, "WARNING") as logs:
			DependencyTable._CreateNote(LicenseFinding, "\u26a0", "# Heading", "colorama", "index.rst:12")

		self.assertEqual("pyTooling", logs.records[0].type)
		self.assertEqual("unsupported_markdown", logs.records[0].subtype)
		self.assertEqual("index.rst:12", logs.records[0].location)


@testsuite("Note footnotes")
class NoteFootnotes(Testcase):
	"""Without a hover, a note's paragraphs and bullet lists are its footnote's content, opened by the label."""

	def _footnotes(self, *texts: str) -> list[nodes.footnote]:
		"""
		Build a table of a license with a justification per text, run ReplaceOverrideNotes, and return the footnotes.

		:param texts: The justifications' Markdown.
		:returns:     The footnotes after the table.
		"""
		document =              new_document("<test>")
		document.settings.env = SimpleNamespace(docname="index")

		tableBody = nodes.tbody()
		for text in texts:
			tableBody += nodes.row("", nodes.entry("", DependencyTable._LicenseEntry(
				_releaseWithFinding(None, text), "colorama", None
			)[0]))
		document += nodes.table("", nodes.tgroup("", tableBody))

		ReplaceOverrideNotes(document).run()

		return [node for node in document.children if isinstance(node, nodes.footnote)]

	@testcase("Paragraphs and a bullet list")
	def ParagraphsAndList(self) -> None:
		"""
		The label opens the first paragraph; the other paragraphs and the bullet list follow it.
		"""
		footnotes = self._footnotes("The index publishes `MIT`.\n\nThe wheel vendors:\n\n- `packaging`\n- `zipp`")

		footnote = footnotes[0]
		self.assertEqual(4, len(footnote))
		self.assertIsInstance(footnote[0], nodes.label)
		self.assertIsInstance(footnote[1], nodes.paragraph)
		self.assertIsInstance(footnote[1][0], nodes.strong)
		self.assertEqual("Stated by hand:", footnote[1][0].astext())
		self.assertEqual("Stated by hand: The index publishes MIT.", footnote[1].astext())
		self.assertIsInstance(footnote[1][3], nodes.literal)
		self.assertIsInstance(footnote[2], nodes.paragraph)
		self.assertEqual("The wheel vendors:", footnote[2].astext())
		self.assertIsInstance(footnote[3], nodes.bullet_list)
		self.assertEqual(["packaging", "zipp"], [item.astext() for item in footnote[3].children])

	@testcase("A note starting with a bullet list")
	def LeadingList(self) -> None:
		"""
		A note starting with a bullet list gets a paragraph holding the label before the list.
		"""
		footnotes = self._footnotes("- `packaging`\n- `zipp`")

		footnote = footnotes[0]
		self.assertEqual(3, len(footnote))
		self.assertIsInstance(footnote[1], nodes.paragraph)
		self.assertEqual("Stated by hand:", footnote[1].astext())
		self.assertIsInstance(footnote[1][0], nodes.strong)
		self.assertIsInstance(footnote[2], nodes.bullet_list)

	@testcase("Justification and finding in one footnote")
	def SharedFootnote(self) -> None:
		"""
		A finding after a justification adds its paragraphs to the justification's footnote, its label opening its first
		paragraph.
		"""
		document =              new_document("<test>")
		document.settings.env = SimpleNamespace(docname="index")
		document += nodes.table("", nodes.tgroup("", nodes.tbody("", nodes.row("", nodes.entry(
			"", DependencyTable._LicenseEntry(
				_releaseWithFinding("The text rewords.\n\nStrictly not `BSD-3-Clause`.", "Only the classifier."),
				"colorama",
				None
			)[0]
		)))))

		ReplaceOverrideNotes(document).run()

		footnotes = [node for node in document.children if isinstance(node, nodes.footnote)]
		self.assertEqual(1, len(footnotes))
		self.assertEqual(
			["Stated by hand: Only the classifier.", "Finding: The text rewords.", "Strictly not BSD-3-Clause."],
			[paragraph.astext() for paragraph in footnotes[0][1:]]
		)


@testsuite("Note boxes in built pages")
class NoteBoxes(Project):
	"""The box of a note in an HTML page, and the footnote in a LaTeX document, written by Sphinx' own writers."""

	@testcase("HTML: box of a justification")
	def HTML(self) -> None:
		"""
		The box holds phrasing content only: the title bar, paragraphs, a list and its items are spans; inline code and
		links are written as Sphinx writes them anywhere.

		Builds a page with a table holding a justification of two paragraphs and a bullet list, and checks the box.
		"""
		self._build(
			dedent("""\
				Index
				#####

				.. note-table::

				   Only the classifier `BSD License`, *ambiguous*, **see** [SPDX](https://spdx.org/licenses/).

				   - `packaging`
				   - `zipp`
			"""),
			conf=NOTE_TABLE_DIRECTIVE,
			pyTooling_ExternalLink_Icons="none"
		)

		self.assertEqual([], self._warningLines())
		self.assertIn(
			'<p>BSD-3-Clause <span aria-label="Stated by hand" class="pytooling-justification" role="note" tabindex="0">'
			'\u270e<span class="pytooling-justification-box" role="tooltip"><span class="pytooling-note-title">'
			'<span class="pytooling-note-sign" aria-hidden="true">\u270e</span>Stated by hand</span>'
			'<span class="pytooling-note-paragraph">Only the classifier <code class="docutils literal notranslate">'
			'<span class="pre">BSD</span> <span class="pre">License</span></code>, <em>ambiguous</em>, <strong>see</strong> '
			'<a class="reference external" href="https://spdx.org/licenses/">SPDX</a>.</span>'
			'<span class="pytooling-note-list"><span class="pytooling-note-item"><span class="pytooling-note-paragraph">'
			'<code class="docutils literal notranslate"><span class="pre">packaging</span></code></span></span>'
			'<span class="pytooling-note-item"><span class="pytooling-note-paragraph">'
			'<code class="docutils literal notranslate"><span class="pre">zipp</span></code></span></span></span>'
			'</span></span></p>',
			self._html("index")
		)

	@testcase("HTML: ordered list, block quote and line break")
	def HTMLOrderedQuoteBreak(self) -> None:
		"""
		An ordered list, a block quote and a line break are phrasing content in the box, too.

		Builds a page with a justification holding an ordered list starting at 2, a block quote and a hard line break,
		and checks the spans, the counter's reset and the ``<br />``.
		"""
		self._build(
			dedent("""\
				Index
				#####

				.. note-table::

				   2. two
				   3. three

				   > quoted\\
				   > text
			"""),
			conf=NOTE_TABLE_DIRECTIVE,
			pyTooling_ExternalLink_Icons="none"
		)

		self.assertEqual([], self._warningLines())
		self.assertIn(
			'<span class="pytooling-note-list pytooling-note-ordered" style="counter-reset: list-item 1">'
			'<span class="pytooling-note-item"><span class="pytooling-note-paragraph">two</span></span>'
			'<span class="pytooling-note-item"><span class="pytooling-note-paragraph">three</span></span></span>'
			'<span class="pytooling-note-quote"><span class="pytooling-note-paragraph">quoted<br />\ntext</span></span>',
			self._html("index")
		)

	@testcase("HTML: a construct outside the subset")
	def HTMLWarning(self) -> None:
		"""
		Raw HTML in a finding is reported at the directive's line, and written as escaped text.
		"""
		self._build(
			"Index\n#####\n\n.. note-table::\n   :finding:\n\n   Clause 3 says <those>.\n", conf=NOTE_TABLE_DIRECTIVE
		)

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: Package 'colorama', note 'Finding', Markdown line 1: raw HTML not supported; "
				"kept as plain text. [pyTooling.unsupported_markdown]"
			],
			self._warningLines()
		)
		self.assertIn(
			'<span class="pytooling-note-paragraph">Clause 3 says &lt;those&gt;.</span>', self._html("index")
		)

	@testcase("LaTeX: footnote of a justification")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the note as a footnote of the table: the label, the paragraphs and an itemize list.
		"""
		self._build(
			dedent("""\
				Index
				#####

				.. note-table::

				   Only the classifier `BSD License`, see [SPDX](https://spdx.org/licenses/).

				   The wheel vendors:

				   - `packaging`
				   - `zipp`
			"""),
			"latex",
			conf=NOTE_TABLE_DIRECTIVE
		)

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn(
			"\\begin{footnote}[1]\\sphinxAtStartFootnote\n"
			"\\sphinxstylestrong{Stated by hand:} Only the classifier \\sphinxcode{\\sphinxupquote{BSD License}}, see "
			"\\sphinxhref{https://spdx.org/licenses/}{SPDX}.\n"
			"\n"
			"\\sphinxAtStartPar\n"
			"The wheel vendors:\n"
			"\\begin{itemize}\n"
			"\\item {} \n"
			"\\sphinxAtStartPar\n"
			"\\sphinxcode{\\sphinxupquote{packaging}}\n",
			latex
		)


@testsuite("Collecting unresolved licenses")
class UnresolvedLicenseCollection(Testcase):
	"""A package whose license the index couldn't answer for is recorded once, by the override file's spelling."""

	@testcase("Two spellings, one entry")
	def TwoSpellings(self) -> None:
		"""
		A package required under two spellings is recorded once, by its canonical name.

		Reports two warnings about an unknown license, naming 'Sphinx_RTD_Theme' and 'sphinx-rtd-theme', and checks
		that one entry remains, keyed 'sphinx-rtd-theme'.
		"""
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)

		with self.assertNoLogs(LOGGER_NAME, level="WARNING"):
			collector._ReportWarnings([_licenseWarning("Sphinx_RTD_Theme"), _licenseWarning("sphinx-rtd-theme")])

		self.assertEqual({"sphinx-rtd-theme": ("license: BSD",)}, collector.UnresolvedLicenses)


@testsuite("Reporting warnings")
class WarningReport(Testcase):
	"""A warning reported while resolving is reported as a Sphinx warning, not raised and not recorded as a license."""

	@testcase("Broken requirement")
	def BrokenRequirement(self) -> None:
		"""
		A warning about a broken requirement is logged with its note.

		Reports a warning about a requirement naming an undeclared extra and checks the warning and its note are logged
		and no unresolved license is recorded.
		"""
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)
		warning = BrokenRequirementWarning(
			"Requirement 'pyTooling[terminal]' names extra 'terminal', which release '1.0' of package 'pyTooling' doesn't "
			"declare."
		)
		warning.add_note("Known extras: yaml")

		with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
			collector._ReportWarnings([warning])

		self.assertEqual(1, len(logCapture.records))
		record =  logCapture.records[0]
		message = record.getMessage()
		self.assertIn("[dependency-table] Requirement 'pyTooling[terminal]' names extra 'terminal'", message)
		self.assertIn("\n  Known extras: yaml", message)
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("broken_requirement", record.subtype)
		self.assertEqual({}, collector.UnresolvedLicenses)

	@testcase("Critical warning")
	def Critical(self) -> None:
		"""
		A critical warning, as pyTooling reports for a release whose version can't be parsed, is logged once.

		Reports a critical warning and checks it is logged.
		"""
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)

		with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
			collector._ReportWarnings([
				UnsupportedVersionWarning(
					"Skipping release '2004d' of package 'pytz'.",
					projectName="pytz",
					version="2004d"
				)
			])

		self.assertEqual(1, len(logCapture.records))
		record = logCapture.records[0]
		self.assertEqual("[dependency-table] Skipping release '2004d' of package 'pytz'.", record.getMessage())
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("unsupported_version", record.subtype)

	@testcase("Caused warning")
	def Cause(self) -> None:
		"""
		A warning with a cause names the cause on a line of its own.

		Reports a warning caused by a ConnectionError and checks the last line of the message.
		"""
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)
		warning =   UnsupportedVersionWarning(
			"Skipping release '2004d' of package 'pytz'.",
			projectName="pytz",
			version="2004d"
		)
		warning.__cause__ = ConnectionError("No route to host.")

		with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
			collector._ReportWarnings([warning])

		self.assertEqual("  Caused by: No route to host.", logCapture.records[0].getMessage().split("\n")[-1])

	@testcase("Subtype of a derived warning class")
	def Subtype_Derived(self) -> None:
		"""
		A warning class not listed in WARNING_SUBTYPES has the subtype of its nearest listed base class.

		Derives a warning class from UnsupportedVersionWarning and checks its subtype.
		"""
		class DerivedWarning(UnsupportedVersionWarning):
			pass

		warning = DerivedWarning("Skipping release '2004d' of package 'pytz'.", projectName="pytz", version="2004d")

		self.assertEqual("unsupported_version", _WarningSubtype(warning))

	@testcase("Subtype of an unlisted warning class")
	def Subtype_Unlisted(self) -> None:
		"""
		A warning without a listed base class is reported with subtype 'dependency_table', not dropped.

		Reports a plain pyTooling warning and checks its type and subtype.
		"""
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)

		with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
			collector._ReportWarnings([Warning("Something else.")])

		record = logCapture.records[0]
		self.assertEqual("[dependency-table] Something else.", record.getMessage())
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("dependency_table", record.subtype)

	@testcase("Unknown licenses at the end of the build")
	def UnknownLicenses(self) -> None:
		"""
		The packages needing a license override are reported at the end of the build with subtype 'unknown_license'.

		Records an unresolved license on a collector which resolved once, ends the build, and checks the warning.
		"""
		app =       SimpleNamespace(events=object())
		collector = DependencyCollector({}, "https://pypi.org", "https://pypi.org/pypi", None)
		collector._ReportWarnings([_licenseWarning("colorama")])
		with collector._stopwatch:
			pass

		_COLLECTORS[id(app.events)] = collector
		with self.assertLogs(LOGGER_NAME, level="WARNING") as logCapture:
			reportBuildTime(app, None)

		self.assertEqual(1, len(logCapture.records))
		record = logCapture.records[0]
		self.assertIn("1 package(s) need a license override", record.getMessage())
		self.assertEqual("pyTooling", record.type)
		self.assertEqual("unknown_license", record.subtype)


@testsuite("Report at the end of a build")
class BuildReport(Project):
	"""The report at the end of a build, whose documents are read by one or by several processes."""

	@testcase("Documents read in parallel")
	def Parallel(self) -> None:
		"""
		The report names the unknown licenses found by each process, and isn't repeated by the next build.

		Builds eight documents, each with a table, by one and by two processes. Instead of asking the package index, a table
		records a package named by its depth. Checks the warning and the number of resolutions, then builds again by
		two processes without the tables.
		"""
		if sys_platform == "win32":
			self.skipTest("Sphinx reads documents in parallel only on platforms with fork().")

		def resolve(collector: DependencyCollector, requirements: Any, limit: int) -> Resolution:
			"""
			Nested function resolving no requirement.

			:param collector:    The collector.
			:param requirements: The requirements, which are ignored.
			:param limit:        The table's depth.
			:returns:            An empty resolution.
			"""
			with collector._stopwatch:
				collector._ReportWarnings([_licenseWarning(f"package{limit}")])

			return Resolver(collector.Index).ResolveRequirements([])

		requirementsFile = self._path / "requirements.txt"
		requirementsFile.write_text("colorama\n", encoding="utf-8")
		documents = {
			f"page{number}": f"Page {number}\n######\n\n.. dependency-table:: main\n   :depth: {number}\n"
			for number in range(1, 9)
		}
		config =    {
			"pyTooling_Dependency_Requirements":     {"main": {"file": str(requirementsFile)}},
			"pyTooling_Dependency_PackageOverrides": []
		}
		for parallel in (0, 2):
			with self.subTest(parallel=parallel), patch.object(DependencyCollector, "Resolve", resolve):
				app =      self._build("Index\n#####\n", documents=documents, parallel=parallel, **config)
				warnings = self._warnings.getvalue()

				self.assertIn("8 package(s) need a license override", warnings)
				for number in range(1, 9):
					self.assertIn(f"package{number}", warnings)

				self.assertIn("8 resolution(s) against the package index", app.status.getvalue())

				# Sphinx stores the environment, so the numbers of the first build could be reported again
				withoutTables = {name: content.partition("..")[0] for name, content in documents.items()}
				app =           self._build(
					"Index\n#####\n", documents=withoutTables, parallel=2, freshEnvironment=False, **config
				)
				self.assertNotIn("license override", self._warnings.getvalue())
				self.assertNotIn("resolution(s)", app.status.getvalue())


@testsuite("Report of unknown licenses")
class UnresolvedLicenseReport(Testcase):
	"""A package needing a license override is reported with what the index published, because that is the reason."""

	@testcase("One package")
	def Package(self) -> None:
		"""
		The report of one package names the package and what the index published.

		Formats one package with a 'license' field and checks the count, the field and the package's name.
		"""
		message = formatUnresolvedLicenses({"multidict": ("license: Apache License 2.0",)})

		self.assertIn("1 package(s) need a license override", message)
		self.assertIn("license: Apache License 2.0", message)
		self.assertIn("multidict", message)

	@testcase("Packages grouped by reason")
	def Group(self) -> None:
		"""
		Packages with the same published information are reported as one group.

		Formats three packages sharing a classifier and checks the classifier appears once, followed by the packages.
		"""
		classifier = "classifier: License :: OSI Approved :: BSD License"
		message = formatUnresolvedLicenses({"Jinja2": (classifier,), "alabaster": (classifier,), "colorama": (classifier,)})

		self.assertEqual(1, message.count(classifier))
		self.assertIn("Jinja2, alabaster, colorama", message)

	@testcase("Biggest group first")
	def Group_Order(self) -> None:
		"""
		The group with the most packages comes first.

		Formats a group of two packages and a single one and checks the order of the lines.
		"""
		classifier = "classifier: License :: OSI Approved :: BSD License"
		message = formatUnresolvedLicenses({
			"multidict": ("license: Apache License 2.0",),
			"Jinja2":    (classifier,),
			"alabaster": (classifier,),
		})
		lines = message.splitlines()

		self.assertEqual(f"  {classifier}", lines[1])
		self.assertEqual("    Jinja2, alabaster", lines[2])
		self.assertEqual("  license: Apache License 2.0", lines[3])

	@testcase("No license information")
	def NoInformation(self) -> None:
		"""
		A package without any published license information says so.

		Formats a package with no fields and checks the message.
		"""
		message = formatUnresolvedLicenses({"mystery": ()})

		self.assertIn("the index published no license information", message)

	@testcase("Several published fields")
	def Fields(self) -> None:
		"""
		Several published fields of one package are joined into one reason.

		Formats a package with a 'license' field and a classifier and checks both, separated by ';'.
		"""
		message = formatUnresolvedLicenses({
			"sphinxcontrib-jsmath": ("license: BSD", "classifier: License :: OSI Approved :: BSD License")
		})

		self.assertIn("license: BSD; classifier: License :: OSI Approved :: BSD License", message)
