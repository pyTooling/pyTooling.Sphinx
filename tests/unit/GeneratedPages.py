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
Unit tests for :mod:`pyTooling.Sphinx.Pages`: pages generated for a model of another domain.

Each testcase builds a small Sphinx project. The pages are built as nodes, written as reStructuredText, or read by
Sphinx.
"""
from os                     import utime
from sys                    import platform
from textwrap               import dedent

from pyTooling.Sphinx.Pages import GeneratedPages
from pyTooling.Testing      import testsuite, testcase

from tests.unit.Extension   import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


#: Code appended to :file:`conf.py`: pages for a tree of dictionaries, below document ``tree``, in domain ``py``.
CONF = dedent("""\
	from pathlib                import Path

	from docutils               import nodes

	from pyTooling.Sphinx.Pages import GeneratedPages

	MODEL = {"name": "root", "children": [{"name": "left"}, {"name": "right", "children": [{"name": "leaf"}]}]}


	class TreePages(GeneratedPages[dict]):
		_DOMAIN = "py"
		_pages = {}

		def _Name(self, entity):
			return entity["name"]

		def _Children(self, roleName, entity):
			return [("node", child) for child in entity.get("children", [])]

		def _Page(self, docName, roleName, entity):
			section = nodes.section("", nodes.title(entity["name"], entity["name"]), ids=[f"tree-{entity['name']}"])
			section += nodes.paragraph("Built as nodes.", "Built as nodes.")
			children = [self.DocName(child) for child in entity.get("children", [])]
			if len(children) > 0:
				section += self._TableOfContents(docName, children)
			return section


	class ReSTPages(TreePages):
		_pages = {}

		def _Fill(self, sphinxApplication, document, docName, roleName, entity):
			name = entity["name"]
			title = f"{name}\\n{'#' * len(name)}"
			text = f".. _tree-{name}:\\n\\n{title}\\n\\nWritten as *text*.\\n\\n.. py:function:: {name}()\\n"
			self._ParseReST(sphinxApplication, document, text)
			children = [self.DocName(child) for child in entity.get("children", [])]
			if len(children) > 0:
				document[-1] += self._TableOfContents(docName, children)


	PAGES = ReSTPages if KIND == "rest" else TreePages


	def createPages(app):
		pages = PAGES("tree", "tree", Path(app.confdir) / "conf.py", [("node", MODEL)])
		PAGES._pages = {"tree": pages}
		pages.Register(app.env)


	def setup(app):
		app.connect("builder-inited", createPages)
		app.connect("env-before-read-docs", PAGES.GenerateAll)
		app.connect("html-page-context", PAGES.HideSource)
""")


@testsuite("Generated pages of another domain")
class Generated(Project):
	"""Pages for a tree of dictionaries, listed below the document ``index`` by its table of contents."""

	def _buildTree(self, kind: str, index: str) -> None:
		"""
		Build the project with the tree's pages.

		:param kind:  ``nodes`` for pages built as nodes, ``rest`` for pages written as reStructuredText.
		:param index: Content of the document ``index``.
		"""
		conf = f"KIND = {kind!r}\n{CONF}"
		self._build(f"{index}\n\n.. toctree::\n\n   tree/root\n", conf=conf)

	@testcase("Built as nodes")
	def Nodes(self) -> None:
		"""
		The pages built as nodes have their document names below the prefix, and are written.

		Builds the project and reads the pages of the tree.
		"""
		self._buildTree("nodes", "Index\n#####\n")

		self.assertEqual([], self._warningLines())
		for docName in ("tree/root", "tree/root/left", "tree/root/right", "tree/root/right/leaf"):
			with self.subTest(document=docName):
				self.assertIn("Built as nodes.", self._html(docName))

	@testcase("Written as reStructuredText")
	def ReST(self) -> None:
		"""
		A page written as reStructuredText runs the directives and roles of every domain: its labels and the objects of
		domain 'py' are referenced from another document.

		Builds the project and resolves a label and a function of a generated page.
		"""
		self._buildTree("rest", "Index\n#####\n\nSee :ref:`tree-leaf` and :py:func:`right`.\n")

		self.assertEqual([], self._warningLines())
		self.assertIn("<em>text</em>", self._html("tree/root/right/leaf"))
		index = self._html("index")
		self.assertIn('href="tree/root/right/leaf.html#tree-leaf"', index)
		self.assertRegex(index, r'href="tree/root/right\.html#\w+" title="right"><code class="xref py py-func')

	@testcase("Current document")
	def CurrentDocument(self) -> None:
		"""
		Generating the pages leaves the environment's current document as it was, when Sphinx starts reading documents.

		Builds the project, whose configuration notes the current document before and after the pages are generated.
		"""
		conf = f"KIND = 'nodes'\n{CONF}" + dedent("""\
			NOTED = []


			def noteDocument(app, env, docnames):
				NOTED.append(env.current_document)
				if len(NOTED) == 2 and NOTED[0] is not NOTED[1]:
					raise RuntimeError("Current document changed.")


			setupPages = setup

			def setup(app):
				app.connect("env-before-read-docs", noteDocument)
				setupPages(app)
				app.connect("env-before-read-docs", noteDocument)
		""")
		self._build("Index\n#####\n\n.. toctree::\n\n   tree/root\n", conf=conf)

		self.assertEqual([], self._warningLines())

	@testcase("Registry")
	def Registry(self) -> None:
		"""
		The registry is per derived class: the base-class has no pages of a model of a derived class.

		Builds the project and checks the registry of the base-class.
		"""
		self._buildTree("nodes", "Index\n#####\n")

		self.assertEqual([], self._warningLines())
		self.assertFalse(GeneratedPages.HasPages("tree"))


#: Code appended to :file:`conf.py`: a page per file of directory ``notes`` and the page ``all`` listing them, below
#: document ``notes``. The names of the documents Sphinx reads are written into a file.
SOURCE_CONF = dedent("""\
	from pathlib                import Path

	from pyTooling.Sphinx.Pages import SourcePages

	NOTES = Path(__file__).parent.parent / "notes"
	FILES = sorted(NOTES.glob("*.txt"))


	class NotePages(SourcePages[Path]):
		_DOMAIN = "py"
		_pages =  {}

		def _Name(self, entity):
			return entity.stem

		def _Children(self, roleName, entity):
			return [("note", file) for file in FILES] if entity is NOTES else []

		def _Source(self, entity):
			return NOTES.parent / "all.txt" if entity is NOTES else entity

		def _ChildrenDirectory(self, docName, directory):
			return directory

		def _Text(self, env, docName, roleName, entity):
			env.note_dependency(NOTES.parent / "shared.dat")
			text = f"{entity.stem}\\n{'#' * 30}\\n\\n.. py:function:: read_{entity.stem}()\\n\\n:unknown:`role`\\n"
			if entity is NOTES:
				children = "\\n".join(f"   /{self._docNames[id(file)]}" for file in FILES)
				text += f"\\n.. toctree::\\n\\n{children}\\n"
			return text


	def createPages(app):
		pages = NotePages("notes", "notes", NOTES, [("note", NOTES)])
		pages.Register(app.env)
		NotePages._pages = {"notes": pages}


	def noteReading(app, doctree):
		with (NOTES.parent / "read.log").open("a", encoding="utf-8") as file:
			file.write(f"{app.env.current_document.docname}\\n")


	def setup(app):
		app.connect("builder-inited", createPages)
		app.connect("env-get-outdated", NotePages.RegisterAll)
		app.connect("env-before-read-docs", NotePages.StartReading)
		app.connect("env-updated", NotePages.FinishReading)
		app.connect("html-page-context", NotePages.HideSource)
		app.connect("doctree-read", noteReading)
""")


@testsuite("Pages read by Sphinx")
class Source(Project):
	"""A page per file of a directory: the file is the source of the page, which Sphinx reads as a document."""

	def setUp(self) -> None:
		super().setUp()
		(self._path / "notes").mkdir()
		for name in ("notes/a.txt", "notes/b.txt", "all.txt", "shared.dat"):
			(self._path / name).write_text("Text", encoding="utf-8")

	def _buildNotes(self, parallel: int = 0, freshEnvironment: bool = False) -> list[str]:
		"""
		Build the project with a page per file.

		:param parallel:         Number of processes reading in parallel.
		:param freshEnvironment: ``False`` reads only the outdated documents.
		:returns:                Names of the documents Sphinx read, sorted.
		"""
		log = self._path / "read.log"
		log.write_text("", encoding="utf-8")
		self._build(
			"Index\n#####\n\n.. toctree::\n\n   notes/notes\n\nSee :py:func:`read_a`.\n", conf=SOURCE_CONF, parallel=parallel,
			freshEnvironment=freshEnvironment
		)

		return sorted(log.read_text(encoding="utf-8").splitlines())

	def _touch(self, name: str) -> None:
		"""
		Set the time of the last change of a file into the future, so it's newer than the last build.

		:param name: Name of the file.
		"""
		time = (self._path / name).stat().st_mtime + 60
		utime(self._path / name, (time, time))

	@testcase("Read by Sphinx")
	def Reading(self) -> None:
		"""
		The pages are documents side by side; their text is parsed, not the content of their files.

		Builds the project, resolves a function described on a page, and checks a page has no link to its source.
		"""
		self.assertListEqual(["index", "notes/a", "notes/b", "notes/notes"], self._buildNotes(freshEnvironment=True))

		self.assertIn('href="notes/a.html#read_a"', self._html("index"))
		self.assertIn('href="a.html"', self._html("notes/notes"))
		self.assertNotIn("_sources", self._html("notes/a"))
		self.assertFalse((self._path / "build" / "html" / "_sources" / "notes").exists())

	@testcase("Location of a message")
	def Location(self) -> None:
		"""
		A message about a page's text names the source file, that the page is generated, and the line in its text.

		Builds pages using an unknown role and checks the location of the messages.
		"""
		self._buildNotes(freshEnvironment=True)

		self.assertIn(
			'notes/a.txt:generated page:6: ERROR: Unknown interpreted text role "unknown". [docutils]', self._warningLines()
		)

	@testcase("Read in parallel")
	def Parallel(self) -> None:
		"""
		The pages are read by several processes, if Sphinx reads in parallel.

		Builds the project with two processes and checks each page is read once and the function is found.
		"""
		if platform == "win32":
			self.skipTest("Sphinx reads documents in parallel only on platforms with fork().")

		self.assertListEqual(
			["index", "notes/a", "notes/b", "notes/notes"], self._buildNotes(parallel=2, freshEnvironment=True)
		)
		self.assertIn('href="notes/a.html#read_a"', self._html("index"))

	@testcase("Incremental build")
	def Incremental(self) -> None:
		"""
		A page is read again, if its source file or a dependency changed.

		Builds the project again without a change, after a change of a page's source file, and after a change of the file
		every page depends on.
		"""
		self._buildNotes(freshEnvironment=True)
		self.assertListEqual([], self._buildNotes())

		self._touch("notes/a.txt")
		self.assertListEqual(["notes/a"], self._buildNotes())

		self._touch("notes/a.txt")
		self._touch("shared.dat")
		self.assertListEqual(["notes/a", "notes/b", "notes/notes"], self._buildNotes())

	@testcase("New and removed page")
	def Children(self) -> None:
		"""
		A new page is read, and so is the page listing it; a page whose source file was removed isn't listed anymore.

		Builds the project, adds a file and builds again, then removes a file and builds again.
		"""
		self._buildNotes(freshEnvironment=True)

		(self._path / "notes" / "c.txt").write_text("Text", encoding="utf-8")
		self.assertListEqual(["notes/c", "notes/notes"], self._buildNotes())
		self.assertIn('href="c.html"', self._html("notes/notes"))

		(self._path / "notes" / "a.txt").unlink()
		self.assertListEqual(["notes/notes"], self._buildNotes())
		self.assertNotIn('href="a.html"', self._html("notes/notes"))
