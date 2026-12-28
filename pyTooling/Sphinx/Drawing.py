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
Drawings of directives, also of other extensions: registering the node of a finished drawing, and the options these
directives share.

Every directive reads option ``:format:`` as :class:`DrawingFormat`, and option ``:legend:`` as :class:`LegendPosition`,
so the options have the same values everywhere. A directive, whose legend can't be in a corner, reads the position by
:func:`legendAboveOrBelow`.

A directive drawing with :mod:`pyTooling.Cartesian2D` - e.g. a graph laid out by :mod:`pyTooling.Graph.Layout` -
returns a :class:`~pyTooling.Sphinx.Node.Drawing` holding the drawing. Its extension registers the node and its
transforms by :func:`registerDrawings`, whether the extension ``pyTooling.Sphinx`` is loaded or not:

.. code-block:: python

   from pyTooling.Sphinx.Node    import Drawing
   from pyTooling.Sphinx.Drawing import DrawingFormat, registerDrawings

   class GraphDirective(SphinxDirective):
     option_spec = {"format": DrawingFormat.Parse}

     def run(self) -> list[Node]:
       canvas = CanvasBuilder().Build(LayeredLayout().Compute(graph))
       return [Drawing("", canvas=canvas, format=self.options.get("format", DrawingFormat.DEFAULT), alt="A graph.")]

   def setup(sphinx: Sphinx) -> dict[str, Any]:
     registerDrawings(sphinx)
     sphinx.add_directive("graph", GraphDirective)
"""
from __future__                        import annotations

from hashlib                           import sha1
from pathlib                           import Path
from posixpath                         import join as joinPosixPath
from typing                            import Any, Optional as Nullable

from docutils                          import nodes
from sphinx.application                import Sphinx
from sphinx.builders                   import Builder
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util.docutils              import is_node_registered
from sphinx.util.logging               import getLogger

from pyTooling.Common                  import StringEnum
from pyTooling.Decorators              import export
from pyTooling.Exceptions              import MissingDependencyError
from pyTooling.Sphinx                  import NODES, registerNodes, registerPostTransformations
from pyTooling.Sphinx.Node             import Drawing, Landscape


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
	Write a drawing's PNG image into the builder's image directory, if its format is a raster format.

	The file is named by a hash of its content, and written only if no file of that name exists: an unchanged drawing is
	written once. Without matplotlib - the extra ``canvas`` -, the drawing is warned about, and drawn as vector graphic.

	:param builder: The builder writing the document.
	:param node:    The drawing.
	:returns:       The image file's path relative to the page, with ``/`` as separator, or ``None`` for a vector graphic.
	"""
	if node["format"] is not DrawingFormat.Raster and node["format"] is not DrawingFormat.PNG:
		return None

	from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibFormat, MatplotlibRenderer

	try:
		content = MatplotlibRenderer(node["canvas"]).Render(MatplotlibFormat.PNG)
	except MissingDependencyError:
		getLogger(__name__).warning(
			"Drawn as vector graphic, as matplotlib isn't installed. Install it with: pip install pyTooling.Sphinx[canvas]",
			location=node, type="pyTooling", subtype="drawing"
		)
		return None

	fileName =  f"drawing-{sha1(content, usedforsecurity=False).hexdigest()}.png"
	imageFile = Path(builder.outdir) / builder.imagedir / fileName
	if not imageFile.exists():
		imageFile.parent.mkdir(parents=True, exist_ok=True)
		with imageFile.open("wb") as file:
			file.write(content)

	return joinPosixPath(builder.imgpath, fileName)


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
		for drawing in list(self.document.findall(Drawing)):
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

	The landscape page is a :class:`~pyTooling.Sphinx.Node.Landscape` container, which the extension ``pyTooling.Sphinx``
	registers. Without that extension, attribute ``landscape`` is warned about.
	"""

	default_priority = 200          #: Priority among the post-transforms.
	formats =          ("latex", )  #: Output formats the transform runs for.

	def run(self, **kwargs: Any) -> None:
		"""
		Put every wide drawing into a landscape container.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		isRegistered = is_node_registered(Landscape)
		for drawing in list(self.document.findall(Drawing)):
			if (landscape := drawing.get("landscape", None)) is None:
				size =      drawing["canvas"].Size
				landscape = size.Width > size.Height and LINE_WIDTH / size.Width < MINIMUM_SCALE and isRegistered

			if not landscape:
				continue
			elif not isRegistered:
				getLogger(__name__).warning(
					"No landscape page: extension 'pyTooling.Sphinx' isn't loaded.",
					location=drawing, type="pyTooling", subtype="drawing"
				)
				continue

			content =   drawing.parent if isinstance(drawing.parent, nodes.figure) else drawing
			container = Landscape()
			content.parent.replace(content, container)
			container += content


@export
def registerDrawings(sphinx: Sphinx) -> None:
	"""
	Register the node of a finished drawing and its transforms with Sphinx, unless they are registered.

	The extension ``pyTooling.Sphinx`` does it itself. An extension using the node calls this function in its ``setup``,
	so its drawings don't depend on the extensions ``conf.py`` loads, and on their order.

	:param sphinx: The Sphinx application to register with.
	"""
	registerNodes(sphinx, [registeredNode for registeredNode in NODES if registeredNode["node"] is Drawing])
	registerPostTransformations(sphinx, (ReplaceDrawings, PutDrawingsOnLandscapePages))
