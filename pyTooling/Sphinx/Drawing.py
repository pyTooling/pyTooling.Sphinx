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
Drawings of directives, also of other extensions: the transforms of a finished drawing, and the options these
directives share.

Every directive reads option ``:format:`` as :class:`DrawingFormat`, option ``:direction:`` as
:class:`DiagramDirection`, and option ``:legend:`` as :class:`LegendPosition`, so the options have the same values
everywhere. A directive, whose legend can't be in a corner, reads the position by :func:`legendAboveOrBelow`.

A directive drawing with :mod:`pyTooling.Cartesian2D` - e.g. a graph laid out by :mod:`pyTooling.Graph.Layout` -
returns a :class:`~pyTooling.Sphinx.Node.Drawing` created from its canvas. Its extension loads the extension
``pyTooling.Sphinx``, which registers the node. Sphinx loads an extension only once, so :file:`conf.py` may list it,
too:

.. code-block:: python

   from pyTooling.Sphinx.Node    import Drawing
   from pyTooling.Sphinx.Drawing import DrawingFormat

   class GraphDirective(SphinxDirective):
     option_spec = {"format": DrawingFormat.Parse}

     def run(self) -> list[Node]:
       canvas = CanvasBuilder().Build(LayeredLayout().Compute(graph))
       drawing = Drawing.FromCanvas(
         canvas, self.options.get("format", DrawingFormat.DEFAULT), "A graph.",
         location=self.get_location(), cacheDirectory=Path(self.env.doctreedir)
       )
       self.set_source_info(drawing)
       return [drawing]

   def setup(sphinx: Sphinx) -> dict[str, Any]:
     sphinx.setup_extension("pyTooling.Sphinx")
     sphinx.add_directive("graph", GraphDirective)

An area of the drawing can be a link in HTML. A :class:`~pyTooling.Sphinx.Node.DrawingLink` holds the area in the
coordinates of the canvas, and a reference, as a role creates it. Sphinx resolves the reference:

.. code-block:: python

   references, _ = self.env.domains.python_domain.role("class")(
     "class", ":class:`Graph`", "Graph", self.lineno, self.state.inliner
   )
   link =    DrawingLink("", *references, area=box, tooltip="The class of a graph.")
   drawing = Drawing.FromCanvas(canvas, DrawingFormat.DEFAULT, "A graph.", links=[link])
"""
from __future__                        import annotations

from hashlib                           import sha1
from pathlib                           import Path
from posixpath                         import join as joinPosixPath
from typing                            import TYPE_CHECKING, Any, Optional as Nullable

from docutils                          import nodes
from sphinx.addnodes                   import pending_xref
from sphinx.application                import Sphinx
from sphinx.builders                   import Builder
from sphinx.domains                    import Domain
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util.logging               import getLogger

from pyTooling.Common                  import StringEnum
from pyTooling.Decorators              import export
from pyTooling.Sphinx.Node             import Drawing, DrawingLink, Landscape

if TYPE_CHECKING:
	from pyTooling.Graph.Layout          import LayoutDirection


__all__ = ["LINE_WIDTH", "MINIMUM_SCALE"]

LINE_WIDTH = 450.0
"""Width of a line in LaTeX in points, on A4 paper with Sphinx' margins."""

MINIMUM_SCALE = 0.6
"""The smallest factor a drawing is scaled down by to fit a line, before LaTeX puts it on a landscape page."""


@export
class DrawingFormat(StringEnum):
	"""
	The format of a drawing, as a directive's option ``:format:`` states it.

	``raster`` and ``vector`` name a category of formats, of which the directive picks one. ``png`` and ``svg`` name a
	file format exactly.
	"""

	Auto =   "auto"    #: The directive picks the format per builder.
	Raster = "raster"  #: A raster format the directive picks, for every builder.
	Vector = "vector"  #: A vector format the directive picks, for every builder.
	PNG =    "png"     #: PNG, for every builder.
	SVG =    "svg"     #: SVG, for every builder.

	DEFAULT = Auto     #: An option without a value picks the format per builder.


@export
class DiagramDirection(StringEnum):
	"""
	The direction, in which the edges of a diagram point, as a directive's option ``:direction:`` states it.

	A directive, whose diagram has another direction by default, handles a missing option itself.
	"""

	TopToBottom = "top-to-bottom"  #: Edges point downwards.
	BottomToTop = "bottom-to-top"  #: Edges point upwards.
	LeftToRight = "left-to-right"  #: Edges point to the right.
	RightToLeft = "right-to-left"  #: Edges point to the left.

	DEFAULT =     TopToBottom      #: An option without a value draws the diagram downwards, which fits a page.

	def ToLayoutDirection(self) -> LayoutDirection:
		"""
		Return the direction for a graph layout of pyTooling.

		:returns: The layout direction of the same name.
		"""
		# imported here, as this module is imported by projects without a graph, too
		from pyTooling.Graph.Layout import LayoutDirection

		return LayoutDirection[self.name]


@export
class LegendPosition(StringEnum):
	"""
	Where a legend is drawn, as a directive's option ``:legend:`` states it.

	A tree's legend gets the CSS class ``tree-legend-<value>``, a unit test summary's legend
	``report-unittest-legend-<value>``. They have no legend in a corner, see :func:`legendAboveOrBelow`.
	"""

	Top =         "top"           #: Above the drawing, tree or table.
	Bottom =      "bottom"        #: Below the drawing, tree or table.
	TopLeft =     "top-left"      #: In the drawing's top left corner.
	TopRight =    "top-right"     #: In the drawing's top right corner.
	BottomLeft =  "bottom-left"   #: In the drawing's bottom left corner.
	BottomRight = "bottom-right"  #: In the drawing's bottom right corner.
	Hidden =      "none"          #: Not at all.

	DEFAULT =     Bottom          #: An option without a value draws the legend below the drawing, tree or table.


@export
def legendAboveOrBelow(option: Nullable[str]) -> LegendPosition:
	"""
	Option converter reading the position of a legend, which can't be in a corner.

	The legend of a table or a tree is such a legend: only a drawing has corners.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The position: above, below, or not at all.
	:raises ValueError: If the value is no position.
	:raises ValueError: If the value names a corner.
	"""
	position = LegendPosition.Parse(option)
	if position is LegendPosition.Top or position is LegendPosition.Bottom or position is LegendPosition.Hidden:
		return position

	raise ValueError(f"The legend can't be in a corner: '{option}'. Use 'top', 'bottom' or 'none'.")


@export
def writeRasterImage(builder: Builder, node: Drawing) -> Nullable[str]:
	"""
	Write a drawing's PNG image into the builder's image directory, if it has one.

	The file is named by a hash of its content. If a file of that name and size exists, it's kept: it has the same
	content. A file of another size, left by an aborted build, is written again.

	If the file can't be written, it's reported as an error, and the drawing is a vector graphic.

	:param builder: The builder writing the document.
	:param node:    The drawing.
	:returns:       The image file's path relative to the page, with ``/`` as separator, or ``None`` for a vector graphic.
	"""
	if (content := node["png"]) is None:
		return None

	fileName =  f"drawing-{sha1(content, usedforsecurity=False).hexdigest()}.png"
	imageFile = Path(builder.outdir) / builder.imagedir / fileName
	try:
		if not imageFile.exists() or imageFile.stat().st_size != len(content):
			imageFile.parent.mkdir(parents=True, exist_ok=True)
			with imageFile.open("wb") as file:
				file.write(content)
	except OSError as ex:
		getLogger(__name__).error(
			f"Couldn't write image file '{imageFile}': {ex.strerror}. Drawn as vector graphic.",
			location=node, type="pyTooling", subtype="drawing"
		)
		return None

	return joinPosixPath(builder.imgpath, fileName)


@export
def ignoreMissingTarget(sphinx: Sphinx, domain: Nullable[Domain], node: pending_xref) -> Nullable[bool]:
	"""
	Call-back for Sphinx' ``warn-missing-reference`` event, which ignores the missing target of an optional
	:class:`~pyTooling.Sphinx.Node.DrawingLink`.

	:param sphinx: The Sphinx application.
	:param domain: The domain of the reference, or ``None``.
	:param node:   The reference, which isn't resolved.
	:returns:      ``True``, if Sphinx doesn't report the reference, or ``None``, if other call-backs and Sphinx decide.
	"""
	return True if isinstance(node.parent, DrawingLink) and node.parent.get("optional", False) else None


@export
class ReplaceDrawings(SphinxPostTransform):
	"""
	A post-transform replacing finished drawings by a text, in the output formats that get no image of them: text, manual
	pages and Texinfo.

	A drawing with attribute ``text`` becomes a literal block of this text. Any other becomes a paragraph
	``[image: <alternative text>]``, as text and manual pages write an image.
	"""

	default_priority = 200                         #: Priority among the post-transforms.
	formats =          ("text", "man", "texinfo")  #: Output formats the transform runs for.

	def run(self, **kwargs: Any) -> None:
		"""
		Replace every drawing.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		for drawing in self.document.findall(Drawing):
			if (text := drawing.get("text", "")) == "":
				drawing.replace_self(nodes.paragraph("", f"[image: {drawing['alt']}]"))
			else:
				drawing.replace_self(nodes.literal_block(text, text))


@export
class PutDrawingsOnLandscapePages(SphinxPostTransform):
	"""
	A post-transform putting finished drawings on landscape pages of their own in LaTeX.

	A drawing's attribute ``landscape`` states whether it gets a landscape page. Without it, a drawing gets one, if it's
	wider than high, and had to be scaled below :data:`MINIMUM_SCALE` to fit a line of :data:`LINE_WIDTH`. A drawing in a
	figure is put there with the figure's caption.

	The landscape page is a :class:`~pyTooling.Sphinx.Node.Landscape` container.
	"""

	default_priority = 200          #: Priority among the post-transforms.
	formats =          ("latex", )  #: Output formats the transform runs for.

	def run(self, **kwargs: Any) -> None:
		"""
		Put every wide drawing into a landscape container.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		for drawing in self.document.findall(Drawing):
			if (landscape := drawing.get("landscape", None)) is None:
				size =      drawing["size"]
				landscape = size.Width > size.Height and LINE_WIDTH / size.Width < MINIMUM_SCALE

			if not landscape:
				continue

			content =   drawing.parent if isinstance(drawing.parent, nodes.figure) else drawing
			container = Landscape()
			content.parent.replace(content, container)
			container += content
