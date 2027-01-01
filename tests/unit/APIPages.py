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
# Copyright 2026-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
"""
Unit tests for :mod:`pyTooling.Sphinx.APIPages` and :mod:`pyTooling.Sphinx.APIModel`: a page per Python module.

Each testcase writes a small package beside a Sphinx project.
"""
from os                        import utime
from pathlib                   import Path
from re                        import findall
from sys                       import modules, path as sys_path, platform
from textwrap                  import dedent
from typing                    import Any
from uuid                      import uuid4

from sphinx.errors             import ExtensionError
from sphinx.util.docutils      import is_directive_registered

from pyTooling.Testing         import testsuite, testcase

from pyTooling.Sphinx.APIModel import APIPackage, APIPagesError

from tests.unit.Extension      import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


CONF = dedent("""\
	from docutils             import nodes
	from docutils.parsers.rst import Directive, directives


	class InheritanceDiagram(Directive):
		required_arguments = 1
		option_spec =        {"parts": int, "private-bases": directives.flag}

		def run(self):
			return [nodes.paragraph("", f"Inheritance diagram of {self.arguments[0]}")]


	directives.register_directive("inheritance-diagram", InheritanceDiagram)
	extensions.append("sphinx.ext.autodoc")
	""")
"""
Extension of the project beside pyTooling.Sphinx, and a directive writing a text instead of an inheritance diagram, so
the tests don't need Graphviz.
"""

SHAPES = dedent('''\
	"""Shapes of a drawing."""
	from typing import TypeVar

	__all__ = ["DEFAULT_SIZE", "HANDLERS", "ShapeType", "Numbers"]

	DEFAULT_SIZE = 10
	"""Size of a new shape."""

	ShapeType = TypeVar("ShapeType")
	"""Type of a shape."""

	Numbers = list[int]
	"""Numbers of a shape."""


	def area(size):
		"""
		Compute the area
		of a shape.

		Second paragraph.
		"""


	__all__.append("area")
	HANDLERS = {"square": area, "circle": area}
	"""Functions by name."""


	class ShapeError(Exception):
		"""Raised for a wrong shape."""

		def Explain(self):
			"""Explain the error."""


	class Shape(dict):
		"""A shape."""

		def Move(self):
			"""Move the shape."""

		def _Update(self):
			"""Update the shape."""


	class Hidden:
		"""Not public."""


	Figure = Shape
	WrongShape = ShapeError

	__all__ += ["ShapeError", "Shape", "Figure", "WrongShape"]
''')  #: Module with public members of every kind.


class Package(Project):
	"""Base-class of the testcases: a package beside the project, whose name is used by no other testcase."""

	_name: str

	def setUp(self) -> None:
		super().setUp()
		self._name = f"package_{uuid4().hex}"
		self._write("__init__.py", '"""A package."""\n')
		sys_path.insert(0, str(self._path))

	def tearDown(self) -> None:
		sys_path.remove(str(self._path))
		for name in [name for name in modules if name.partition(".")[0] == self._name]:
			del modules[name]

		super().tearDown()

	def _write(self, name: str, content: str) -> None:
		"""
		Write a file of the package.

		:param name:    Path of the file in the package's directory.
		:param content: Content of the file.
		"""
		file = self._path / self._name / name
		file.parent.mkdir(parents=True, exist_ok=True)
		file.write_text(content, encoding="utf-8")

	def _buildPackage(self, conf: str = CONF, parallel: int = 0, freshEnvironment: bool = True, **options: Any) -> None:
		"""
		Build the project with the pages of the package.

		:param conf:             Python code appended to :file:`conf.py`.
		:param parallel:         Number of processes reading in parallel.
		:param freshEnvironment: ``False`` reads only the outdated documents.
		:param options:          Options of the package.
		"""
		packages = {self._name: {"directory": f"../{self._name}", "pages": "api"} | options}
		index =    f"Index\n#####\n\n.. toctree::\n\n   api/{self._name}\n"
		self._build(
			index, conf=f"{conf}pyTooling_APIPages_Packages = {packages!r}\n", parallel=parallel,
			freshEnvironment=freshEnvironment
		)

	def _page(self, module: str = "") -> str:
		"""
		Read the page of a module.

		:param module: Name of the module in the package, or an empty string for the package.
		:returns:      The page's HTML.
		"""
		return self._html(f"api/{self._name}{'.' if module != '' else ''}{module}")

	def _objects(self, module: str) -> list[str]:
		"""
		Return the names described on a module's page.

		:param module: Name of the module in the package.
		:returns:      The names without the module's name, in the order of the page.
		"""
		return findall(rf'<dt class="sig[^>]*id="{self._name}\.{module}\.([\w.]+)"', self._page(module))


@testsuite("Options in conf.py")
class Options(Package):
	"""The dictionary of a package is checked, and a module's options are taken from the package and its patterns."""

	def _parse(self, **values: Any) -> APIPackage:
		"""
		Read the options of the package.

		:param values: The options.
		:returns:      The package.
		"""
		return APIPackage.Parse("conf.py: X", self._name, {"directory": self._name} | values, self._path)

	@testcase("Wrong options")
	def Wrong(self) -> None:
		"""
		A mistake is an error naming the option.

		Reads options with a mistake and checks the message and the notes.
		"""
		directory = str(self._path / "missing")
		for values, message, notes in (
			(
				{"clases": {}}, "conf.py: X.clases: Unknown option.",
				["Known options: directory, pages, exclude, modules, title, variables, classes, exceptions."]
			),
			({"directory": directory}, f"conf.py: X.directory: Directory '{directory}' doesn't exist.", []),
			({"title": 1}, "conf.py: X.title: Is not a string.", ["Got type 'int'."]),
			({"classes": True}, "conf.py: X.classes: Is not a dictionary.", ["Got type 'bool'."]),
			({"classes": {"private": 1}}, "conf.py: X.classes.private: Is not a boolean.", ["Got type 'int'."]),
			({"classes": {"skip": "enum"}}, "conf.py: X.classes.skip: Is not a list of strings.", ["Got value 'enum'."]),
			({"variables": {"values": True}}, "conf.py: X.variables.values: Unknown option.", ["Known options: value."]),
			(
				{"modules": {"*.a": {"classes": {"all": True}}}}, "conf.py: X.modules[*.a].classes.all: Unknown option.",
				["Known options: members, undocumented, private, special, inherited, exclude, skip, inheritance."]
			)
		):
			with self.subTest(message=message):
				with self.assertRaises(APIPagesError) as context:
					self._parse(**values)

				self.assertEqual(message, str(context.exception))
				self.assertListEqual(notes, getattr(context.exception, "__notes__", []))

	@testcase("Missing directory")
	def Directory(self) -> None:
		"""
		The directory of a package is required.

		Reads options without a directory.
		"""
		with self.assertRaises(APIPagesError) as context:
			APIPackage.Parse("conf.py: X", self._name, {}, self._path)

		self.assertEqual("conf.py: X.directory: Configuration is missing.", str(context.exception))

	@testcase("Inherited options")
	def Inherited(self) -> None:
		"""
		A module has the options of its package, changed by each matching pattern in the order of the patterns.

		Reads the options of a package and two patterns, and checks the options of three modules.
		"""
		package = self._parse(
			title="Title",
			classes={"private": False, "exclude": ["x"]},
			modules={
				f"{self._name}.a*": {"classes": {"inherited": False}, "title": "A"},
				f"{self._name}.ab": {"classes": {"private": True}}
			}
		)

		root = package.OptionsOf(self._name)
		self.assertEqual("Title", root._title)
		self.assertFalse(root._classes._private)
		self.assertTrue(root._exceptions._private)

		other = package.OptionsOf(f"{self._name}.b")
		self.assertIsNone(other._title)
		self.assertListEqual(
			[":members:", ":special-members:", ":inherited-members:", ":exclude-members: x"],
			other._classes.DirectiveOptions()
		)

		both = package.OptionsOf(f"{self._name}.ab")
		self.assertEqual("A", both._title)
		self.assertListEqual(
			[":members:", ":private-members:", ":special-members:", ":exclude-members: x"], both._classes.DirectiveOptions()
		)

	@testcase("Missing extension")
	def Extension(self) -> None:
		"""
		The pages need autodoc, and an inheritance diagram needs the extension providing it.

		Builds the project without extensions, with autodoc only, and with autodoc only but without diagrams.
		"""
		with self.assertRaises(ExtensionError) as context:
			self._buildPackage(conf="")

		self.assertEqual(
			"conf.py: pyTooling_APIPages_Packages: Extension 'sphinx.ext.autodoc' is not loaded.", str(context.exception)
		)

		conf = 'extensions.append("sphinx.ext.autodoc")\n'
		if not is_directive_registered("inheritance-diagram"):
			with self.assertRaises(ExtensionError) as context:
				self._buildPackage(conf=conf)

			self.assertIn("Directive 'inheritance-diagram' is not registered.", str(context.exception))

		self._buildPackage(conf=conf, classes={"inheritance": False}, exceptions={"inheritance": False})
		self.assertListEqual([], self._warningLines())


@testsuite("Pages of a package")
class Pages(Package):
	"""The pages of the modules, their content and their messages."""

	@testcase("Document names and navigation")
	def Navigation(self) -> None:
		"""
		Every module has a page named by its full name, and the page of a package lists its modules.

		Builds the pages of nested packages and compares the links between them.
		"""
		self._write("left.py", '"""Left."""\n')
		self._write("sub/__init__.py", '"""Sub."""\n')
		self._write("sub/leaf.py", '"""Leaf."""\n')
		self._write("sub/hidden.py", '"""Hidden."""\n')
		self._buildPackage(title="Reference", exclude=["*.hidden"])

		self.assertListEqual([], self._warningLines())
		self.assertIn("<h1>Reference<", self._page())
		self.assertIn(f"<h1>{self._name}.sub.leaf<", self._page("sub.leaf"))
		self.assertIn(f'href="{self._name}.left.html"', self._page())
		self.assertIn(f'href="{self._name}.sub.leaf.html"', self._page("sub"))
		self.assertFalse((self._path / "build" / "html" / "api" / f"{self._name}.sub.hidden.html").exists())
		self.assertFalse((self._path / "src" / "api").exists())

	@testcase("Public members")
	def Members(self) -> None:
		"""
		A page describes the names listed in '__all__' by kind: variables, functions, exceptions and classes.

		Builds the page of a module with every kind, and checks the described names and the summaries.
		"""
		self._write("shapes.py", SHAPES)
		self._buildPackage(classes={"skip": ["builtins"]})

		self.assertListEqual([], self._warningLines())
		self.assertListEqual(
			[
				"DEFAULT_SIZE", "HANDLERS", "ShapeType", "Numbers", "area", "ShapeError", "WrongShape", "Shape", "Shape.Move",
				"Shape._Update", "Figure"
			],
			self._objects("shapes")
		)
		page = self._page("shapes")
		self.assertIn("Compute the area of a shape.", page)
		self.assertNotIn(" at 0x", page)
		self.assertEqual(2, page.count("Inheritance diagram of"))

	@testcase("Options of a module")
	def ModuleOptions(self) -> None:
		"""
		A pattern changes how the classes and exceptions of the matching modules are described.

		Builds the pages of two modules with the same content, one of them with other options.
		"""
		self._write("shapes.py", SHAPES)
		self._write("plain.py", SHAPES)
		self._buildPackage(
			classes={"inherited": False},
			modules={
				"*.plain": {
					"classes":    {"private": False, "inheritance": False},
					"exceptions": {"members": True, "inherited": False, "inheritance": False},
					"variables":  {"value": False}
				}
			}
		)

		self.assertListEqual([], self._warningLines())
		self.assertIn("Shape._Update", self._objects("shapes"))
		self.assertNotIn("ShapeError.Explain", self._objects("shapes"))
		self.assertNotIn("Shape._Update", self._objects("plain"))
		self.assertIn("ShapeError.Explain", self._objects("plain"))
		self.assertNotIn("Inheritance diagram of", self._page("plain"))
		self.assertNotIn("highlight-text", self._page("plain"))

	@testcase("Names in '__api__'")
	def API(self) -> None:
		"""
		The names in '__api__' are described instead of the ones in '__all__'.

		Builds the page of a module with both lists.
		"""
		self._write("shapes.py", f'{SHAPES}\n__api__ = ["Hidden"]\n')
		self._buildPackage()

		self.assertListEqual(["Hidden"], self._objects("shapes"))

	@testcase("Messages")
	def Messages(self) -> None:
		"""
		A module that can't be imported, a missing name and an unused pattern are warnings; the pages are built.

		Builds a package with these mistakes and compares the warnings.
		"""
		self._write("broken.py", 'raise RuntimeError("Doesn\'t work.")\n')
		self._write("missing.py", '"""Missing."""\n__all__ = ["Name"]\n')
		self._buildPackage(exclude=["*.unknown"])

		self.assertListEqual(
			[
				f"WARNING: conf.py: pyTooling_APIPages_Packages:[{self._name}]: Pattern '*.unknown' matches no module. "
				"[pyTooling.api_pages]",
				f"{self._name}/broken.py: WARNING: Module '{self._name}.broken' can't be imported. RuntimeError: Doesn't work. "
				"[pyTooling.api_pages]",
				f"{self._name}/missing.py: WARNING: Module '{self._name}.missing' lists 'Name' as public, but doesn't have it. "
				"[pyTooling.api_pages]"
			],
			self._warningLines()
		)
		self.assertIn(f"<h1>{self._name}.broken<", self._page("broken"))

	@testcase("Module of another directory")
	def OtherDirectory(self) -> None:
		"""
		A module imported from another directory than the declared one is a warning.

		Builds the pages for a copy of the package, while Python imports the original.
		"""
		copy = self._path / "copy" / self._name
		copy.mkdir(parents=True)
		(copy / "__init__.py").write_text('"""A copy."""\n', encoding="utf-8")
		self._buildPackage(directory=f"../copy/{self._name}")

		self.assertEqual(1, len(lines := self._warningLines()))
		self.assertRegex(lines[0], rf"Module '{self._name}' was imported from '.*', not from '.*copy.*'\.")


@testsuite("Reading the pages")
class Reading(Package):
	"""Which pages Sphinx reads, and by how many processes."""

	#: Code appended to :file:`conf.py`: the names of the documents Sphinx reads are written into a file.
	_CONF = CONF + dedent("""\
		from pathlib import Path


		def noteReading(app, doctree):
			with (Path(__file__).parent.parent / "read.log").open("a", encoding="utf-8") as file:
				file.write(f"{app.env.current_document.docname}\\n")


		def setup(app):
			app.connect("doctree-read", noteReading)
	""")

	def _read(self, parallel: int = 0, freshEnvironment: bool = False) -> list[str]:
		"""
		Build the project.

		:param parallel:         Number of processes reading in parallel.
		:param freshEnvironment: ``False`` reads only the outdated documents.
		:returns:                Names of the modules whose pages Sphinx read, sorted.
		"""
		log = self._path / "read.log"
		log.write_text("", encoding="utf-8")
		self._buildPackage(self._CONF, parallel, freshEnvironment, classes={"skip": ["builtins"]})
		self.assertListEqual([], self._warningLines())

		prefix =   f"api/{self._name}."
		docNames = log.read_text(encoding="utf-8").splitlines()
		return sorted(name[len(prefix):] for name in docNames if name.startswith(prefix))

	@testcase("Incremental build")
	def Incremental(self) -> None:
		"""
		Only the pages of a changed module and of modules inheriting from its classes are read again.

		Builds the package, then again without a change and after a change of the module with the base-class.
		"""
		self._write(
			"base.py",
			'"""Base."""\n__all__ = ["Base"]\n\nclass Base:\n\t"""Base."""\n\n\tdef M(self):\n\t\t"""M."""\n'
		)
		self._write(
			"derived.py",
			f'"""Derived."""\nfrom {self._name}.base import Base\n__all__ = ["D"]\n\nclass D(Base):\n\t"""D."""\n'
		)
		self._write("other.py", '"""Other."""\n')

		self.assertListEqual(["base", "derived", "other"], self._read(freshEnvironment=True))
		self.assertIn("D.M", self._objects("derived"))
		self.assertListEqual([], self._read())

		file = Path(self._path / self._name / "base.py")
		time = file.stat().st_mtime + 60
		utime(file, (time, time))
		self.assertListEqual(["base", "derived"], self._read())

	@testcase("Read in parallel")
	def Parallel(self) -> None:
		"""
		Pages read by several processes have the same content as the ones read by one process.

		Builds the package with one and with two processes, and compares the pages.
		"""
		if platform == "win32":
			self.skipTest("Sphinx reads documents in parallel only on platforms with fork().")

		self._write("shapes.py", SHAPES)
		self._write("other.py", '"""Other."""\n')
		self._read(freshEnvironment=True)
		pages = [self._page(), self._page("shapes"), self._page("other")]

		self.assertListEqual(["other", "shapes"], self._read(parallel=2, freshEnvironment=True))
		self.assertListEqual(pages, [self._page(), self._page("shapes"), self._page("other")])
