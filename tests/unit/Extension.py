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
Unit tests for the Sphinx extension :mod:`pyTooling.Sphinx`, each built in a small Sphinx project.
"""
from html                          import unescape
from io                            import StringIO
from logging                       import getLogger
from os                            import sep
from pathlib                       import Path
from re                            import DOTALL, findall, search, sub
from sys                           import platform
from tempfile                      import TemporaryDirectory
from textwrap                      import dedent
from typing                        import Any, Optional as Nullable
from unicodedata                   import unidata_version
from unittest.mock                 import MagicMock
from warnings                      import catch_warnings, filterwarnings

from docutils                      import nodes
from sphinx.ext.graphviz           import graphviz
from sphinx.testing.util           import SphinxTestApp
from sphinx.util.console           import strip_colors

from pyTooling.Common              import readResourceFile
from pyTooling.Testing             import Testcase, testsuite, testcase

from pyTooling.Sphinx              import __version__, LATEX_PACKAGE, NODES, REPORT_ROLES, SUBSTITUTIONS, \
                                          scaleColumnWidths, setup, HTML, LaTeX, Resources
from pyTooling.Sphinx.Abbreviation import ROLES as ABBREVIATION_ROLES, AbbreviationDomain
from pyTooling.Sphinx.Drawing      import DrawingFormat
from pyTooling.Sphinx.Node         import Drawing, Landscape
from pyTooling.Sphinx.Roles        import BREAK_ROLES, COPY_ROLE, DOI_ROLE, PYTHON_CODE_ROLE, STYLE_ROLES
from pyTooling.Sphinx.SchemaGraph  import DotGraph


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Project(Testcase):
	"""Base-class of the testcases: a temporary directory holding a Sphinx project per testcase."""

	_directory: TemporaryDirectory
	_path:      Path
	_warnings:  StringIO

	def setUp(self) -> None:
		self._directory = TemporaryDirectory()
		self._path = Path(self._directory.name)
		(self._path / "src").mkdir()

	def tearDown(self) -> None:
		self._directory.cleanup()

	def _build(
		self,
		index: str,
		builder: str = "html",
		documents: Nullable[dict[str, str]] = None,
		parallel: int = 0,
		conf: str = "",
		freshEnvironment: bool = True,
		**config: Any
	) -> "SphinxTestApp":
		"""
		Write the documents and build the project.

		A file whose content is unchanged isn't written again, so an incremental build doesn't read it again.

		:param index:            Content of the document ``index``.
		:param builder:          Optional, name of the builder. Default: ``"html"``.
		:param documents:        Optional, more documents, keyed by name; ``index`` lists them in a hidden toctree.
		:param parallel:         Optional, number of processes reading in parallel; ``0`` reads serially.
		:param conf:             Optional, Python code appended to :file:`conf.py`. Default: ``""``.
		:param freshEnvironment: Optional, ``False`` reads only the documents changed since the last build of the
		                         testcase. Default: ``True``.
		:param config:           Configuration values overriding the defaults.
		:returns:                The Sphinx application after the build.
		"""
		def writeFile(file: Path, content: str) -> None:
			"""
			Nested function writing a file of the project, unless it holds the content already.

			:param file:    The file.
			:param content: The file's content.
			"""
			if not file.exists() or file.read_text(encoding="utf-8") != content:
				file.write_text(content, encoding="utf-8")

		source = self._path / "src"
		writeFile(source / "conf.py", f'extensions = ["pyTooling.Sphinx"]\n{conf}')
		if documents is not None:
			index += "\n.. toctree::\n   :hidden:\n\n" + "".join(f"   {name}\n" for name in documents)
			for name, content in documents.items():
				writeFile(source / f"{name}.rst", content)

		writeFile(source / "index.rst", index)

		self._warnings = StringIO()
		try:
			app = SphinxTestApp(
				builder, source, self._path / "build", freshenv=freshEnvironment, confoverrides=config, status=StringIO(),
				warning=self._warnings, parallel=parallel
			)
			try:
				with catch_warnings():
					# Sphinx forks its reading processes; in a multi-threaded process, like a pytest-xdist worker, Python
					# warns about fork(), and pytest turns a DeprecationWarning into an error.
					filterwarnings("ignore", r"This process .* is multi-threaded, use of fork\(\)", DeprecationWarning)
					app.build()
			finally:
				app.cleanup()
		finally:
			# Sphinx doesn't remove its log handlers. They refer to the application, also if its initialization failed.
			getLogger("sphinx").handlers.clear()

		return app

	def _html(self, name: str) -> str:
		"""
		Read a built page.

		:param name: Name of the document.
		:returns:    The page's HTML.
		"""
		return (self._path / "build" / "html" / f"{name}.html").read_text(encoding="utf-8")

	def _warningLines(self) -> list[str]:
		"""
		Return the warnings of the last build, without the temporary directory's path and with ``/`` as path separator.

		The temporary directory is removed as given and as resolved, e.g. below ``/private/var`` on macOS.

		:returns: One line per warning.
		"""
		prefixes = sorted({str(self._path), str(self._path.resolve())}, key=len, reverse=True)
		lines = []
		for line in self._warnings.getvalue().splitlines():
			line = strip_colors(line)
			for prefix in prefixes:
				line = line.replace(f"{prefix}{sep}", "").replace(f"{prefix}/", "")
			lines.append(line.replace("\\", "/") if sep == "\\" else line)

		return lines


@testsuite("Widths of columns")
class ColumnWidths(Testcase):
	"""The relative widths of a table's columns as numbers of characters."""

	@testcase("Scaled")
	def Scaled(self) -> None:
		"""
		Relative widths are scaled by a common factor, so the longest title in relation to its width fits.

		Scales widths 5 and 1, with and without a column leaving its width to the writer.
		"""
		self.assertEqual([40, 8], scaleColumnWidths((("Name", 5), ("Coverage", 1))))
		self.assertEqual([40, None, 8], scaleColumnWidths((("Name", 5), ("Description", None), ("Coverage", 1))))

	@testcase("Wide enough")
	def Unchanged(self) -> None:
		"""
		Widths, into which each title fits, aren't changed.

		Checks two wide columns, no column, and a column without a title.
		"""
		self.assertEqual([10, 45], scaleColumnWidths((("Icon", 10), ("Name", 45))))
		self.assertEqual([], scaleColumnWidths(()))
		self.assertEqual([2], scaleColumnWidths((("", 2), )))


@testsuite("Extension registration")
class Registration(Project):
	"""What the extension registers with Sphinx."""

	@testcase("Extension metadata")
	def Metadata(self) -> None:
		"""
		The extension reports its version and is safe for parallel reading.

		Builds an empty project with the extension and checks the build has no warnings, the version Sphinx reports is the
		package's '__version__', and 'parallel_read_safe' is set.
		"""
		app = self._build("Index\n#####\n")

		self.assertEqual([], self._warningLines())
		self.assertEqual(__version__, app.extensions["pyTooling.Sphinx"].version)
		self.assertTrue(app.extensions["pyTooling.Sphinx"].parallel_read_safe)

	@testcase("Error of a directive, reading in parallel")
	def ErrorInParallel(self) -> None:
		"""
		A directive's error is logged with its traceback, also if a process reading documents in parallel sends it.

		Builds two documents with two processes, one of them naming a report which isn't configured.
		"""
		if platform == "win32":
			self.skipTest("Sphinx reads documents in parallel only on platforms with fork().")

		page = "Page\n####\n\n"
		self._build(
			"Index\n#####\n", parallel=2,
			documents={"one": f"{page}.. report:unittest-summary::\n   :reportid: unknown\n", "two": page}
		)

		lines = self._warningLines()
		self.assertIn("ERROR:   ReportExtensionError: No unit testing configuration item for 'unknown'.", lines)
		self.assertIn("Traceback (most recent call last):", lines)
		self.assertIn("Page", self._html("one"))

	@testcase("Registered roles and directives")
	def RolesAndDirectives(self) -> None:
		"""
		The extension's setup() registers every role and directive it brings.

		Calls setup() with a mocked application and compares the names passed to 'add_role' and 'add_directive' with the
		style, break, code, DOI, abbreviation and unit test roles and the seven directives, and checks the abbreviation
		domain is added.
		"""
		app = MagicMock()
		metadata = setup(app)

		roles = {call.args[0] for call in app.add_role.call_args_list}
		directives = {call.args[0] for call in app.add_directive.call_args_list}
		self.assertEqual(
			{
				*STYLE_ROLES, *BREAK_ROLES, PYTHON_CODE_ROLE, COPY_ROLE, DOI_ROLE, *ABBREVIATION_ROLES, *REPORT_ROLES
			},
			roles
		)
		self.assertEqual(
			{
				"condensed-class", "dependency-table", "jsonschema-graph", "xmlschema-graph", "shields", "tree", "class-tree",
				"class-diagram", "unicode-table", "abbreviations"
			},
			directives
		)
		app.add_domain.assert_any_call(AbbreviationDomain)
		self.assertEqual(__version__, metadata["version"])

	@testcase("Registered nodes")
	def Nodes(self) -> None:
		"""
		The extension's setup() registers every node in NODES with its visitors.

		Calls setup() with a mocked application and compares the arguments passed to 'add_node' with NODES: HTML visitors
		for every node, LaTeX visitors where NODES has them.
		"""
		app = MagicMock()
		setup(app)

		registered = [(call.args[0], call.kwargs) for call in app.add_node.call_args_list]
		expected = [(entry["node"], {key: entry[key] for key in ("html", "latex") if key in entry}) for entry in NODES]
		self.assertEqual(expected, registered)

	@testcase("Landscape node")
	def Landscape(self) -> None:
		"""
		The 'Landscape' node is registered with visitors for HTML and LaTeX.

		Looks up 'Landscape' in NODES and checks it carries the visitors of 'pyTooling.Sphinx.HTML' and
		'pyTooling.Sphinx.LaTeX'.
		"""
		entry = next(entry for entry in NODES if entry["name"] == "Landscape")

		self.assertIs(Landscape, entry["node"])
		self.assertEqual((HTML.visit_Landscape, HTML.depart_Landscape), entry["html"])
		self.assertEqual((LaTeX.visit_Landscape, LaTeX.depart_Landscape), entry.get("latex"))

	@testcase("Substitutions in the prolog")
	def Substitutions(self) -> None:
		"""
		The extension adds its substitutions to 'rst_prolog'.

		Builds an empty project and checks the configured prolog contains 'SUBSTITUTIONS'.
		"""
		app = self._build("Index\n#####\n")

		self.assertIn(SUBSTITUTIONS, app.config.rst_prolog)

	@testcase("Substitution files in the prolog")
	def Substitutions_Files(self) -> None:
		"""
		The prolog includes docutils' substitution files 'isonum.txt' and 'mmlalias.txt'.

		Builds a page using '|rarr|' and '|copy|' without a project prolog and checks both are replaced, without warnings.
		"""
		self._build("Index\n#####\n\nArrow |rarr| and |copy|.\n")

		html = self._html("index")
		self.assertIn("Arrow \u2192 and \u00a9.", html)
		self.assertListEqual([], self._warningLines())

	@testcase("Substitutions the project defines")
	def Substitutions_ProjectDefinition(self) -> None:
		"""
		A substitution the project's prolog defines already is not appended: the project's definition stays.

		Builds a page with a project prolog defining '|br|' as raw HTML and checks that definition is used, without a
		duplicate definition error.
		"""
		app = self._build(
			"Index\n#####\n\nA |br| B\n",
			rst_prolog='.. |br| raw:: html\n\n   <br class="project" />\n'
		)

		self.assertIn('<br class="project" />', self._html("index"))
		self.assertNotIn(".. |br| replace::", app.config.rst_prolog)
		self.assertListEqual([], self._warningLines())

	@testcase("Substitution files the project includes")
	def Substitutions_ProjectInclude(self) -> None:
		"""
		A substitution file the project's prolog includes already is not included a second time.

		Builds a page with a project prolog including 'isonum.txt' and checks '|rarr|' is replaced, without duplicate
		definition errors, and the file is included once.
		"""
		app = self._build("Index\n#####\n\nArrow |rarr|.\n", rst_prolog=".. include:: <isonum.txt>\n")

		self.assertIn("Arrow \u2192.", self._html("index"))
		self.assertEqual(1, app.config.rst_prolog.count(".. include:: <isonum.txt>"))
		self.assertListEqual([], self._warningLines())


@testsuite("Rendering in a document")
class Rendering(Project):
	"""What the extension's roles and stylesheet put into a built page."""

	@testcase("Style roles")
	def StyleRoles(self) -> None:
		"""
		The style, diff, code and break roles render without warnings.

		Builds a document using ':red:', ':addition:', ':pycode:' and '|br|', and checks the page holds their output, e.g.
		the CSS class 'colorred'.
		"""
		self._build("Index\n#####\n\n:red:`red` :addition:`added` :pycode:`print(1)` line|br|break\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('class="colorred"', html)
		self.assertIn("added", html)
		self.assertIn("print", html)

	@testcase("Copy role")
	def CopyRole(self) -> None:
		"""
		A snippet is a literal with a button copying it; characters with a meaning in HTML and backslashes are kept.

		Builds two snippets, and compares the text shown with the text copied.
		"""
		self._build("Index\n#####\n\n:copy:`git clone <url> \"a & b\"` and :copy:`C:\\Tools\\GHDL`\n")

		self.assertEqual([], self._warningLines())
		html =     self._html("index")
		pattern =  r'<code[^>]*>(.*?)</code><button[^>]*aria-label="Copy to clipboard"[^>]*data-copy="([^"]*)"'
		snippets = [
			(unescape(sub(r"<[^>]*>", "", shown)), unescape(copied)) for shown, copied in findall(pattern, html, DOTALL)
		]
		self.assertListEqual([
			('git clone <url> "a & b"', 'git clone <url> "a & b"'),
			("C:\\Tools\\GHDL",         "C:\\Tools\\GHDL")
		], snippets)

	@testcase("Copy role in a heading")
	def CopyRole_Heading(self) -> None:
		"""The heading has a button, but not the link to it in the table of contents."""
		self._build("Index\n#####\n\n.. contents::\n\nRun :copy:`make`\n****************\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertEqual(1, html.count('data-copy="make"'))
		self.assertRegex(html, r'<h2>.*Run <code[^>]*>.*?</code><button[^>]*data-copy="make"')

	@testcase("Copy role in LaTeX")
	def CopyRole_LaTeX(self) -> None:
		"""LaTeX has the literal without a button."""
		self._build("Index\n#####\n\nRun :copy:`make html` now.\n", builder="latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("Run \\sphinxcode{\\sphinxupquote{make html}} now.", latex)

	@testcase("Copy buttons of code blocks")
	def CopyButtons(self) -> None:
		"""
		The script adding the buttons is left out by the configuration, or if extension 'sphinx_copybutton' is loaded.

		Builds a page with and without the script. A module without content replaces the other extension.
		"""
		(self._path / "sphinx_copybutton.py").write_text("def setup(sphinx):\n\treturn {}\n", encoding="utf-8")
		load = f"import sys\nsys.path.insert(0, {str(self._path)!r})\nextensions.append('sphinx_copybutton')\n"
		for conf, count in (
			("",                                1),
			("pyTooling_CopyButtons = False\n", 0),
			(load,                              0)
		):
			with self.subTest(conf=conf):
				self._build("Index\n#####\n", conf=conf)

				self.assertEqual([], self._warningLines())
				self.assertEqual(
					count, len(findall(r'<script src="_static/CopyCode\.[0-9a-f]{32}\.js', self._html("index")))
				)

	@testcase("DOI role")
	def DOIRole(self) -> None:
		"""
		A DOI becomes a link to its resolver, ``doi:`` and the identifier as text; an explicit title replaces the text.
		"""
		self._build("Index\n#####\n\n:doi:`10.1016/0020-0190(93)90079-O` and :doi:`Gansner et al. <10.1109/32.221135>`\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('href="https://doi.org/10.1016/0020-0190(93)90079-O"', html)
		self.assertIn(">doi:10.1016/0020-0190(93)90079-O<", html)
		self.assertIn('href="https://doi.org/10.1109/32.221135"', html)
		self.assertIn(">Gansner et al.<", html)
		self.assertIn("doi", search(r'<a class="([^"]*)" href="https://doi.org/10.1109', html).group(1).split())

	@testcase("DOI role, not a DOI")
	def DOIRole_Invalid(self) -> None:
		"""
		An identifier not of a DOI's form is reported as a warning and written as text, without a link.
		"""
		self._build("Index\n#####\n\n:doi:`doi:10.1109/32.221135`\n")

		warnings = self._warningLines()
		self.assertEqual(1, len(warnings))
		self.assertIn("'doi:10.1109/32.221135' is not a DOI: expected '10.<registrant>/<suffix>'", warnings[0])
		self.assertNotIn("https://doi.org/", self._html("index"))

	@testcase("DOI role in LaTeX")
	def DOIRole_LaTeX(self) -> None:
		"""
		The LaTeX builder writes the link as ``\\sphinxhref``, Sphinx' wrapper of ``\\href``.
		"""
		self._build("Index\n#####\n\n:doi:`10.1109/32.221135`\n", builder="latex")

		self.assertEqual([], self._warningLines())
		tex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn(r"\sphinxhref{https://doi.org/10.1109/32.221135}{doi:10.1109/32.221135}", tex)

	@testcase("Parallel build")
	def Parallel(self) -> None:
		"""
		A project builds with parallel readers, which makes Sphinx merge every domain's data.

		Builds seven documents with two processes - Sphinx reads in parallel from six documents on - and checks there is
		no warning, and the documents were built.
		"""
		documents = {f"doc{number}": f"Document {number}\n##########\n\n:acs:`FSM`\n" for number in range(6)}
		self._build(
			"Index\n#####\n\n.. abbreviations::\n\n   FSM\n      :long: finite-state machine\n",
			documents=documents,
			parallel=2
		)

		self.assertEqual([], self._warningLines())
		self.assertIn('href="index.html#abbreviation-FSM"', self._html("doc5"))

	@testcase("Stylesheet linked")
	def Stylesheet(self) -> None:
		"""
		Every page links the extension's stylesheet.

		Builds an empty project and checks the page links 'pyTooling.css' under the hashed name Sphinx gives a static
		file.
		"""
		self._build("Index\n#####\n")

		html = self._html("index")
		self.assertRegex(html, r'_static/pyTooling\.[0-9a-f]{32}\.css')

	@testcase("Script linked")
	def Script(self) -> None:
		"""
		Every page links the extension's script, which gives the copy buttons their function.

		Builds an empty project and checks the page links 'pyTooling.js' under the hashed name Sphinx gives a static file.
		"""
		self._build("Index\n#####\n")

		html = self._html("index")
		self.assertRegex(html, r'<script src="_static/pyTooling\.[0-9a-f]{32}\.js')

	@testcase("LaTeX package")
	def LaTeXPackage(self) -> None:
		"""
		A LaTeX build gets the extension's LaTeX package: the file in the build directory, loaded by the document.

		Builds a document using ':strike:' and ':underline:' as LaTeX, and checks the package file equals the resource,
		the document loads it and writes both roles with their commands. An HTML build gets no package file.
		"""
		self._build("Index\n#####\n\n:strike:`gone` :underline:`stressed`\n", "latex")

		self.assertEqual([], self._warningLines())
		latexDirectory = self._path / "build" / "latex"
		package = (latexDirectory / f"{LATEX_PACKAGE}.sty").read_text(encoding="utf-8")
		self.assertEqual(readResourceFile(Resources, f"{LATEX_PACKAGE}.sty"), package)
		self.assertIn("\\RequirePackage[normalem]{ulem}", package)
		latex = next(latexDirectory.glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn(f"\\usepackage{{{LATEX_PACKAGE}}}", latex)
		self.assertIn("\\DUrole{strike}{gone} \\DUrole{underline}{stressed}", latex)

		self._build("Index\n#####\n")

		self.assertFalse((self._path / "build" / "html" / f"{LATEX_PACKAGE}.sty").exists())


@testsuite("Read the Docs style")
class ReadTheDocsStyle(Project):
	"""The stylesheet with the common look, which a configuration value switches on."""

	def _Stylesheets(self) -> list[str]:
		"""
		Return the names of the stylesheets a page links.

		:returns: The names without directory, hash and checksum, in the order of the page.
		"""
		links = findall(r'<link rel="stylesheet"[^>]* href="[^"]*/([^"/]+?)(?:\?[^"]*)?"', self._html("index"))
		return [f"{name.split('.')[0]}.css" for name in links]

	@testcase("Off by default")
	def Default(self) -> None:
		"""
		Without the configuration value, the stylesheet is neither installed nor linked.

		Builds a page and checks the linked stylesheets.
		"""
		self._build("Index\n#####\n")

		self.assertEqual([], self._warningLines())
		self.assertIn("pyTooling.css", self._Stylesheets())
		self.assertNotIn("ReadTheDocs.css", self._Stylesheets())
		self.assertEqual([], list((self._path / "build" / "html" / "_static").glob("ReadTheDocs.*.css")))

	@testcase("Switched on")
	def SwitchedOn(self) -> None:
		"""
		The stylesheet is linked behind the theme's one, and before the project's own, whose rules have priority.

		Builds a page with a stylesheet of the project, and with a theme, which comes with Sphinx.
		"""
		(self._path / "src" / "_static").mkdir()
		(self._path / "src" / "_static" / "override.css").write_text(":root {}\n", encoding="utf-8")
		self._build(
			"Index\n#####\n", html_theme="classic", html_static_path=["_static"], html_css_files=["override.css"],
			pyTooling_ReadTheDocsStyle=True
		)

		self.assertEqual([], self._warningLines())
		order = [name for name in self._Stylesheets() if name in ("classic.css", "ReadTheDocs.css", "override.css")]
		self.assertEqual(["classic.css", "ReadTheDocs.css", "override.css"], order)
		self.assertEqual(1, len(list((self._path / "build" / "html" / "_static").glob("ReadTheDocs.*.css"))))


@testsuite("LaTeX defaults")
class LaTeXDefaults(Project):
	"""The table style and the nesting depth of lists, which the extension sets unless 'conf.py' sets them."""

	@testcase("Defaults")
	def Defaults(self) -> None:
		"""
		A project setting neither gets tables in style 'booktabs' only, and lists nesting up to 10 levels.

		Builds an empty project as LaTeX and checks the options passed to package 'sphinx'.
		"""
		self._build("Index\n#####\n", "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\PassOptionsToPackage{booktabs}{sphinx}", latex)
		self.assertNotIn("colorrows", latex)
		self.assertRegex(latex, r"\\usepackage\[,[^]]*maxlistdepth=10[^]]*\]\{sphinx\}")

	@testcase("Set in conf.py")
	def ConfPy(self) -> None:
		"""
		A project setting both in 'conf.py' keeps its values.

		Builds an empty project as LaTeX with 'colorrows' and a nesting depth of 6.
		"""
		self._build(
			"Index\n#####\n", "latex",
			conf='latex_table_style = ["booktabs", "colorrows"]\nlatex_elements = {"maxlistdepth": "6"}\n'
		)

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\PassOptionsToPackage{colorrows}{sphinx}", latex)
		self.assertRegex(latex, r"\\usepackage\[,[^]]*maxlistdepth=6[^]]*\]\{sphinx\}")

	@testcase("Set on the command line")
	def Overrides(self) -> None:
		"""
		A table style set on the command line ('-D') is kept.

		Builds an empty project as LaTeX with the table style 'borderless'.
		"""
		self._build("Index\n#####\n", "latex", latex_table_style=["borderless"])

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\PassOptionsToPackage{borderless}{sphinx}", latex)
		self.assertNotIn("\\PassOptionsToPackage{booktabs}{sphinx}", latex)


@testsuite("Trees in a document")
class TreeRendering(Project):
	"""What the 'tree' directive puts into a built page, in HTML and in LaTeX."""

	_document = (
		"Index\n#####\n\n"
		".. _target:\n\n"
		"Target\n******\n\n"
		".. tree::\n"
		"   :root-icon: U+1F4E6\n"
		"   :leaf-icon: U+1F4C4\n"
		"   :icons:     > U+1F4C1\n"
		"{options}"
		"\n"
		"   - root\n"
		"     - node\n"
		"       - see :ref:`target`\n"
		"     > empty\n"
	)

	@testcase("HTML")
	def HTML(self) -> None:
		"""
		An entry with children is a 'details' element with both expander icons; every entry has its kind's class.

		Builds a tree with a root, a node, a leaf linking to a label and a leaf with a declared marker, and checks the
		page.
		"""
		self._build(self._document.format(options=""))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<ul class="pytooling-tree">', html)
		self.assertIn('<li class="tree-root tree-expandable"><details open><summary>', html)
		self.assertIn('<span class="tree-expander tree-expanded" aria-hidden="true">\u25be</span>', html)
		self.assertIn('<span class="tree-expander tree-collapsed" aria-hidden="true">\u25b8</span>', html)
		self.assertIn(
			'<span class="tree-icon" aria-hidden="true">\U0001f4e6</span><span class="tree-text">root</span>', html
		)
		self.assertIn('<li class="tree-node tree-expandable"><details open>', html)
		self.assertIn('<a class="reference internal" href="#target">', html)
		self.assertIn(
			'<li class="tree-leaf"><span class="tree-expander" aria-hidden="true"></span>'
			'<span class="tree-icon" aria-hidden="true">\U0001f4c1</span><span class="tree-text">empty</span></li>',
			html
		)

	@testcase("Expanded levels")
	def ExpandedLevels(self) -> None:
		"""
		':expanded-levels:' expands that many levels and collapses the rest.

		Builds the tree with one expanded level and checks the root is open and the node isn't.
		"""
		self._build(self._document.format(options="   :expanded-levels: 1\n"))

		self.assertEqual([], self._warningLines())

		html = self._html("index")
		self.assertIn('<li class="tree-root tree-expandable"><details open>', html)
		self.assertIn('<li class="tree-node tree-expandable"><details><summary>', html)

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX renders the tree as nested bullet lists, without icons.

		Builds the tree as LaTeX and checks the three nested 'itemize' environments and that no icon is written.
		"""
		self._build(self._document.format(options=""), "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertEqual(3, latex.count("\\begin{itemize}"))
		self.assertNotIn("\U0001f4e6", latex)
		self.assertNotIn("\u25be", latex)

	@testcase("Content error")
	def ContentError(self) -> None:
		"""
		A mistake in the content is reported at the directive's line.

		Builds a tree whose content isn't an entry, and checks the warning.
		"""
		self._build("Index\n#####\n\n.. tree::\n\n   root\n")

		self.assertEqual(
			["src/index.rst:4: ERROR: tree: 'root' is not an entry, which starts with '- '. [docutils]"],
			self._warningLines()
		)

	@testcase("Error in an entry")
	def EntryError(self) -> None:
		"""
		A mistake in an entry's text is reported at the entry's line.

		Builds a tree whose second entry uses an unknown role, and checks the warning names line 7.
		"""
		self._build("Index\n#####\n\n.. tree::\n\n   - root\n     - :unknown:`x`\n")

		self.assertEqual(
			['src/index.rst:7: ERROR: Unknown interpreted text role "unknown". [docutils]'],
			self._warningLines()
		)


@testsuite("Trees with descriptions in a document")
class TreeDescriptionRendering(Project):
	"""What the 'tree' directive puts into a built page for entries with descriptions, in HTML, text and LaTeX."""

	_document = (
		"Index\n#####\n\n"
		".. tree::\n"
		"   :leaf-icon: U+1F4C4\n"
		"\n"
		"   - root     | the root\n"
		"     - node\n"
		"       - leaf | e.g. ``leaf.py``\n"
	)

	@testcase("HTML")
	def HTML(self) -> None:
		"""
		Every entry is a row of the label and the description, which is empty for an entry without one; the roots state
		the column's width, each row its level, and the separator isn't written.

		Builds a tree with a described root, a node without description and a described leaf with an icon, and checks
		the page.
		"""
		self._build(self._document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn(
			'<li class="tree-root tree-expandable" style="--pyTooling-tree-column: '
			'calc(var(--pyTooling-tree-expander-width) + max(4ch, calc(1 * var(--pyTooling-tree-level) + 4ch), '
			'calc(2 * var(--pyTooling-tree-level) + 7ch)))"><details open><summary>'
			'<span class="tree-row" style="--pyTooling-tree-depth: 0"><span class="tree-label">'
			'<span class="tree-expander tree-expanded" aria-hidden="true">\u25be</span>',
			html
		)
		self.assertIn(
			'<span class="tree-text">root</span></span><span class="tree-description">the root</span></span></summary>',
			html
		)
		self.assertIn(
			'<li class="tree-node tree-expandable"><details open><summary>'
			'<span class="tree-row" style="--pyTooling-tree-depth: 1"><span class="tree-label">',
			html
		)
		self.assertIn(
			'<span class="tree-text">node</span></span><span class="tree-description"></span></span></summary>', html
		)
		self.assertIn(
			'<li class="tree-leaf"><span class="tree-row" style="--pyTooling-tree-depth: 2"><span class="tree-label">'
			'<span class="tree-expander" aria-hidden="true"></span>'
			'<span class="tree-icon" aria-hidden="true">\U0001f4c4</span><span class="tree-text">leaf</span></span>'
			'<span class="tree-description">e.g. <code class="docutils literal notranslate"><span class="pre">leaf.py</span>'
			'</code></span></span></li>',
			html
		)
		self.assertNotIn("\u2013", html)

	@testcase("Text")
	def Text(self) -> None:
		"""
		A format without visitors of its own writes the description behind the entry's text and an en dash.

		Builds the tree as plain text and checks each entry's line.
		"""
		self._build(self._document, "text")

		self.assertEqual([], self._warningLines())
		text = (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		self.assertIn("* root \u2013 the root\n", text)
		self.assertIn("  * node\n", text)
		self.assertIn('    * leaf \u2013 e.g. "leaf.py"\n', text)

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the description behind the entry's text and an en dash.

		Builds the tree as LaTeX and checks the root's and the leaf's item.
		"""
		self._build(self._document, "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("root \\textendash{} the root", latex)
		self.assertIn("leaf \\textendash{} e.g. \\sphinxcode{\\sphinxupquote{leaf.py}}", latex)

	@testcase("Error in a description")
	def DescriptionError(self) -> None:
		"""
		A mistake in a description is reported at the entry's line.

		Builds a tree whose second entry's description uses an unknown role, and checks the warning names line 7.
		"""
		self._build("Index\n#####\n\n.. tree::\n\n   - root\n     - child | :unknown:`x`\n")

		self.assertEqual(
			['src/index.rst:7: ERROR: Unknown interpreted text role "unknown". [docutils]'],
			self._warningLines()
		)


@testsuite("Trees with a legend in a document")
class TreeLegendRendering(Project):
	"""What the 'tree' directive puts into a built page for icons with texts: a legend in HTML, none in text and LaTeX."""

	_document = (
		"Index\n#####\n\n"
		".. tree::\n"
		"{options}"
		"   :root-icon: U+1F4E6 | package\n"
		"   :node-icon: U+1F4C1 | directory\n"
		"   :leaf-icon: U+1F4C4\n"
		"   :icons:     > U+1F4C1 | directory\n"
		"               # U+1F40D | Python module, see :ref:`genindex`\n"
		"\n"
		"   - root\n"
		"     - node\n"
		"       # module.py\n"
		"     > empty\n"
	)

	_legend = (
		'<p aria-hidden="true" class="pytooling-tree-legend tree-legend-{position}">'
		'<span class="tree-legend-item"><span class="tree-icon">\U0001f4e6</span>'
		'<span class="tree-text">package</span></span>'
		'<span class="tree-legend-item"><span class="tree-icon">\U0001f4c1</span>'
		'<span class="tree-text">directory</span></span>'
		'<span class="tree-legend-item"><span class="tree-icon">\U0001f40d</span>'
		'<span class="tree-text">Python module, see '
		'<a class="reference internal" href="genindex.html"><span class="std std-ref">Index</span></a></span></span></p>'
	)

	@testcase("Below the tree")
	def Bottom(self) -> None:
		"""
		By default, the legend follows the tree: an item per icon with a text, in the order declared; an icon declared
		twice with the same text has one item, and an icon without a text none.

		Builds a tree whose node and marker '>' share the folder with the same text, and whose leaves have no text, and
		checks the legend follows the tree.
		"""
		self._build(self._document.format(options=""))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		legend = self._legend.format(position="bottom")
		self.assertIn(legend, html)
		self.assertLess(html.index('<ul class="pytooling-tree">'), html.index(legend))
		self.assertNotIn('<span class="tree-icon">\U0001f4c4</span>', html)

	@testcase("Above the tree")
	def Top(self) -> None:
		"""
		':legend: top' puts the legend in front of the tree.

		Builds the tree with the legend at the top and checks it precedes the tree.
		"""
		self._build(self._document.format(options="   :legend:    top\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		legend = self._legend.format(position="top")
		self.assertIn(legend, html)
		self.assertLess(html.index(legend), html.index('<ul class="pytooling-tree">'))

	@testcase("No legend")
	def NoLegend(self) -> None:
		"""
		':legend: none' draws no legend, but the icons.

		Builds the tree without legend and checks the page.
		"""
		self._build(self._document.format(options="   :legend:    none\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertNotIn("pytooling-tree-legend", html)
		self.assertIn('<span class="tree-icon" aria-hidden="true">\U0001f40d</span>', html)

	@testcase("Two texts for one icon")
	def Conflict(self) -> None:
		"""
		An icon declared with two different texts is rejected: the legend would contradict itself.

		Builds a tree whose node and marker share the folder with different texts, and checks the error.
		"""
		self._build(
			"Index\n#####\n\n.. tree::\n   :node-icon: U+1F4C1 | directory\n   :icons: > U+1F4C1 | folder\n\n   - root\n"
		)

		self.assertEqual(
			["src/index.rst:4: ERROR: tree: Icon '\U0001f4c1' has two texts: 'directory' and 'folder'. [docutils]"],
			self._warningLines()
		)

	@testcase("Legend without texts")
	def NoTexts(self) -> None:
		"""
		':legend:' with no icon having a text draws no legend, and is warned about.

		Builds a tree with ':legend: top' and icons without texts, and checks the warning.
		"""
		self._build("Index\n#####\n\n.. tree::\n   :legend: top\n   :leaf-icon: U+1F4C4\n\n   - root\n")

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: tree: ':legend: top' without an icon having a text draws no legend. [docutils]"
			],
			self._warningLines()
		)
		self.assertNotIn("pytooling-tree-legend", self._html("index"))

	@testcase("Text")
	def Text(self) -> None:
		"""
		Plain text draws no icons in a tree, so it has no legend.

		Builds the tree as plain text and checks the legend's texts are missing.
		"""
		self._build(self._document.format(options=""), "text")

		self.assertEqual([], self._warningLines())
		text = (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		self.assertIn("* root\n", text)
		self.assertNotIn("directory", text)
		self.assertNotIn("Python module", text)

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX draws no icons in a tree, so it has no legend.

		Builds the tree as LaTeX and checks the legend's texts are missing.
		"""
		self._build(self._document.format(options=""), "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("root", latex)
		self.assertNotIn("directory", latex)
		self.assertNotIn("Python module", latex)


@testsuite("Unicode tables in a document")
class UnicodeTableRendering(Project):
	"""What the 'unicode-table' directive puts into a built page: in HTML with copy buttons, in LaTeX without icons."""

	_document = (
		"Index\n#####\n\n"
		".. unicode-table::\n"
		"   :class: icons\n"
		"\n"
		"   U+1F4E6       | the *package*\n"
		"   U+2699 U+FE0F\n"
	)

	@staticmethod
	def _button(copy: str, label: str) -> str:
		"""
		Return the opening tag of a copy button, as HTML writes it.

		:param copy:  The text the button copies.
		:param label: The button's label.
		:returns:     The tag.
		"""
		return (
			f'<button aria-label="{label}" class="pytooling-copy" data-copy="{copy}" title="{label}" type="button">'
			'<svg class="copy-icon"'
		)

	@testcase("HTML")
	def HTML(self) -> None:
		"""
		A row per icon: the icon and its code points, each with a copy button, its name, and its description.

		Builds a table of a package with a description and a gear with a variation selector, and checks the page.
		"""
		self._build(self._document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<table class="pytooling-unicode-table icons docutils align-default">', html)
		self.assertIn(
			'<th class="head"><p>Icon</p></th>\n<th class="head"><p>Name</p></th>\n'
			'<th class="head"><p>Code points</p></th>\n<th class="head"><p>Description</p></th>',
			html
		)
		self.assertIn(
			'<td><p><span class="unicode-glyph">\U0001f4e6</span>'
			+ self._button("\U0001f4e6", "Copy the icon PACKAGE"),
			html
		)
		self.assertIn("<td><p>PACKAGE</p></td>", html)
		self.assertIn(
			'<td><p><code class="docutils literal notranslate"><span class="pre">U+1F4E6</span></code>'
			+ self._button("U+1F4E6", "Copy the code points of PACKAGE"),
			html
		)
		self.assertIn("<td><p>the <em>package</em></p></td>", html)
		self.assertIn(self._button("\U00002699\U0000fe0f", "Copy the icon GEAR"), html)
		self.assertIn("<td><p>GEAR</p></td>", html)
		self.assertIn(self._button("U+2699 U+FE0F", "Copy the code points of GEAR"), html)

	@testcase("Without descriptions")
	def NoDescriptions(self) -> None:
		"""
		A table without any description has no column for them.

		Builds a table of one icon without a description, and checks the header.
		"""
		self._build("Index\n#####\n\n.. unicode-table::\n\n   U+1F4C1\n")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<th class="head"><p>Code points</p></th>\n</tr>', html)
		self.assertNotIn("Description", html)

	@testcase("Unassigned character")
	def Unassigned(self) -> None:
		"""
		A code point not assigned in Python's Unicode version is warned about at its line, and still gets its row.

		Builds a table listing U+0378, and checks the warning and the row's name.
		"""
		self._build("Index\n#####\n\n.. unicode-table::\n\n   U+1F4C1\n   U+0378 | a typo\n")

		self.assertEqual(
			[
				f"src/index.rst:7: WARNING: unicode-table: U+0378 isn't assigned in Unicode {unidata_version}, which "
				"Python's 'unicodedata' knows; its name is unknown. [docutils]"
			],
			self._warningLines()
		)
		self.assertIn("<td><p>&lt;reserved-0378&gt;</p></td>", self._html("index"))

	@testcase("Content error")
	def ContentError(self) -> None:
		"""
		A mistake in the content is reported at the directive's line, where the table would be.

		Builds a table of a surrogate code point, and checks the error.
		"""
		self._build("Index\n#####\n\n.. unicode-table::\n\n   U+D800\n")

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: unicode-table: 'U+D800' has an invalid icon: 'U+D800' is a surrogate code point, "
				"which is no character. [docutils]"
			],
			self._warningLines()
		)
		self.assertNotIn("pytooling-unicode-table", self._html("index"))

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the names, code points and descriptions, but neither the icons' column nor copy buttons.

		Builds the table as LaTeX, and checks the table has three columns and the document no icon.
		"""
		self._build(self._document, "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\begin{tabulary}{\\linewidth}[t]{TTT}", latex)
		self.assertIn("\\sphinxstyletheadfamily \\sphinxAtStartPar\nName", latex)
		self.assertNotIn("\\sphinxstyletheadfamily \\sphinxAtStartPar\nIcon", latex)
		self.assertIn("PACKAGE", latex)
		self.assertIn("\\sphinxcode{\\sphinxupquote{U+2699 U+FE0F}}", latex)
		self.assertIn("the \\sphinxstyleemphasis{package}", latex)
		self.assertNotIn("\U0001f4e6", latex)
		self.assertNotIn("\U00002699", latex)
		self.assertNotIn("Copy the", latex)

	@testcase("Text")
	def Text(self) -> None:
		"""
		Plain text writes the icons, but no copy buttons.

		Builds the table as plain text, and checks the icon is written and no button.
		"""
		self._build(self._document, "text")

		self.assertEqual([], self._warningLines())
		text = (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		self.assertIn("\U0001f4e6", text)
		self.assertIn("PACKAGE", text)
		self.assertNotIn("Copy the", text)


@testsuite("Abbreviations in a document")
class AbbreviationRendering(Project):
	"""What the 'abbreviations' directive and the abbreviation roles put into a built page."""

	_list = (
		".. abbreviations::\n\n"
		"   FSM\n"
		"      :long:        finite-state machine\n"
		"      :long-plural: finite-state machines\n\n"
		"      A machine in one of a finite number of states, see :acs:`HDL`.\n\n"
		"      Its transitions are drawn as a graph.\n\n"
		"   HDL\n"
		"      :long: hardware description language\n"
	)

	def _abbr(self, short: str, long: str, text: Nullable[str] = None, summary: Nullable[str] = None) -> str:
		"""
		Return the HTML of a short form with its box.

		:param short:   The short form; the box shows it only if a title replaced it.
		:param long:    The long form the box shows.
		:param text:    Optional, the title shown instead of the short form.
		:param summary: Optional, the description's summary the box shows.
		:returns:       The ``<abbr>`` element.
		"""
		box = (
			("" if text is None else f"<strong>{short}</strong> ") + long +
			("" if summary is None else f'<span class="pytooling-abbreviation-summary">{summary}</span>')
		)
		return (
			f'<abbr class="pytooling-abbreviation">{short if text is None else text}<span class="pytooling-abbreviation-box" '
			f'role="tooltip">{box}</span></abbr>'
		)

	@testcase("List")
	def List(self) -> None:
		"""
		The list is a definition list; each abbreviation is a target, its long form opens its definition.

		Builds a list of two abbreviations, one with a description, and checks the terms and definitions.
		"""
		self._build(f"Index\n#####\n\n{self._list}")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<dl class="pytooling-abbreviations">', html)
		self.assertIn('<dt id="abbreviation-FSM">FSM</dt><dd><p class="abbreviation-long">finite-state machine</p>', html)
		self.assertIn("A machine in one of a finite number of states, see", html)
		self.assertIn('<dt id="abbreviation-HDL">HDL</dt>', html)

	@testcase("Roles")
	def Roles(self) -> None:
		"""
		Each role writes the form it names, linked to the abbreviation; a short form carries the box.

		Builds a paragraph using every role and checks each one's output.
		"""
		roles = ", ".join(f":{role}:`FSM`" for role in ("ac", "acs", "acl", "acf", "acp", "acsp", "aclp", "acfp"))
		self._build(f"Index\n#####\n\n{roles}\n\n{self._list}")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		singular = self._abbr("FSM", "finite-state machine")
		plural = self._abbr("FSMs", "finite-state machines")
		for role, content in (
			("ac",   singular),
			("acs",  singular),
			("acl",  "finite-state machine"),
			("acf",  f"finite-state machine ({singular})"),
			("acp",  plural),
			("acsp", plural),
			("aclp", "finite-state machines"),
			("acfp", f"finite-state machines ({plural})"),
		):
			with self.subTest(role=role):
				self.assertIn(
					f'<a class="reference internal" href="#abbreviation-FSM"><span class="xref abbreviation abbreviation-{role}">'
					f'{content}</span></a>',
					html
				)

	@testcase("Title and domain prefix")
	def Title(self) -> None:
		"""
		A title replaces the form, the box still explains the abbreviation; the roles also exist in their domain.

		Builds a reference with a title and one written ':abbreviation:acl:', and checks both.
		"""
		self._build(f"Index\n#####\n\n:acs:`FSM-based <FSM>` and :abbreviation:acl:`HDL`\n\n{self._list}")

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn(self._abbr("FSM", "finite-state machine", "FSM-based"), html)
		self.assertIn('abbreviation-acl">hardware description language</span></a>', html)

	@testcase("Summary in the box")
	def Summary(self) -> None:
		"""
		With 'pyTooling_Abbreviation_ShowSummary', the box also shows the summary of the description: its first paragraph.

		Builds ':acs:' of an abbreviation with a two-paragraph description and of one without a description, with the
		option set, and checks both boxes.
		"""
		self._build(
			f"Index\n#####\n\n:acs:`FSM` and :acs:`HDL`\n\n{self._list}", pyTooling_Abbreviation_ShowSummary=True
		)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn(
			self._abbr("FSM", "finite-state machine", summary="A machine in one of a finite number of states, see HDL."),
			html
		)
		self.assertIn(self._abbr("HDL", "hardware description language"), html)
		self.assertNotIn("Its transitions are drawn as a graph.</span>", html)

	@testcase("Default plurals")
	def DefaultPlurals(self) -> None:
		"""
		Without ':plural:' and ':long-plural:', a plural appends an 's'.

		Builds ':aclp:' and ':acsp:' of an abbreviation stating neither plural, and checks both.
		"""
		self._build(f"Index\n#####\n\n:aclp:`HDL`, :acsp:`HDL`\n\n{self._list}")

		html = self._html("index")
		self.assertIn("hardware description languages</span></a>", html)
		self.assertIn(self._abbr("HDLs", "hardware description languages"), html)

	@testcase("Another document")
	def OtherDocument(self) -> None:
		"""
		A role refers to an abbreviation listed in another document.

		Builds the list in one document and a reference in another, and checks the link points to the list's page.
		"""
		listing = f"Abbreviations\n#############\n\n{self._list}"
		self._build("Index\n#####\n\n:acf:`HDL`\n", documents={"abbreviations": listing})

		self.assertEqual([], self._warningLines())
		self.assertIn('href="abbreviations.html#abbreviation-HDL"', self._html("index"))

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX writes the form as an abbreviation with a hyperlink, without the box.

		Builds a short form as LaTeX and checks the hyperlink, and that the long form isn't written beside it.
		"""
		self._build(f"Index\n#####\n\n:acs:`FSM`\n\n{self._list}", "latex")

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\hyperref[\\detokenize{index:abbreviation-FSM}]", latex)
		self.assertIn("{\\sphinxstyleabbreviation{FSM}}", latex)
		self.assertEqual(1, latex.count("finite\\sphinxhyphen{}state machine"), "Only the list writes the long form.")

	@testcase("Alphabetical order")
	def Ordered(self) -> None:
		"""
		The list is shown in alphabetical order, ignoring case, unless ':ordered:' is 'no'.

		Builds a list written as 'HDL', 'fsm', 'ASIC' with the default, with ':ordered: no', and with ':ordered:' without a
		value, and checks the order of the terms on the page.
		"""
		unordered = (
			"   HDL\n      :long: hardware description language\n\n"
			"   fsm\n      :long: finite-state machine\n\n"
			"   ASIC\n      :long: application-specific integrated circuit\n"
		)
		for option, order in (
			("",                 ("ASIC", "fsm", "HDL")),
			("   :ordered: no\n", ("HDL", "fsm", "ASIC")),
			("   :ordered:\n",    ("ASIC", "fsm", "HDL"))
		):
			with self.subTest(option=option):
				self._build(f"Index\n#####\n\n.. abbreviations::\n{option}\n{unordered}\n:acs:`fsm`\n")

				self.assertEqual([], self._warningLines())
				html = self._html("index")
				positions = [html.index(f'<dt id="abbreviation-{short}">') for short in order]
				self.assertListEqual(sorted(positions), positions)
				self.assertIn('href="#abbreviation-fsm"', html)

	@testcase("Option error")
	def OptionError(self) -> None:
		"""
		A value of ':ordered:' which isn't a boolean value is reported at the directive's line.

		Builds a list with ':ordered: maybe' and checks the message.
		"""
		self._build("Index\n#####\n\n.. abbreviations::\n   :ordered: maybe\n\n   FSM\n      :long: m\n")

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: abbreviations::ordered: 'maybe' not supported for a boolean value "
				"(yes/true/on, no/false/off). [docutils]"
			],
			self._warningLines()
		)

	@testcase("Option without a value")
	def OptionWithoutValue(self) -> None:
		"""
		An option needing a value is reported at the directive's line, if it has none, and the build continues.

		Builds a list with ':class:' and a report with ':reportid:', both without a value, and checks the messages.
		"""
		self._build(
			"Index\n#####\n\n.. abbreviations::\n   :class:\n\n   FSM\n      :long: m\n\n"
			".. report:doc-coverage::\n   :reportid:\n"
		)

		errors = [line for line in self._warningLines() if "ERROR" in line]
		self.assertEqual(2, len(errors))
		self.assertTrue(errors[0].startswith('src/index.rst:4: ERROR: Error in "abbreviations" directive:'))
		self.assertTrue(errors[1].startswith('src/index.rst:10: ERROR: Error in "report:doc-coverage" directive:'))
		self.assertEqual(2, self._warnings.getvalue().count("Option has no value."))

	@testcase("Unknown abbreviation")
	def Unknown(self) -> None:
		"""
		A reference to an abbreviation that isn't in a list is reported at its line.

		Builds a reference to 'XYZ' and checks the warning.
		"""
		self._build("Index\n#####\n\n:acs:`XYZ`\n")

		self.assertEqual(
			["src/index.rst:4: WARNING: abbreviation 'XYZ' isn't in a list of abbreviations [ref.acs]"],
			self._warningLines()
		)

	@testcase("Listed twice")
	def Duplicate(self) -> None:
		"""
		An abbreviation listed in two documents is reported at the second.

		Builds two documents listing 'HDL' and checks the warning names the first one.
		"""
		second = "Second\n######\n\n.. abbreviations::\n\n   HDL\n      :long: hardware description language\n"
		self._build(f"Index\n#####\n\n{self._list}", documents={"second": second})

		self.assertEqual(
			["src/second.rst:6: WARNING: abbreviation 'HDL' is in the list of document 'index' already"],
			self._warningLines()
		)

	@testcase("Content errors")
	def ContentErrors(self) -> None:
		"""
		A list that isn't a definition list of abbreviations with their fields is reported at the directive's line.

		Builds a paragraph instead of a list, an abbreviation without ':long:', one with an unknown field, and one
		without fields, and checks each message.
		"""
		for content, message in (
			("   FSM is a machine.\n", "The directive's content isn't a definition list of abbreviations."),
			("   FSM\n      :plural: FSMs\n", "Abbreviation 'FSM' has no field ':long:'."),
			("   FSM\n      :long: m\n      :short: F\n", "Abbreviation 'FSM' has an unknown field ':short:'."),
			("   FSM\n      finite-state machine\n", "Abbreviation 'FSM' doesn't start with a field list, e.g. ':long:'."),
		):
			with self.subTest(content=content):
				self._build(f"Index\n#####\n\n.. abbreviations::\n\n{content}")

				self.assertEqual([f"src/index.rst:4: ERROR: abbreviations: {message} [docutils]"], self._warningLines())


@testsuite("Schema graphs in a document")
class SchemaGraphRendering(Project):
	"""Where 'xmlschema-graph' finds the schema it draws."""

	@testcase("Schema of a package")
	def Package(self) -> None:
		"""
		With ':package:', the argument names a resource file of that package.

		Builds a document drawing 'TestReport-v0.1.xsd' of 'pyTooling.Resources', and checks the document holds the drawing
		with its alternative text, and a listing of the types.
		"""
		app = self._build(
			"Index\n#####\n\n.. xmlschema-graph:: TestReport-v0.1.xsd\n   :package: pyTooling.Resources\n",
			builder="dummy"
		)

		self.assertEqual([], self._warningLines())
		drawings = list(app.env.get_doctree("index").findall(Drawing))
		self.assertEqual(1, len(drawings))
		self.assertEqual("Diagram of TestReport-v0.1.xsd", drawings[0]["alt"])
		self.assertIs(DrawingFormat.Auto, drawings[0]["format"])
		self.assertIn("testsuite «complexType»\n  @name  xsd:string  required\n", drawings[0]["text"])

	@testcase("JSON schema")
	def JSONSchema(self) -> None:
		"""
		Directive 'jsonschema-graph' draws a JSON schema.

		Builds a document drawing 'Table-v1.0.schema.json' of 'pyTooling.Resources', and checks the drawing's listing.
		"""
		app = self._build(
			"Index\n#####\n\n.. jsonschema-graph:: Table-v1.0.schema.json\n   :package: pyTooling.Resources\n",
			builder="dummy"
		)

		self.assertEqual([], self._warningLines())
		drawing = next(iter(app.env.get_doctree("index").findall(Drawing)))
		self.assertTrue(drawing["text"].startswith("pyTooling table «object»\n  format  string = 1.0 (fixed)  required\n"))

	@testcase("Search")
	def Search(self) -> None:
		"""
		Sphinx' search finds the names in a diagram, and the listing isn't written twice.

		Builds a document drawing 'Table-v1.0.schema.json' in HTML, LaTeX and as text, and checks the words in the search
		index and the number of listings.
		"""
		document = "Index\n#####\n\n.. jsonschema-graph:: Table-v1.0.schema.json\n   :package: pyTooling.Resources\n"
		self._build(document)

		index = (self._path / "build" / "html" / "searchindex.js").read_text(encoding="utf-8")
		for word in ("columngroup", "rowspan"):
			with self.subTest(word=word):
				self.assertIn(f'"{word}"', index)

		listing = "pyTooling table «object»"
		self.assertNotIn(listing, self._html("index"))

		self._build(document, "latex")
		self.assertNotIn(listing, next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8"))

		self._build(document, "text")
		self.assertEqual(1, (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8").count(listing))

	@testcase("Options")
	def Options(self) -> None:
		"""
		The options select the types and state how they are drawn.

		Builds a document using every option, and checks the listing, the drawing's format, the alternative text and the
		caption.
		"""
		app = self._build(dedent("""\
			Index
			#####

			.. xmlschema-graph:: TestReport-v0.1.xsd
			   :package: pyTooling.Resources
			   :caption: A testcase.
			   :alt: Type testcase
			   :start: testcase
			   :depth: 1
			   :exclude: status
			   :simple-types: boxes
			   :documentation:
			   :direction: left-to-right
			   :format: vector
			"""), builder="dummy")

		self.assertEqual([], self._warningLines())
		doctree = app.env.get_doctree("index")
		drawing = next(iter(doctree.findall(Drawing)))
		types =   [line for line in drawing["text"].splitlines() if not line.startswith(" ")]
		self.assertEqual(["preservingstring «simpleType»", "testcase «complexType»"], types)
		self.assertIs(DrawingFormat.Vector, drawing["format"])
		self.assertEqual("Type testcase", drawing["alt"])
		self.assertEqual("A testcase.", next(iter(doctree.findall(nodes.caption))).astext())

	@testcase("Mistakes in the options")
	def Options_Mistakes(self) -> None:
		"""
		A depth without start is warned about, and an unknown name or an empty selection is an error.

		Builds a document per mistake, and checks the message.
		"""
		for options, message in (
			(":depth: 1",       "xmlschema-graph: Option ':depth:' without option ':start:' is ignored."),
			(":start: unknown", "ValueError: Parameter 'start' names a type, which isn't in the graph."),
			(
				":exclude: TestReport, testreport, testsuite, testcase, status, preservingstring",
				"SphinxExtensionError: Schema has no type to draw."
			),
		):
			with self.subTest(options=options):
				self._build(
					"Index\n#####\n\n.. xmlschema-graph:: TestReport-v0.1.xsd\n   :package: pyTooling.Resources\n"
					f"   {options}\n",
					builder="dummy"
				)

				self.assertIn(message, "\n".join(self._warningLines()))

	@testcase("Schema drawn by Graphviz")
	def Graphviz(self) -> None:
		"""
		A directive deriving from the former base-class is drawn by Graphviz.

		Builds a document using such a directive of :file:`conf.py` - with the 'dummy' builder, so Graphviz needn't be
		installed -, and checks the document holds the graph.
		"""
		conf = dedent("""\
			from pyTooling.Sphinx.SchemaGraph import DotGraph, SchemaGraph

			class DotDirective(SchemaGraph):
			  directiveName = "dot-schema"

			  @classmethod
			  def _RenderGraph(cls, schemaFile):
			    return str(DotGraph())

			def setup(sphinx):
			  sphinx.add_directive("dot-schema", DotDirective)
			""")
		app = self._build(
			"Index\n#####\n\n.. dot-schema:: TestReport-v0.1.xsd\n   :package: pyTooling.Resources\n",
			builder="dummy", conf=conf
		)

		self.assertEqual([], self._warningLines())
		graphs = list(app.env.get_doctree("index").findall(graphviz))
		self.assertEqual(1, len(graphs))
		self.assertEqual("Diagram of TestReport-v0.1.xsd", graphs[0]["alt"])
		self.assertEqual(str(DotGraph()), graphs[0]["code"])

	@testcase("Schema file missing")
	def File_Missing(self) -> None:
		"""
		A schema file that can't be read is an error at the directive, and the build goes on.

		Builds a document naming a file that doesn't exist, and checks the error's location, and the message on the page.
		"""
		app = self._build("Index\n#####\n\n.. xmlschema-graph:: Missing.xsd\n", builder="dummy")

		errors = [line for line in self._warningLines() if "Couldn't read schema" in line]
		self.assertEqual(1, len(errors))
		self.assertTrue(errors[0].startswith("src/index.rst:4: ERROR: xmlschema-graph: Couldn't read schema '"), errors[0])
		self.assertIn("read schema", app.env.get_doctree("index").astext())

	@testcase("Schema missing in a package")
	def Package_Missing(self) -> None:
		"""
		A file the package doesn't hold is reported at the directive.

		Builds a document naming 'Missing.xsd' of 'pyTooling.Resources', and checks the error names file and package.
		"""
		self._build("Index\n#####\n\n.. xmlschema-graph:: Missing.xsd\n   :package: pyTooling.Resources\n", builder="dummy")

		self.assertIn(
			"xmlschema-graph: Couldn't find schema 'Missing.xsd' in package 'pyTooling.Resources'.",
			"\n".join(self._warningLines())
		)

	@testcase("Package missing")
	def Package_Unknown(self) -> None:
		"""
		A package that can't be imported is reported at the directive.

		Builds a document naming the package 'pyTooling.NoSuchPackage', and checks the error says it can't be imported.
		"""
		self._build(
			"Index\n#####\n\n.. xmlschema-graph:: TestReport-v0.1.xsd\n   :package: pyTooling.NoSuchPackage\n",
			builder="dummy"
		)

		self.assertIn(
			"xmlschema-graph: Couldn't import package 'pyTooling.NoSuchPackage'.",
			"\n".join(self._warningLines())
		)
