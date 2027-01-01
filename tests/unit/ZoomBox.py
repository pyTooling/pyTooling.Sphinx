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
Unit tests for :mod:`pyTooling.Sphinx.ZoomBox`: the option converters, and the ``pytooling:zoom-box`` directive in built
pages.
"""
from pathlib                   import Path
from re                        import search
from unittest.mock             import MagicMock

from docutils.nodes            import container

from pyTooling.Common          import getResourceFile
from pyTooling.Testing         import Testcase, testsuite, testcase

from pyTooling.Sphinx          import Resources, COPY_CODE_SCRIPT, SAVE_DRAWING_SCRIPT, SCRIPT, STYLESHEET, \
                                      ZOOM_BOX_SCRIPT, setup
from pyTooling.Sphinx.Node     import Drawing, ZoomContainer
from pyTooling.Sphinx.ZoomBox  import Movement, ZoomBox, cssLength, stickyCount

from tests.unit.Extension      import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


TABLE = "= =\nA B\n= =\n1 2\n= ="
"""A table with a header row and one row."""


@testsuite("Zoom box options")
class Options(Testcase):
	"""The option converters."""

	@testcase("Movement")
	def Movement_Parse(self) -> None:
		"""An option without a value decides by the content; an unknown value is rejected."""
		self.assertIs(Movement.Auto, Movement.Parse(None))
		self.assertIs(Movement.Free, Movement.Parse("free"))
		self.assertIs(Movement.Limited, Movement.Parse("limited"))

		with self.assertRaises(ValueError):
			Movement.Parse("unlimited")

	@testcase("Length")
	def Length(self) -> None:
		"""A length has a unit of CSS; a number is in pixels."""
		self.assertEqual("480px", cssLength("480px"))
		self.assertEqual("480px", cssLength("480"))
		self.assertEqual("12.5em", cssLength(" 12.5 em "))
		self.assertEqual("50vh", cssLength("50vh"))

	@testcase("Wrong length")
	def Length_Wrong(self) -> None:
		"""A missing value, a word, a negative or unknown length, zero, and more than a length are rejected."""
		for option, message in (
			(None,           "Value is missing"),
			("high",         "'high' isn't a length, like '480px' or '50vh'"),
			("-5px",         "'-5px' isn't a length, like '480px' or '50vh'"),
			("50%",          "'50%' isn't a length, like '480px' or '50vh'"),
			("5px; top: 0",  "'5px; top: 0' isn't a length, like '480px' or '50vh'"),
			("0px",          "Length is zero")
		):
			with self.subTest(option=option):
				with self.assertRaises(ValueError) as context:
					cssLength(option)

				self.assertEqual(message, str(context.exception))


	@testcase("Number of sticky rows")
	def StickyCount(self) -> None:
		"""An option without a value is one row or column; zero, a negative number and a word are rejected."""
		self.assertEqual(1, stickyCount(None))
		self.assertEqual(1, stickyCount(" "))
		self.assertEqual(3, stickyCount("3"))

		for option in ("0", "-1", "two"):
			with self.subTest(option=option):
				with self.assertRaises(ValueError):
					stickyCount(option)


@testsuite("Zoom box in a document")
class Rendering(Project):
	"""What the 'pytooling:zoom-box' directive puts into a built page."""

	@staticmethod
	def _document(content: str, options: str = "") -> str:
		"""
		Return a document with a 'pytooling:zoom-box' directive in its line 4.

		:param content: The directive's content.
		:param options: Optional, the option lines, each ending in a line break.
		:returns:       The document.
		"""
		lines = "".join(f"   {line}\n" for line in content.splitlines())
		return f"Index\n#####\n\n.. pytooling:zoom-box::\n{options}\n{lines}"

	def _page(self) -> str:
		"""
		Read the built page.

		:returns: The page's HTML.
		"""
		return (self._path / "build" / "html" / "index.html").read_text(encoding="utf-8")

	@testcase("Registration")
	def Registration(self) -> None:
		"""The extension registers the directive in domain 'pytooling', and the node."""
		app = MagicMock()
		setup(app)

		app.add_directive_to_domain.assert_any_call("pytooling", "zoom-box", ZoomBox)
		self.assertIn(ZoomContainer, [call.args[0] for call in app.add_node.call_args_list])

	@testcase("Script")
	def Script(self) -> None:
		"""A page links both scripts, which are in the build once, also after a second build."""
		for _ in range(2):
			self._build("Index\n#####\n")

		html = self._page()
		self.assertRegex(html, r'<script src="_static/pyTooling\.[0-9a-f]{32}\.js')
		self.assertRegex(html, r'<script src="_static/ZoomBox\.[0-9a-f]{32}\.js')
		self.assertEqual(1, len(list((self._path / "build" / "html" / "_static").glob("ZoomBox.*.js"))))
		self.assertEqual(1, len(list((self._path / "build" / "html" / "_static").glob("pyTooling.*.js"))))

	@testcase("Resource files")
	def ResourceFiles(self) -> None:
		"""
		The scripts and the stylesheet name their license, and are read and written as UTF-8 on every platform.

		Builds an empty project and compares the files in the build with the resources.
		"""
		self._build("Index\n#####\n")

		static = self._path / "build" / "html" / "_static"
		for resource in (STYLESHEET, SCRIPT, ZOOM_BOX_SCRIPT, SAVE_DRAWING_SCRIPT, COPY_CODE_SCRIPT):
			with self.subTest(resource=resource):
				content = getResourceFile(Resources, resource).read_text(encoding="utf-8")
				name =    Path(resource)
				file =    next(static.glob(f"{name.stem}.*{name.suffix}"))

				self.assertIn("SPDX-License-Identifier: Apache-2.0", content)
				self.assertEqual(content, file.read_text(encoding="utf-8"))

	@testcase("Diagram")
	def Diagram(self) -> None:
		"""A content without a table moves freely, and is in the box' view."""
		self._build(self._document("A paragraph."))

		self.assertEqual("", self._warnings.getvalue())
		self.assertIn(
			'<div class="pytooling-zoom" data-movement="free">\n'
			'<div class="pytooling-zoom-view">\n'
			'<div class="pytooling-zoom-content">\n'
			'<p>A paragraph.</p>\n'
			'</div>\n</div>\n</div>\n',
			self._page()
		)

	@testcase("Table")
	def Table(self) -> None:
		"""A table's movement is limited to its edges, also if the table is nested in another element."""
		for content in (TABLE, ".. container:: wide\n\n" + "\n".join(f"   {line}" for line in TABLE.splitlines())):
			with self.subTest(content=content):
				self._build(self._document(content))

				self.assertEqual("", self._warnings.getvalue())
				self.assertIn('<div class="pytooling-zoom" data-movement="limited">', self._page())

	@testcase("Drawing with sticky groups")
	def StickyGroups(self) -> None:
		"""The movement of an inline SVG image with a sticky group is limited, unless option ':movement:' says otherwise."""
		for attributes, options, expected in (
			('class="pytooling-sticky-top"',                                         "",                     "limited"),
			('class="pytooling-sticky-bottom"',                                      "",                     "limited"),
			('id="names" class="labels pytooling-sticky-left" transform="scale(2)"', "",                     "limited"),
			('class="pytooling-sticky-right"',                                       "",                     "limited"),
			("class='pytooling-sticky-corner'",                                      "",                     "limited"),
			('class="pytooling-sticky-top"',                                         "   :movement: free\n", "free"),
			('class="pytooling-sticky-background"',                                  "",                     "free"),
			('class="my-pytooling-sticky-top"',                                      "",                     "free"),
			('class="axis" id="pytooling-sticky-top"',                               "",                     "free")
		):
			with self.subTest(attributes=attributes, options=options):
				image = f"<svg><g {attributes}><text>pytooling-sticky-top</text></g></svg>"
				self._build(self._document(f".. raw:: html\n\n   {image}", options))

				self.assertEqual("", self._warnings.getvalue())
				self.assertIn(f'<div class="pytooling-zoom" data-movement="{expected}">', self._page())
				self.assertIn(image, self._page())

	@testcase("Finished drawing with sticky groups")
	def StickyGroups_Drawing(self) -> None:
		"""The movement of a finished drawing is limited, if its SVG image has a sticky group and is the one on the page."""
		sticky = '<svg><g class="pytooling-sticky-left" /></svg>'
		for svg, png, expected in (
			(sticky,             None,   True),
			(sticky,             b"PNG", False),
			("<svg><g /></svg>", None,   False)
		):
			with self.subTest(svg=svg, png=png):
				content = container("", Drawing("", svg=svg, png=png))

				self.assertIs(expected, ZoomBox._HasStickyGroups([content]))

	@testcase("Raw text of another format")
	def StickyGroups_OtherFormat(self) -> None:
		"""A raw text for another output format isn't on the page, so it doesn't limit the movement."""
		self._build(self._document('.. raw:: latex\n\n   <g class="pytooling-sticky-top">\n\nA paragraph.'))

		self.assertIn('data-movement="free"', self._page())

	@testcase("Automatic box")
	def Automatic(self) -> None:
		"""
		The diagram of a schema is in an automatic box.

		Builds a diagram without options, with a height, and without a box, and checks the box.
		"""
		schema = "Index\n#####\n\n.. jsonschema-graph:: Table-v1.0.schema.json\n   :package: pyTooling.Resources\n"
		for options, expected in (
			("",                     '<div class="pytooling-zoom" data-automatic="" data-movement="free">'),
			("   :height: 70vh\n",
			 '<div class="pytooling-zoom" data-automatic="" data-movement="free" style="--pyTooling-zoom-height: 70vh">'),
			("   :no-zoom-box:\n",   None)
		):
			with self.subTest(options=options):
				self._build(schema + options)

				self.assertEqual("", self._warnings.getvalue())
				html = self._page()
				self.assertIn("<svg", html)
				self.assertIn('data-save="Diagram of Table-v1.0.schema.json"', html)
				if expected is None:
					self.assertNotIn('class="pytooling-zoom', html)
				else:
					self.assertIn(expected, html)

	@testcase("No save buttons")
	def NoSaveButtons(self) -> None:
		"""Option ':no-save-button:' leaves out the buttons saving the diagram of a schema."""
		self._build(
			"Index\n#####\n\n.. jsonschema-graph:: Table-v1.0.schema.json\n   :package: pyTooling.Resources\n"
			"   :no-save-button:\n"
		)

		self.assertEqual("", self._warnings.getvalue())
		self.assertIn("<svg", self._page())
		self.assertNotIn("data-save", self._page())

	@testcase("Automatic box in a box")
	def Automatic_Nested(self) -> None:
		"""
		An automatic box is left out in the directive's box.

		Builds a box with two diagrams, one of them in a figure, and checks that there is one box.
		"""
		schema = ".. jsonschema-graph:: Table-v1.0.schema.json\n   :package: pyTooling.Resources\n"
		self._build(self._document(f"{schema}\n{schema}   :caption: A caption."))

		self.assertEqual("", self._warnings.getvalue())
		html = self._page()
		self.assertEqual(1, html.count('class="pytooling-zoom"'))
		self.assertEqual(2, html.count("<svg"))
		self.assertNotIn("data-automatic", html)

	@testcase("Sticky rows and columns")
	def Sticky(self) -> None:
		"""The options become CSS classes of each table in the box, unless the table has such a class itself."""
		options = "   :sticky-footer: 2\n   :sticky-columns:\n   :sticky-right-columns: 3\n   :no-sticky-header:\n"
		for cssClass, expected in (
			("wide",           ("wide", "no-sticky-header", "sticky-footer-2", "sticky-columns-1", "sticky-right-columns-3")),
			("sticky-footer",  ("sticky-footer", "no-sticky-header", "sticky-columns-1", "sticky-right-columns-3")),
			("sticky-header",  ("sticky-header", "sticky-footer-2", "sticky-columns-1", "sticky-right-columns-3")),
			("sticky-columns", ("sticky-columns", "no-sticky-header", "sticky-footer-2", "sticky-right-columns-3"))
		):
			with self.subTest(cssClass=cssClass):
				self._build(self._document(f".. csv-table::\n   :class: {cssClass}\n\n   a, b\n   c, d\n", options))

				self.assertEqual("", self._warnings.getvalue())
				classes = search(r'<table class="([^"]*)"', self._page())[1].split()
				self.assertListEqual(list(expected), [name for name in classes if name == "wide" or "sticky" in name])

	@testcase("Sticky rows without a table")
	def Sticky_NoTable(self) -> None:
		"""An option for a table is warned about, if the box has none."""
		self._build(self._document("A paragraph.", "   :sticky-footer: 2\n"))

		self.assertIn(
			"index.rst:4: WARNING: pytooling:zoom-box: Option ':sticky-footer:' is ignored: the box has no table.",
			self._warnings.getvalue()
		)
		self.assertNotIn("sticky", self._page().split("<body")[1])

	@testcase("Movement option")
	def Movement_Option(self) -> None:
		"""Option ':movement:' overrides the decision by the content."""
		self._build(self._document(TABLE, "   :movement: free\n"))
		self.assertIn('data-movement="free"', self._page())

		self._build(self._document("A paragraph.", "   :movement: limited\n"))
		self.assertIn('data-movement="limited"', self._page())

	@testcase("Size and overview")
	def Size(self) -> None:
		"""The height and the width are custom properties of the box, and the overview is marked as hidden."""
		self._build(self._document("A paragraph.", "   :height: 300\n   :width: 60em\n   :hide-overview:\n"))

		self.assertEqual("", self._warnings.getvalue())
		html = self._page()
		self.assertIn('data-overview="hidden"', html)
		self.assertIn('style="--pyTooling-zoom-height: 300px; --pyTooling-zoom-width: 60em"', html)

	@testcase("Name and caption")
	def Caption(self) -> None:
		"""A caption makes the box a figure, which is the target then; else the box is the target."""
		self._build(self._document("A paragraph.", "   :name: box\n"))
		self.assertRegex(self._page(), r'<div class="pytooling-zoom"[^>]* id="box"')

		self._build(self._document("A paragraph.", "   :name: box\n   :caption: A caption.\n") + "\nSee :ref:`box`.\n")
		self.assertEqual("", self._warnings.getvalue())
		html = self._page()
		self.assertRegex(html, r'<figure class="[^"]*" id="box">')
		self.assertIn('<a class="reference internal" href="#box"><span class="std std-ref">A caption.</span></a>', html)

	@testcase("Caption of a table")
	def Caption_Table(self) -> None:
		"""A caption is rejected, if the box has a table."""
		self._build(self._document(TABLE, "   :caption: A caption.\n"))

		self.assertIn(
			"index.rst:4: ERROR: pytooling:zoom-box: A box with a table has no caption. Use the title of the table.",
			self._warnings.getvalue()
		)

	@testcase("No content")
	def NoContent(self) -> None:
		"""A directive without content is an error."""
		self._build("Index\n#####\n\n.. pytooling:zoom-box::\n")

		self.assertIn(
			'Content block expected for the "pytooling:zoom-box" directive; none found.',
			self._warnings.getvalue()
		)

	@testcase("Other formats")
	def OtherFormats(self) -> None:
		"""LaTeX and text write the content only."""
		self._build(self._document(TABLE), builder="latex")
		self.assertEqual("", self._warnings.getvalue())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertIn("\\begin{tabulary}", latex)
		self.assertNotIn("zoom", latex)

		self._build(self._document("A paragraph."), builder="text")
		self.assertEqual("", self._warnings.getvalue())
		self.assertEqual(
			"Index\n*****\n\nA paragraph.\n",
			(self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		)
