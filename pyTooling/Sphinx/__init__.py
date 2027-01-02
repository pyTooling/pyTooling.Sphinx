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
# Copyright 2023-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
A Sphinx extension providing the roles, nodes and directives shared by pyTooling and its sibling projects.

Every project in the family used to carry its own :file:`doc/prolog.inc` - eighteen hand-copied files, 36 to 67
lines each, already drifted apart - declaring the same roles as **ReST source** that is re-parsed into every
document of every project. This extension declares them once:

.. code-block:: Python

   # doc/conf.py
   extensions = [
     ...,
     "pyTooling.Sphinx",
   ]

.. rubric:: What it registers

* the **style roles**, together with the stylesheet they need - so the styling is a CSS file instead of a
  ``raw:: html`` block smuggled into every page - and the LaTeX package :file:`pyTooling.Sphinx.sty`, which strikes
  through and underlines in LaTeX:

  * ``:bolditalic:``, ``:underline:``, ``:strike:`` and ``:xlarge:`` - weight, decoration and size;
  * ``:red:``, ``:green:``, ``:blue:`` and ``:purple:`` - colour, each from a CSS custom property a project can
    redefine;
  * ``:deletion:`` and ``:addition:`` - the two a diff needs.

* the **code role**:

  * ``:pycode:`` - highlights inline Python.

* the **abbreviation roles**, named as in LaTeX' ``acro`` package:

  * ``:acs:``, ``:acl:`` and ``:acf:`` - an abbreviation, its long form, or both;
  * ``:acsp:``, ``:aclp:`` and ``:acfp:`` - their plurals.

* the **directives**:

  * :rst:dir:`condensed-class` - renders a class' public interface from its source;
  * :rst:dir:`class-diagram` - draws classes as boxes like in UML, and the references between them;
  * :rst:dir:`inheritance-diagram` - draws classes with their base-classes, without Graphviz. It's registered, if
    ``pyTooling_ReplaceInheritanceDiagram`` is ``True``, and replaces the directive of the same name of
    :mod:`sphinx.ext.inheritance_diagram`.
  * :rst:dir:`dependency-table` - renders a project's dependencies from its requirements files, which
    :file:`conf.py` declares under ``pyTooling_Dependency_Requirements``;
  * :rst:dir:`jsonschema-graph` - draws the types of a JSON schema as boxes with their members, connected by edges.
  * :rst:dir:`xmlschema-graph` - draws the types of an XML schema as boxes with their members, connected by edges. It
    needs :mod:`xmlschema` only in a project that uses it.
  * :rst:dir:`shields` - renders a project's badges from shields.io, in rows, from the coordinates its options
    state: the GitHub repository, the PyPI package, the licenses, the workflow and the documentation's URL.
  * :rst:dir:`tree` - draws a hierarchy written as an indented list as a tree, each node foldable in HTML.
  * :rst:dir:`class-tree` - draws a part of a class hierarchy as a tree: the path to a class and its derived classes.
  * :rst:dir:`unicode-table` - lists icons with their Unicode names and code points, which HTML copies into the
    clipboard on a click; the script doing so is linked like the stylesheet.
  * :rst:dir:`abbreviations` - lists abbreviations, which the abbreviation roles refer to.

* the domain ``report`` - unit test, code coverage and documentation coverage reports as tables -, with the
  configuration values ``pyTooling_Unittest_Testsuites``, ``pyTooling_CodeCoverage_Packages`` and
  ``pyTooling_DocCoverage_Packages`` declaring the reports. Reading a report needs the extra ``reports``
  (pyEDAA.Reports), which is imported only then:

  * :rst:dir:`report:unittest-summary` - a unit test report, per testsuite and testcase; a report declared with
    ``pages`` gets a page per testsuite and testcase (:mod:`~pyTooling.Sphinx.UnittestPages`), which the roles
    ``:ts:`` and ``:tc:`` - also ``:report:ts:`` and ``:report:tc:`` - refer to;
  * :rst:dir:`report:code-coverage` and :rst:dir:`report:code-coverage-legend` - a code coverage report and its
    coverage levels;
  * :rst:dir:`report:doc-coverage` and :rst:dir:`report:doc-coverage-legend` - a package's documentation coverage
    and its coverage levels; a package declared with ``pages`` gets a page per package and module
    (:class:`~pyTooling.Sphinx.DocCoverage.DocCoverageReportPages`), which the role ``:doccov:`` refers to.

* the domain ``pytooling`` - drawings made with pyTooling's data models, and other large content:

  * :rst:dir:`pytooling:canvas` - a drawing built with :mod:`pyTooling.Cartesian2D` by the Python code in its content;
    HTML gets an SVG image, LaTeX a PDF document, which needs the extra ``canvas`` (matplotlib);
  * :rst:dir:`pytooling:zoom-box` - a box around any content, e.g. a drawing or a table, which a reader of the HTML
    page zooms and moves.

* the **nodes** the directives emit, listed in :data:`NODES` with their visitors per output format.

* the **external link icons** - in HTML, an icon behind each external link, chosen by its target, and the size behind
  each download -, with the configuration values ``pyTooling_ExternalLink_Icons``, ``pyTooling_ExternalLink_NewTab``,
  ``pyTooling_ExternalLink_Hosts``, ``pyTooling_ExternalLink_DownloadSizes``, ``pyTooling_ExternalLink_RemoteSizes``
  and ``pyTooling_ExternalLink_RemoteSizeTimeout`` (:mod:`~pyTooling.Sphinx.ExternalLink`).

Two classes aren't registered, because they are base-classes for a project's own directives:
:class:`~pyTooling.Sphinx.BaseDirective` offers typed option access and table construction
over the untyped mapping and the hand-assembled node trees docutils presents, and
:class:`~pyTooling.Sphinx.SchemaGraph.SchemaDiagram` draws a schema file named as a directive's
argument, leaving only the reading of that schema to a derived class.

.. attention::

   This package requires **Python 3.12 or newer**, because it requires Sphinx 9.1 and Sphinx 9.1 does.

.. seealso::

   :mod:`pyTooling.Documentation`
      |rarr| The doc-string helpers, which need no Sphinx.
"""
__author__ =            "Patrick Lehmann"
__email__ =             "Paebbels@gmail.com"
__copyright__ =         "2026-2026, Patrick Lehmann"
__license__ =           "Apache License, Version 2.0"
__version__ =           "1.7.1"
__keywords__ =          ["Sphinx", "Sphinx Extension", "Documentation", "Directive", "Role", "Domain", "docutils"]
__project_url__ =       "https://github.com/pyTooling/pyTooling.Sphinx"
__documentation_url__ = "https://pyTooling.github.io/pyTooling.Sphinx"
__issue_tracker_url__ = "https://GitHub.com/pyTooling/pyTooling.Sphinx/issues"

from hashlib                 import md5
from math                    import ceil
from pathlib                 import Path
from re                      import MULTILINE, compile as re_compile, match as re_match
from traceback               import format_exception, format_tb
from typing                  import Any, ClassVar, Iterable, Iterator, NamedTuple, Optional as Nullable

from docutils                import nodes
from sphinx.addnodes         import pending_xref
from sphinx.application      import Sphinx
from sphinx.builders         import Builder
from sphinx.config           import Config
from sphinx.directives       import ObjectDescription
from sphinx.domains          import Domain, ObjType
from sphinx.environment      import BuildEnvironment
from sphinx.errors           import ExtensionError, NoUri
from sphinx.roles            import XRefRole
from sphinx.util.logging     import getLogger
from sphinx.util.nodes       import make_refnode

from pyTooling.Common        import StringEnum, getFullyQualifiedName, getResourceFile, getTypeName, \
                                    readResourceFile
from pyTooling.Decorators    import export, readonly
from pyTooling.Documentation import DocumentationError

from pyTooling.Sphinx        import Resources as SphinxResources
from pyTooling.Sphinx.HTML   import translateLandscape as translateLandscapeAsHTML, \
                                    translateCoverageListing as translateCoverageListingAsHTML, \
                                    translateDocCoverageListing as translateDocCoverageListingAsHTML, \
                                    translateAbbreviation, translateTreeItem, translateTreeLabel, \
                                    translateTreeSeparator, translateTreeDescription, translateTreeLegend, \
                                    translateTreeLegendItem, translateCopyButton, translateReportInfo, \
                                    translateReportColumnTitle, \
                                    translateCoverageScale, translateEmoji, \
                                    translateLineBreak as translateLineBreakAsHTML, \
                                    translateReportIndentation as translateReportIndentationAsHTML, \
                                    translateTaskListCheckbox as translateTaskListCheckboxAsHTML, \
                                    translateFoldedDependencies, translateFoldedSummary, translateLicenseFinding, \
                                    translateOverrideJustification, \
                                    translateDrawing as translateDrawingAsHTML, translateZoomContainer
from pyTooling.Sphinx.LaTeX  import translateLandscape as translateLandscapeAsLaTeX, \
                                    translateCoverageListing as translateCoverageListingAsLaTeX, \
                                    translateDocCoverageListing as translateDocCoverageListingAsLaTeX, \
                                    translateLineBreak as translateLineBreakAsLaTeX, \
                                    translateReportIndentation as translateReportIndentationAsLaTeX, \
                                    translateTaskListCheckbox as translateTaskListCheckboxAsLaTeX, \
                                    translateDrawing as translateDrawingAsLaTeX
from pyTooling.Sphinx.Node   import Abbreviation, Landscape, RegisteredNode, TreeItem, TreeLabel, TreeSeparator, \
                                    CopyButton, CoverageScale, ReportInfo, ReportColumnTitle, \
                                    CoverageListing, DocCoverageListing, \
                                    TreeDescription, TreeLegend, \
                                    Emoji, LineBreak, ReportIndentation, TaskListCheckbox, TreeLegendItem, \
                                    FoldedDependencies, FoldedSummary, LicenseFinding, OverrideJustification, \
                                    Drawing, ZoomContainer


__all__ = [
	"STYLESHEET", "READ_THE_DOCS_STYLESHEET", "READ_THE_DOCS_CONFIG", "SCRIPT", "ZOOM_BOX_SCRIPT",
	"SAVE_DRAWING_SCRIPT", "SAVE_BUTTONS_CONFIG", "COPY_CODE_SCRIPT", "COPY_BUTTONS_CONFIG", "LATEX_PACKAGE",
	"SUBSTITUTIONS", "NODES", "LINE_ANCHOR", "REPORT_ROLES"
]

STYLESHEET = "pyTooling.css"
"""Name of the stylesheet, in :mod:`pyTooling.Sphinx.Resources`."""

READ_THE_DOCS_STYLESHEET = "ReadTheDocs.css"
"""
Name of the stylesheet, in :mod:`pyTooling.Sphinx.Resources`: it has the common look of documentations using the Read
the Docs theme.
"""

READ_THE_DOCS_CONFIG = "pyTooling_ReadTheDocsStyle"
"""Name of the configuration value, which adds :data:`READ_THE_DOCS_STYLESHEET` to each page."""

SCRIPT = "pyTooling.js"
"""
Name of the script, in :mod:`pyTooling.Sphinx.Resources`: it gives the copy buttons their function, e.g. the ones of
the ``unicode-table`` directive.
"""

ZOOM_BOX_SCRIPT = "ZoomBox.js"
"""
Name of the script, in :mod:`pyTooling.Sphinx.Resources`: it zooms and moves the content of the
:rst:dir:`pytooling:zoom-box` directive.
"""

SAVE_DRAWING_SCRIPT = "SaveDrawing.js"
"""Name of the script, in :mod:`pyTooling.Sphinx.Resources`: it saves a drawing as SVG or PNG image."""

SAVE_BUTTONS_CONFIG = "pyTooling_SaveButtons"
"""Name of the configuration value, which leaves out the buttons saving a drawing, if it's ``False``."""

COPY_CODE_SCRIPT = "CopyCode.js"
"""Name of the script, in :mod:`pyTooling.Sphinx.Resources`: it adds a copy button to each code block."""

COPY_BUTTONS_CONFIG = "pyTooling_CopyButtons"
"""Name of the configuration value, which leaves out the copy buttons of the code blocks, if it's ``False``."""

LATEX_PACKAGE = "pyTooling.Sphinx"
"""
Name of the LaTeX package, whose file :file:`pyTooling.Sphinx.sty` is in :mod:`pyTooling.Sphinx.Resources`: it
defines the commands LaTeX writes for the style roles ``:strike:`` and ``:underline:``.
"""

SUBSTITUTIONS = """
.. include:: <isonum.txt>

.. include:: <mmlalias.txt>

.. |degree| unicode:: U+00B0
   :trim:

.. |br| replace:: :br:`.`

.. |hr| replace:: :hr:`.`
"""
"""
Substitutions that have to stay substitutions, because ``|br|`` is written as one in every project.

The docutils substitution files ``isonum.txt`` and ``mmlalias.txt`` define ``|rarr|``, ``|copy|`` and the like.
``|br|`` and ``|hr|`` delegate to the ``:br:`` and ``:hr:`` roles rather than writing HTML themselves, so they
reach every output format instead of only HTML - see :func:`~pyTooling.Sphinx.Roles.breakRole`.
"""

NODES: tuple[RegisteredNode, ...] = (
	{"name": "TreeItem",              "node": TreeItem,              "html": translateTreeItem},
	{"name": "TreeLabel",             "node": TreeLabel,             "html": translateTreeLabel},
	{"name": "TreeSeparator",         "node": TreeSeparator,         "html": translateTreeSeparator},
	{"name": "TreeDescription",       "node": TreeDescription,       "html": translateTreeDescription},
	{"name": "TreeLegend",            "node": TreeLegend,            "html": translateTreeLegend},
	{"name": "TreeLegendItem",        "node": TreeLegendItem,        "html": translateTreeLegendItem},
	{"name": "CopyButton",            "node": CopyButton,            "html": translateCopyButton},
	{"name": "ReportInfo",            "node": ReportInfo,            "html": translateReportInfo},
	{"name": "ReportColumnTitle",     "node": ReportColumnTitle,     "html": translateReportColumnTitle},
	{"name": "CoverageScale",         "node": CoverageScale,         "html": translateCoverageScale},
	{"name": "Abbreviation",          "node": Abbreviation,          "html": translateAbbreviation},
	{"name": "Landscape",             "node": Landscape,             "html": translateLandscapeAsHTML,
	 "latex": translateLandscapeAsLaTeX},
	{"name": "CoverageListing",       "node": CoverageListing,       "html": translateCoverageListingAsHTML,
	 "latex": translateCoverageListingAsLaTeX},
	{"name": "DocCoverageListing",    "node": DocCoverageListing,    "html": translateDocCoverageListingAsHTML,
	 "latex": translateDocCoverageListingAsLaTeX},
	{"name": "Emoji",                 "node": Emoji,                 "html": translateEmoji},
	{"name": "TaskListCheckbox",      "node": TaskListCheckbox,      "html": translateTaskListCheckboxAsHTML,
	 "latex": translateTaskListCheckboxAsLaTeX},
	{"name": "LineBreak",             "node": LineBreak,             "html": translateLineBreakAsHTML,
	 "latex": translateLineBreakAsLaTeX},
	{"name": "ReportIndentation",     "node": ReportIndentation,     "html": translateReportIndentationAsHTML,
	 "latex": translateReportIndentationAsLaTeX},
	{"name": "FoldedDependencies",    "node": FoldedDependencies,    "html": translateFoldedDependencies},
	{"name": "FoldedSummary",         "node": FoldedSummary,         "html": translateFoldedSummary},
	{"name": "LicenseFinding",        "node": LicenseFinding,        "html": translateLicenseFinding},
	{"name": "OverrideJustification", "node": OverrideJustification, "html": translateOverrideJustification},
	{"name": "Drawing",               "node": Drawing,               "html": translateDrawingAsHTML,
	 "latex": translateDrawingAsLaTeX},
	{"name": "ZoomContainer",         "node": ZoomContainer,         "html": translateZoomContainer},
)
"""
The nodes the extension registers, each with its visitors per output format.

A format without visitors of its own - e.g. LaTeX for the tree's nodes - writes a node with the visitors of its
base-class.
"""


@export
class SphinxExtensionError(ExtensionError, DocumentationError):
	"""
	Base-exception of all exceptions raised by :mod:`pyTooling.Sphinx`.

	It derives from **both** hierarchies on purpose: :exc:`~sphinx.errors.ExtensionError` is what Sphinx catches and
	reports with the position of the directive, and :exc:`~pyTooling.Documentation.DocumentationError` is what a
	caller of pyTooling catches. Neither would be enough alone.
	"""


@export
class ReportExtensionError(SphinxExtensionError):
	"""
	The exception raised by the ``report`` domain.

	It is raised e.g. for a mistake in the domain's configuration values or options.
	"""


@export
class ReportsPackageMissingError(ReportExtensionError):
	"""
	The exception raised when a report is read, but the optional packages of the extra ``reports`` aren't installed.

	The message names what was attempted and the packages it needs; a note says how to install them.
	"""

	def __init__(self, task: str, packages: str = "'pyEDAA.Reports'") -> None:
		"""
		Initialize the exception with what was attempted and the packages it needs.

		The message starts with the task, e.g. ``Reading a unit test report needs 'pyEDAA.Reports'``.

		:param task:     What needs the packages.
		:param packages: Optional, the packages needed, quoted. Default: ``'pyEDAA.Reports'``.
		"""
		super().__init__(f"{task} needs {packages}, which isn't installed.")
		self.add_note("Install it with: pip install pyTooling.Sphinx[reports]")


@export
class LegendStyle(StringEnum):
	"""
	How a legend directive of domain ``report`` lays out the coverage levels, as its option ``:style:`` states it.
	"""

	HorizontalTable = "horizontal-table"  #: A table with a column per level.
	VerticalTable =   "vertical-table"    #: A table with a row per level.

	DEFAULT =         HorizontalTable     #: Without the option, a legend has a column per level.


@export
def strip(option: Nullable[str]) -> str:
	"""
	Option converter removing surrounding whitespace.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The value without surrounding whitespace.
	:raises ValueError: If the option has no value.
	"""
	if option is None:
		raise ValueError("Option has no value.")

	return option.strip()


@export
def stripAndNormalize(option: Nullable[str]) -> str:
	"""
	Option converter removing surrounding whitespace and lowering the case.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The value without surrounding whitespace, in lower case.
	:raises ValueError: If the option has no value.
	"""
	if option is None:
		raise ValueError("Option has no value.")

	return option.strip().lower()


@export
def parseBoolean(option: Nullable[str]) -> bool:
	"""
	Option converter reading a boolean value.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           ``True`` for ``yes``, ``true``, ``on`` or no value; ``False`` for ``no``, ``false`` or ``off``.
	:raises ValueError: If the option has another value.
	"""
	if option is None or (value := stripAndNormalize(option)) in ("", "yes", "true", "on"):
		return True
	elif value in ("no", "false", "off"):
		return False

	raise ValueError(f"'{option}' not supported for a boolean value (yes/true/on, no/false/off).")


@export
def scaleColumnWidths(columns: Iterable[tuple[str, Nullable[int]]]) -> list[Nullable[int]]:
	"""
	Scale the relative widths of a table's columns by a common factor, so each title fits into its column.

	The text builder takes a column's width as a number of characters. HTML and LaTeX use the proportions of the widths,
	which stay the same.

	:param columns: One ``(title, width)`` pair per column; a width of ``None`` leaves it to the writer.
	:returns:       The widths of the columns, in their order.
	"""
	pairs =  list(columns)
	factor = max((ceil(len(title) / width) for title, width in pairs if width is not None), default=1)
	return [None if width is None else width * max(factor, 1) for _, width in pairs]


@export
class BaseDirective(ObjectDescription[str]):
	"""
	Base-class for a directive, offering typed option access and table construction.

	A derived class sets :attr:`directiveName` - which is what the error messages name - and declares
	``option_spec`` as any directive does. What it gets in return is a ``_Parse***Option`` per type instead of
	reaching into :attr:`options` and validating by hand, and a ``_Create***TableHeader`` per table shape instead of
	assembling :class:`~docutils.nodes.tgroup`, :class:`~docutils.nodes.colspec`, :class:`~docutils.nodes.thead`
	and :class:`~docutils.nodes.row` in the right order.
	"""

	has_content =               False  #: A boolean; ``True`` if content is allowed.
	required_arguments =        0      #: Number of required directive arguments.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	option_spec =               {}     #: Mapping of option names to validator functions.

	directiveName: str  #: Name the directive is invoked by, used in every error message.

	def _ParseBooleanOption(self, optionName: str, default: Nullable[bool] = None) -> bool:
		"""
		Read an option written as ``yes``/``true``/``on`` or ``no``/``false``/``off``.

		:param optionName:             Name of the option to read.
		:param default:                Optional, the value to return when the option wasn't given.
		:returns:                      The option's value.
		:raises SphinxExtensionError:  If the option wasn't given and has no default.
		:raises SphinxExtensionError:  If the option's value is none of the accepted spellings.
		"""
		try:
			option = self.options[optionName]
		except KeyError as cause:
			if default is not None:
				return default

			raise SphinxExtensionError(
				f"{self.directiveName}: Required option '{optionName}' not found for directive."
			) from cause

		try:
			return parseBoolean(option)
		except ValueError as cause:
			raise SphinxExtensionError(f"{self.directiveName}::{optionName}: {cause}") from cause

	def _ParseStringOption(self, optionName: str, default: Nullable[str] = None, regexp: str = "\\w+") -> str:
		"""
		Read an option that has to match a regular expression.

		The pattern defaults to one or more word characters.

		:param optionName:             Name of the option to read.
		:param default:                Optional, the value to return when the option wasn't given.
		:param regexp:                 Optional, the pattern the value has to match.
		:returns:                      The option's value.
		:raises SphinxExtensionError:  If the option wasn't given and has no default.
		:raises SphinxExtensionError:  If the option's value doesn't match the pattern.
		"""
		try:
			option: str = self.options[optionName]
		except KeyError as cause:
			if default is not None:
				return default

			raise SphinxExtensionError(
				f"{self.directiveName}: Required option '{optionName}' not found for directive."
			) from cause

		if re_match(regexp, option):
			return option

		raise SphinxExtensionError(
			f"{self.directiveName}::{optionName}: '{option}' not an accepted value for regexp '{regexp}'."
		)

	def _CreateSingleRowTableHeader(
		self,
		columns: list[tuple[str, Nullable[int]]],
		identifier: str,
		classes: list[str]
	) -> nodes.tgroup:
		"""
		Create a table with a single header row.

		:param columns:    One ``(title, width)`` pair per column; a width of ``None`` leaves it to the writer.
		:param identifier: Identifier of the table.
		:param classes:    CSS classes to put on the table.
		:returns:          The table's column group, with the header row already in it.
		"""
		table = nodes.table("", identifier=identifier, classes=classes)
		table += (tableGroup := nodes.tgroup(cols=(len(columns))))

		# Setup column specifications
		for width in scaleColumnWidths(columns):
			tableGroup += nodes.colspec(colwidth=width)

		tableGroup += (tableHeader := nodes.thead())
		tableHeader += (headerRow := nodes.row())

		# Setup header row
		for columnTitle, _ in columns:
			headerRow += nodes.entry("", nodes.paragraph(text=columnTitle))

		return tableGroup

	def _CreateDoubleRowTableHeader(
		self,
		columns: list[tuple[str, Nullable[list[tuple[str, int]]], Nullable[int]]],
		identifier: str,
		classes: list[str]
	) -> nodes.tgroup:
		"""
		Create a table whose header spans two rows, so a column can group sub-columns.

		A column's ``subColumns`` is ``None`` when it spans both header rows, and otherwise holds the
		``(title, width)`` pairs below it.

		:param columns:    One ``(title, subColumns, width)`` triple per column.
		:param identifier: Identifier of the table.
		:param classes:    CSS classes to put on the table.
		:returns:          The table's column group, with both header rows already in it.
		"""
		columnCount = sum(len(groupColumn[1]) if groupColumn[1] is not None else 1 for groupColumn in columns)

		# Create table with N columns
		table = nodes.table("", identifier=identifier, classes=classes)
		table += (tableGroup := nodes.tgroup(cols=columnCount))

		# Setup column specifications
		columnWidths: list[tuple[str, Nullable[int]]] = []
		for columnTitle, more, width in columns:
			if more is None:
				columnWidths.append((columnTitle, width))
			else:
				columnWidths.extend(more)

		for width in scaleColumnWidths(columnWidths):
			tableGroup += nodes.colspec(colwidth=width)

		tableGroup += (tableHeader := nodes.thead())
		tableHeader += (headerRow1 := nodes.row())

		# Setup primary header row
		for columnTitle, more, _ in columns:
			if more is None:
				headerRow1 += nodes.entry("", nodes.paragraph(text=columnTitle), morerows=1)
			else:
				headerRow1 += nodes.entry("", nodes.paragraph(text=columnTitle), morecols=(morecols := len(more) - 1))
				for _ in range(morecols):
					headerRow1 += None

		# Setup secondary header row
		tableHeader += (headerRow2 := nodes.row())
		for columnTitle, more, _ in columns:
			if more is None:
				headerRow2 += None
			else:
				for columnTitle, _ in more:
					headerRow2 += nodes.entry("", nodes.paragraph(text=columnTitle))

		return tableGroup

	def _CreateRotatedTableHeader(
		self,
		columns: list[tuple[str, Nullable[list[str]]]],
		identifier: str,
		classes: list[str]
	) -> nodes.tgroup:
		"""
		Create a table whose header titles are rotated, for many narrow columns.

		:param columns:    One ``(title, classes)`` pair per column; the classes are put on the header cell.
		:param identifier: Identifier of the table.
		:param classes:    CSS classes to put on the table.
		:returns:          The table's column group, with the header row already in it.
		"""
		table = nodes.table("", identifier=identifier, classes=classes)
		table += (tableGroup := nodes.tgroup(cols=len(columns)))

		# Setup column specifications
		for i, _ in enumerate(columns):
			tableGroup += nodes.colspec(classes=[f"col-{i}"])

		tableGroup += (tableHeader := nodes.thead())
		tableHeader += (headerRow := nodes.row())

		# Setup header row
		for columnTitle, columnClasses in columns:
			span = nodes.inline("", text=columnTitle)
			div =  nodes.container("", nodes.paragraph("", "", span))
			headerRow += nodes.entry("", div, classes=[] if columnClasses is None else columnClasses)

		return tableGroup

	@staticmethod
	def _ExplainTable(tableGroup: nodes.tgroup, info: ReportInfo, descriptions: Iterable[str]) -> None:
		"""
		Add the button explaining a table to the right edge of the table's header, and a tooltip to the titles of the
		columns.

		:param tableGroup:   The table's column group, with the header in it.
		:param info:         The button.
		:param descriptions: The descriptions of the last columns, in their order. A column before them gets no tooltip.
		"""
		rows =  tableGroup.next_node(nodes.thead).children
		texts = tuple(descriptions)
		for entry, description in zip(rows[-1].children[-len(texts):], texts):
			paragraph =    entry[0]
			paragraph[:] = [ReportColumnTitle("", "", *paragraph.children, description=description)]

		corner = rows[0][-1]
		corner["classes"].append("report-info-cell")
		corner[0].append(info)

	def _internalError(
		self,
		container: nodes.container,
		location: str,
		message: str,
		exception: Exception
	) -> list[nodes.Node]:
		"""
		Report an exception a directive couldn't recover from, in the log **and** on the page.

		A directive that fails silently leaves a hole in the documentation that nobody notices. This puts the message
		where a reader sees it and the traceback where a maintainer does. The exception's notes - e.g. how to install a
		missing package - are logged below it.

		:param container: The container the message is put into.
		:param location:  Name of the logger, which is what the log line is attributed to.
		:param message:   What went wrong, in one sentence.
		:param exception: The exception that was caught.
		:returns:         The container, as the list a directive's ``run`` returns.
		"""
		logger = getLogger(location)
		logger.error(f"{message}")
		logger.error(f"  {getTypeName(exception)}: {exception}")
		for note in getattr(exception, "__notes__", ()):
			logger.error(f"    {note}")

		if exception.__cause__ is not None:
			logger.error(f"    {getTypeName(exception.__cause__)}: {exception.__cause__}")

		# the traceback as text: an exception's traceback can't be sent from a process reading documents in parallel
		try:
			lines = format_exception(exception)
		except ImportError:
			# Python 3.15 describes a ModuleNotFoundError by searching the missing module's package, which may fail, too
			lines = format_tb(exception.__traceback__)

		logger.error(f"{exception}\n{''.join(lines).rstrip()}")

		container += nodes.paragraph(text=message)

		return [container]


@export
class ConfigurableDirective(BaseDirective):
	"""
	Base-class for a directive, whose options can have defaults in the configuration.

	A derived class sets :attr:`configName` to the name of the configuration value - a dictionary of options and their
	values, written as in the directive -, and :attr:`configurableOptions` to the options, which can have a default.
	:meth:`_Options` returns the options of the directive together with these defaults.
	"""

	configName:          str                       #: Name of the configuration value with the options' defaults.
	configurableOptions: ClassVar[dict[str, Any]]  #: Options having a default, with their validator functions.

	@classmethod
	def CheckConfiguration(cls, config: Config) -> None:
		"""
		Check the defaults of the options.

		:param config:                The configuration.
		:raises SphinxExtensionError: If the configuration value names an unknown option.
		:raises SphinxExtensionError: If the value of an option is wrong.
		"""
		for name, value in config[cls.configName].items():
			if (converter := cls.configurableOptions.get(name, None)) is None:
				ex = SphinxExtensionError(f"conf.py: {cls.configName}: Unknown option '{name}'.")
				ex.add_note(f"Known options: {', '.join(cls.configurableOptions)}.")
				raise ex

			try:
				converter(value)
			except (AttributeError, TypeError, ValueError) as cause:
				ex = SphinxExtensionError(f"conf.py: {cls.configName}: Wrong value for option '{name}'.")
				ex.add_note(f"Got value '{value}'.")
				raise ex from cause

	def _Options(self) -> dict[str, Any]:
		"""
		Return the options of the directive, and the defaults of the configuration for the other options.

		:returns: The values by the options' names.
		"""
		defaults = self.config[self.configName]
		return {name: self.configurableOptions[name](value) for name, value in defaults.items()} | self.options


@export
def installStaticFiles(sphinx: Sphinx) -> None:
	"""
	Call-back for Sphinx' ``builder-inited`` event, writing the stylesheets and the scripts into the build and linking
	them.

	A file is named by the hash of its content, so a browser re-reads it when it changes and re-uses it when it doesn't.
	Older copies are removed when the content changed.

	The script :data:`COPY_CODE_SCRIPT` is left out, if extension ``sphinx_copybutton`` is loaded, as a code block would
	have two buttons.

	:param sphinx: The Sphinx application.
	"""
	staticDirectory = (Path(sphinx.outdir) / "_pyTooling_static").resolve()
	staticDirectory.mkdir(exist_ok=True)
	sphinx.config.html_static_path.append(str(staticDirectory))

	resources = [
		(STYLESHEET,          sphinx.add_css_file),
		(SCRIPT,              sphinx.add_js_file),
		(ZOOM_BOX_SCRIPT,     sphinx.add_js_file),
		(SAVE_DRAWING_SCRIPT, sphinx.add_js_file)
	]
	if getattr(sphinx.config, READ_THE_DOCS_CONFIG):
		resources.append((READ_THE_DOCS_STYLESHEET, sphinx.add_css_file))

	if getattr(sphinx.config, COPY_BUTTONS_CONFIG) and "sphinx_copybutton" not in sphinx.extensions:
		resources.append((COPY_CODE_SCRIPT, sphinx.add_js_file))

	for resource, addFile in resources:
		stem, _, suffix = resource.rpartition(".")
		content = getResourceFile(SphinxResources, resource).read_text(encoding="utf-8")
		digest = md5(content.encode("utf-8")).hexdigest()  # nosec B324 - a cache-busting name, not a signature
		staticFile = staticDirectory / f"{stem}.{digest}.{suffix}"
		addFile(staticFile.name)

		if not staticFile.exists():
			# Only this package's own copies - the directory is on 'html_static_path', so another extension may
			# have written its files beside ours.
			for outdated in staticDirectory.glob(f"{stem}.*.{suffix}"):
				outdated.unlink()

			staticFile.write_text(content, encoding="utf-8")


@export
def installLaTeXPackage(sphinx: Sphinx) -> None:
	"""
	Call-back for Sphinx' ``builder-inited`` event, writing the LaTeX package :data:`LATEX_PACKAGE` into the build of a
	LaTeX builder, where the document's ``\\usepackage`` finds it.

	:param sphinx: The Sphinx application.
	"""
	if sphinx.builder.format != "latex":
		return

	content = readResourceFile(SphinxResources, f"{LATEX_PACKAGE}.sty")
	with (Path(sphinx.outdir) / f"{LATEX_PACKAGE}.sty").open("w", encoding="utf-8") as file:
		file.write(content)


@export
def extendProlog(sphinx: Sphinx, config: Any) -> None:
	"""
	Call-back for Sphinx' ``config-inited`` event, appending the shared substitutions to ``rst_prolog``.

	A role can be registered; a **substitution** cannot - ``|br|`` is substitution syntax, and every project writes
	it that way already. Appending them here is what lets a project delete them from its own prolog without changing
	a single document.

	A substitution or an included substitution file the project's prolog defines already is not appended, so the
	project's definition stays and docutils reports no duplicate definition.

	:param sphinx: The Sphinx application.
	:param config: The configuration, after :file:`conf.py` was read.
	"""
	definition = re_compile(r"^\.\. (\|[^|]+\||include:: \S+)", MULTILINE)

	prolog =  "" if config.rst_prolog is None else config.rst_prolog
	defined = set(definition.findall(prolog))

	blocks = []
	for block in SUBSTITUTIONS.strip("\n").split("\n\n"):
		if definition.match(block)[1] not in defined:
			blocks.append(block)

	config.rst_prolog = prolog + "\n\n" + "\n\n".join(blocks) + "\n"


@export
def setLaTeXDefaults(sphinx: Sphinx, config: Config) -> None:
	"""
	Call-back for Sphinx' ``config-inited`` event, setting LaTeX defaults, unless :file:`conf.py` sets them.

	* ``latex_table_style``: ``["booktabs"]``, without Sphinx' default ``colorrows``.
	* ``latex_elements["maxlistdepth"]``: ``"10"`` nested lists, e.g. a :rst:dir:`tree` with more than 4 levels.

	:param sphinx: The Sphinx application.
	:param config: The configuration, after :file:`conf.py` was read.
	"""
	if "latex_table_style" not in config._raw_config and "latex_table_style" not in config.overrides:
		config.latex_table_style = ["booktabs"]

	config.latex_elements = {"maxlistdepth": "10"} | config.latex_elements


@export
class ReportEntry(NamedTuple):
	"""
	An object of a report shown by a generated page - a testcase, a source file, ...: where it is, and its names.

	An object is shown by a page of its own, or - with an anchor - by a part of another page.
	"""

	docName:   str                    #: Name of the generated document showing the object.
	reportID:  str                    #: Identifier of the report in its configuration value.
	path:      tuple[str, ...]        #: Names of the objects from the report's root down to this object's own name.
	separator: str                    #: Separator of the names in a qualified name, e.g. ``.`` or ``/``.
	title:     Nullable[str]          #: Title of the object written for a reader, if the report has one.
	anchor:    Nullable[str] = None   #: Anchor of the object's part of the page, or ``None`` for the whole page.

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to return the object's own name, the last element of :attr:`path`.

		:returns: The name.
		"""
		return self.path[-1]

	@readonly
	def QualifiedName(self) -> str:
		"""
		Read-only property to return the qualified name: the names of :attr:`path` joined by :attr:`separator`.

		A testcase of pytest is named ``pytest.tests.unit.Arithmetic.Addition.test_Positive``.

		:returns: The qualified name.
		"""
		return self.separator.join(self.path)

	def Matches(self, name: str) -> bool:
		"""
		Check whether a name is the qualified name or a suffix of it, which starts at an element of :attr:`path`.

		:param name: The name as written in a reference, without a report ID.
		:returns:    ``True`` if the name is the qualified name or one of its suffixes.
		"""
		return any(self.separator.join(self.path[index:]) == name for index in range(len(self.path)))


@export
class ReportRoleDefinition(NamedTuple):
	"""
	What a role of domain ``report`` refers to: a kind of object of the reports declared in a configuration value.
	"""

	objectType:  str           #: The object type, as listed by the domain, e.g. ``testcase``.
	configValue: str           #: The configuration value declaring the reports; its first report is the default one.
	reports:     str           #: The reports, as a warning names them, e.g. ``unit test reports``.
	lineAnchors: bool = False  #: Whether a target may end in ``#<line number>``, linking to the line on the page.


LINE_ANCHOR = re_compile(r"#(\d+)$")
"""The line number a target of a role with line anchors may end in, e.g. ``#12`` of ``src/Counter.vhdl#12``."""

REPORT_ROLES = {
	"tc":     ReportRoleDefinition("testcase",  "pyTooling_Unittest_Testsuites",   "unit test reports"),
	"ts":     ReportRoleDefinition("testsuite", "pyTooling_Unittest_Testsuites",   "unit test reports"),
	"cov":    ReportRoleDefinition("source",    "pyTooling_CodeCoverage_Packages", "code coverage reports", True),
	"doccov": ReportRoleDefinition("module",    "pyTooling_DocCoverage_Packages",  "documentation coverage reports"),
}
"""The roles referring to the objects of reports with pages, by role name."""


@export
class ReportRole(XRefRole):
	"""
	A role of domain ``report`` referring to an object of a report with pages.

	Role ``tc`` refers to a testcase, ``ts`` to a testsuite.

	Sphinx registers a role outside a domain without one, so the reference would be resolved by nobody; this role puts
	its domain - ``report``, or the one of a domain derived from :class:`ReportDomain` - on the reference, and uses its
	name as the reference's type. So it works as ``:report:tc:`` and as the global ``:tc:``.
	"""

	_domain: str  #: Name of the domain resolving the role's references.

	def __init__(self, *, domain: str = "report", **kwargs: Any) -> None:
		"""
		Initializes a role of domain ``report``, or of a domain derived from :class:`ReportDomain`.

		:param domain:      Optional, name of the domain resolving the role's references. Default: ``"report"``.
		:param kwargs:      The parameters of :class:`~sphinx.roles.XRefRole`.
		:raises ValueError: If parameter 'domain' is None.
		:raises TypeError:  If parameter 'domain' is not of type :class:`str`.
		"""
		super().__init__(**kwargs)

		if domain is None:
			raise ValueError("Parameter 'domain' is None.")
		elif not isinstance(domain, str):
			ex = TypeError("Parameter 'domain' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(domain)}'.")
			raise ex

		self._domain = domain

	def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:
		"""
		Create the reference, or only the text if the role is written with ``!``.

		:returns: The nodes and messages a role returns.
		"""
		self.refdomain = self._domain
		self.reftype = self.name.rpartition(":")[2]
		self.classes = ["xref", self._domain, f"{self._domain}-{self.reftype}"]

		if self.disabled:
			return self.create_non_xref_node()

		return self.create_xref_node()


@export
class ReportDomain(Domain):
	"""
	The Sphinx domain ``report``, integrating unit test, code coverage and documentation coverage reports.

	Its directives are registered by :func:`setup`, and read their reports from the files declared in :file:`conf.py`.

	A report with generated pages contributes an object per page - e.g. a unit test report its testsuites and
	testcases -, which the roles of :data:`REPORT_ROLES` refer to, e.g. ``:report:tc:``, also registered as ``:tc:``. A
	reference names an object by its qualified name, or by a suffix of it, optionally preceded by the report's
	identifier and a colon; without one, the first report of the role's configuration value is meant.

	A domain of another family of reports - e.g. a build summary of a simulation framework - derives from it: it names
	its roles in :attr:`_ROLES`, and declares :attr:`name`, :attr:`object_types`, :attr:`initial_data`, :attr:`roles` and
	:attr:`dangling_warnings` from them, as this domain does from :data:`REPORT_ROLES`. Its roles are
	:class:`ReportRole` instances naming the domain.
	"""

	_ROLES: ClassVar[dict[str, ReportRoleDefinition]] = REPORT_ROLES  #: The domain's roles, by role name.

	name =         "report"  #: Name of the domain, the prefix of its directives.
	label =        "rpt"     #: Name of the domain, as displayed.
	data_version = 2         #: Version of the domain data's layout; a pickled environment of another version is dropped.

	object_types = {
		definition.objectType: ObjType(definition.objectType, roleName) for roleName, definition in REPORT_ROLES.items()
	}  #: The objects: per role, the objects of the reports with generated pages.
	initial_data: dict[str, Any] = {
		roleName: {} for roleName in REPORT_ROLES
	}  #: The data of an empty documentation: per role, no object.
	roles = {
		roleName: ReportRole(innernodeclass=nodes.inline, warn_dangling=True) for roleName in REPORT_ROLES
	}  #: The roles, also registered without the domain's prefix.
	dangling_warnings = {
		roleName: f"{definition.objectType} '%(target)s' not found in the {definition.reports}"
		for roleName, definition in REPORT_ROLES.items()
	}  #: The warning for a reference to an unknown object, per role.

	def AddEntry(self, roleName: str, entry: ReportEntry) -> None:
		"""
		Register an object, which has a generated page.

		:param roleName: Name of the role referring to the object.
		:param entry:    The object.
		"""
		self.data[roleName].setdefault(entry.reportID, {})[entry.QualifiedName] = entry

	def FindEntries(self, roleName: str, target: str) -> list[ReportEntry]:
		"""
		Find the objects a reference's target names.

		A target is ``[<report ID>:]<name>``. If the part before the first colon isn't the identifier of a report, the
		whole target is the name in the default report - the first one of the role's configuration value -, as e.g. a
		parametrized testcase's name may contain a colon. A name is a qualified name or a suffix of one (see
		:meth:`ReportEntry.Matches`); an exact qualified name wins over suffixes.

		:param roleName: Name of the role referring to the object.
		:param target:   The reference's target.
		:returns:        The matching entries: none, one, or several if the name is ambiguous.
		"""
		reports: dict[str, dict[str, ReportEntry]] = self.data[roleName]
		configuredReports = list(self.env.config[self._ROLES[roleName].configValue])

		reportID, separator, name = target.partition(":")
		if separator == "" or reportID not in configuredReports:
			if len(configuredReports) == 0:
				return []

			reportID, name = configuredReports[0], target

		entries = reports.get(reportID, {})
		if (entry := entries.get(name)) is not None:
			return [entry]

		return [entry for entry in entries.values() if entry.Matches(name)]

	def clear_doc(self, docname: str) -> None:
		"""
		Forget the objects of a document, before it is generated again.

		:param docname: Name of the document.
		"""
		for roleName in self._ROLES:
			for entries in self.data[roleName].values():
				for qualifiedName in [name for name, entry in entries.items() if entry.docName == docname]:
					del entries[qualifiedName]

	def merge_domaindata(self, docnames: Iterable[str], otherdata: dict[str, Any]) -> None:
		"""
		Take over the objects a parallel reader collected for its documents.

		:param docnames:  Names of the documents the other reader read.
		:param otherdata: The other reader's domain data.
		"""
		documents = set(docnames)
		for roleName in self._ROLES:
			for reportID, entries in otherdata[roleName].items():
				ownEntries = self.data[roleName].setdefault(reportID, {})
				for qualifiedName, entry in entries.items():
					if entry.docName in documents:
						ownEntries[qualifiedName] = entry

	def resolve_xref(
		self,
		env: BuildEnvironment,
		fromdocname: str,
		builder: Builder,
		typ: str,
		target: str,
		node: pending_xref,
		contnode: nodes.Element
	) -> Nullable[nodes.Element]:
		"""
		Resolve a reference to an object of a report into a link to its page.

		The link shows the object's name, or the title written in the role; in HTML, its title written for a reader - if
		the report has one - is shown on hover. It points to the object's anchor, if it has one, and to a line, if the
		target ends in one. An ambiguous name is warned about and shown as text.

		:param env:         The build environment.
		:param fromdocname: Name of the document holding the reference.
		:param builder:     The builder writing the documents.
		:param typ:         The role's name.
		:param target:      The object referred to.
		:param node:        The reference.
		:param contnode:    The reference's text.
		:returns:           The link, the text if the name is ambiguous or the builder doesn't write the page, or
		                    ``None`` if nothing matches.
		"""
		if typ not in self._ROLES:
			return None

		anchor = line = ""
		if self._ROLES[typ].lineAnchors and (match := LINE_ANCHOR.search(target)) is not None:
			target, line = target[:match.start()], match[1]
			anchor = f"L{line}"

		entries = self.FindEntries(typ, target)
		if len(entries) == 0:
			return None
		elif len(entries) > 1:
			candidates = ", ".join(sorted(f"{entry.reportID}:{entry.QualifiedName}" for entry in entries))
			getLogger(__name__).warning(
				f"{self._ROLES[typ].objectType} '{target}' is ambiguous, candidates: {candidates}",
				location=node, type="ref", subtype=typ
			)
			return contnode

		entry = entries[0]
		if node.get("refexplicit", False):
			content = contnode
		else:
			text = entry.Name if line == "" else f"{entry.Name}:{line}"
			content = nodes.inline(text, text, classes=contnode["classes"])

		try:
			return make_refnode(builder, fromdocname, entry.docName, anchor or entry.anchor, content, entry.title)
		except NoUri:
			# a builder may not write every document, so a link to a page becomes the name
			return content

	def resolve_any_xref(
		self,
		env: BuildEnvironment,
		fromdocname: str,
		builder: Builder,
		target: str,
		node: pending_xref,
		contnode: nodes.Element
	) -> list[tuple[str, nodes.reference]]:
		"""
		Resolve a reference of role ``:any:`` to an object of a report with an unambiguous name.

		:param env:         The build environment.
		:param fromdocname: Name of the document holding the reference.
		:param builder:     The builder writing the documents.
		:param target:      The text referred to.
		:param node:        The reference.
		:param contnode:    The reference's text.
		:returns:           A role and link per kind of object the text names unambiguously.
		"""
		results: list[tuple[str, nodes.reference]] = []
		for roleName in self._ROLES:
			if len(entries := self.FindEntries(roleName, target)) == 1:
				entry = entries[0]
				content = nodes.inline(entry.Name, entry.Name, classes=contnode["classes"])
				reference = make_refnode(builder, fromdocname, entry.docName, entry.anchor, content, entry.title)
				results.append((f"{self.name}:{roleName}", reference))

		return results

	def get_objects(self) -> Iterator[tuple[str, str, str, str, str, int]]:
		"""
		Name the objects of the reports, for the search and for other documentations referring to them.

		An object's name is ``<report ID>:<qualified name>``. A testcase gets a lower search priority than a testsuite,
		as a report may have thousands of them.

		:returns: A tuple per object: name, display name, type, document, anchor and search priority.
		"""
		for roleName, definition in self._ROLES.items():
			priority = 2 if roleName == "tc" else 1
			for reportID, entries in self.data[roleName].items():
				for qualifiedName, entry in entries.items():
					yield (
						f"{reportID}:{qualifiedName}", entry.QualifiedName, definition.objectType, entry.docName,
						entry.anchor or "", priority
					)


@export
class PyToolingDomain(Domain):
	"""
	The Sphinx domain ``pytooling``, holding the directives for drawings and other large content.

	Its directives :rst:dir:`pytooling:canvas` (:class:`~pyTooling.Sphinx.Canvas.Canvas`) and
	:rst:dir:`pytooling:zoom-box` (:class:`~pyTooling.Sphinx.ZoomBox.ZoomBox`) are registered by :func:`setup`.
	The domain keeps no data: it has no objects to refer to.
	"""

	name =  "pytooling"  #: Name of the domain, the prefix of its directives.
	label = "pyTooling"  #: Name of the domain, as displayed.

	def merge_domaindata(self, docnames: Iterable[str], otherdata: dict[str, Any]) -> None:
		"""
		Take over the data a parallel reader collected for its documents, which is none.

		:param docnames:  Names of the documents the other reader read.
		:param otherdata: The other reader's domain data.
		"""


@export
def checkReportConfiguration(sphinx: Sphinx, config: Config) -> None:
	"""
	Call-back for Sphinx' ``config-inited`` event, checking the reports' configuration values and loading their settings.

	A mistake is logged as an error rather than stopping the build; a directive naming that report fails on its own.

	:param sphinx: The Sphinx application.
	:param config: The configuration, after :file:`conf.py` was read.
	"""
	from pyTooling.Sphinx.CodeCoverage import CodeCoverageBase
	from pyTooling.Sphinx.DocCoverage  import DocCoverageBase
	from pyTooling.Sphinx.Unittest     import UnittestSummary

	checkConfigurations = (
		CodeCoverageBase.CheckConfiguration,
		DocCoverageBase.CheckConfiguration,
		UnittestSummary.CheckConfiguration,
	)

	for check in checkConfigurations:
		try:
			check(sphinx, config)
		except ReportExtensionError as ex:
			getLogger(__name__).error(f"Caught {getTypeName(ex)} when checking configuration variables.\n  {ex}")


@export
def readReports(sphinx: Sphinx) -> None:
	"""
	Call-back for Sphinx' ``builder-inited`` event, reading the report files, analyzing the documented packages, and
	registering the reports' pages.

	:param sphinx: The Sphinx application.
	"""
	from pyTooling.Sphinx.CodeCoverage      import CodeCoverageBase
	from pyTooling.Sphinx.CodeCoveragePages import CodeCoverageReportPages
	from pyTooling.Sphinx.DocCoverage       import DocCoverageBase, DocCoverageReportPages
	from pyTooling.Sphinx.Unittest          import UnittestSummary
	from pyTooling.Sphinx.UnittestPages     import UnittestReportPages

	CodeCoverageBase.ReadReports(sphinx)
	DocCoverageBase.AnalyzePackages(sphinx)
	UnittestSummary.ReadReports(sphinx)
	CodeCoverageReportPages.CreatePages(sphinx)
	DocCoverageReportPages.CreatePages(sphinx)
	UnittestReportPages.CreatePages(sphinx)


@export
def setup(sphinx: Sphinx) -> dict[str, Any]:
	"""
	Register the roles, the nodes, the directives and the domains ``report`` and ``pytooling`` with Sphinx.

	The modules are imported here rather than with the package, and none of them imports an optional dependency at
	module level - e.g. pyEDAA.Reports is imported only when a report is read - so the extension works without them.

	:param sphinx: The Sphinx application to register with.
	:returns:      The extension's metadata.
	"""
	from pyTooling.Sphinx.Abbreviation       import CONFIG_PREFIX as ABBREVIATION_PREFIX, ROLES as ABBREVIATION_ROLES, \
	                                                AbbreviationDomain, AbbreviationRole, Abbreviations
	from pyTooling.Sphinx.Canvas             import Canvas
	from pyTooling.Sphinx.ClassDiagram       import CLASS_DIAGRAM_CONFIG, ClassDiagram, checkClassDiagramConfiguration
	from pyTooling.Sphinx.ClassReference     import ClassReferencePages
	from pyTooling.Sphinx.ClassTree          import ClassTree
	from pyTooling.Sphinx.CodeCoverage       import CONFIG_PREFIX as CODE_COVERAGE_PREFIX, CodeCoverage, \
	                                                CodeCoverageBase, CodeCoverageLegend, FileCoverage
	from pyTooling.Sphinx.CodeCoveragePages  import CodeCoverageReportPages
	from pyTooling.Sphinx.CondensedClass     import CondensedClass
	from pyTooling.Sphinx.DependencyTable    import CONFIG_PREFIX, PROJECT_ROOT_CONFIG, DependencyTable, \
	                                                ReplaceFoldedDependencies, ReplaceOverrideNotes, \
	                                                clearReport, mergeReport, prepareEntrypoints, reportBuildTime
	from pyTooling.Sphinx.DocCoverage        import CONFIG_PREFIX as DOC_COVERAGE_PREFIX, DocCoverageBase, \
	                                                DocCoverageLegend, DocCoverageReportPages, DocStrCoverage
	from pyTooling.Sphinx.Drawing            import PutDrawingsOnLandscapePages, ReplaceDrawings, ignoreMissingTarget
	from pyTooling.Sphinx.ExternalLink       import CONFIG_PREFIX as EXTERNAL_LINK_PREFIX, BaseExternalLinkTransform, \
	                                                MarkDownloadLinks, MarkExternalLinks, MarkIntersphinxLinks, \
	                                                AddDownloadSizes, checkExternalLinkConfiguration
	from pyTooling.Sphinx.GitHubMarkdown     import RasterizeShieldsBadges
	from pyTooling.Sphinx.InheritanceDiagram import INHERITANCE_DIAGRAM_CONFIG, REPLACE_INHERITANCE_DIAGRAM_CONFIG, \
	                                                replaceInheritanceDiagram
	from pyTooling.Sphinx.JSONSchemaGraph    import JSONSchemaGraph
	from pyTooling.Sphinx.Pages              import SourcePageParser
	from pyTooling.Sphinx.ReferenceModel     import PACKAGES_CONFIG as CLASS_REFERENCE_PACKAGES_CONFIG, \
	                                                TEMPLATE_CONFIG as CLASS_REFERENCE_TEMPLATE_CONFIG
	from pyTooling.Sphinx.Roles              import BREAK_ROLES, COPY_ROLE, DOI_ROLE, PYTHON_CODE_ROLE, \
	                                                STYLE_ROLES, breakRole, copyRole, doiRole, pythonCodeRole, \
	                                                styleRole
	from pyTooling.Sphinx.Shields            import Shields, checkVectorBadges
	from pyTooling.Sphinx.Tree               import RemoveTreeLegends, Tree
	from pyTooling.Sphinx.UnicodeTable       import RemoveUnicodeGlyphs, UnicodeTable
	from pyTooling.Sphinx.Unittest           import CONFIG_PREFIX as UNITTEST_PREFIX, UnittestSummary
	from pyTooling.Sphinx.UnittestPages      import UnittestReportPages
	from pyTooling.Sphinx.Workaround         import FixLatexTableWidths
	from pyTooling.Sphinx.XMLSchemaGraph     import XMLSchemaGraph
	from pyTooling.Sphinx.ZoomBox            import ZoomBox

	for roleName in STYLE_ROLES:
		sphinx.add_role(roleName, styleRole)

	for roleName in BREAK_ROLES:
		sphinx.add_role(roleName, breakRole)

	sphinx.add_role(PYTHON_CODE_ROLE, pythonCodeRole)
	sphinx.add_role(COPY_ROLE, copyRole)
	sphinx.add_role(DOI_ROLE, doiRole)

	# the abbreviation roles outside their domain too, as LaTeX' 'acro' names them: ':acs:', not ':abbreviation:acs:'
	sphinx.add_domain(AbbreviationDomain)
	for roleName in ABBREVIATION_ROLES:
		sphinx.add_role(roleName, AbbreviationRole(innernodeclass=nodes.inline, warn_dangling=True))

	# the report roles outside their domain too: ':tc:', not only ':report:tc:'
	for roleName in REPORT_ROLES:
		sphinx.add_role(roleName, ReportRole(innernodeclass=nodes.inline, warn_dangling=True))

	sphinx.add_directive("condensed-class", CondensedClass)
	sphinx.add_directive("class-diagram", ClassDiagram)
	sphinx.add_directive("dependency-table", DependencyTable)
	sphinx.add_directive("jsonschema-graph", JSONSchemaGraph)
	sphinx.add_directive("xmlschema-graph", XMLSchemaGraph)
	sphinx.add_directive("shields", Shields)
	sphinx.add_directive("tree", Tree)
	sphinx.add_directive("class-tree", ClassTree)
	sphinx.add_directive("unicode-table", UnicodeTable)
	sphinx.add_directive("abbreviations", Abbreviations)

	# Without the domain, these become global directives: 'add_directive' instead of 'add_directive_to_domain'.
	reportDirectives = {
		"code-coverage":        CodeCoverage,
		"code-coverage-legend": CodeCoverageLegend,
		"file-coverage":        FileCoverage,
		"doc-coverage":         DocStrCoverage,
		"doc-coverage-legend":  DocCoverageLegend,
		"unittest-summary":     UnittestSummary,
	}
	sphinx.add_domain(ReportDomain)
	for directiveName, directive in reportDirectives.items():
		sphinx.add_directive_to_domain(ReportDomain.name, directiveName, directive)

	sphinx.add_domain(PyToolingDomain)
	sphinx.add_directive_to_domain(PyToolingDomain.name, "canvas", Canvas)
	sphinx.add_directive_to_domain(PyToolingDomain.name, "zoom-box", ZoomBox)

	for entry in NODES:
		if "latex" in entry:
			sphinx.add_node(entry["node"], html=entry["html"], latex=entry["latex"])
		else:
			sphinx.add_node(entry["node"], html=entry["html"])

	# those of the same priority run in this order
	for transformation in (
		ReplaceDrawings,
		PutDrawingsOnLandscapePages,
		FixLatexTableWidths,
		RemoveTreeLegends,
		ReplaceFoldedDependencies,
		ReplaceOverrideNotes,
		RemoveUnicodeGlyphs,
		RasterizeShieldsBadges,
		# HTML only: the first marks the links written with their URI, the second the links resolved in between
		MarkExternalLinks,
		MarkIntersphinxLinks,
		MarkDownloadLinks,
		AddDownloadSizes
	):
		sphinx.add_post_transform(transformation)

	# the report tables are put into 'Landscape' nodes, whose LaTeX environment is package 'pdflscape''s
	sphinx.add_latex_package("pdflscape")
	# the extension's own package, which 'installLaTeXPackage' copies into the build
	sphinx.add_latex_package(LATEX_PACKAGE)

	sphinx.setup_extension("sphinx.ext.graphviz")
	sphinx.setup_extension("sphinx.ext.imgconverter")
	# loaded here, so its directive can be replaced, wherever 'conf.py' lists it
	sphinx.setup_extension("sphinx.ext.inheritance_diagram")

	for prefix, configValues in (
		(CONFIG_PREFIX,        DependencyTable.configValues),
		(CODE_COVERAGE_PREFIX, CodeCoverageBase.configValues),
		(DOC_COVERAGE_PREFIX,  DocCoverageBase.configValues),
		(UNITTEST_PREFIX,      UnittestSummary.configValues),
		(EXTERNAL_LINK_PREFIX, BaseExternalLinkTransform.configValues),
	):
		for configName, (default, rebuild, types) in configValues.items():
			sphinx.add_config_value(f"{prefix}_{configName}", default, rebuild, types)

	for configName, (default, rebuild, types) in Abbreviations.configValues.items():
		sphinx.add_config_value(f"{ABBREVIATION_PREFIX}_{configName}", default, rebuild, types)

	sphinx.add_config_value(PROJECT_ROOT_CONFIG, None, "env", (str, Path))
	sphinx.add_config_value(READ_THE_DOCS_CONFIG, False, "html", (bool, ))
	sphinx.add_config_value(SAVE_BUTTONS_CONFIG, True, "html", (bool, ))
	sphinx.add_config_value(COPY_BUTTONS_CONFIG, True, "html", (bool, ))
	sphinx.add_config_value(CLASS_DIAGRAM_CONFIG, {}, "env", (dict, ))
	sphinx.add_config_value(INHERITANCE_DIAGRAM_CONFIG, {}, "env", (dict, ))
	sphinx.add_config_value(REPLACE_INHERITANCE_DIAGRAM_CONFIG, False, "env", (bool, ))
	sphinx.add_config_value(CLASS_REFERENCE_PACKAGES_CONFIG, {}, "env", (dict, ))
	sphinx.add_config_value(CLASS_REFERENCE_TEMPLATE_CONFIG, None, "env", (str, ))

	sphinx.connect("config-inited", extendProlog)
	sphinx.connect("config-inited", setLaTeXDefaults)
	# after the configuration values above are registered, and before any document is read - a requirements file
	# that doesn't exist should end the build here rather than in the middle of a page
	sphinx.connect("config-inited", prepareEntrypoints)
	sphinx.connect("config-inited", checkReportConfiguration)
	sphinx.connect("config-inited", checkExternalLinkConfiguration)
	sphinx.connect("config-inited", checkClassDiagramConfiguration)
	sphinx.connect("config-inited", replaceInheritanceDiagram)
	sphinx.connect("builder-inited", readReports)
	for reportPages in (CodeCoverageReportPages, DocCoverageReportPages, UnittestReportPages):
		sphinx.connect("env-before-read-docs", reportPages.GenerateAll)
		sphinx.connect("html-page-context", reportPages.HideSource)
	sphinx.add_source_parser(SourcePageParser)
	sphinx.connect("config-inited", ClassReferencePages.CheckConfiguration)
	sphinx.connect("builder-inited", ClassReferencePages.CreatePages)
	sphinx.connect("env-get-outdated", ClassReferencePages.RegisterAll)
	sphinx.connect("env-before-read-docs", ClassReferencePages.StartReading)
	sphinx.connect("env-updated", ClassReferencePages.FinishReading)
	sphinx.connect("html-page-context", ClassReferencePages.HideSource)
	sphinx.connect("env-before-read-docs", clearReport)
	sphinx.connect("env-merge-info", mergeReport)
	sphinx.connect("build-finished", reportBuildTime)
	sphinx.connect("builder-inited", installStaticFiles)
	sphinx.connect("builder-inited", installLaTeXPackage)
	sphinx.connect("doctree-resolved", checkVectorBadges)
	sphinx.connect("warn-missing-reference", ignoreMissingTarget)

	# The extension's version is the package's, so a second number to keep in step would only ever disagree.
	return {
		"version":             __version__,
		"env_version":         3,  # to be increased, if a node changes: Sphinx reads the stored documents again
		"parallel_read_safe":  True,
		"parallel_write_safe": True
	}
