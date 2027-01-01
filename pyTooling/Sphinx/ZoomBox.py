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
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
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
A Sphinx directive putting any content into a box, which a reader zooms and moves: a drawing, a graph, an image or a
table, which is larger than the page.

.. code-block:: ReST

   .. pytooling:zoom-box::
      :caption: The schema of a report file.
      :height:  400px

      .. image:: Schema.svg

In HTML, the script :file:`ZoomBox.js` of :mod:`pyTooling.Sphinx.Resources` gives the box its buttons: full size, zoom,
slide in four directions, an overview of the whole content, and restore. Every other output format - and HTML without
JavaScript - writes the content as without the box.

.. seealso::

   :ref:`DIR/ZoomBox`
      |rarr| The directive's options, with rendered examples.
   :class:`~pyTooling.Sphinx.Node.ZoomContainer`
      |rarr| The node holding the content.
"""
from re                       import compile as re_compile
from typing                   import Any, ClassVar, Optional as Nullable, Pattern

from docutils                 import nodes
from docutils.parsers.rst     import directives
from sphinx.ext.graphviz      import figure_wrapper
from sphinx.util.logging      import getLogger

from pyTooling.Common         import StringEnum
from pyTooling.Decorators     import export

from pyTooling.Sphinx         import BaseDirective, strip
from pyTooling.Sphinx.Drawing import LegendPosition
from pyTooling.Sphinx.Node    import Drawing, ZoomContainer


@export
class Movement(StringEnum):
	"""
	How far the content of a zoom box is moved, as the directive's option ``:movement:`` states it.
	"""

	Auto =    "auto"     #: ``limited``, if the content has a table or a drawing with sticky groups, else ``free``.
	Free =    "free"     #: Beyond the content's edges, for a diagram. The box shows the whole content at first.
	Limited = "limited"  #: Up to the content's edges, for a table. The box shows the top left corner at first, unscaled.

	DEFAULT = Auto       #: An option without a value decides by the content.


_CSS_LENGTH: Pattern[str] = re_compile(r"(?P<number>\d+(?:\.\d+)?)\s*(?P<unit>px|pt|mm|cm|in|em|rem|vh|vw)?")
"""A length in CSS: a positive number and its unit."""

_STICKY_GROUP: Pattern[str] = re_compile(
	r"""<g\s(?:[^>]*\s)?class=(["'])(?:(?!\1).)*(?<=["'\s])pytooling-sticky-(?:top|bottom|left|right|corner)(?=["'\s])"""
)
"""A group of an inline SVG image, which stays in view, while the image is moved."""


@export
def cssLength(option: str) -> str:
	"""
	Option converter reading a length for the stylesheet. A number without a unit is in pixels.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The length with its unit.
	:raises ValueError: If the option has no value.
	:raises ValueError: If the value isn't a length in ``px``, ``pt``, ``mm``, ``cm``, ``in``, ``em``, ``rem``, ``vh`` or
	                    ``vw``.
	:raises ValueError: If the length is zero.
	"""
	if option is None:
		raise ValueError("Value is missing")
	elif (match := _CSS_LENGTH.fullmatch(option.strip())) is None:
		raise ValueError(f"'{option}' isn't a length, like '480px' or '50vh'")
	elif float(match["number"]) == 0:
		raise ValueError("Length is zero")

	return f"{match['number']}{match['unit'] or 'px'}"


@export
def stickyCount(option: Nullable[str]) -> int:
	"""
	Option converter reading a number of sticky rows or columns.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The number; ``1``, if the option has no value.
	:raises ValueError: If the value isn't a positive integer.
	"""
	return 1 if option is None or option.strip() == "" else directives.positive_int(option)


@export
def boxTable(table: nodes.table, height: Nullable[str] = None) -> ZoomContainer:
	"""
	Put a report's summary table into a zoom box, which is left out, unless the table is wider than the page's text.

	The first column, which names the rows, and the last row, which sums them up, stay in view. Without the box, the
	header and the last row do. The overview is hidden at first, as it would cover a part of the numbers.

	:param table:  The table.
	:param height: Optional, height of the box as a length in CSS. A higher table has a box, too. Default: ``None``, as
	               high as the table.
	:returns:      The box.
	"""
	table["classes"] += ["sticky-columns", "sticky-footer"]

	return ZoomContainer(
		"", table, movement=Movement.Limited.value, height=height, width=None, overview=False, automatic=True
	)


@export
def placeLegend(container: nodes.Element, legend: nodes.Element, position: LegendPosition) -> None:
	"""
	Put the legend of a report's table above or below the table.

	A legend below the table gets a common element with it, in which HTML keeps the legend at the lower edge of the
	window, as long as the table is there.

	:param container: The element holding the table or its zoom box.
	:param legend:    The legend.
	:param position:  Where the legend is put; at another position than above or below, there is no legend.
	"""
	if position is LegendPosition.Top:
		container.insert(0, legend)
	elif position is LegendPosition.Bottom:
		tableWithLegend = nodes.container("", *container.children, legend, classes=["report-table-with-legend"])
		container.children.clear()
		container += tableWithLegend


@export
def boxDrawing(drawing: Drawing, height: Nullable[str] = None) -> ZoomContainer:
	"""
	Put a drawing into a zoom box, which is left out, while the page has enough room for the drawing.

	:param drawing: The drawing.
	:param height:  Optional, height of the box as a length in CSS. Default: ``None``, as high as the drawing within
	                limits.
	:returns:       The box.
	"""
	return ZoomContainer(
		"", drawing, movement=Movement.Free.value, height=height, width=None, overview=True, automatic=True
	)


@export
class ZoomBox(BaseDirective):
	"""
	The ``pytooling:zoom-box`` directive: a box, whose content a reader zooms and moves.

	``:movement:`` says how far the content is moved, ``:height:`` sets the box' height and ``:width:`` the width the
	content is laid out in, ``:hide-overview:`` hides the overview at first, ``:caption:`` writes a caption below the box,
	and ``:name:`` makes the box - or its figure - a target.

	``:sticky-footer:``, ``:sticky-columns:`` and ``:sticky-right-columns:`` keep the last rows, the columns at the left
	and the columns at the right of a table in view, ``:no-sticky-header:`` lets its header rows move. They are written as
	CSS classes of the table, unless the table has such a class itself.

	A drawing marks the groups staying in view by CSS classes like ``pytooling-sticky-top``. Its box is moved like the one
	of a table.

	The automatic box of a table or drawing in the content is left out: the content is in the directive's box already.
	"""

	directiveName: str = "pytooling:zoom-box"  #: Name the directive is invoked by.

	has_content =               True   #: A boolean; ``True`` if content is allowed.
	required_arguments =        0      #: Number of required directive arguments.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: ClassVar[dict[str, Any]] = {  # type: ignore[misc]
		"caption":              strip,
		"name":                 strip,
		"movement":             Movement.Parse,
		"height":               cssLength,
		"width":                cssLength,
		"hide-overview":        directives.flag,
		"no-sticky-header":     directives.flag,
		"sticky-footer":        stickyCount,
		"sticky-columns":       stickyCount,
		"sticky-right-columns": stickyCount,
	}

	def run(self) -> list[nodes.Node]:
		"""
		Parse the content and put it into a node of its own.

		:returns:               The box, wrapped in a figure when a caption was given.
		:raises DirectiveError: If the directive has no content.
		:raises DirectiveError: If a caption was given for a table: LaTeX can't write a table in a figure.
		"""
		self.assert_has_content()

		content =  self.parse_content_to_nodes()
		tables =   [table for node in content for table in node.findall(nodes.table)]
		hasTable = len(tables) > 0
		self._MarkStickyParts(tables)
		movement = self.options.get("movement", Movement.Auto)
		if movement is Movement.Auto:
			movement = Movement.Limited if hasTable or self._HasStickyGroups(content) else Movement.Free

		container = ZoomContainer(
			"", *content,
			movement=movement.value,
			height=self.options.get("height", None),
			width=self.options.get("width", None),
			overview="hide-overview" not in self.options
		)
		self.set_source_info(container)

		# 'list(...)' is needed: replacing a node while searching skips its next sibling
		for box in list(container.findall(ZoomContainer)):
			if box.get("automatic", False):
				box.replace_self(box.children)

		caption: Nullable[str] = self.options.get("caption", None)
		if caption is None:
			self.add_name(container)
			return [container]
		elif hasTable:
			raise self.error(f"{self.directiveName}: A box with a table has no caption. Use the title of the table.")

		figure = figure_wrapper(self, container, caption)
		self.add_name(figure)
		return [figure]

	@staticmethod
	def _HasStickyGroups(content: list[nodes.Node]) -> bool:
		"""
		Check, if the content has an inline SVG image with a group marked as sticky.

		The image is a drawing, or it's written as HTML by the document.

		:param content: The nodes in the box.
		:returns:       ``True``, if a group of an image is marked.
		"""
		for node in content:
			for drawing in node.findall(Drawing):
				if drawing["png"] is None and _STICKY_GROUP.search(drawing["svg"]) is not None:
					return True

			for raw in node.findall(nodes.raw):
				if "html" in raw["format"].split() and _STICKY_GROUP.search(raw.astext()) is not None:
					return True

		return False

	def _MarkStickyParts(self, tables: list[nodes.table]) -> None:
		"""
		Add the CSS classes of the sticky parts to the tables, as the directive's options state them.

		A class of the table itself has priority. Without a table, the options are warned about.

		:param tables: The tables in the box.
		"""
		for option, name in (
			("no-sticky-header",     "sticky-header"),
			("sticky-footer",        "sticky-footer"),
			("sticky-columns",       "sticky-columns"),
			("sticky-right-columns", "sticky-right-columns")
		):
			if option not in self.options:
				continue
			elif len(tables) == 0:
				getLogger(__name__).warning(
					f"{self.directiveName}: Option ':{option}:' is ignored: the box has no table.",
					location=self.get_location(), type="pyTooling", subtype="zoom_box"
				)
				continue

			count =    self.options[option]
			cssClass = option if count is None else f"{option}-{count}"
			for table in tables:
				if not any(name in tableClass for tableClass in table["classes"]):
					table["classes"].append(cssClass)
