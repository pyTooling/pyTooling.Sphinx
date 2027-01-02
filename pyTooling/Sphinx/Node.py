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
The docutils nodes pyTooling.Sphinx adds, and what registering one with Sphinx takes.

A node is a class here; the functions writing it are in a module per output format - :mod:`~pyTooling.Sphinx.HTML`
and :mod:`~pyTooling.Sphinx.LaTeX` - and :data:`~pyTooling.Sphinx.NODES` pairs both for :func:`~pyTooling.Sphinx.setup`.
A node without visitors for a format is written by the visitors of its base-class there.
"""
from __future__                     import annotations

from hashlib                        import sha1
from importlib.metadata             import PackageNotFoundError, version
from os                             import getpid
from pathlib                        import Path
from typing                         import TYPE_CHECKING, Any, Callable, ClassVar, Iterable, NotRequired, \
                                           Optional as Nullable, Self, TypedDict, Union

from docutils                       import nodes
from sphinx.util.logging            import getLogger

from pyTooling.Common               import __version__ as pyToolingVersion, getFullyQualifiedName
from pyTooling.Decorators           import export
from pyTooling.Exceptions           import MissingDependencyError

if TYPE_CHECKING:
	from pyTooling.Cartesian2D.Groups import Canvas2D
	from pyTooling.Sphinx.Drawing     import DrawingFormat


__all__ = ["visitFunc", "departFunc", "COVERAGE_STATES", "DOCUMENTATION_STATES"]

COVERAGE_STATES = {
	"covered":   "covered",
	"partial":   "partial",
	"uncovered": "uncovered",
	"excluded":  "excluded",
	"":          "not executable",
}
"""
The coverage states of a listing's lines, as the listing's legend names them, by state; ``""`` for a line, which
isn't executable.
"""

DOCUMENTATION_STATES = {
	"documented":   "documented",
	"undocumented": "undocumented",
	"ignored":      "ignored",
	"excluded":     "excluded",
	"":             "not counted",
}
"""
The documentation states of a condensed listing's lines, as the listing's legend names them, by state; ``""`` for a
line, whose documentation isn't counted.
"""

type visitFunc =  Callable[[Any, Any], Any]
"""A function writing the start of a node: called with the translator and the node."""

type departFunc = Callable[[Any, Any], Any]
"""A function writing the end of a node: called with the translator and the node."""


@export
class RegisteredNode(TypedDict):
	"""An entry of :data:`~pyTooling.Sphinx.NODES`: a node class, and its visitors per output format."""

	name:  str                                        #: Name of the node.
	node:  type[nodes.Element]                        #: The node class to register.
	html:  tuple[visitFunc, departFunc]               #: Visit and depart function writing the node in HTML.
	latex: NotRequired[tuple[visitFunc, departFunc]]  #: Visit and depart function writing the node in LaTeX, if any.


@export
class TreeItem(nodes.list_item):
	"""
	An entry of a tree: a list item, which HTML draws around a ``<details>`` element if the entry has children.

	Attribute ``expanded`` states whether the entry is expanded initially, and is ``None`` if it has no children.
	Attribute ``columnWidth`` holds the width of the column of the entries' texts as a CSS length, measured from the
	tree's left edge, if the entry is a root of a tree with descriptions; else ``None``.
	"""


@export
class TreeLabel(nodes.paragraph):
	"""
	An entry's text: a paragraph, which HTML draws as the ``<summary>`` of the entry's ``<details>`` element.

	Attribute ``icon`` holds the icon of the entry's kind, ``expandedIcon`` and ``collapsedIcon`` the icons showing
	whether the entry is expanded. Both are ``None`` if the entry has no children. Attribute ``level`` holds the entry's
	level, ``0`` for a root, and ``descriptionColumn`` whether the tree has descriptions: then HTML draws the entry as
	a row of two columns, whether this entry has a description or not.

	An entry's description follows its text, as a :class:`TreeSeparator` and a :class:`TreeDescription`.
	"""


@export
class TreeSeparator(nodes.inline):
	"""
	The separator between an entry's text and its description: an en dash, which HTML skips.

	HTML draws the description in a column of its own. Every other format - e.g. LaTeX - writes its base-class, so the
	description follows the text in the same line: ``text – description``.
	"""


@export
class TreeDescription(nodes.inline):
	"""
	An entry's description, which HTML draws in a column of its own: all descriptions of a tree start at the same
	horizontal position, whatever the entry's level.
	"""


@export
class TreeLegend(nodes.paragraph):
	"""
	A tree's legend: a paragraph of :class:`TreeLegendItem` nodes, which HTML draws as one line above or below the tree.

	Formats drawing no icons in a tree don't get it: :class:`~pyTooling.Sphinx.Tree.RemoveTreeLegends` removes it.
	"""


@export
class TreeLegendItem(nodes.inline):
	"""
	An item of a tree's legend: the text explaining an icon. Attribute ``icon`` holds the icon.
	"""


@export
class ReportInfo(nodes.inline):
	"""
	A button explaining a report table, which HTML draws as an *i* in a circle at the right edge of the table's header. It
	opens a box. Every other format writes nothing.

	Attribute ``summary`` holds the first paragraph, and ``entries`` a list of ``(name, description)`` pairs, e.g. of the
	table's columns. ``identifier`` is the box' ID, which is unique on the page. The node has no children, so a format
	writing its base-class - an inline element - writes nothing.
	"""


@export
class ReportColumnTitle(nodes.inline):
	"""
	The title of a column in a report table, explained by a tooltip in HTML.

	Attribute ``description`` is the text of the tooltip. A format writing its base-class - an inline element - writes the
	title only.
	"""


@export
class CoverageScale(nodes.paragraph):
	"""
	A scale of coverage levels from 0 to 100 percent, on which the coverage of a report and its limit are marked.

	HTML draws it as a bar with a part per level. Every other format writes the node's text, a sentence with the levels.

	Attribute ``levels`` holds a tuple per level: its lower and upper limit in percent, its CSS class and its description.
	``coverage`` and ``limit`` hold the marked values in percent, and ``legend`` the CSS class of the legend's table,
	by which a stylesheet colors the levels.
	"""

	@classmethod
	def FromLevels(
		cls,
		levels:      dict[Union[int, str], dict[str, str]],
		coverage:    float,
		limit:       float,
		legendClass: str,
		**attributes: Any
	) -> Self:
		"""
		Create the scale of a report's coverage levels.

		:param levels:      The coverage levels: an upper limit in percent or ``error``, to a CSS class and text. Level
		                    ``error`` isn't a part of the scale.
		:param coverage:    The report's coverage, in range 0.0..1.0.
		:param limit:       The coverage below which the report fails, in range 0.0..1.0.
		:param legendClass: The CSS class of the legend's table.
		:param attributes:  Further attributes of the node.
		:returns:           The node.
		:raises ValueError: If parameter 'levels' is None.
		:raises TypeError:  If parameter 'levels' is not of type :class:`dict`.
		:raises ValueError: If parameter 'levels' has no level above 0 percent.
		:raises ValueError: If parameter 'coverage' is None.
		:raises TypeError:  If parameter 'coverage' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'coverage' is out of range 0.0..1.0.
		:raises ValueError: If parameter 'limit' is None.
		:raises TypeError:  If parameter 'limit' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'limit' is out of range 0.0..1.0.
		:raises ValueError: If parameter 'legendClass' is None.
		:raises TypeError:  If parameter 'legendClass' is not of type :class:`str`.
		"""
		if levels is None:
			raise ValueError("Parameter 'levels' is None.")
		elif not isinstance(levels, dict):
			ex = TypeError("Parameter 'levels' is not of type 'dict'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(levels)}'.")
			raise ex

		upperLimits = sorted(level for level in levels if isinstance(level, int) and level > 0)
		if len(upperLimits) == 0:
			raise ValueError("Parameter 'levels' has no level above 0 percent.")

		for name, value in (
			("coverage", coverage),
			("limit",    limit)
		):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(value, (float, int)):
				ex = TypeError(f"Parameter '{name}' is not of type 'float' or 'int'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex
			elif not (0.0 <= value <= 1.0):
				ex = ValueError(f"Parameter '{name}' is out of range 0.0..1.0.")
				ex.add_note(f"Got value '{value}'.")
				raise ex

		if legendClass is None:
			raise ValueError("Parameter 'legendClass' is None.")
		elif not isinstance(legendClass, str):
			ex = TypeError("Parameter 'legendClass' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(legendClass)}'.")
			raise ex

		parts = []
		lower = 0
		for upper in upperLimits:
			parts.append((lower, upper, levels[upper]["class"], levels[upper]["desc"]))
			lower = upper

		# neighboring levels with the same description are one item of the text
		items = [
			(upper, description) for index, (_, upper, _, description) in enumerate(parts)
			if index + 1 == len(parts) or parts[index + 1][3] != description
		]
		texts = [f"below {upper} % {description}" for upper, description in items[:-1]]
		texts.append(f"else {items[-1][1]}" if len(texts) > 0 else items[-1][1])

		return cls(
			"",
			f"Coverage levels: {', '.join(texts)}. Overall: {coverage * 100:.1f} %, limit: {limit * 100:.0f} %.",
			levels=parts,
			coverage=coverage * 100,
			limit=limit * 100,
			legend=legendClass,
			**attributes
		)


@export
class CopyButton(nodes.inline):
	"""
	A button copying a text into the clipboard, which HTML draws as a ``<button>``; every other format writes nothing.

	Attribute ``copy`` holds the text to copy, and ``label`` what the button does, for a screen reader and as a tooltip.
	The node has no children, so a format writing its base-class - an inline element - writes nothing.

	The script :file:`pyTooling.js` gives the button its function.
	"""


@export
class Abbreviation(nodes.abbreviation):
	"""
	A reference to an abbreviation in its short form, which HTML draws with a box explaining it on hover.

	Attributes ``short`` and ``long`` hold the abbreviation's forms, even if the node's text is a title the role was
	written with; ``summary`` holds the summary of its description the box shows, or an empty string. The attribute
	``explanation`` of the base-class is left unset: LaTeX and text would append it in parentheses, and an abbreviation
	is written in the form its role asks for.
	"""


@export
class OverrideNote(nodes.inline):
	"""
	A sign beside an entry of a dependency table, which HTML draws with a box showing what a license override states
	about the entry, on hover or keyboard focus.

	The node's first child is the sign's text; the children after it are the text the override states, as paragraphs,
	lists and block quotes. HTML writes them into the box, below a title bar with the sign and the label of the node's
	kind. LaTeX, text, manual pages and Texinfo have no hover:
	:class:`~pyTooling.Sphinx.DependencyTable.ReplaceOverrideNotes` turns the node into a footnote there, which opens with
	the label.
	"""

	_LABEL: ClassVar[str]  #: Label of the box's title bar and the footnote, naming what the note is.


@export
class LicenseFinding(OverrideNote):
	"""
	A warning sign beside a license, whose note is the finding: a caveat on the license.
	"""

	_LABEL: ClassVar[str] = "Finding"  #: Label of the box's title bar and the footnote.


@export
class OverrideJustification(OverrideNote):
	"""
	A pencil beside a license or a repository link stated by a license override, whose note is the override's
	justification.
	"""

	_LABEL: ClassVar[str] = "Stated by hand"  #: Label of the box's title bar and the footnote.


@export
class Landscape(nodes.container):
	"""
	A container whose content LaTeX puts on landscape pages; HTML writes the content only.

	A wide table is such content.

	LaTeX's ``landscape`` environment needs package ``pdflscape``, which :func:`~pyTooling.Sphinx.setup` requests. The
	report tables of domain ``report`` are what this node holds.
	"""


@export
class CoverageListing(nodes.literal_block):
	"""
	A source file's code coverage: its lines, syntax highlighted, each marked by its coverage state.

	Attribute ``lines`` holds a tuple per line: the line number, the state (``covered``, ``partial``, ``uncovered``,
	``excluded``, or ``""`` for a line, which isn't executable), the hits or ``None``, the number of branches and of
	taken branches, and the line's tokens as ``(CSS class, text)`` pairs - the short classes of Pygments' token types,
	which Sphinx' Pygments stylesheet colors. Attribute ``anchors`` states whether a line gets the ID ``L<number>``.
	Attribute ``path`` holds the file's path in the report, which the listing's header shows beside the legend of the
	coverage states.

	The node's text is the plain source, so a builder without visitors for this node writes it as a literal block.
	"""


@export
class DocCoverageListing(nodes.literal_block):
	"""
	A Python module's documentation coverage: its condensed source, syntax highlighted, each line marked by its
	documentation state.

	The source is condensed to what is documented: a function's or class' decorators, its header and its doc-string,
	fields and variables; a body is elided to one ``...`` line.

	Attribute ``lines`` holds a tuple per line: the line number - ``None`` for an elided body's ``...`` -, the state
	(``documented``, ``undocumented``, ``ignored``, ``excluded``, or ``""`` for a line, whose documentation isn't
	counted), and the line's tokens as ``(CSS class, text)`` pairs - the short classes of Pygments' token types, which
	Sphinx' Pygments stylesheet colors. Attribute ``path`` holds the module's path, which the listing's header shows
	beside the legend of the documentation states.

	The node's text is the condensed source, so a builder without visitors for this node writes it as a literal block.
	"""


@export
class Emoji(nodes.inline):
	"""
	An emoji: its characters, which HTML draws with its shortcode as tooltip.

	Attribute ``shortcode`` holds the emoji's GitHub shortcode without colons, e.g. ``tada``. LaTeX writes its base-class,
	so the characters as they are - LuaLaTeX draws them with a Unicode emoji font, which e.g. :file:`pytooling.sty` of
	the MiKTeX image maps them to.
	"""


@export
class TaskListCheckbox(nodes.inline):
	"""
	The checkbox opening a task list item, which HTML draws as a disabled checkbox.

	Attribute ``checked`` states whether the task is done. The node's text is a ballot box, with check if the task is
	done, so a format writing its base-class - an inline element - writes that character. LaTeX writes a box symbol.
	"""


@export
class ReportIndentation(nodes.inline):
	"""
	The name of an entry in a report table, indented by the entry's depth: HTML as a padding, LaTeX by a macro.

	Attribute ``level`` holds the number of indentation steps, e.g. ``2`` for a testcase in a testsuite. A wrapped name
	stays at its indentation. A format writing its base-class - an inline element - writes the name without indentation.

	The name is written as it is: Sphinx doesn't replace quotes, dashes and dots by typographic ones.
	"""

	def __init__(self, rawsource: str = "", text: str = "", *children: nodes.Node, **attributes: Any) -> None:
		"""
		Initializes an indented name.

		:param rawsource:  Optional, the source of the name. Default: ``""``.
		:param text:       Optional, the name. Default: ``""``.
		:param children:   Further children, like a reference.
		:param attributes: Attributes of the node, like ``level``.
		"""
		super().__init__(rawsource, text, *children, **attributes)
		self["support_smartquotes"] = False


@export
class LineBreak(nodes.inline):
	"""
	A line break inside a paragraph, which HTML writes as ``<br />`` and LaTeX as ``\\newline``.

	The node's text is a newline, so a format writing its base-class - an inline element - writes a space.
	"""


@export
class FoldedDependencies(nodes.container):
	"""
	The folded dependencies of a duplicate in a dependency table: a :class:`FoldedSummary` and the bullet
	list of the dependencies, which HTML draws as a ``<details>`` element, unfolded by a click on its summary.

	Formats that can't unfold anything - LaTeX, text, manual pages and Texinfo - get the summary alone:
	:class:`~pyTooling.Sphinx.DependencyTable.ReplaceFoldedDependencies` replaces the node.
	"""


@export
class FoldedSummary(nodes.paragraph):
	"""
	The summary of a duplicate's folded dependencies: how many there are, and a link to the line showing them; HTML
	draws it as the ``<summary>`` of the :class:`FoldedDependencies`'s ``<details>`` element.
	"""


@export
class DrawingLink(nodes.Inline, nodes.Element):
	"""
	An area of a :class:`Drawing`, which is a link in HTML. Its child is the reference, which Sphinx resolves. If it has
	several references, the first resolved one is the link.

	Attribute ``area`` is the area as :class:`~pyTooling.Cartesian2D.BoundingBox2D` in the coordinates of the canvas.
	:meth:`Drawing.FromCanvas` replaces it by the area in points from the upper left corner of the drawing. Attribute
	``tooltip`` is the text shown, while the mouse is above the area.

	If no reference is resolved, the area isn't a link. Sphinx reports it like for a role, e.g. if ``nitpicky`` is set.
	Attribute ``optional`` is optional: ``True``, if it isn't reported at all.

	Attribute ``focusable`` is optional, too: ``False``, if the key :kbd:`Tab` skips the link. This keeps the way short
	through a drawing with many links.
	"""


@export
class Drawing(nodes.General, nodes.Element):
	"""
	A finished drawing, which HTML writes as inline SVG image or as PNG image, LaTeX as TikZ picture or as PNG image.

	A directive drawing something itself returns it, e.g. a laid out graph. :meth:`FromCanvas` renders a canvas and
	creates the node.

	Attributes ``svg`` and ``tikz`` hold the rendered SVG image and TikZ picture, ``png`` the content of the PNG image, or
	``None``, if the format isn't a raster format. ``format`` holds the
	:class:`~pyTooling.Sphinx.Drawing.DrawingFormat`, ``size`` the drawing's :class:`~pyTooling.Cartesian2D.Size2D` in
	points, which is the same in each format, and ``alt`` the alternative text.

	Attribute ``text`` is optional: the text replacing the drawing in text, manual pages and Texinfo, e.g. a listing of a
	graph's vertices and edges. It's the node's child, too, so Sphinx' search finds its words. Attribute ``landscape`` is
	optional, too: whether LaTeX puts the drawing on a landscape page, by default if it's too wide for a line. Attribute
	``save`` is optional, too: ``False`` leaves out the button, by which a reader saves the drawing.

	The children are the text and a :class:`DrawingLink` per area, which is a link in HTML. Attribute ``origin`` holds the
	upper left corner of the drawing in the coordinates of the SVG image, as :class:`~pyTooling.Cartesian2D.Offset2D`.
	"""

	@classmethod
	def FromCanvas(
		cls,
		canvas:         Canvas2D,
		drawingFormat:  DrawingFormat,
		alt:            str,
		*,
		margin:         float = 0.0,
		location:       Nullable[str] = None,
		cacheDirectory: Nullable[Path] = None,
		links:          Nullable[Iterable[DrawingLink]] = None,
		**attributes:   Any
	) -> Self:
		"""
		Render a canvas and create the drawing's node.

		The node holds the rendered pictures, not the canvas: Sphinx stores the nodes of each document in a file, and a
		canvas refers to the model it was drawn from. SVG image and TikZ picture are always rendered, as a build in another
		output format uses the stored nodes, without running the directive again.

		If matplotlib - the extra ``canvas`` - isn't installed, a raster format is warned about, and the drawing is a vector
		graphic.

		:param canvas:           The canvas.
		:param drawingFormat:    The drawing's format.
		:param alt:              The alternative text, which is the SVG image's title, too.
		:param margin:           Optional, space around the drawing in points. Default: ``0.0``.
		:param location:         Optional, location the warning is reported at. Default: ``None``.
		:param cacheDirectory:   Optional, directory the PNG image is kept in. The image of an unchanged drawing is read
		                         from there instead of being rendered again. Default: ``None``.
		:param links:            Optional, the areas of the canvas, which are links in HTML. Default: ``None``, no links.
		:param attributes:       Further attributes of the node.
		:returns:                The node.
		:raises ValueError:      If parameter 'canvas' is None.
		:raises TypeError:       If parameter 'canvas' is not of type :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`.
		:raises ValueError:      If parameter 'drawingFormat' is None.
		:raises TypeError:       If parameter 'drawingFormat' is not of type
		                         :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`.
		:raises ValueError:      If parameter 'alt' is None.
		:raises TypeError:       If parameter 'alt' is not of type :class:`str`.
		:raises TypeError:       If parameter 'cacheDirectory' is not of type :class:`~pathlib.Path`.
		:raises TypeError:       If parameter 'links' is not iterable.
		:raises TypeError:       If an element of parameter 'links' is not of type :class:`DrawingLink`.
		:raises EmptyGroupError: If the canvas has neither a size nor children.
		"""
		# imported here, as this module is imported by projects without a drawing, too
		from pyTooling.Cartesian2D             import BoundingBox2D, Offset2D, Size2D
		from pyTooling.Cartesian2D.Groups      import Canvas2D, YAxisDirection
		from pyTooling.Cartesian2D.Render.SVG  import SVGRenderer
		from pyTooling.Cartesian2D.Render.TikZ import TikZRenderer
		from pyTooling.Sphinx.Drawing          import DrawingFormat

		if canvas is None:
			raise ValueError("Parameter 'canvas' is None.")
		elif not isinstance(canvas, Canvas2D):
			ex = TypeError("Parameter 'canvas' is not of type 'Canvas2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(canvas)}'.")
			raise ex

		if drawingFormat is None:
			raise ValueError("Parameter 'drawingFormat' is None.")
		elif not isinstance(drawingFormat, DrawingFormat):
			ex = TypeError("Parameter 'drawingFormat' is not of type 'DrawingFormat'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(drawingFormat)}'.")
			raise ex

		if alt is None:
			raise ValueError("Parameter 'alt' is None.")
		elif not isinstance(alt, str):
			ex = TypeError("Parameter 'alt' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alt)}'.")
			raise ex

		if cacheDirectory is not None and not isinstance(cacheDirectory, Path):
			ex = TypeError("Parameter 'cacheDirectory' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(cacheDirectory)}'.")
			raise ex

		if links is not None and not isinstance(links, Iterable):
			ex = TypeError("Parameter 'links' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(links)}'.")
			raise ex

		svgRenderer = SVGRenderer(canvas, margin=margin, title=alt)
		extent =      svgRenderer.Extent
		svg =         svgRenderer.Render()
		tikz =        TikZRenderer(canvas, margin=margin).Render()
		png =         None
		if drawingFormat is DrawingFormat.Raster or drawingFormat is DrawingFormat.PNG:
			png = cls._RenderPNG(canvas, margin, svg, location, cacheDirectory)

		pointsUp = canvas.Direction is YAxisDirection.Up
		drawing =  cls(
			"",
			svg=svg,
			tikz=tikz,
			png=png,
			format=drawingFormat,
			size=Size2D(extent.Width, extent.Height),
			origin=Offset2D(extent.MinX, -extent.MaxY if pointsUp else extent.MinY),
			alt=alt,
			**attributes
		)
		if (text := attributes.get("text", None)) is not None:
			drawing += nodes.Text(text)

		if links is not None:
			for link in links:
				if not isinstance(link, DrawingLink):
					ex = TypeError("An element of parameter 'links' is not of type 'DrawingLink'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(link)}'.")
					raise ex

				area =         link["area"]
				left =         area.MinX - extent.MinX
				top =          extent.MaxY - area.MaxY if pointsUp else area.MinY - extent.MinY
				link["area"] = BoundingBox2D(left, top, left + area.Width, top + area.Height)
				drawing +=     link

		return drawing

	@staticmethod
	def _RenderPNG(
		canvas:         Canvas2D,
		margin:         float,
		svg:            str,
		location:       Nullable[str],
		cacheDirectory: Nullable[Path]
	) -> Nullable[bytes]:
		"""
		Render a canvas as PNG image, or read the image kept by an earlier build.

		The image's file is named by a hash of the SVG image, which describes the same drawing, and of the versions of
		pyTooling and matplotlib. If the file can't be read or written, it's warned about: the image is rendered again.

		:param canvas:         The canvas.
		:param margin:         Space around the drawing in points.
		:param svg:            The SVG image of the canvas.
		:param location:       Location a warning is reported at, or ``None``.
		:param cacheDirectory: Directory the image is kept in, or ``None``.
		:returns:              The image's content, or ``None``, if matplotlib isn't installed.
		"""
		from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibFormat, MatplotlibRenderer

		imageFile = None
		try:
			if cacheDirectory is not None:
				hashKey =   "\n".join((svg, pyToolingVersion, version("matplotlib")))
				imageFile = cacheDirectory / f"drawing-{sha1(hashKey.encode('utf-8'), usedforsecurity=False).hexdigest()}.png"
				if imageFile.exists():
					with imageFile.open("rb") as file:
						return file.read()
		except PackageNotFoundError:
			imageFile = None
		except OSError as ex:
			getLogger(__name__).warning(
				f"Couldn't read image file '{imageFile}': {ex.strerror}. The image is rendered again.",
				location=location, type="pyTooling", subtype="drawing"
			)

		try:
			png = MatplotlibRenderer(canvas, margin=margin).Render(MatplotlibFormat.PNG)
		except MissingDependencyError:
			getLogger(__name__).warning(
				"Drawn as vector graphic, as matplotlib isn't installed. Install it with: pip install pyTooling.Sphinx[canvas]",
				location=location, type="pyTooling", subtype="drawing"
			)
			return None

		if imageFile is not None:
			# renamed when it's complete, as another process might read it
			temporaryFile = imageFile.with_suffix(f".{getpid()}.tmp")
			try:
				imageFile.parent.mkdir(parents=True, exist_ok=True)
				with temporaryFile.open("wb") as file:
					file.write(png)

				temporaryFile.replace(imageFile)
			except OSError as ex:
				getLogger(__name__).warning(
					f"Couldn't write image file '{imageFile}': {ex.strerror}. The next build renders the image again.",
					location=location, type="pyTooling", subtype="drawing"
				)

		return png


@export
class ZoomContainer(nodes.container):
	"""
	The content of a ``pytooling:zoom-box`` directive (:class:`~pyTooling.Sphinx.ZoomBox.ZoomBox`), which a reader of the
	HTML page zooms and moves. Every other format writes the content only.

	Attribute ``movement`` says how far the content is moved: ``free`` or ``limited``. ``height`` is the box' height and
	``width`` the width the content is laid out in, both as a length in CSS, or ``None``. ``overview`` states whether the
	overview may be shown at first. ``automatic`` states whether the box is left out, while the page has enough room for
	the content.
	"""
