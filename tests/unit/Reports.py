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
Unit tests for the domain ``report`` of :mod:`pyTooling.Sphinx`, each built in a small Sphinx project.
"""
from os                               import environ
from pathlib                          import Path
from re                               import findall
from subprocess                       import run as subprocess_run
from sys                              import executable
from textwrap                         import dedent
from typing                           import ClassVar, Optional as Nullable, Union
from unittest.mock                    import MagicMock

from pyTooling.Sphinx                 import LegendStyle, ReportDomain, ReportRole, setup
from pyTooling.Sphinx.DependencyTable import ReplaceFoldedDependencies, ReplaceOverrideNotes
from pyTooling.Sphinx.Drawing         import PutDrawingsOnLandscapePages, ReplaceDrawings
from pyTooling.Sphinx.ExternalLink    import AddDownloadSizes, MarkDownloadLinks, MarkExternalLinks, \
                                             MarkIntersphinxLinks
from pyTooling.Sphinx.GitHubMarkdown  import RasterizeShieldsBadges
from pyTooling.Sphinx.Node            import CoverageScale
from pyTooling.Sphinx.Tree            import RemoveTreeLegends
from pyTooling.Sphinx.UnicodeTable    import RemoveUnicodeGlyphs
from pyTooling.Sphinx.Unittest        import UnittestSummary
from pyTooling.Sphinx.Workaround      import FixLatexTableWidths
from pyTooling.Testing                import Testcase, testsuite, testcase

from tests.unit.Extension             import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


DATA = Path(__file__).parent.parent / "data" / "Report"
"""Directory of the report files the testcases read."""

COVERAGE = Path(__file__).parent.parent / "data" / "CodeCoverage" / "Python" / "coverage.json"
"""coverage.py's JSON report of the fixture package 'myPackage'."""

LEVELS = Path(__file__).parent.parent / "data" / "CodeCoverage" / "Levels.xml"
"""Cobertura report of files with a lower branch coverage, a lower line coverage, and without branches."""

DIRECTIVES = {
	"code-coverage", "code-coverage-legend", "file-coverage", "doc-coverage", "doc-coverage-legend", "unittest-summary"
}
"""Names of the directives in domain ``report``."""

CONFIG_VALUES = {
	"pyTooling_CodeCoverage_Packages", "pyTooling_CodeCoverage_Levels", "pyTooling_DocCoverage_Packages",
	"pyTooling_DocCoverage_Levels", "pyTooling_Unittest_Testsuites"
}
"""Names of the configuration values the domain's directives read."""


class ReportProject(Project):
	"""Base-class of the testcases: a Sphinx project with the report files of the testcases."""

	def _buildReport(self, index: str, builder: str = "html", documents: Nullable[dict[str, str]] = None) -> None:
		"""
		Write the document and build the project, with a unit test report, a code coverage report and a package.

		:param index:     Content of the document ``index``.
		:param builder:   Optional, name of the builder. Default: ``"html"``.
		:param documents: Optional, more documents, keyed by name.
		"""
		package = self._path / "myPackage"
		package.mkdir()
		(package / "__init__.py").write_text('"""A documented package."""\n', encoding="utf-8")
		(package / "Module.py").write_text('def function() -> None:\n\tpass\n', encoding="utf-8")

		self._build(
			index, builder, documents,
			pyTooling_Unittest_Testsuites={"ut": {"xml_report": str(DATA / "unittest.xml")}},
			pyTooling_CodeCoverage_Packages={
				"cov": {"name": "myPackage", "json_report": str(COVERAGE), "fail_below": 80, "levels": "default"}
			},
			pyTooling_DocCoverage_Packages={
				"doc": {"name": "myPackage", "directory": str(package), "fail_below": 80, "levels": "default"}
			}
		)


@testsuite("Report domain registration")
class Registration(ReportProject):
	"""What the extension registers with Sphinx for the domain 'report'."""

	@testcase("Domain, directives and configuration values")
	def Domain(self) -> None:
		"""
		The extension registers domain 'report' with its directives, and the configuration values under their new names.

		Builds an empty project and checks the registry and the configuration.
		"""
		app = self._build("Index\n#####\n")

		self.assertEqual([], self._warningLines())
		self.assertIn("report", app.registry.domains)
		self.assertEqual(DIRECTIVES, set(app.registry.domain_directives["report"]))
		for name in CONFIG_VALUES:
			with self.subTest(name=name):
				self.assertIn(name, app.config)
		self.assertNotIn("report_codecov_packages", app.config)

	@testcase("Setup with a mock")
	def Setup(self) -> None:
		"""
		The extension's setup() registers the domain, its directives and configuration values, the LaTeX packages and
		the post-transforms.

		Calls setup() with a mocked application and checks the calls.
		"""
		app = MagicMock()
		setup(app)

		app.add_domain.assert_any_call(ReportDomain)
		self.assertEqual(
			DIRECTIVES, {call.args[1] for call in app.add_directive_to_domain.call_args_list if call.args[0] == "report"}
		)
		self.assertEqual(
			[("pdflscape", ), ("pyTooling.Sphinx", )], [call.args for call in app.add_latex_package.call_args_list]
		)
		self.assertEqual(
			[
				ReplaceDrawings, PutDrawingsOnLandscapePages, FixLatexTableWidths, RemoveTreeLegends,
				ReplaceFoldedDependencies, ReplaceOverrideNotes, RemoveUnicodeGlyphs, RasterizeShieldsBadges,
				MarkExternalLinks, MarkIntersphinxLinks, MarkDownloadLinks, AddDownloadSizes
			],
			[call.args[0] for call in app.add_post_transform.call_args_list]
		)
		self.assertLessEqual(CONFIG_VALUES, {call.args[0] for call in app.add_config_value.call_args_list})

	@testcase("Core extension without pyEDAA.Reports")
	def CoreWithoutReports(self) -> None:
		"""
		Setting up 'pyTooling.Sphinx', including the domain 'report', doesn't import pyEDAA.Reports.

		Runs a Python process that sets up the extension with a mocked application, and checks 'sys.modules'.
		"""
		script = dedent("""\
			import sys
			from unittest.mock import MagicMock

			import pyTooling.Sphinx

			pyTooling.Sphinx.setup(MagicMock())
			assert "pyTooling.Sphinx.Unittest" in sys.modules, "the report directives weren't imported"
			assert not any(name.startswith("pyEDAA") for name in sys.modules), "pyEDAA.Reports was imported"
		""")
		root = Path(__file__).parent.parent.parent
		result = subprocess_run(
			[executable, "-c", script], cwd=root, env=environ.copy(), capture_output=True, text=True, check=False
		)

		self.assertEqual(0, result.returncode, result.stderr)

	@testcase("Reports without pyEDAA.Reports")
	def WithoutReportsPackage(self) -> None:
		"""
		Without pyEDAA.Reports, the extension sets up and the reports' configuration is checked; a report directive says
		the report needs pyEDAA.Reports, and how to install it.

		Runs a Python process in which pyEDAA.Reports can't be imported, builds a unit test summary and a documentation
		coverage table, and checks the messages and 'sys.modules'.
		"""
		package = self._path / "myPackage"
		package.mkdir()
		(package / "__init__.py").write_text('"""A documented package."""\n', encoding="utf-8")
		source = self._path / "src"
		(source / "conf.py").write_text(dedent(f"""\
			extensions = ["pyTooling.Sphinx"]
			pyTooling_Unittest_Testsuites = {{"ut": {{"xml_report": {str(DATA / "unittest.xml")!r}}}}}
			pyTooling_DocCoverage_Packages = {{
				"doc": {{"name": "myPackage", "directory": {str(package)!r}, "fail_below": 80, "levels": "default"}}
			}}
		"""), encoding="utf-8")
		(source / "index.rst").write_text(
			"Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n\n.. report:doc-coverage::\n   :reportid: doc\n",
			encoding="utf-8"
		)
		script = dedent("""\
			import sys
			from io import StringIO
			from pathlib import Path

			sys.modules["pyEDAA.Reports"] = None

			from sphinx.testing.util import SphinxTestApp

			warnings = StringIO()
			app = SphinxTestApp(
				"html", Path(sys.argv[1]), Path(sys.argv[2]), freshenv=True, status=StringIO(), warning=warnings
			)
			try:
				app.build()
			finally:
				app.cleanup()

			print(warnings.getvalue())
			assert not any(name.startswith("pyEDAA.Reports.") for name in sys.modules), "pyEDAA.Reports was imported"
		""")
		root = Path(__file__).parent.parent.parent
		result = subprocess_run(
			[executable, "-c", script, str(source), str(self._path / "build")],
			cwd=root, env=environ.copy(), capture_output=True, text=True, check=False
		)

		self.assertEqual(0, result.returncode, result.stderr)
		self.assertIn(
			"ReportsPackageMissingError: Reading a unit test report needs 'pyEDAA.Reports', which isn't installed.",
			result.stdout
		)
		self.assertIn(
			"ReportsPackageMissingError: Analyzing the documentation coverage needs 'pyEDAA.Reports', which isn't installed.",
			result.stdout
		)
		self.assertIn("Install it with: pip install pyTooling.Sphinx[reports]", result.stdout)
		self.assertNotIn("checking configuration variables", result.stdout)

	@testcase("Missing report file")
	def MissingReport(self) -> None:
		"""
		A report file that doesn't exist is logged as an error when the configuration is checked.

		Builds a project declaring a missing unit test report and checks the error.
		"""
		self._build(
			"Index\n#####\n",
			pyTooling_Unittest_Testsuites={"ut": {"xml_report": "missing.xml"}}
		)

		self.assertEqual(
			[
				"ERROR: Caught ReportExtensionError when checking configuration variables.",
				"  conf.py: pyTooling_Unittest_Testsuites:[ut].xml_report: Unittest report file 'missing.xml' doesn't exist."
			],
			self._warningLines()
		)


@testsuite("Reports in a document")
class Rendering(ReportProject):
	"""What the directives put into a built page, in HTML and in LaTeX."""

	_document = dedent("""\
		Index
		#####

		.. report:unittest-summary::
		   :reportid: ut

		.. report:code-coverage::
		   :reportid: cov

		.. report:code-coverage-legend::
		   :reportid: cov
		   :style: vertical-table

		.. report:doc-coverage::
		   :reportid: doc

		.. report:doc-coverage-legend::
		   :reportid: doc
	""")

	@testcase("HTML")
	def HTML(self) -> None:
		"""
		Each directive renders its table, with the CSS classes of the stylesheet.

		Builds a document using five directives and checks the tables' and rows' classes and a testcase's name.
		"""
		self._buildReport(self._document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('class="report-unittest-table report-unittest-ut sticky-columns sticky-footer docutils', html)
		self.assertIn('class="report-testcase testcase-failed', html)
		self.assertIn("test_ByZero", html)
		self.assertIn('class="report-codecov-table report-codecov-cov sticky-columns sticky-footer docutils', html)
		self.assertIn('class="report-file report-cov-below60', html)
		self.assertIn('class="report-directory report-cov-below60', html)
		self.assertIn('class="report-codecov-legend docutils', html)
		self.assertIn('class="report-doccov-table report-doccov-doc sticky-columns sticky-footer docutils', html)
		self.assertIn('class="report-doccov-legend docutils', html)

	@testcase("Zoom box")
	def ZoomBox(self) -> None:
		"""
		A summary table is in an automatic zoom box, whose height an option sets, and which another option leaves out.

		Builds a table with a height, one without options and one without a box.
		"""
		automatic = '<div class="pytooling-zoom" data-automatic="" data-movement="limited" data-overview="hidden"'
		document =  dedent("""\
			Index
			#####

			.. report:unittest-summary::
			   :reportid: ut
			   :height: 70vh

			.. report:code-coverage::
			   :reportid: cov

			.. report:doc-coverage::
			   :reportid: doc
			   :no-zoom-box:
		""")

		self._buildReport(document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn(f'{automatic} style="--pyTooling-zoom-height: 70vh">', html)
		self.assertIn(f"{automatic}>", html)
		self.assertEqual(2, html.count('<div class="pytooling-zoom"'))

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX puts the unit test and code coverage tables on landscape pages, with the column widths stated.

		Builds the document as LaTeX and checks the landscape environments, the package and the column specification.
		"""
		self._buildReport(self._document, "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertEqual(2, latex.count("\\begin{landscape}"))
		self.assertEqual(2, latex.count("\\end{landscape}"))
		self.assertIn("\\usepackage{pdflscape}", latex)

	@testcase("Indented names in HTML")
	def IndentationHTML(self) -> None:
		"""
		A name in a report table is indented by its depth: a span with the number of indentation steps.

		Builds the document and checks a testcase (two steps per level), a file and a module.
		"""
		self._buildReport(self._document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn(
			'<td><p><span class="report-indentation" style="--pyTooling-report-level: 12">\u274ctest_ByZero</span></p></td>',
			html
		)
		self.assertIn(
			'<td><p><span class="report-indentation" '
			'style="--pyTooling-report-level: 3">\U0001f4c4Length.py</span></p></td>', html
		)
		self.assertIn(
			'<td><p><span class="report-indentation" '
			'style="--pyTooling-report-level: 2">\u2699\ufe0fModule</span></p></td>', html
		)

	@testcase("Names with quotes and dashes")
	def NamesAsWritten(self) -> None:
		"""
		The name of a testcase is shown as it is: quotes, dashes and dots aren't replaced by typographic ones.

		Builds the table of a report having testcases with parameters, and checks their names.
		"""
		report = self._path / "names.xml"
		report.write_text(dedent("""\
			<?xml version="1.0" encoding="utf-8"?>
			<testsuites name="pytest" tests="2" failures="0" errors="0" skipped="0" time="0.1">
			<testsuite name="pytest" errors="0" failures="0" skipped="0" tests="2" time="0.1"
				timestamp="2027-01-01T10:00:00.000000" hostname="host">
			<testcase classname="tests.unit.Options" name="test_Option[--verbose]" time="0.01"/>
			<testcase classname="tests.unit.Options" name="test_Option['a'...]" time="0.01"/>
			</testsuite>
			</testsuites>
			"""), encoding="utf-8")
		self._build(
			"Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n",
			pyTooling_Unittest_Testsuites={"ut": {"xml_report": str(report)}}
		)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn("test_Option[--verbose]</span>", html)
		self.assertIn("test_Option['a'...]</span>", html)

	@testcase("Indented names in LaTeX")
	def IndentationLaTeX(self) -> None:
		"""
		A name in a report table is indented by its depth: macro '\\pyToolingReportIndentation' with the number of steps.

		Builds the document as LaTeX and checks a testcase (two steps per level), a file and a module.
		"""
		self._buildReport(self._document, "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\pyToolingReportIndentation{12}\u274ctest\\_ByZero", latex)
		self.assertIn("\\pyToolingReportIndentation{3}\U0001f4c4Length.py", latex)
		self.assertIn("\\pyToolingReportIndentation{2}\u2699\ufe0fModule", latex)

	@testcase("Unknown report")
	def UnknownReport(self) -> None:
		"""
		A directive naming a report that isn't configured reports it on the page and in the log.

		Builds a unit test summary with an unknown report ID and checks the page's message.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: unknown\n")

		self.assertIn("<p>Caught ReportExtensionError when checking options for directive", self._html("index"))
		self.assertIn(
			"ERROR: Caught ReportExtensionError when checking options for directive 'unittest-summary'.",
			"\n".join(self._warningLines())
		)


@testsuite("Derived report domain")
class DerivedDomain(Project):
	"""A domain derived from 'ReportDomain' with roles of its own, resolving references to the entries it registers."""

	_conf = dedent("""\
		from docutils                import nodes
		from sphinx.domains          import ObjType
		from sphinx.util.docutils    import SphinxDirective
		from pyTooling.Sphinx        import ReportDomain, ReportEntry, ReportRole, ReportRoleDefinition

		ROLES = {"run": ReportRoleDefinition("run", "own_Reports", "own reports")}

		class OwnDomain(ReportDomain):
			_ROLES = ROLES
			name = "own"
			label = "own"
			object_types = {d.objectType: ObjType(d.objectType, r) for r, d in ROLES.items()}
			initial_data = {r: {} for r in ROLES}
			roles = {r: ReportRole(domain="own", innernodeclass=nodes.inline, warn_dangling=True) for r in ROLES}
			dangling_warnings = {r: f"{d.objectType} '%(target)s' not found in the {d.reports}" for r, d in ROLES.items()}

		class RunEntry(SphinxDirective):
			def run(self):
				entry = ReportEntry(self.env.docname, "r1", ("Suite", "Run1"), ".", "First run")
				self.env.domains["own"].AddEntry("run", entry)
				return []

		def setup(app):
			app.add_config_value("own_Reports", {"r1": {}}, "env", dict)
			app.add_domain(OwnDomain)
			app.add_directive_to_domain("own", "run-entry", RunEntry)
	""")

	@testcase("References")
	def References(self) -> None:
		"""
		A role of the derived domain resolves a qualified name and a suffix of it, and warns about an unknown name in the
		domain's own words.

		Builds a project whose second document registers an entry, and checks the links and the warning.
		"""
		self._build(
			"Index\n#####\n\n:own:run:`r1:Suite.Run1`, :own:run:`Run1` and :own:run:`Run2`.\n",
			documents={"other": "Other\n#####\n\n.. own:run-entry::\n"}, conf=self._conf
		)

		html = self._html("index")
		self.assertEqual(
			2, html.count('href="other.html" title="First run"><span class="xref own own-run">Run1</span></a>')
		)
		self.assertEqual(
			["src/index.rst:4: WARNING: run 'Run2' not found in the own reports [ref.run]"], self._warningLines()
		)

	@testcase("Role parameter")
	def RoleParameter(self) -> None:
		"""
		A role's domain is a string.

		Creates roles with a missing domain and a domain of a wrong type.
		"""
		with self.assertRaises(ValueError) as context:
			_ = ReportRole(domain=None)
		self.assertEqual("Parameter 'domain' is None.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ReportRole(domain=1)
		self.assertEqual("Parameter 'domain' is not of type 'str'.", str(context.exception))


@testsuite("Coverage legend style")
class CoverageLegendStyle(Testcase):
	"""The option ``:style:`` of a coverage legend is read by LegendStyle, spelled as documents write it."""

	@testcase("Default")
	def Default(self) -> None:
		"""
		A legend without the option has a column per level.

		Parses the option without a value and checks the member.
		"""
		self.assertIs(LegendStyle.HorizontalTable, LegendStyle.Parse(None))

	@testcase("Values")
	def Values(self) -> None:
		"""
		The values are written with dashes; the old member spelling is rejected, naming the values.

		Parses 'vertical-table' and checks 'vertical_table' is rejected.
		"""
		self.assertIs(LegendStyle.VerticalTable, LegendStyle.Parse("vertical-table"))
		with self.assertRaises(ValueError) as exceptionCapture:
			LegendStyle.Parse("vertical_table")

		self.assertEqual(["Allowed values: horizontal-table, vertical-table."], exceptionCapture.exception.__notes__)


@testsuite("Scale of coverage levels")
class Scale(ReportProject):
	"""Option ':legend:' of the coverage tables: the scale of the coverage levels, and the button explaining a table."""

	_SCALE: ClassVar[str] = 'class="report-coverage-scale-bottom report-coverage-scale"'

	_LEVELS: ClassVar[dict[Union[int, str], dict[str, str]]] = {
		50:      {"class": "low",   "desc": "poor"},
		80:      {"class": "mid",   "desc": "good"},
		90:      {"class": "high",  "desc": "good"},
		100:     {"class": "full",  "desc": "best"},
		"error": {"class": "error", "desc": "error"}
	}

	def _buildTables(self, options: str = "") -> tuple[str, str]:
		"""
		Build a page with a code coverage table and one with a documentation coverage table, without warnings.

		:param options: Optional, the directives' further options. Default: none.
		:returns:       A 2-tuple consisting of:

		                * The page with the code coverage table.
		                * The page with the documentation coverage table.
		"""
		self._buildReport(
			f"Index\n#####\n\n.. report:code-coverage::\n   :reportid: cov\n{options}",
			documents={"second": f"Second\n######\n\n.. report:doc-coverage::\n   :reportid: doc\n{options}"}
		)
		self.assertEqual([], self._warningLines())

		return self._html("index"), self._html("second")

	@testcase("Below the table")
	def Bottom(self) -> None:
		"""
		Without the option, the scale is below the table, in a common element, with the levels' classes and both marks.

		Builds both coverage tables and checks the scales' classes, levels, marks, and their places.
		"""
		for prefix, html in zip(("codecov", "doccov"), self._buildTables()):
			with self.subTest(prefix=prefix):
				self.assertIn('<div class="report-table-with-legend docutils container">', html)
				self.assertEqual(1, html.count(self._SCALE))
				self.assertIn(f'<table class="report-{prefix}-legend"><tbody><tr class="report-cov-below10">', html)
				self.assertRegex(html, r'style="(left|right): [0-9.]+%">Overall [0-9.]+ %</div>')
				self.assertIn(">Limit 80 %</span>", html)
				self.assertLess(html.index(f'class="report-{prefix}-table'), html.index(self._SCALE))

	@testcase("Above the table")
	def Top(self) -> None:
		"""
		``:legend: top`` draws the scale above the table.

		Builds both coverage tables and checks the scales' places.
		"""
		for prefix, html in zip(("codecov", "doccov"), self._buildTables("   :legend: top\n")):
			with self.subTest(prefix=prefix):
				self.assertNotIn('class="report-table-with-legend', html)
				self.assertLess(
					html.index('class="report-coverage-scale-top report-coverage-scale"'),
					html.index(f'class="report-{prefix}-table')
				)

	@testcase("Without a scale")
	def Hidden(self) -> None:
		"""
		``:legend: none`` draws no scale.

		Builds both coverage tables and checks that the page has the table, but no scale.
		"""
		for prefix, html in zip(("codecov", "doccov"), self._buildTables("   :legend: none\n")):
			with self.subTest(prefix=prefix):
				self.assertIn(f'class="report-{prefix}-table', html)
				self.assertNotIn("report-coverage-scale", html)

	@testcase("Coverage deciding the level")
	def LowerCoverage(self) -> None:
		"""
		The lower one of line and branch coverage colors a row and is marked on the scale; with option
		``:no-branch-coverage:``, it's the line coverage.

		Builds the table of a report, whose files have a lower branch coverage, a lower line coverage and no branches, with
		and without the option, and checks the rows' colors, the mark and the text of the scale.
		"""
		for option, coverage, overall, branches in (
			("",                            "50.0", "report-cov-below60", "report-cov-below30"),
			("   :no-branch-coverage:\n", "66.7", "report-cov-below70", "report-cov-below100")
		):
			with self.subTest(option=option):
				self._build(
					f"Index\n#####\n\n.. report:code-coverage::\n   :reportid: levels\n{option}",
					pyTooling_CodeCoverage_Packages={
						"levels": {"name": "Levels", "xml_report": str(LEVELS), "fail_below": 80, "levels": "default"}
					}
				)

				self.assertEqual([], self._warningLines())
				html = self._html("index")
				self.assertListEqual([
					("package",   overall),
					("directory", overall),
					("file",      branches),
					("file",      "report-cov-below30"),
					("file",      "report-cov-below80"),
					("summary",   overall)
				], findall(r'<tr class="report-(package|directory|file|summary) (report-cov-\w+) ', html))
				self.assertIn(f">Overall {coverage} %</div>", html)
				self.assertIn(f"Overall: {coverage} %, limit: 80 %.", html)

	@testcase("Descriptions of the columns")
	def ColumnTitles(self) -> None:
		"""
		The titles of the columns have tooltips, except the first one's, and the button explaining the table is in the last
		cell of the header's first row.

		Builds a document with the tables of a code coverage report, with and without the branch coverage, and of a
		documentation coverage report. Checks the titles with tooltips, and the cells with the button.
		"""
		self._buildReport(
			"Index\n#####\n\n.. report:code-coverage::\n   :reportid: cov\n\n"
			".. report:code-coverage::\n   :reportid: cov\n   :no-branch-coverage:\n\n"
			".. report:doc-coverage::\n   :reportid: doc\n"
		)

		self.assertEqual([], self._warningLines())
		html =   self._html("index")
		titles = findall(r'<th [^>]*><p><span class="report-column-title" title="([^"]+)">([^<]+)</span>', html)
		lines =  ["Total", "Excluded", "Covered", "Missing", "Coverage"]
		self.assertListEqual(
			[*lines, "Total", "Covered", "Partial", "Missing", "Coverage", *lines, "Total", "Covered", "Missing",
			"Coverage in %"],
			[title for _, title in titles]
		)
		self.assertEqual("Lines that can be executed.", titles[0][0])
		self.assertEqual("Branches that can be taken.", titles[5][0])

		cells = findall(r'<th class="[^"]*report-info-cell[^"]*"[^>]*><p>(?:<span[^>]*>)?([^<]+)(?:</span>)?<button', html)
		self.assertListEqual(["Branches", "Lines", "Coverage in %"], cells)

	@testcase("Info button")
	def Info(self) -> None:
		"""
		The table's header has a button opening a box, which explains the columns the table has.

		Builds a table with and one without branches, and checks the boxes' identifiers and the explained columns.
		"""
		self._buildReport(dedent("""\
			Index
			#####

			.. report:code-coverage::
			   :reportid: cov

			.. report:code-coverage::
			   :reportid: cov
			   :no-branch-coverage:
		"""))

		self.assertEqual([], self._warningLines())
		html =        self._html("index")
		identifiers = findall(r'<button type="button" class="report-info" popovertarget="([^"]+)"', html)
		self.assertEqual(2, len(identifiers))
		self.assertEqual(2, len(set(identifiers)))
		for identifier in identifiers:
			self.assertEqual(1, html.count(f'<span popover class="report-info-box" id="{identifier}">'))

		self.assertEqual(
			1, html.count("The color of a row is the level of its line coverage or branch coverage, whichever is lower.")
		)
		self.assertEqual(1, html.count("The color of a row is the level of its line coverage."))
		self.assertEqual(1, html.count("<b>Partial</b>"))
		self.assertEqual(2, html.count("<b>Missing</b>"))

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the scale as a sentence, and nothing for the button.

		Builds the code coverage table as LaTeX and checks the sentence.
		"""
		self._buildReport("Index\n#####\n\n.. report:code-coverage::\n   :reportid: cov\n", "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("Coverage levels: below 30 \\% almost unused, below 50 \\% poorly used, ", latex)
		self.assertNotIn("Lines that", latex)

	@testcase("Levels")
	def Levels(self) -> None:
		"""
		The scale has a part per level, and its text names neighboring levels with the same description once.

		Creates a scale from levels, two of which share a description, and checks its parts, values and text.
		"""
		scale = CoverageScale.FromLevels(self._LEVELS, 0.875, 0.8, "legend")

		self.assertEqual(
			[(0, 50, "low", "poor"), (50, 80, "mid", "good"), (80, 90, "high", "good"), (90, 100, "full", "best")],
			scale["levels"]
		)
		self.assertAlmostEqual(87.5, scale["coverage"])
		self.assertAlmostEqual(80.0, scale["limit"])
		self.assertEqual(
			"Coverage levels: below 50 % poor, below 90 % good, else best. Overall: 87.5 %, limit: 80 %.", scale.astext()
		)

	@testcase("Single level")
	def SingleLevel(self) -> None:
		"""
		A palette of one level has a text, too.

		Creates a scale from one level and checks its text.
		"""
		scale = CoverageScale.FromLevels({100: {"class": "all", "desc": "any"}}, 0.0, 1.0, "legend")

		self.assertEqual("Coverage levels: any. Overall: 0.0 %, limit: 100 %.", scale.astext())

	@testcase("Wrong parameters")
	def WrongParameters(self) -> None:
		"""
		A parameter which is None, of a wrong type or out of range raises an exception.

		Creates scales with one wrong parameter each and checks the messages.
		"""
		for arguments, exception, message in (
			((None, 0.5, 0.8, "legend"),          ValueError, "Parameter 'levels' is None."),
			(([], 0.5, 0.8, "legend"),            TypeError,  "Parameter 'levels' is not of type 'dict'."),
			(({"error": {}}, 0.5, 0.8, "legend"), ValueError, "Parameter 'levels' has no level above 0 percent."),
			((self._LEVELS, None, 0.8, "legend"), ValueError, "Parameter 'coverage' is None."),
			((self._LEVELS, "50", 0.8, "legend"), TypeError,  "Parameter 'coverage' is not of type 'float' or 'int'."),
			((self._LEVELS, 50.0, 0.8, "legend"), ValueError, "Parameter 'coverage' is out of range 0.0..1.0."),
			((self._LEVELS, 0.5, 80, "legend"),   ValueError, "Parameter 'limit' is out of range 0.0..1.0."),
			((self._LEVELS, 0.5, 0.8, None),      ValueError, "Parameter 'legendClass' is None."),
			((self._LEVELS, 0.5, 0.8, 1),         TypeError,  "Parameter 'legendClass' is not of type 'str'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exception) as context:
					CoverageScale.FromLevels(*arguments)

				self.assertEqual(message, str(context.exception))


@testsuite("Unit test summary legend")
class UnittestLegend(ReportProject):
	"""Option ':legend:' of 'report:unittest-summary': the legend of the status symbols, below or above the table."""

	@testcase("Below the table")
	def Bottom(self) -> None:
		"""
		Without the option, the legend is a paragraph below the table, naming every status symbol.

		Builds a unit test summary and checks the legend's classes, its first and last item, and its place.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<p class="report-unittest-legend report-unittest-legend-bottom">Legend: ', html)
		self.assertIn('<span class="report-unittest-legend-item">✅ passed</span>, ', html)
		self.assertIn('<span class="report-unittest-legend-item">❓ unknown</span></p>', html)
		self.assertEqual(len(UnittestSummary._LEGEND), html.count('class="report-unittest-legend-item"'))
		self.assertLess(html.index('class="report-unittest-table'), html.index('class="report-unittest-legend'))
		self.assertRegex(
			html,
			r'(?s)<div class="report-table-with-legend docutils container">\s*<div class="pytooling-zoom".*'
			r'</div>\s*<p class="report-unittest-legend report-unittest-legend-bottom">.*?</p>\s*</div>'
		)

	@testcase("Above the table")
	def Top(self) -> None:
		"""
		``:legend: top`` draws the legend above the table.

		Builds a unit test summary and checks the legend's class and its place.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n   :legend: top\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<p class="report-unittest-legend report-unittest-legend-top">Legend: ', html)
		self.assertLess(html.index('class="report-unittest-legend'), html.index('class="report-unittest-table'))

	@testcase("Without a legend")
	def Hidden(self) -> None:
		"""
		``:legend: none`` draws no legend.

		Builds a unit test summary and checks that the page has the table, but no legend.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n   :legend: none\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('class="report-unittest-table', html)
		self.assertNotIn('class="report-unittest-legend', html)

	@testcase("Unknown position")
	def UnknownPosition(self) -> None:
		"""
		A position other than ``top``, ``bottom`` or ``none`` is an error of the directive's option.

		Builds a unit test summary with ``:legend: left`` and checks the error.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n   :legend: left\n")

		warnings = "\n".join(self._warningLines())
		self.assertIn('Error in "report:unittest-summary" directive:', warnings)
		self.assertIn("'left' is not a valid LegendPosition.", warnings)

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the legend too, on the table's landscape page.

		Builds a unit test summary as LaTeX and checks that the legend is between the landscape environment's begin and end.
		"""
		self._buildReport("Index\n#####\n\n.. report:unittest-summary::\n   :reportid: ut\n", "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		legend = latex.index("Legend: ")
		self.assertLess(latex.index("\\begin{landscape}"), legend)
		self.assertLess(legend, latex.index("\\end{landscape}"))
