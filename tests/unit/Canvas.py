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
Unit tests for :mod:`pyTooling.Sphinx.Canvas`: the namespace the code runs in, running the code, the option converter,
and the ``pytooling:canvas`` directive in built pages.
"""
from os                            import utime
from pathlib                       import Path
from tempfile                      import TemporaryDirectory
from traceback                     import extract_tb
from unittest.mock                 import MagicMock, patch

from pyTooling.Cartesian2D         import Angle, Drawing, Shapes
from pyTooling.Cartesian2D.Groups  import Canvas2D, Group2D, YAxisDirection
from pyTooling.Exceptions          import MissingDependencyError
from pyTooling.Testing             import Testcase, testsuite, testcase

from pyTooling.Sphinx              import PyToolingDomain, setup
from pyTooling.Sphinx.Canvas       import RENDERERS, Canvas, CanvasError, ReplaceCanvasDrawings, nonNegativeFloat
from pyTooling.Sphinx.Node         import CanvasDrawing

from tests.unit.Extension          import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


CIRCLE = "Circle(Point2D(0, 0), 10, stroke=Stroke(1, CurrentColor()), parent=canvas)"
"""Code drawing a circle of radius 10 around the origin: a drawing 20 points wide and high."""


@testsuite("Canvas namespace and code")
class Code(Testcase):
	"""The namespace the code runs in, running the code, and the option converter of ':margin:'."""

	@testcase("Namespace")
	def Namespace(self) -> None:
		"""
		The namespace holds a new canvas, the drawing model's public names and the module 'Shapes'.

		Creates two namespaces and checks 'canvas' is a new, empty canvas with the y-axis up in each, names of
		'pyTooling.Cartesian2D', 'Groups' and 'Drawing' are there, and 'Shapes' is the module.
		"""
		namespace = Canvas._CreateNamespace()

		self.assertIsInstance(namespace["canvas"], Canvas2D)
		self.assertIs(YAxisDirection.Up, namespace["canvas"].Direction)
		self.assertEqual(0, len(namespace["canvas"].Children))
		self.assertIs(Angle, namespace["Angle"])
		self.assertIs(Group2D, namespace["Group2D"])
		self.assertIs(Drawing.Circle, namespace["Circle"])
		self.assertIs(Shapes, namespace["Shapes"])
		self.assertIsNot(namespace["canvas"], Canvas._CreateNamespace()["canvas"])

	@testcase("Drawable names win")
	def Namespace_Shadowed(self) -> None:
		"""
		A drawable element shadows the geometric element of the same name.

		Checks 'LineSegment2D' and 'ArcSegment2D', which 'pyTooling.Cartesian2D' and 'Drawing' both have, are the drawable
		classes.
		"""
		namespace = Canvas._CreateNamespace()

		self.assertIs(Drawing.LineSegment2D, namespace["LineSegment2D"])
		self.assertIs(Drawing.ArcSegment2D, namespace["ArcSegment2D"])

	@testcase("Running the code")
	def Execute(self) -> None:
		"""
		The code draws on 'canvas', which is returned.

		Runs code adding a circle, and checks the returned canvas holds it.
		"""
		canvas = Canvas._ExecuteCode(CIRCLE, "<test>", None, None)

		self.assertIsInstance(canvas, Canvas2D)
		self.assertEqual(1, len(canvas.Children))
		self.assertIsInstance(canvas.Children[0], Drawing.Circle)

	@testcase("Drawing of an old doctree")
	def WriteImage_OldDoctree(self) -> None:
		"""
		A drawing pickled by v1.3.0 has no 'fileCode' and 'filePath'; it is rendered as a drawing without ':file:'.

		Writes the image of a node without both attributes, and checks the file exists.
		"""
		node = CanvasDrawing("", code=CIRCLE, filename="<test>", margin=4.0, alt="Drawing")
		with TemporaryDirectory() as directory:
			builder = MagicMock(outdir=directory, imagedir="_images", imgpath="_images")
			(Path(directory) / "_images").mkdir()
			path =    Canvas.WriteImage(builder, node, "svg")

			self.assertTrue((Path(directory) / path).exists())

	@testcase("Rebound canvas")
	def Execute_Rebound(self) -> None:
		"""
		Code binding 'canvas' to something else than a canvas, or deleting it, raises a CanvasError.

		Runs 'canvas = 5' and 'del canvas', and checks the message and the note naming the type.
		"""
		for code, typeName in (
			("canvas = 5", "int"),
			("del canvas", "NoneType"),
		):
			with self.subTest(code=code):
				with self.assertRaises(CanvasError) as context:
					Canvas._ExecuteCode(code, "<test>", None, None)

				self.assertEqual("Name 'canvas' isn't bound to a 'Canvas2D'.", str(context.exception))
				self.assertEqual([f"Got type '{typeName}'."], context.exception.__notes__)

	@testcase("Exceptions of the code")
	def Execute_Exception(self) -> None:
		"""
		An exception the code raises, and a syntax error, are passed on.

		Runs code dividing by zero and code with an unclosed parenthesis, and checks the exceptions and the file name of
		the syntax error.
		"""
		with self.assertRaises(ZeroDivisionError):
			Canvas._ExecuteCode("x = 1 / 0", "<test>", None, None)

		with self.assertRaises(SyntaxError) as context:
			Canvas._ExecuteCode("x = (", "<test>", None, None)

		self.assertEqual("<test>", context.exception.filename)

	@testcase("Running the code of a file")
	def Execute_File(self) -> None:
		"""
		The file's code runs first, then the content's code, in the same namespace.

		Runs a file's code binding 'center' and drawing a circle, and content drawing a second circle around 'center', and
		checks both circles in order.
		"""
		canvas = Canvas._ExecuteCode(
			"Circle(center, 5, stroke=Stroke(1, CurrentColor()), parent=canvas)",
			"<test>",
			"center = Point2D(3, 4)\n" + CIRCLE,
			"/project/Example.py"
		)

		self.assertEqual(2, len(canvas.Children))
		self.assertEqual(10, canvas.Children[0].Radius)
		self.assertEqual(5, canvas.Children[1].Radius)
		self.assertEqual((3, 4), (canvas.Children[1].Center.X, canvas.Children[1].Center.Y))

	@testcase("Exceptions of the file's code")
	def Execute_FileException(self) -> None:
		"""
		An exception the file's code raises, and a syntax error in it, name the file.

		Runs a file's code dividing by zero and a file's code with an unclosed parenthesis, and checks the exceptions, the
		file name and line of the traceback's last frame, and the file name of the syntax error.
		"""
		try:
			Canvas._ExecuteCode(CIRCLE, "<test>", "x = 1\ny = x / 0", "/project/Example.py")
		except ZeroDivisionError as ex:
			frame = extract_tb(ex.__traceback__)[-1]
		else:
			self.fail("No ZeroDivisionError raised.")

		self.assertEqual("/project/Example.py", frame.filename)
		self.assertEqual(2, frame.lineno)

		with self.assertRaises(SyntaxError) as context:
			Canvas._ExecuteCode(CIRCLE, "<test>", "x = (", "/project/Example.py")

		self.assertEqual("/project/Example.py", context.exception.filename)

	@testcase("Parameter checks")
	def Execute_Parameters(self) -> None:
		"""
		A missing or non-string code or file name is rejected; a file's code needs the file's name.

		Calls 'Canvas._ExecuteCode' with None and with an integer for each parameter, and checks the exceptions and
		messages.
		"""
		for code, filename, fileCode, filePath, exceptionType, message in (
			(None,   "<test>", None,   None,     ValueError, "Parameter 'code' is None."),
			(1,      "<test>", None,   None,     TypeError,  "Parameter 'code' is not of type 'str'."),
			("pass", None,     None,   None,     ValueError, "Parameter 'filename' is None."),
			("pass", 1,        None,   None,     TypeError,  "Parameter 'filename' is not of type 'str'."),
			("pass", "<test>", 1,      "/a.py",  TypeError,  "Parameter 'fileCode' is not of type 'str'."),
			("pass", "<test>", "pass", None,     ValueError, "Parameter 'filePath' is None, but parameter 'fileCode' isn't."),
			("pass", "<test>", "pass", 1,        TypeError,  "Parameter 'filePath' is not of type 'str'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					Canvas._ExecuteCode(code, filename, fileCode, filePath)

				self.assertEqual(message, str(context.exception))

	@testcase("Margin option")
	def Margin(self) -> None:
		"""
		The option converter reads a finite number, which isn't negative.

		Converts integers and decimals, and checks a missing value, a word, infinity, NaN and a negative number are
		rejected.
		"""
		self.assertEqual(0.0, nonNegativeFloat("0"))
		self.assertEqual(4.5, nonNegativeFloat(" 4.5 "))

		for option, message in (
			(None,  "Value is missing"),
			("inf", "Value isn't finite"),
			("nan", "Value isn't finite"),
			("-1",  "Value is negative"),
		):
			with self.subTest(option=option):
				with self.assertRaises(ValueError) as context:
					nonNegativeFloat(option)

				self.assertEqual(message, str(context.exception))

		with self.assertRaises(ValueError):
			nonNegativeFloat("wide")


@testsuite("Canvas registration")
class Registration(Testcase):
	"""What the extension registers for the directive."""

	@testcase("Domain and directive")
	def DomainAndDirective(self) -> None:
		"""
		The extension registers the domain 'pytooling' with its directive 'canvas', and the post-transform.

		Calls setup() with a mocked application and checks the calls of 'add_domain', 'add_directive_to_domain' and
		'add_post_transform'.
		"""
		app = MagicMock()
		setup(app)

		self.assertEqual("pytooling", PyToolingDomain.name)
		self.assertEqual("pyTooling", PyToolingDomain.label)
		app.add_domain.assert_any_call(PyToolingDomain)
		app.add_directive_to_domain.assert_any_call("pytooling", "canvas", Canvas)
		app.add_post_transform.assert_any_call(ReplaceCanvasDrawings)


@testsuite("Canvas in a document")
class Rendering(Project):
	"""What the 'pytooling:canvas' directive puts into a built page."""

	@staticmethod
	def _document(code: str = CIRCLE, options: str = "") -> str:
		"""
		Return a document with a 'pytooling:canvas' directive in its line 4; its code starts in line 6 plus the number of
		option lines.

		:param code:    Optional, the code, one line per line.
		:param options: Optional, the option lines, each ending in a line break.
		:returns:       The document.
		"""
		content = "".join(f"   {line}\n" for line in code.splitlines())
		return f"Index\n#####\n\n.. pytooling:canvas::\n{options}\n{content}"

	def _images(self, directory: str = "html/_images") -> list[Path]:
		"""
		Return the image files of the drawings.

		:param directory: Optional, the directory below the build directory holding them.
		:returns:         The files, sorted.
		"""
		return sorted((self._path / "build" / directory).glob("canvas-*"))

	def _latex(self) -> str:
		"""
		Read the built LaTeX document.

		:returns: The document's text.
		"""
		return next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")

	@testcase("Domain in a build")
	def Domain(self) -> None:
		"""
		A build knows the domain 'pytooling' and its directive 'canvas'.

		Builds an empty project and checks the registry of the application.
		"""
		app = self._build("Index\n#####\n")

		self.assertIs(PyToolingDomain, app.registry.domains["pytooling"])
		self.assertIs(Canvas, app.registry.domain_directives["pytooling"]["canvas"])

	@testcase("HTML")
	def HTML(self) -> None:
		"""
		HTML gets an SVG image in the builder's image directory, shown by an '<img>' element.

		Builds the circle and checks there are no warnings, one SVG image as wide as the circle and its stroke plus the
		default margin of 2 points on each side, and the element showing it with the default alternative text.
		"""
		self._build(self._document())

		self.assertEqual([], self._warningLines())
		images = self._images()
		self.assertEqual(1, len(images))
		self.assertEqual(".svg", images[0].suffix)
		self.assertIn('width="25pt" height="25pt"', images[0].read_text(encoding="utf-8"))
		self.assertIn(
			f'<img alt="Drawing" class="pytooling-canvas" src="_images/{images[0].name}" />', self._html("index")
		)

	@testcase("LaTeX")
	def LaTeX(self) -> None:
		"""
		LaTeX gets a PDF document, rendered with matplotlib, included by '\\sphinxincludegraphics'.

		Builds the circle with the LaTeX builder and checks there are no warnings, one PDF document, and the command
		including it.
		"""
		self._build(self._document(), "latex")

		self.assertEqual([], self._warningLines())
		images = self._images("latex")
		self.assertEqual(1, len(images))
		self.assertEqual(".pdf", images[0].suffix)
		self.assertTrue(images[0].read_bytes().startswith(b"%PDF"))
		self.assertIn(f"\n\\noindent\\sphinxincludegraphics{{{images[0].name}}}\n", self._latex())

	@testcase("LaTeX without matplotlib")
	def LaTeX_MissingMatplotlib(self) -> None:
		"""
		Without matplotlib, the drawing is reported as an error naming the extra, and left out.

		Builds the circle with the LaTeX builder and a PDF renderer raising MissingDependencyError, and checks the error
		and the missing image.
		"""
		class Renderer:
			"""A renderer failing as the matplotlib renderer does without matplotlib."""

			def __init__(self, element: Canvas2D, margin: float) -> None:
				"""Take the canvas and the margin, which aren't used."""

			def Write(self, path: Path) -> None:
				"""Raise the exception of a missing matplotlib."""
				raise MissingDependencyError(dependency="matplotlib", extra="diagram")

		with patch.dict(RENDERERS, {"pdf": Renderer}):
			self._build(self._document(), "latex")

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: pytooling:canvas: Rendering a drawing as PDF needs 'matplotlib', which isn't "
				"installed.",
				"  Install it with: pip install pyTooling.Sphinx[canvas]"
			],
			self._warningLines()
		)
		self.assertEqual([], self._images("latex"))
		self.assertNotIn("\\sphinxincludegraphics", self._latex())

	@testcase("Text")
	def Text(self) -> None:
		"""
		The text builder gets the alternative text, as for an image.

		Builds the circle with the text builder and checks there are no warnings and the paragraph replacing the drawing.
		"""
		self._build(self._document(options="   :alt: A circle.\n"), "text")

		self.assertEqual([], self._warningLines())
		text = (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		self.assertIn("[image: A circle.]", text)

	@testcase("Caption")
	def Caption(self) -> None:
		"""
		A caption wraps the drawing into a figure; the caption is the alternative text.

		Builds the circle with a caption and checks the figure, its caption and the image's alternative text.
		"""
		self._build(self._document(options="   :caption: A circle.\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<figure class="align-default" id="id1">\n<img alt="A circle." class="pytooling-canvas"', html)
		self.assertIn('<span class="caption-text">A circle.</span>', html)

	@testcase("Alternative text")
	def Alt(self) -> None:
		"""
		The alternative text wins over the caption.

		Builds the circle with a caption and an alternative text, and checks the image's alternative text.
		"""
		self._build(self._document(options="   :caption: A circle.\n   :alt:     Round.\n"))

		self.assertEqual([], self._warningLines())
		self.assertIn('<img alt="Round." class="pytooling-canvas"', self._html("index"))

	@testcase("Target")
	def Name(self) -> None:
		"""
		A name makes the drawing a target, or with a caption its figure, which ':ref:' refers to.

		Builds a drawing with a name and a figure with a name, refers to both, and checks the identifiers in HTML and the
		labels in LaTeX.
		"""
		document = (
			self._document(options="   :name: plain\n") + "\n" +
			self._document(options="   :name:    figure\n   :caption: A circle.\n").removeprefix("Index\n#####\n") +
			"\nSee :ref:`figure` and :ref:`the circle <plain>`.\n"
		)
		self._build(document)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<img alt="Drawing" class="pytooling-canvas" id="plain"', html)
		self.assertIn('<figure class="align-default" id="figure">', html)
		self.assertIn('href="#figure"', html)
		self.assertIn('href="#plain"', html)

		self._build(document, "latex")

		latex = self._latex()
		self.assertIn("\\noindent\\phantomsection\\label{\\detokenize{index:plain}}\\sphinxincludegraphics{", latex)
		self.assertIn("\\label{\\detokenize{index:figure}}", latex)

	@testcase("Margin")
	def Margin(self) -> None:
		"""
		The margin is added on each side of the drawing.

		Builds the circle with a margin of 5 and checks the image is 31 points wide and high: the circle, its
		stroke of 1 point and the margins.
		"""
		self._build(self._document(options="   :margin: 5\n"))

		self.assertEqual([], self._warningLines())
		self.assertIn('width="31pt" height="31pt"', self._images()[0].read_text(encoding="utf-8"))

	@testcase("Invalid margin")
	def Margin_Invalid(self) -> None:
		"""
		A negative margin is an error of the directive.

		Builds the circle with a margin of -1 and checks the error and that nothing is drawn.
		"""
		self._build(self._document(options="   :margin: -1\n"))

		warnings = self._warningLines()
		self.assertEqual('src/index.rst:4: ERROR: Error in "pytooling:canvas" directive:', warnings[0])
		self.assertEqual("invalid option value: (option: \"margin\"; value: '-1')", warnings[1])
		self.assertEqual("Value is negative.", warnings[2])
		self.assertEqual([], self._images())

	@testcase("Show code")
	def ShowCode(self) -> None:
		"""
		The code is shown as a Python code block below the drawing.

		Builds the circle with ':show-code:' and checks the highlighted block follows the image.
		"""
		self._build(self._document(options="   :show-code:\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertLess(html.index('class="pytooling-canvas"'), html.index('<div class="highlight-python notranslate">'))
		self.assertIn('<span class="n">Circle</span>', html)

	@testcase("Without show code")
	def ShowCode_Default(self) -> None:
		"""
		Without ':show-code:', the code isn't shown.

		Builds the circle and checks there is no code block.
		"""
		self._build(self._document())

		self.assertNotIn("highlight-python", self._html("index"))

	@testcase("Same code, same image")
	def Cache(self) -> None:
		"""
		An image file is named by a hash of the code and the margin, so equal drawings share one file.

		Builds the circle twice, and once more with a margin, and checks there are two SVG images; builds the same
		document again and checks the images aren't written again.
		"""
		document = (
			self._document() + "\n" +
			self._document().removeprefix("Index\n#####\n") + "\n" +
			self._document(options="   :margin: 1\n").removeprefix("Index\n#####\n")
		)
		self._build(document)

		images = self._images()
		self.assertEqual(2, len(images))

		modified = [image.stat().st_mtime_ns for image in images]
		with patch.dict(RENDERERS, {"svg": None}):
			self._build(document)

		self.assertEqual([], self._warningLines())
		self.assertEqual(modified, [image.stat().st_mtime_ns for image in self._images()])

	@testcase("Exception in the code")
	def Error_Exception(self) -> None:
		"""
		An exception of the code is reported at the code's line, and its message replaces the drawing.

		Builds code dividing by zero in its second line, and checks the error at line 7 of the document, the message on
		the page and that nothing is drawn.
		"""
		self._build(self._document("x = 1\ny = x / 0\n" + CIRCLE))

		self.assertEqual(
			["src/index.rst:7: ERROR: pytooling:canvas: Line 2 of the code raised ZeroDivisionError: division by zero"],
			self._warningLines()
		)
		self.assertIn(
			"<p>pytooling:canvas: Line 2 of the code raised ZeroDivisionError: division by zero</p>", self._html("index")
		)
		self.assertEqual([], self._images())

	@testcase("Exception with notes")
	def Error_Notes(self) -> None:
		"""
		The notes of an exception the code raises are logged below its message.

		Builds code calling a pyTooling constructor with a wrong type, and checks the error and its note.
		"""
		self._build(self._document("Point2D('a', 0)"))

		self.assertEqual(
			[
				"src/index.rst:6: ERROR: pytooling:canvas: Line 1 of the code raised TypeError: Parameter 'x' is not of type "
				"'float' or 'int'.",
				"  Got type 'str'."
			],
			self._warningLines()
		)

	@testcase("Syntax error")
	def Error_Syntax(self) -> None:
		"""
		A syntax error is reported at the code's line, and its message replaces the drawing.

		Builds code with an unclosed parenthesis in its third line, and checks the error at line 8 of the document.
		"""
		self._build(self._document(CIRCLE + "\n\nx = (\n"))

		self.assertEqual(
			["src/index.rst:8: ERROR: pytooling:canvas: Line 3 of the code raised SyntaxError: '(' was never closed"],
			self._warningLines()
		)
		self.assertIn("Line 3 of the code raised SyntaxError", self._html("index"))
		self.assertEqual([], self._images())

	@testcase("Rebound canvas")
	def Error_Rebound(self) -> None:
		"""
		Code binding 'canvas' to something else than a canvas is reported at the directive.

		Builds 'canvas = 5' and checks the error with its note at line 4 of the document.
		"""
		self._build(self._document("canvas = 5"))

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: pytooling:canvas: Name 'canvas' isn't bound to a 'Canvas2D'.",
				"  Got type 'int'."
			],
			self._warningLines()
		)
		self.assertEqual([], self._images())

	@testcase("Drawing that can't be rendered")
	def Error_Rendering(self) -> None:
		"""
		An element without style can't be rendered: the error is reported at the directive, and nothing is drawn.

		Builds code putting a geometric circle on the canvas, and checks the error with its notes.
		"""
		self._build(self._document("Shapes.Circle(Point2D(0, 0), 10, parent=canvas)"))

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: pytooling:canvas: Couldn't render the drawing as SVG: TypeError: Element is not "
				"supported by 'SVGRenderer'.",
				"  Got type 'pyTooling.Cartesian2D.Shapes.Circle'.",
				"  Draw it with a drawable class of 'pyTooling.Cartesian2D.Drawing'."
			],
			self._warningLines()
		)
		self.assertNotIn('class="pytooling-canvas"', self._html("index"))

	@testcase("Empty canvas")
	def Empty(self) -> None:
		"""
		A canvas without elements is warned about, and nothing is drawn.

		Builds code drawing nothing and checks the warning, its type and subtype, and that no image is written.
		"""
		self._build(self._document("x = 1"))

		self.assertEqual(
			["src/index.rst:4: WARNING: pytooling:canvas: Canvas has no elements, so nothing is drawn. [pyTooling.canvas]"],
			self._warningLines()
		)
		self.assertEqual([], self._images())
		self.assertNotIn('class="pytooling-canvas"', self._html("index"))

	def _writeFile(self, name: str, code: str) -> Path:
		"""
		Write a Python file into the project's source directory, for option ':file:'.

		:param name: The file's path relative to the source directory.
		:param code: The file's code.
		:returns:    The file.
		"""
		file = self._path / "src" / name
		file.parent.mkdir(parents=True, exist_ok=True)
		file.write_text(code, encoding="utf-8")

		return file

	@testcase("Code of a file")
	def File(self) -> None:
		"""
		The file's code runs before the content's code, and the document depends on the file.

		Builds a file binding 'center' and content drawing a circle around it, and checks there are no warnings, one SVG
		image as wide as the circle and its stroke plus the margin, and the file among the document's dependencies.
		"""
		self._writeFile("example.py", "center = Point2D(30, 40)\n")
		app = self._build(self._document(CIRCLE.replace("Point2D(0, 0)", "center"), "   :file: example.py\n"))

		self.assertEqual([], self._warningLines())
		images = self._images()
		self.assertEqual(1, len(images))
		self.assertIn('width="25pt" height="25pt"', images[0].read_text(encoding="utf-8"))
		dependencies = {Path(path).resolve() for path in app.env.dependencies["index"]}
		self.assertIn((self._path / "src" / "example.py").resolve(), dependencies)

	@testcase("File without content")
	def File_WithoutContent(self) -> None:
		"""
		A file's code alone draws, without content.

		Builds a file drawing the circle and a directive without content, and checks there are no warnings and one image.
		"""
		self._writeFile("example.py", CIRCLE)
		self._build(self._document("", "   :file: example.py\n"))

		self.assertEqual([], self._warningLines())
		self.assertEqual(1, len(self._images()))

	@testcase("File paths")
	def File_Paths(self) -> None:
		"""
		A relative path is relative to the document, an absolute path relative to the source directory.

		Builds a document in a subdirectory naming one file by a relative and one by an absolute path, and checks there
		are no warnings, two images and both files among the document's dependencies.
		"""
		self._writeFile("code/one.py", CIRCLE)
		self._writeFile("code/two.py", CIRCLE.replace("10", "20"))
		(self._path / "src" / "sub").mkdir()
		document = (
			self._document("", "   :file: ../code/one.py\n") + "\n" +
			self._document("", "   :file: /code/two.py\n").removeprefix("Index\n#####\n")
		)
		app = self._build("Index\n#####\n", documents={"sub/page": document.replace("Index\n#####", "Page\n####")})

		self.assertEqual([], self._warningLines())
		self.assertEqual(2, len(self._images()))
		dependencies = {Path(path).resolve() for path in app.env.dependencies["sub/page"]}
		self.assertIn((self._path / "src" / "code" / "one.py").resolve(), dependencies)
		self.assertIn((self._path / "src" / "code" / "two.py").resolve(), dependencies)

	@testcase("Changed file")
	def File_Changed(self) -> None:
		"""
		A changed file is drawn again in an incremental build, while the document is unchanged.

		Builds a file drawing the circle, changes its radius, builds again without a fresh environment, and checks the
		page shows a new image 40 points wide.
		"""
		file =     self._writeFile("example.py", CIRCLE)
		document = self._document("", "   :file: example.py\n")
		self._build(document)
		firstImage = self._images()[0]

		file.write_text(CIRCLE.replace("10", "18"), encoding="utf-8")
		modified = file.stat().st_mtime + 10
		utime(file, (modified, modified))
		self._build(document, freshEnvironment=False)

		self.assertEqual([], self._warningLines())
		newImages = [image for image in self._images() if image != firstImage]
		self.assertEqual(1, len(newImages))
		self.assertIn('width="41pt" height="41pt"', newImages[0].read_text(encoding="utf-8"))
		self.assertIn(f'src="_images/{newImages[0].name}"', self._html("index"))

	@testcase("Show code with a file")
	def File_ShowCode(self) -> None:
		"""
		':show-code:' shows the file's code and the content's code, below the drawing.

		Builds a file binding a radius and content drawing the circle with it, and checks the two code blocks and their
		order.
		"""
		self._writeFile("example.py", "radius = 10\n")
		self._build(self._document(CIRCLE.replace("10", "radius"), "   :file:      example.py\n   :show-code:\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertEqual(2, html.count('<div class="highlight-python notranslate">'))
		self.assertLess(html.index('class="pytooling-canvas"'), html.index('<div class="highlight-python notranslate">'))
		self.assertLess(html.index('<span class="mi">10</span>'), html.index('<span class="n">Circle</span>'))

	@testcase("Show code with a file, without content")
	def File_ShowCode_WithoutContent(self) -> None:
		"""
		Without content, ':show-code:' shows the file's code only.

		Builds a file drawing the circle, and checks there is one code block.
		"""
		self._writeFile("example.py", CIRCLE + "\n")
		self._build(self._document("", "   :file:      example.py\n   :show-code:\n"))

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertEqual(1, html.count('<div class="highlight-python notranslate">'))
		self.assertIn('<span class="n">Circle</span>', html)

	@testcase("Missing file")
	def Error_FileMissing(self) -> None:
		"""
		A file that can't be read is reported at the directive, and its message replaces the drawing.

		Builds a directive naming a missing file, and checks the error, the message on the page and that nothing is drawn.
		"""
		self._build(self._document("", "   :file: missing.py\n"))

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: pytooling:canvas: Couldn't read file 'missing.py': FileNotFoundError: No such file "
				"or directory"
			],
			self._warningLines()
		)
		self.assertIn(
			"<p>pytooling:canvas: Couldn’t read file ‘missing.py’: FileNotFoundError: No such file or directory</p>",
			self._html("index")
		)
		self.assertEqual([], self._images())

	@testcase("Exception in the file's code")
	def Error_FileException(self) -> None:
		"""
		An exception of the file's code is reported at the file's line, naming the drawing's location.

		Builds a file dividing by zero in its second line, and checks the error at line 2 of the file, the line naming the
		directive, the message on the page and that nothing is drawn.
		"""
		self._writeFile("example.py", "x = 1\ny = x / 0\n")
		self._build(self._document(CIRCLE, "   :file: example.py\n"))

		self.assertEqual(
			[
				"src/example.py:2: ERROR: pytooling:canvas: Line 2 of file 'example.py' raised ZeroDivisionError: division "
				"by zero",
				"  Drawing at src/index.rst:4."
			],
			self._warningLines()
		)
		self.assertIn(
			"<p>pytooling:canvas: Line 2 of file ‘example.py’ raised ZeroDivisionError: division by zero</p>",
			self._html("index")
		)
		self.assertEqual([], self._images())

	@testcase("Exception in a function of the file")
	def Error_FileFunction(self) -> None:
		"""
		An exception raised in a function of the file, which the content calls, is reported at the function's line.

		Builds a file defining a function, which raises a pyTooling exception with a note in its second line, and content
		calling it, and checks the error at line 3 of the file with the note.
		"""
		self._writeFile("example.py", "def draw():\n\tpass\n\tPoint2D('a', 0)\n")
		self._build(self._document("draw()", "   :file: example.py\n"))

		self.assertEqual(
			[
				"src/example.py:3: ERROR: pytooling:canvas: Line 3 of file 'example.py' raised TypeError: Parameter 'x' is not "
				"of type 'float' or 'int'.",
				"  Got type 'str'.",
				"  Drawing at src/index.rst:4."
			],
			self._warningLines()
		)

	@testcase("Syntax error in the file")
	def Error_FileSyntax(self) -> None:
		"""
		A syntax error in the file is reported at the file's line.

		Builds a file with an unclosed parenthesis in its second line, and checks the error at line 2 of the file.
		"""
		self._writeFile("example.py", "x = 1\ny = (\n")
		self._build(self._document(CIRCLE, "   :file: example.py\n"))

		self.assertEqual(
			[
				"src/example.py:2: ERROR: pytooling:canvas: Line 2 of file 'example.py' raised SyntaxError: '(' was never "
				"closed",
				"  Drawing at src/index.rst:4."
			],
			self._warningLines()
		)
		self.assertEqual([], self._images())

	@testcase("File not in UTF-8")
	def Error_FileEncoding(self) -> None:
		"""
		A file, which isn't UTF-8, is reported at the directive.

		Builds a directive naming a file in Latin-1, and checks the error and that nothing is drawn.
		"""
		(self._path / "src" / "example.py").write_bytes(b"# \xe4\n")
		self._build(self._document("", "   :file: example.py\n"))

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: pytooling:canvas: Couldn't read file 'example.py': UnicodeDecodeError: 'utf-8' "
				"codec can't decode byte 0xe4 in position 2: invalid continuation byte"
			],
			self._warningLines()
		)
		self.assertEqual([], self._images())
