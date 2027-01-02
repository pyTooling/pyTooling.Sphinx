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
Unit tests for :mod:`pyTooling.Sphinx.Drawing`: the options shared by the directives with a drawing, and the node
of a finished drawing.
"""
from os                            import utime
from pathlib                       import Path
from re                            import findall, search
from tempfile                      import TemporaryDirectory
from textwrap                      import dedent
from unittest.mock                 import patch
from zlib                          import compress

from docutils                      import nodes

from pyTooling.Cartesian2D         import BoundingBox2D, Point2D
from pyTooling.Cartesian2D.Drawing import LineSegment2D
from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection
from pyTooling.Graph.Layout        import LayoutDirection
from pyTooling.Testing             import Testcase, testsuite, testcase

from pyTooling.Sphinx.Drawing      import DiagramDirection, DrawingFormat, LegendPosition, legendAboveOrBelow
from pyTooling.Sphinx.HTML         import createFileName
from pyTooling.Sphinx.Node         import Drawing, DrawingLink
from pyTooling.Sphinx.Shields      import ShieldFormat
from pyTooling.Sphinx.Tree         import LegendPosition as TreeLegendPosition

from tests.unit.Extension          import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Drawing format")
class Format(Testcase):
	"""Option ':format:' of the directives with a drawing."""

	@testcase("Values")
	def Values(self) -> None:
		"""
		The option names a category or a file format; without a value, the directive picks the format.

		Parses each value and no value, and checks the members.
		"""
		for value, member in (
			("auto",   DrawingFormat.Auto),
			("raster", DrawingFormat.Raster),
			("vector", DrawingFormat.Vector),
			("png",    DrawingFormat.PNG),
			("svg",    DrawingFormat.SVG),
			(None,     DrawingFormat.Auto),
		):
			with self.subTest(value=value):
				self.assertIs(member, DrawingFormat.Parse(value))

	@testcase("Former names")
	def FormerNames(self) -> None:
		"""
		The names of the badges' format and of the tree's legend position can still be imported.

		Checks that both are the same class as the new one.
		"""
		self.assertIs(DrawingFormat, ShieldFormat)
		self.assertIs(LegendPosition, TreeLegendPosition)


@testsuite("Diagram direction")
class Direction(Testcase):
	"""Option ':direction:' of the directives with a diagram."""

	@testcase("Values")
	def Values(self) -> None:
		"""
		The option names the direction of the edges; without a value, they point downwards.

		Parses each value and no value, and checks the members and the layout directions.
		"""
		for value, member, layoutDirection in (
			("top-to-bottom", DiagramDirection.TopToBottom, LayoutDirection.TopToBottom),
			("bottom-to-top", DiagramDirection.BottomToTop, LayoutDirection.BottomToTop),
			("left-to-right", DiagramDirection.LeftToRight, LayoutDirection.LeftToRight),
			("right-to-left", DiagramDirection.RightToLeft, LayoutDirection.RightToLeft),
			(None,            DiagramDirection.TopToBottom, LayoutDirection.TopToBottom)
		):
			with self.subTest(value=value):
				direction = DiagramDirection.Parse(value)

				self.assertIs(member, direction)
				self.assertIs(layoutDirection, direction.ToLayoutDirection())

	@testcase("All directions")
	def AllDirections(self) -> None:
		"""
		Each layout direction of pyTooling has a value.

		Compares the names of both enumerations.
		"""
		self.assertListEqual(
			[direction.name for direction in LayoutDirection], [direction.name for direction in DiagramDirection]
		)


@testsuite("Legend position")
class Legend(Testcase):
	"""Option ':legend:': where the legend is drawn."""

	@testcase("Positions")
	def Positions(self) -> None:
		"""
		The legend is above, below, in a corner, or not drawn; without a value, it is below.

		Parses each position and no value, and checks the members.
		"""
		for value, position in (
			("top",          LegendPosition.Top),
			("bottom",       LegendPosition.Bottom),
			("top-left",     LegendPosition.TopLeft),
			("top-right",    LegendPosition.TopRight),
			("bottom-left",  LegendPosition.BottomLeft),
			("bottom-right", LegendPosition.BottomRight),
			("none",         LegendPosition.Hidden),
			(None,           LegendPosition.Bottom),
		):
			with self.subTest(value=value):
				self.assertIs(position, LegendPosition.Parse(value))

	@testcase("Unknown position")
	def Unknown(self) -> None:
		"""
		Any other value is rejected, and the note lists the positions.

		Parses 'left' and checks the ValueError and its note.
		"""
		with self.assertRaises(ValueError) as context:
			LegendPosition.Parse("left")

		self.assertEqual("'left' is not a valid LegendPosition.", str(context.exception))
		self.assertEqual(
			["Allowed values: top, bottom, top-left, top-right, bottom-left, bottom-right, none."],
			context.exception.__notes__
		)

	@testcase("Above or below")
	def AboveOrBelow(self) -> None:
		"""
		A legend of a tree or table is above, below, or not drawn.

		Converts each of these positions and no value, and checks the members.
		"""
		for value, position in (
			("top",    LegendPosition.Top),
			("bottom", LegendPosition.Bottom),
			("none",   LegendPosition.Hidden),
			(None,     LegendPosition.Bottom),
		):
			with self.subTest(value=value):
				self.assertIs(position, legendAboveOrBelow(value))

	@testcase("No corner")
	def NoCorner(self) -> None:
		"""
		A legend of a tree or table can't be in a corner.

		Converts each corner and an unknown value, and checks the ValueError.
		"""
		for value in ("top-left", "top-right", "bottom-left", "bottom-right"):
			with self.subTest(value=value):
				with self.assertRaises(ValueError) as context:
					legendAboveOrBelow(value)

				self.assertEqual(
					f"The legend can't be in a corner: '{value}'. Use 'top', 'bottom' or 'none'.", str(context.exception)
				)

		with self.assertRaises(ValueError) as context:
			legendAboveOrBelow("left")

		self.assertEqual("'left' is not a valid LegendPosition.", str(context.exception))


#: A :file:`conf.py` with an extension, whose directive ``rectangle`` draws a rectangle of the given width and height.
CONF = dedent("""\
	from pathlib                       import Path

	from docutils                      import nodes
	from docutils.parsers.rst          import directives
	from sphinx.addnodes               import pending_xref
	from sphinx.util.docutils          import SphinxDirective

	from pyTooling.Cartesian2D         import BoundingBox2D, Point2D, Size2D
	from pyTooling.Cartesian2D.Drawing import Rectangle
	from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection

	from pyTooling.Sphinx.Node         import Drawing, DrawingLink
	from pyTooling.Sphinx.Drawing      import DrawingFormat


	class RectangleDirective(SphinxDirective):
		required_arguments = 2
		option_spec = {
			"format":       DrawingFormat.Parse,
			"text":         directives.unchanged,
			"caption":      directives.unchanged,
			"name":         directives.unchanged,
			"landscape":    directives.flag,
			"no-landscape": directives.flag,
			"links":        directives.unchanged,
		}

		def run(self):
			width, height = map(float, self.arguments)
			canvas = Canvas2D(YAxisDirection.Down, Size2D(width, height), [
				Rectangle(Point2D(1, 1), Point2D(width - 1, 1), Point2D(width - 1, height - 1), Point2D(1, height - 1))
			])
			links =  []
			for index, target in enumerate(self.options.get("links", "").split()):
				reference = pending_xref(
					"", nodes.inline(target, target), refdomain="std", reftype="ref", reftarget=target, refexplicit=True,
					refdoc=self.env.docname
				)
				area =      BoundingBox2D(10 + 20 * index, 5, 25 + 20 * index, 17)
				links.append(DrawingLink("", reference, area=area, tooltip=f"To \\"{target}\\" & back"))

			drawing = Drawing.FromCanvas(
				canvas, self.options.get("format", DrawingFormat.DEFAULT), "A <rectangle>.", location=self.get_location(),
				cacheDirectory=Path(self.env.doctreedir), links=links, classes=["test"]
			)
			self.set_source_info(drawing)
			if "text" in self.options:
				drawing["text"] = self.options["text"]

			if "landscape" in self.options or "no-landscape" in self.options:
				drawing["landscape"] = "landscape" in self.options

			result = drawing
			if "caption" in self.options:
				result = nodes.figure("", drawing)
				result += nodes.caption("", self.options["caption"])

			self.add_name(result)
			return [result]


	def setup(sphinx):
		sphinx.setup_extension("pyTooling.Sphinx")
		sphinx.add_directive("rectangle", RectangleDirective)
""")


class DrawingProject(Project):
	"""Base-class of the testcases building a document with directive ``rectangle``."""

	def _draw(self, arguments: str = "100 50", options: str = "", builder: str = "html", conf: str = "") -> str:
		"""
		Build a document with the directive in line 4, and return the output.

		:param arguments: Optional, width and height. Default: ``"100 50"``.
		:param options:   Optional, the option lines, each ending in a line break. Default: ``""``.
		:param builder:   Optional, name of the builder. Default: ``"html"``.
		:param conf:      Optional, Python code appended to :file:`conf.py`. Default: ``""``.
		:returns:         The page or document.
		"""
		self._build(f"Index\n#####\n\n.. rectangle:: {arguments}\n{options}", builder, conf=f"{CONF}{conf}")

		pattern = {"html": "index.html", "latex": "*.tex", "text": "index.txt"}[builder]
		return next((self._path / "build" / builder).glob(pattern)).read_text(encoding="utf-8")

	def _images(self, directory: str = "html/_images") -> list[Path]:
		"""
		Return the PNG images of the drawings.

		:param directory: Optional, the directory below the build directory holding them. Default: ``"html/_images"``.
		:returns:         The files.
		"""
		return list((self._path / "build" / directory).glob("drawing-*.png"))


@testsuite("Drawing in HTML")
class HTML(DrawingProject):
	"""A finished drawing in HTML."""

	@testcase("Vector")
	def Vector(self) -> None:
		"""
		Every format but the raster formats is an inline SVG image.

		Builds each format, and checks the element, the title and that there is no image file.
		"""
		for drawingFormat in ("auto", "vector", "svg"):
			with self.subTest(format=drawingFormat):
				html = self._draw(options=f"   :format: {drawingFormat}\n")

				self.assertEqual([], self._warningLines())
				self.assertIn('<div class="test pytooling-drawing" data-save="A rectangle" style="overflow-x: auto;">', html)
				self.assertIn("<title>A &lt;rectangle&gt;.</title>", html)
				self.assertEqual([], self._images())

	@testcase("Raster")
	def Raster(self) -> None:
		"""
		A raster format is a PNG image, shown in the drawing's size.

		Builds both formats, and checks the element and the image file.
		"""
		for drawingFormat in ("raster", "png"):
			with self.subTest(format=drawingFormat):
				html = self._draw(options=f"   :format: {drawingFormat}\n")

				self.assertEqual([], self._warningLines())
				images = self._images()
				self.assertEqual(1, len(images))
				self.assertEqual(b"\x89PNG", images[0].read_bytes()[:4])
				self.assertIn(
					f'<img src="_images/{images[0].name}" alt="A &lt;rectangle&gt;." '
					'style="width: 100pt; max-width: none;" />',
					html
				)
				self.assertNotIn("<svg xmlns", html)

	@testcase("Without matplotlib")
	def MissingDependency(self) -> None:
		"""
		Without matplotlib, a raster image is warned about, and drawn as vector graphic.

		Builds a raster image with matplotlib hidden, and checks the warning and the SVG image.
		"""
		with patch.dict("sys.modules", {"matplotlib": None}):
			html = self._draw(options="   :format: raster\n")

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: Drawn as vector graphic, as matplotlib isn't installed. Install it with: "
				"pip install pyTooling.Sphinx[canvas] [pyTooling.drawing]"
			],
			self._warningLines()
		)
		self.assertIn("<svg", html)

	@testcase("Existing image file")
	def Raster_Existing(self) -> None:
		"""
		An image file of the same content is kept, and an incomplete one is written again.

		Builds three times, sets the file's time in between, then truncates the file, and checks time and content.
		"""
		self._draw(options="   :format: raster\n")
		image =   self._images()[0]
		content = image.read_bytes()

		utime(image, (1000, 1000))
		self._draw(options="   :format: raster\n")
		self.assertEqual(1000, image.stat().st_mtime)

		image.write_bytes(content[:20])
		self._draw(options="   :format: raster\n")
		self.assertEqual([image], self._images())
		self.assertEqual(content, image.read_bytes())

	@testcase("Image file can't be written")
	def Raster_WriteError(self) -> None:
		"""
		An image file, which can't be written, is an error in the log, and the drawing is a vector graphic.

		Builds with a file in place of the image directory, and checks the error and the SVG image.
		"""
		directory = self._path / "build" / "html"
		directory.mkdir(parents=True)
		(directory / "_images").write_text("", encoding="utf-8")

		html = self._draw(options="   :format: raster\n")

		warnings = self._warningLines()
		self.assertEqual(1, len(warnings))
		self.assertRegex(
			warnings[0],
			r"^src/index\.rst:4: ERROR: Couldn't write image file '.+\.png': .+\. Drawn as vector graphic\. "
			r"\[pyTooling\.drawing\]$"
		)
		self.assertIn("<svg", html)

	@testcase("Target")
	def Target(self) -> None:
		"""
		A drawing with a name is the target of a reference.

		Builds a named drawing and checks its 'id'.
		"""
		self.assertRegex(
			self._draw(options="   :name: box\n"), r'<div class="test pytooling-drawing" [^>]*id="box"'
		)

	def _drawLinks(self, options: str = "", builder: str = "html") -> str:
		"""
		Build a document with a drawing in line 11, whose areas are linked to a label on the page, a label on another page,
		and a label, which doesn't exist.

		:param options: Optional, the option lines, each ending in a line break. Default: ``""``.
		:param builder: Optional, name of the builder. Default: ``"html"``.
		:returns:       The page or document.
		"""
		self._build(
			".. _top:\n\nIndex\n#####\n\n.. _here:\n\nHere\n****\n\n"
			f".. rectangle:: 100 50\n   :links: here there missing\n{options}",
			builder, {"other": ".. _there:\n\nOther\n#####\n"}, conf=CONF
		)
		self.assertEqual([], self._warningLines())

		pattern = {"html": "index.html", "latex": "*.tex", "text": "index.txt"}[builder]
		return next((self._path / "build" / builder).glob(pattern)).read_text(encoding="utf-8")

	@testcase("Links")
	def Links(self) -> None:
		"""
		An area is a link above the drawing, if its reference is resolved.

		Builds a drawing with a reference to the same page, to another page, and an unknown one, and checks the elements.
		"""
		html = self._drawLinks()

		self.assertEqual(
			'<g class="pytooling-drawing-links">\n'
			'<a class="pytooling-drawing-link" href="#here"><title>To &quot;here&quot; &amp; back</title>'
			'<rect x="10" y="5" width="15" height="12" /></a>\n'
			'<a class="pytooling-drawing-link" href="other.html#there"><title>To &quot;there&quot; &amp; back</title>'
			'<rect x="30" y="5" width="15" height="12" /></a>\n'
			"</g>\n</svg>",
			html[html.index('<g class="pytooling-drawing-links">'):html.index("</svg>") + 6]
		)

	@testcase("Links of a PNG image")
	def Links_Raster(self) -> None:
		"""
		The areas of a PNG image are an image map in pixels.

		Builds the same drawing as PNG image, and checks the map.
		"""
		html = self._drawLinks("   :format: png\n")

		mapName = search(r'<img [^>]*usemap="#(drawing-links-\d+)"', html)[1]
		self.assertIn(
			f'<map name="{mapName}">\n'
			'<area alt="To &quot;here&quot; &amp; back" coords="13,7,33,23" href="#here" shape="rect" '
			'title="To &quot;here&quot; &amp; back" />\n'
			'<area alt="To &quot;there&quot; &amp; back" coords="40,7,60,23" href="other.html#there" shape="rect" '
			'title="To &quot;there&quot; &amp; back" />\n'
			"</map>",
			html
		)

	@testcase("Link to another site")
	def Links_SameTab(self) -> None:
		"""
		A link of a drawing to another site has no icon, and opens in the same browser tab, unlike a link in a text.

		Builds a drawing as vector graphic and as PNG image, whose area is linked to an object of another documentation, and
		the same link in a text. Checks the attributes of the links.
		"""
		inventory = self._path / "Other.inv"
		inventory.write_bytes(
			b"# Sphinx inventory version 2\n# Project: Other\n# Version: 1.0\n"
			b"# The remainder of this file is compressed using zlib.\n" +
			compress(b"there std:label -1 page.html#there There\n")
		)
		for options, element in (("", "a"), ("   :format: png\n", "area")):
			with self.subTest(element=element):
				self._build(
					f"Index\n#####\n\nSee :ref:`there`.\n\n.. rectangle:: 100 50\n   :links: there\n{options}",
					conf=(
						f"{CONF}extensions.append('sphinx.ext.intersphinx')\npyTooling_ExternalLink_Icons = 'all'\n"
						f"intersphinx_mapping = {{'other': ('https://example.org/', {str(inventory)!r})}}\n"
					)
				)

				self.assertEqual([], self._warningLines())
				links = findall(r'<(?:a|area) [^>]*href="https://example\.org/page\.html#there"[^>]*>', self._html("index"))
				self.assertEqual(2, len(links))
				self.assertIn('target="_blank"', links[0])
				self.assertTrue(links[1].startswith(f"<{element} "))
				self.assertNotIn("target=", links[1])
				self.assertNotIn("pytooling-link-icon", links[1])

	@testcase("Attributes of links")
	def Links_Attributes(self) -> None:
		"""
		The first resolved reference is the link, key :kbd:`Tab` can skip it, and a missing target can be ignored.

		Creates a drawing with a link of two references, and one without a target, while ``nitpicky`` is set.
		"""
		directive = dedent("""
			class LinkDirective(SphinxDirective):
				has_content = True

				def run(self):
					canvas = Canvas2D(YAxisDirection.Down, Size2D(100, 50))
					links =  [
						DrawingLink(
							"", *(
								pending_xref("", nodes.inline(), refdomain="py", reftype="obj", reftarget=target)
								for target in line.split()
							),
							area=BoundingBox2D(0, 0, 10, 10), tooltip=line, optional=line != "reported", focusable=False
						)
						for line in self.content
					]
					return [Drawing.FromCanvas(canvas, DrawingFormat.Auto, "A", links=links)]


			def setup(sphinx):
				sphinx.setup_extension("pyTooling.Sphinx")
				sphinx.add_directive("links", LinkDirective)
		""")
		self._build(
			"Index\n#####\n\n.. links::\n\n   missing found\n   ignored\n   reported\n\n.. py:data:: found\n",
			conf=f"{CONF}\n{directive}", nitpicky=True
		)

		html = self._html("index")
		self.assertEqual(1, html.count('class="pytooling-drawing-link"'))
		self.assertIn('<a class="pytooling-drawing-link" href="#found" tabindex="-1"><title>missing found</title>', html)
		warnings = [line for line in self._warningLines() if line != ""]
		self.assertEqual(1, len(warnings))
		self.assertIn("py:obj reference target not found: reported", warnings[0])

	@testcase("Links in other formats")
	def Links_OtherFormats(self) -> None:
		"""
		LaTeX and text write the drawing without links.

		Builds both formats, and checks that the text of the references isn't written.
		"""
		tex = self._drawLinks(builder="latex")
		self.assertIn("\\begin{tikzpicture}", tex)
		self.assertNotIn("{here}", tex)

		self.assertEqual("Index\n*****\n\n\nHere\n====\n\n[image: A <rectangle>.]\n", self._drawLinks(builder="text"))

	@testcase("Save buttons")
	def SaveButtons(self) -> None:
		"""
		A drawing names the file it's saved as, unless the configuration leaves out the buttons.

		Builds a drawing with and without buttons, and checks the script and the attribute.
		"""
		for conf, count in (
			("",                                1),
			("pyTooling_SaveButtons = True\n",  1),
			("pyTooling_SaveButtons = False\n", 0)
		):
			with self.subTest(conf=conf):
				html = self._draw(conf=conf)

				self.assertRegex(html, r'<script src="_static/SaveDrawing\.[0-9a-f]{32}\.js')
				self.assertEqual(count, html.count('data-save="A rectangle"'))
				self.assertEqual(count, html.count("data-save="))

	@testcase("File name")
	def FileName(self) -> None:
		"""The name of the file has only characters, which each operating system allows."""
		for title, name in (
			("Diagram of class Host",        "Diagram of class Host"),
			("a/b\\c: <d> | \"e\"?\n* f",     "a b c d e f"),
			("Übersicht (1), Teil 2...",     "Übersicht (1), Teil 2"),
			("../..",                        "Drawing"),
			("",                             "Drawing"),
			("x" * 99 + " yz",               "x" * 99)
		):
			with self.subTest(title=title):
				self.assertEqual(name, createFileName(title))


@testsuite("Drawing in LaTeX")
class LaTeX(DrawingProject):
	"""A finished drawing in LaTeX."""

	@testcase("Vector")
	def Vector(self) -> None:
		"""
		A vector format is a TikZ picture, whose package is loaded once.

		Builds the default format, and checks the drawing, the package and that there is no landscape page.
		"""
		tex = self._draw(builder="latex")

		self.assertEqual([], self._warningLines())
		self.assertIn("\\begin{tikzpicture}", tex)
		self.assertEqual(1, tex.count("\\usepackage{tikz}"))
		self.assertNotIn("\\begin{landscape}", tex)

	@testcase("Without drawing")
	def WithoutDrawing(self) -> None:
		"""
		A document without a drawing doesn't load the package.

		Builds a document without the directive, and checks the package isn't loaded.
		"""
		self._build("Index\n#####\n", "latex")

		tex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertNotIn("\\usepackage{tikz}", tex)

	@testcase("Raster")
	def Raster(self) -> None:
		"""
		A raster format is a PNG image.

		Builds a raster image, and checks the command and the image file.
		"""
		tex = self._draw(options="   :format: raster\n", builder="latex")

		self.assertEqual([], self._warningLines())
		self.assertIn(f"\\sphinxincludegraphics{{{self._images('latex')[0].name}}}", tex)
		self.assertNotIn("tikzpicture", tex)

	@testcase("SVG")
	def SVG(self) -> None:
		"""
		LaTeX can't include an SVG image: it's warned about, and drawn as TikZ picture.

		Builds format 'svg', and checks the warning and the drawing.
		"""
		tex = self._draw(options="   :format: svg\n", builder="latex")

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: LaTeX can't include an SVG image: drawn as TikZ picture. Use format 'auto' or "
				"'vector'. [pyTooling.drawing]"
			],
			self._warningLines()
		)
		self.assertIn("\\begin{tikzpicture}", tex)

	@testcase("Landscape page")
	def Landscape(self) -> None:
		"""
		A wide drawing is on a landscape page, unless its attribute states something else.

		Builds drawings around the limit of 750 points, a high one, and both values of the attribute.
		"""
		for arguments, options, isLandscape in (
			("740 100",  "",                    False),
			("760 100",  "",                    True),
			("760 800",  "",                    False),
			("760 100",  "   :no-landscape:\n", False),
			("100 50",   "   :landscape:\n",    True),
		):
			with self.subTest(arguments=arguments, options=options):
				tex = self._draw(arguments, options, "latex")

				self.assertEqual([], self._warningLines())
				self.assertEqual(isLandscape, "\\begin{landscape}" in tex)

	@testcase("Landscape page of a figure")
	def Landscape_Figure(self) -> None:
		"""
		A figure is on the landscape page as a whole, and has one target.

		Builds a named figure, and checks the nesting of the environments and the label.
		"""
		tex = self._draw(options="   :landscape:\n   :caption: A box.\n   :name: box\n", builder="latex")

		self.assertEqual([], self._warningLines())
		self.assertLess(tex.index("\\begin{landscape}"), tex.index("\\begin{figure}"))
		self.assertLess(tex.index("\\end{figure}"), tex.index("\\end{landscape}"))
		self.assertEqual(1, tex.count("\\label{\\detokenize{index:box}}"))


@testsuite("Drawing in other formats")
class Text(DrawingProject):
	"""A finished drawing in an output format without images."""

	@testcase("Text")
	def Listing(self) -> None:
		"""
		The drawing's text replaces it, or its alternative text.

		Builds a drawing with and without a text, and checks both.
		"""
		self.assertIn("\n   100 x 50\n", self._draw(options="   :text: 100 x 50\n", builder="text"))
		self.assertIn("\n[image: A <rectangle>.]\n", self._draw(builder="text"))

	@testcase("Adjacent drawings")
	def Adjacent(self) -> None:
		"""
		Every one of several adjacent drawings is replaced, or put on a landscape page.

		Builds four drawings in text and in LaTeX, and counts the replacements and landscape pages.
		"""
		index = "Index\n#####\n\n" + ".. rectangle:: 760 100\n\n" * 4
		self._build(index, "text", conf=CONF)
		self.assertEqual(4, (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8").count("[image: "))

		self._build(index, "latex", conf=CONF)
		tex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertEqual(4, tex.count("\\begin{landscape}"))


@testsuite("Drawing of another extension")
class OtherExtension(DrawingProject):
	"""Another extension returns the node, and loads the extension 'pyTooling.Sphinx'."""

	@testcase("Order of extensions")
	def Order(self) -> None:
		"""
		The node is registered once, whichever extension is loaded first, and if only the other one is listed.

		Builds with each list of extensions, and checks there is no warning, neither in HTML nor in LaTeX.
		"""
		(self._path / "src" / "drawing.py").write_text(CONF, encoding="utf-8")
		prolog = "from sys import path\npath.insert(0, __import__('os').path.dirname(__file__))\n"
		for extensions in ('["drawing", "pyTooling.Sphinx"]', '["pyTooling.Sphinx", "drawing"]', '["drawing"]'):
			conf = f"{prolog}extensions = {extensions}\n"
			with self.subTest(extensions=extensions):
				self._build("Index\n#####\n\n.. rectangle:: 760 100\n", conf=conf)
				self.assertEqual([], self._warningLines())
				self.assertIn('<div class="test pytooling-drawing"', self._html("index"))

				self._build("Index\n#####\n\n.. rectangle:: 760 100\n", "latex", conf=conf)
				self.assertEqual([], self._warningLines())
				tex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
				self.assertEqual(1, tex.count("\\begin{landscape}"))

	@testcase("Second output format")
	def SecondBuilder(self) -> None:
		"""
		A build in another output format uses the stored nodes, without running the directive again.

		Builds HTML, then LaTeX with an unchanged document and creating a drawing forbidden, and checks the TikZ picture.
		"""
		index = "Index\n#####\n\n.. rectangle:: 100 50\n"
		self._build(index, conf=CONF)
		self.assertIn("<svg", self._html("index"))

		with patch.object(Drawing, "FromCanvas", side_effect=AssertionError("The directive runs again.")):
			self._build(index, "latex", conf=CONF, freshEnvironment=False)

		self.assertEqual([], self._warningLines())
		tex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\begin{tikzpicture}", tex)

	@testcase("Unloadable model")
	def Model(self) -> None:
		"""
		A drawing's elements may refer to objects Sphinx can't store, e.g. of a class defined in a function.

		Builds with such an object as value of the rectangle, and checks the image, and that it isn't in the stored file.
		"""
		conf = CONF.replace("Point2D(1, height - 1))", "Point2D(1, height - 1), value=type('Unstorable', (), {})())")
		self.assertNotEqual(CONF, conf)

		self._build("Index\n#####\n\n.. rectangle:: 100 50\n", conf=conf)

		self.assertEqual([], self._warningLines())
		self.assertIn("<svg", self._html("index"))
		doctree = next(self._path.rglob("index.doctree")).read_bytes()
		self.assertIn(b"tikzpicture", doctree)
		self.assertNotIn(b"Unstorable", doctree)


@testsuite("Drawing from a canvas")
class FromCanvas(Testcase):
	"""Creating the node from a canvas."""

	_canvas: Canvas2D  #: A canvas holding a line from (0, 0) to (30, 20).

	def setUp(self) -> None:
		"""Create the canvas."""
		self._canvas = Canvas2D(YAxisDirection.Down, None, [LineSegment2D(Point2D(0, 0), Point2D(30, 20))])

	@testcase("Attributes")
	def Attributes(self) -> None:
		"""
		The node holds the pictures and the size, and the further attributes passed.

		Creates a node with and without margin and attributes, and checks them.
		"""
		drawing = Drawing.FromCanvas(self._canvas, DrawingFormat.Auto, "A line.")

		self.assertIn("<title>A line.</title>", drawing["svg"])
		self.assertIn("tikzpicture", drawing["tikz"])
		self.assertIsNone(drawing["png"])
		self.assertEqual("A line.", drawing["alt"])
		self.assertIs(DrawingFormat.Auto, drawing["format"])
		self.assertEqual((30, 20), (drawing["size"].Width, drawing["size"].Height))
		for name in ("canvas", "text", "landscape"):
			self.assertNotIn(name, drawing)

		drawing = Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", margin=5, text="line", landscape=True)

		self.assertEqual((40, 30), (drawing["size"].Width, drawing["size"].Height))
		self.assertEqual(b"\x89PNG", drawing["png"][:4])
		self.assertEqual("line", drawing["text"])
		self.assertTrue(drawing["landscape"])

	@testcase("Areas of links")
	def Links(self) -> None:
		"""
		The area of a link is measured from the upper left corner of the drawing, whatever the canvas' coordinates are.

		Creates a node of a canvas with each direction of the y-axis and a margin, and checks the area and the origin.
		"""
		for direction, area, origin in (
			(YAxisDirection.Down, (15, 10, 25, 15), (-5, -5)),
			(YAxisDirection.Up,   (15, 15, 25, 20), (-5, -25))
		):
			with self.subTest(direction=direction):
				canvas =  Canvas2D(direction, None, [LineSegment2D(Point2D(0, 0), Point2D(30, 20))])
				link =    DrawingLink("", nodes.reference(), area=BoundingBox2D(10, 5, 20, 10), tooltip="Middle")
				drawing = Drawing.FromCanvas(canvas, DrawingFormat.Auto, "A line.", margin=5, links=[link])

				self.assertListEqual([link], drawing.children)
				box = link["area"]
				self.assertTupleEqual(area, (box.MinX, box.MinY, box.MaxX, box.MaxY))
				self.assertTupleEqual(origin, (drawing["origin"].XOffset, drawing["origin"].YOffset))

	@testcase("Kept PNG image")
	def Cache(self) -> None:
		"""
		A PNG image is rendered once, and kept for an unchanged drawing.

		Creates a node twice, the second time with rendering forbidden, and checks both have the same image; then checks a
		changed drawing and another version of matplotlib are rendered.
		"""
		renderer = "pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer.Render"
		with TemporaryDirectory() as directory:
			parameters = {"cacheDirectory": Path(directory) / "cache"}
			png =        Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", **parameters)["png"]
			images =     list(Path(directory).rglob("*"))
			self.assertEqual(["cache", ".png"], [images[0].name, images[1].suffix])
			self.assertEqual(png, images[1].read_bytes())

			with patch(renderer, side_effect=AssertionError("Rendered again.")):
				self.assertEqual(png, Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", **parameters)["png"])

			with patch(renderer, return_value=b"new") as render:
				Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", margin=5, **parameters)
				with patch("pyTooling.Sphinx.Node.version", return_value="0.0"):
					Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", **parameters)

				self.assertEqual(2, render.call_count)

	@testcase("Image can't be kept")
	def Cache_Error(self) -> None:
		"""
		An image, which can't be kept or read, is rendered and warned about.

		Passes a file as directory, then replaces the kept image by a directory, and checks the image and the warnings.
		"""
		with TemporaryDirectory() as directory, patch("pyTooling.Sphinx.Node.getLogger") as getLogger:
			noDirectory = Path(directory) / "file"
			noDirectory.write_text("", encoding="utf-8")
			png = Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", cacheDirectory=noDirectory)["png"]
			self.assertEqual(b"\x89PNG", png[:4])

			Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", cacheDirectory=Path(directory))
			image = next(Path(directory).glob("*.png"))
			image.unlink()
			image.mkdir()
			png = Drawing.FromCanvas(self._canvas, DrawingFormat.PNG, "A line.", cacheDirectory=Path(directory))["png"]
			self.assertEqual(b"\x89PNG", png[:4])

		messages = [call.args[0] for call in getLogger.return_value.warning.call_args_list]
		self.assertTrue(messages[0].startswith("Couldn't write image file"))
		self.assertTrue(messages[1].startswith("Couldn't read image file"))

	@testcase("Parameters")
	def Parameters(self) -> None:
		"""
		A wrong parameter is rejected.

		Passes None and an object of a wrong type for each parameter, and checks the exception and its message.
		"""
		arguments = {"canvas": self._canvas, "drawingFormat": DrawingFormat.Auto, "alt": "A line."}
		for name, typeName in (
			("canvas",        "Canvas2D"),
			("drawingFormat", "DrawingFormat"),
			("alt",           "str")
		):
			with self.subTest(parameter=name):
				with self.assertRaises(ValueError) as context:
					Drawing.FromCanvas(**{**arguments, name: None})

				self.assertEqual(f"Parameter '{name}' is None.", str(context.exception))

				with self.assertRaises(TypeError) as context:
					Drawing.FromCanvas(**{**arguments, name: 5})

				self.assertEqual(f"Parameter '{name}' is not of type '{typeName}'.", str(context.exception))
				self.assertEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			Drawing.FromCanvas(**arguments, cacheDirectory="cache")

		self.assertEqual("Parameter 'cacheDirectory' is not of type 'Path'.", str(context.exception))

		with self.assertRaises(TypeError) as context:
			Drawing.FromCanvas(**arguments, links=5)

		self.assertEqual("Parameter 'links' is not iterable.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)

		with self.assertRaises(TypeError) as context:
			Drawing.FromCanvas(**arguments, links=["link"])

		self.assertEqual("An element of parameter 'links' is not of type 'DrawingLink'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)
