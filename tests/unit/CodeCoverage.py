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
Unit tests for :mod:`pyTooling.Sphinx.CodeCoverage`: checking the configuration values and the coverage levels.
"""
from pathlib                       import Path

from pyTooling.Sphinx              import ReportExtensionError
from pyTooling.Sphinx.CodeCoverage import CONFIG_PREFIX, CodeCoverageBase, lowerCoverage
from pyTooling.Testing             import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


DATA = Path(__file__).parent.parent / "data" / "CodeCoverage"
"""Directory of the code coverage reports and their sources."""

REPORT = DATA / "Python" / "coverage.json"
"""coverage.py's JSON report of the fixture package 'myPackage'."""

LEVELS = DATA / "Levels.xml"
"""Cobertura report of files with a lower branch coverage, a lower line coverage, and without branches."""


class ConfigurationTestcase(Testcase):
	"""Base-class of the testcases: the configuration read by a previous testcase is discarded."""

	def setUp(self) -> None:
		CodeCoverageBase._coverageLevelDefinitions.clear()
		CodeCoverageBase._packageConfigurations.clear()

	def tearDown(self) -> None:
		CodeCoverageBase._coverageLevelDefinitions.clear()
		CodeCoverageBase._packageConfigurations.clear()

	@staticmethod
	def _Configuration(**packages: dict[str, object]) -> dict[str, object]:
		"""
		Build a configuration with the default palette and the given packages.

		:param packages: The package configurations, by report ID.
		:returns:        The configuration, keyed by the configuration values' names.
		"""
		return {
			f"{CONFIG_PREFIX}_Levels":   CodeCoverageBase.defaultCoverageDefinitions,
			f"{CONFIG_PREFIX}_Packages": packages,
		}


@testsuite("Code coverage configuration")
class Configuration(ConfigurationTestcase):
	"""Reading 'pyTooling_CodeCoverage_Levels' and 'pyTooling_CodeCoverage_Packages'."""

	@testcase("Configuration value names")
	def Names(self) -> None:
		"""
		The configuration values carry the prefix 'pyTooling_CodeCoverage'.

		Checks the prefix and the names in 'configValues'.
		"""
		self.assertEqual("pyTooling_CodeCoverage", CONFIG_PREFIX)
		self.assertEqual({"Packages", "Levels"}, set(CodeCoverageBase.configValues))

	@testcase("Valid package")
	def Package(self) -> None:
		"""
		A package naming the default palette is loaded with that palette, and 'fail_below' as a fraction.

		Checks the configuration of a package reading the fixture report.
		"""
		CodeCoverageBase.CheckConfiguration(None, self._Configuration(
			src={"name": "myPackage", "json_report": str(REPORT), "fail_below": 80, "levels": "default"}
		))

		package = CodeCoverageBase._packageConfigurations["src"]
		self.assertEqual("myPackage", package["name"])
		self.assertEqual(REPORT, package["report"])
		self.assertEqual("coverage.py", package["format"])
		self.assertIsNone(package["sources"])
		self.assertIsNone(package["pages"])
		self.assertEqual(0.8, package["failBelow"])
		self.assertEqual("report-cov-below100", package["levels"][100]["class"])

	@testcase("Cobertura report with pages")
	def CoberturaPages(self) -> None:
		"""
		A Cobertura report with 'sources' and 'pages' is loaded with its format, and the document name normalized.

		Checks the configuration of the VHDL fixture report.
		"""
		CodeCoverageBase.CheckConfiguration(None, self._Configuration(vhdl={
			"name": "myDesign", "xml_report": str(DATA / "VHDL" / "Cobertura.xml"), "sources": str(DATA / "VHDL"),
			"pages": "/coverage/vhdl/", "fail_below": 80, "levels": "default"
		}))

		package = CodeCoverageBase._packageConfigurations["vhdl"]
		self.assertEqual("Cobertura", package["format"])
		self.assertEqual(DATA / "VHDL", package["sources"])
		self.assertEqual("coverage/vhdl", package["pages"])

	@testcase("Number of report files")
	def ReportFiles(self) -> None:
		"""
		A package configuration needs exactly one report file: neither none nor both formats.

		Checks the ReportExtensionError's message and note for both cases.
		"""
		for files in ({}, {"json_report": str(REPORT), "xml_report": str(DATA / "Python" / "coverage.xml")}):
			with self.subTest(files=list(files)):
				with self.assertRaises(ReportExtensionError) as context:
					CodeCoverageBase.CheckConfiguration(None, self._Configuration(
						src={"name": "myPackage", "fail_below": 80, "levels": "default"} | files
					))

				self.assertEqual(
					"conf.py: pyTooling_CodeCoverage_Packages:[src]: Configuration needs exactly one report file.",
					str(context.exception)
				)
				self.assertEqual(["Use one of: xml_report, json_report"], context.exception.__notes__)

	@testcase("Missing source directory")
	def MissingSources(self) -> None:
		"""
		A 'sources' directory that doesn't exist is rejected.

		Checks the ReportExtensionError's message.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(src={
				"name": "myPackage", "json_report": str(REPORT), "sources": "missing", "fail_below": 80, "levels": "default"
			}))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].sources: Source directory 'missing' doesn't exist.",
			str(context.exception)
		)

	@testcase("Pages without sources")
	def PagesWithoutSources(self) -> None:
		"""
		A package configuration with 'pages' needs 'sources', as a file's page shows its source.

		Checks the ReportExtensionError's message.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(src={
				"name": "myPackage", "json_report": str(REPORT), "pages": "coverage", "fail_below": 80, "levels": "default"
			}))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].sources: Configuration is missing, as 'pages' needs it.",
			str(context.exception)
		)

	@testcase("Missing report file")
	def MissingReport(self) -> None:
		"""
		A report file that doesn't exist is rejected.

		Checks the ReportExtensionError's message names the configuration value, the report ID and the file.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(
				src={"name": "myPackage", "json_report": "missing.json", "fail_below": 80, "levels": "default"}
			))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].json_report: Coverage report file 'missing.json' doesn't exist.",
			str(context.exception)
		)

	@testcase("Missing field")
	def MissingField(self) -> None:
		"""
		A package configuration without 'name' is rejected.

		Checks the ReportExtensionError's message.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(src={"json_report": str(REPORT)}))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].name: Configuration is missing.", str(context.exception)
		)

	@testcase("Limit out of range")
	def FailBelowRange(self) -> None:
		"""
		'fail_below' is a percentage: 0 and 100 are accepted, -1 and 101 are rejected.

		Checks the loaded fractions, and the ReportExtensionError's message.
		"""
		for failBelow, fraction in ((0, 0.0), (100, 1.0)):
			with self.subTest(failBelow=failBelow):
				CodeCoverageBase.CheckConfiguration(None, self._Configuration(
					src={"name": "myPackage", "json_report": str(REPORT), "fail_below": failBelow, "levels": "default"}
				))

				self.assertEqual(fraction, CodeCoverageBase._packageConfigurations["src"]["failBelow"])

		for failBelow in (-1, 101):
			with self.subTest(failBelow=failBelow):
				with self.assertRaises(ReportExtensionError) as context:
					CodeCoverageBase.CheckConfiguration(None, self._Configuration(
					src={"name": "myPackage", "json_report": str(REPORT), "fail_below": failBelow, "levels": "default"}
				))

				self.assertEqual(
					"conf.py: pyTooling_CodeCoverage_Packages:[src].fail_below: Is out of range 0..100.", str(context.exception)
				)

	@testcase("Undefined palette")
	def UndefinedPalette(self) -> None:
		"""
		A package naming a palette that isn't defined is rejected.

		Checks a ReportExtensionError is raised.
		"""
		with self.assertRaises(ReportExtensionError):
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(
				src={"name": "myPackage", "json_report": str(REPORT), "fail_below": 80, "levels": "unknown"}
			))

	@testcase("Wrong type of levels")
	def LevelsType(self) -> None:
		"""
		Levels that are neither a palette's name nor a dictionary are rejected, with a note naming the type.

		Checks the ReportExtensionError's message and note.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(
				src={"name": "myPackage", "json_report": str(REPORT), "fail_below": 80, "levels": 5}
			))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].levels: Is neither a palette's name nor a dictionary.",
			str(context.exception)
		)
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

	@testcase("Levels as a dictionary")
	def LevelsDictionary(self) -> None:
		"""
		A package declaring its own levels as a dictionary is loaded with these levels.

		Checks the loaded levels and the level a coverage falls into.
		"""
		levels = {
			50:      {"class": "mine-low",   "desc": "low"},
			100:     {"class": "mine-high",  "desc": "high"},
			"error": {"class": "mine-error", "desc": "error"}
		}
		CodeCoverageBase.CheckConfiguration(None, self._Configuration(
			src={"name": "myPackage", "json_report": str(REPORT), "fail_below": 80, "levels": levels}
		))

		package = CodeCoverageBase._packageConfigurations["src"]
		self.assertEqual(levels, package["levels"])
		self.assertEqual("mine-low", CodeCoverageBase.LevelOf(package["levels"], 0.3, "class"))
		self.assertEqual("mine-high", CodeCoverageBase.LevelOf(package["levels"], 0.8, "class"))

	@testcase("Levels dictionary without CSS class")
	def LevelsDictionaryWithoutClass(self) -> None:
		"""
		A package's levels dictionary is checked like a palette: a level without CSS class is rejected.

		Checks the ReportExtensionError's message.
		"""
		levels = {
			100:     {"desc": "high"},
			"error": {"class": "mine-error", "desc": "error"}
		}
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, self._Configuration(
				src={"name": "myPackage", "json_report": str(REPORT), "fail_below": 80, "levels": levels}
			))

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Packages:[src].levels[100].class: CSS class is missing.",
			str(context.exception)
		)

	@testcase("Palette without level 100")
	def PaletteWithoutMaximum(self) -> None:
		"""
		A palette without level 100 is rejected.

		Checks the ReportExtensionError's message.
		"""
		with self.assertRaises(ReportExtensionError) as context:
			CodeCoverageBase.CheckConfiguration(None, {
				f"{CONFIG_PREFIX}_Levels":   {"mine": {"error": {"class": "c", "desc": "d"}}},
				f"{CONFIG_PREFIX}_Packages": {},
			})

		self.assertEqual(
			"conf.py: pyTooling_CodeCoverage_Levels:[mine][100]: Configuration is missing.", str(context.exception)
		)


@testsuite("Code coverage levels")
class Levels(ConfigurationTestcase):
	"""Looking up the level a coverage falls into."""

	@testcase("Color of a coverage")
	def ConvertToColor(self) -> None:
		"""
		A coverage selects the first level whose limit is above it; a negative coverage selects 'error'.

		Checks the CSS classes for 0 %, 49.9 %, 50 %, 100 % and -1.
		"""
		directive = CodeCoverageBase.__new__(CodeCoverageBase)
		directive._levels = CodeCoverageBase.defaultCoverageDefinitions["default"]

		for coverage, cssClass in (
			(0.0,   "report-cov-below10"),
			(0.499, "report-cov-below50"),
			(0.5,   "report-cov-below60"),
			(1.0,   "report-cov-below100"),
			(-1.0,  "report-cov-error"),
		):
			with self.subTest(coverage=coverage):
				self.assertEqual(cssClass, directive._ConvertToColor(coverage, "class"))

	@testcase("Lower one of line and branch coverage")
	def LowerCoverage(self) -> None:
		"""
		The lower one of line coverage and branch coverage decides; without branches, it's the line coverage.

		Reads a report with a file for each case, and checks the coverage of the files and of the whole report, with and
		without the branch coverage.
		"""
		CodeCoverageBase.CheckConfiguration(None, self._Configuration(
			levels={"name": "Levels", "xml_report": str(LEVELS), "fail_below": 80, "levels": "default"}
		))
		coverage = CodeCoverageBase._ReadReport(CodeCoverageBase._packageConfigurations["levels"])
		files =    {file._name: file for file in coverage.IterateFiles()}

		self.assertEqual({"Branches.c", "Lines.c", "Plain.c"}, set(files))
		for entity, lower, lineCoverage in (
			(files["Branches.c"], 0.25, 1.0),
			(files["Lines.c"],    0.25, 0.25),
			(files["Plain.c"],    0.75, 0.75),
			(coverage,            0.5,  8 / 12)
		):
			with self.subTest(name=entity._name):
				self.assertEqual(lower, lowerCoverage(entity))
				self.assertEqual(lineCoverage, lowerCoverage(entity, branchCoverage=False))
