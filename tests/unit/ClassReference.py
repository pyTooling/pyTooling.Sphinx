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
Unit tests for :mod:`pyTooling.Sphinx.ClassReference` and :mod:`pyTooling.Sphinx.ReferenceModel`: a page per Python
module.

Each testcase writes a small package beside a Sphinx project.
"""
from os                              import utime
from pathlib                         import Path
from re                              import findall, sub
from sys                             import modules, path as sys_path, platform
from textwrap                        import dedent
from typing                          import Any
from uuid                            import uuid4
from zlib                            import compress

from sphinx.errors                   import ExtensionError

from pyTooling.Testing               import testsuite, testcase

from pyTooling.Sphinx.ClassReference import ClassReferencePages, PublicMembers
from pyTooling.Sphinx.ReferenceModel import ReferencePackage, ClassReferenceError

from tests.unit.Extension            import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


CONF = dedent("""\
	extensions.append("sphinx.ext.autodoc")
	pyTooling_ReplaceInheritanceDiagram = True
	""")
"""Extension of the project beside pyTooling.Sphinx, and inheritance diagrams drawn without Graphviz."""

ALL_MEMBERS = {"private": True, "special": True, "inherited": True, "inheritance": True}
"""Options describing each member of a class."""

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
			index, conf=f"{conf}pyTooling_ClassReference_Packages = {packages!r}\n", parallel=parallel,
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

	def _parse(self, **values: Any) -> ReferencePackage:
		"""
		Read the options of the package.

		:param values: The options.
		:returns:      The package.
		"""
		return ReferencePackage.Parse("conf.py: X", self._name, {"directory": self._name} | values, self._path)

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
				with self.assertRaises(ClassReferenceError) as context:
					self._parse(**values)

				self.assertEqual(message, str(context.exception))
				self.assertListEqual(notes, getattr(context.exception, "__notes__", []))

	@testcase("Missing directory")
	def Directory(self) -> None:
		"""
		The directory of a package is required.

		Reads options without a directory.
		"""
		with self.assertRaises(ClassReferenceError) as context:
			ReferencePackage.Parse("conf.py: X", self._name, {}, self._path)

		self.assertEqual("conf.py: X.directory: Configuration is missing.", str(context.exception))

	@testcase("Default options")
	def Default(self) -> None:
		"""
		As in autodoc, the public members of classes and exceptions are described.

		Reads a package without options, and checks the options of its module.
		"""
		options = self._parse().OptionsOf(f"{self._name}.a")

		self.assertTrue(options._variableValue)
		for classOptions in (options._classes, options._exceptions):
			self.assertListEqual(
				[":members:", ":exclude-members: __weakref__, __init_subclass__, __class_getitem__"],
				classOptions.DirectiveOptions()
			)
			self.assertTupleEqual((), classOptions._skip)
			self.assertFalse(classOptions._inheritance)

	@testcase("Inherited options")
	def Inherited(self) -> None:
		"""
		A module has the options of its package, changed by each matching pattern in the order of the patterns.

		Reads the options of a package and two patterns, and checks the options of three modules.
		"""
		package = self._parse(
			title="Title",
			classes={"special": True, "inherited": True, "exclude": ["x"]},
			exceptions={"private": True},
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
		The pages need autodoc.

		Builds the project without and with the extension.
		"""
		with self.assertRaises(ExtensionError) as context:
			self._buildPackage(conf="")

		self.assertEqual(
			"conf.py: pyTooling_ClassReference_Packages: Extension 'sphinx.ext.autodoc' is not loaded.",
			str(context.exception)
		)

		self._buildPackage()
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
		self._buildPackage(classes=ALL_MEMBERS | {"skip": ["builtins"]}, exceptions=ALL_MEMBERS | {"members": False})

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
		for summary in ("Size of a new shape.", "Functions by name.", "Type of a shape.", "Numbers of a shape."):
			with self.subTest(summary=summary):
				self.assertEqual(2, page.count(summary))

		self.assertNotIn(" at 0x", page)
		self.assertEqual(2, page.count('data-save="Inheritance diagram of'))

	@testcase("Kinds of members")
	def Kinds(self) -> None:
		"""
		Constants, both kinds of warnings and all other exceptions are listed separately.

		Sorts the members of a module by their kind, and builds its page.
		"""
		self._write("kinds.py", dedent('''\
			"""Kinds."""
			from typing import TypeVar
			from pyTooling.Warning import CriticalWarning, Warning as ToolingWarning

			__all__ = ["LIMIT", "T", "name", "Lost", "Created", "Deprecated", "Stop", "Wrong", "Plain"]

			LIMIT = 5
			T =     TypeVar("T")
			name =  "x"  #: The name.

			class Lost(CriticalWarning):
				"""Lost."""

			class Created(ToolingWarning):
				"""Created."""

			class Deprecated(UserWarning):
				"""Deprecated."""

			class Stop(BaseException):
				"""Stop."""

			class Wrong(ValueError):
				"""Wrong."""

			class Plain:
				"""Plain."""
		'''))
		self._buildPackage()

		self.assertListEqual([], self._warningLines())
		members = PublicMembers(modules[f"{self._name}.kinds"])
		self.assertListEqual(["LIMIT"], list(members._constants))
		self.assertListEqual(["T", "name"], list(members._variables))
		self.assertListEqual(["Lost"], list(members._criticalWarnings))
		self.assertListEqual(["Created", "Deprecated"], list(members._warnings))
		self.assertListEqual(["Stop", "Wrong"], list(members._exceptions))
		self.assertListEqual(["Plain"], list(members._classes))

		page = self._page("kinds")
		self.assertRegex(page, r"LIMIT</span></code></a>:\s*Undocumented\.")
		self.assertRegex(page, r"name</span></code></a>:\s*The name\.")

		headings = ["Constants", "Variables", "Exceptions", "Critical Warnings", "Warnings", "Classes"]
		self.assertListEqual(headings * 2, findall(r"<p><strong>([\w ]+)</strong></p>", page))

	@testcase("Members described by default")
	def Default(self) -> None:
		"""
		Without options, the public members of classes and exceptions are described, and no diagram is drawn.

		Builds the page of a module with every kind, and checks the described names.
		"""
		self._write("shapes.py", SHAPES)
		self._buildPackage()

		self.assertListEqual([], self._warningLines())
		self.assertListEqual(
			[
				"DEFAULT_SIZE", "HANDLERS", "ShapeType", "Numbers", "area", "ShapeError", "ShapeError.Explain", "WrongShape",
				"Shape", "Shape.Move", "Figure"
			],
			self._objects("shapes")
		)
		self.assertNotIn("Inheritance diagram of", self._page("shapes"))

	@testcase("Options of a module")
	def ModuleOptions(self) -> None:
		"""
		A pattern changes how the classes and exceptions of the matching modules are described.

		Builds the pages of two modules with the same content, one of them with other options.
		"""
		self._write("shapes.py", SHAPES)
		self._write("plain.py", SHAPES)
		self._buildPackage(
			classes=ALL_MEMBERS | {"inherited": False},
			exceptions={"members": False},
			modules={
				"*.plain": {
					"classes":    {"private": False, "inheritance": False},
					"exceptions": {"members": True},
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
				f"WARNING: conf.py: pyTooling_ClassReference_Packages:[{self._name}]: Pattern '*.unknown' matches no module. "
				"[pyTooling.class_reference]",
				f"{self._name}/broken.py: WARNING: Module '{self._name}.broken' can't be imported. RuntimeError: Doesn't work. "
				"[pyTooling.class_reference]",
				f"{self._name}/missing.py: WARNING: Module '{self._name}.missing' lists 'Name' as public, but doesn't have it. "
				"[pyTooling.class_reference]"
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

@testsuite("Templates of a project")
class Templates(Package):
	"""A project replaces the template, or blocks of it."""

	#: Code appended to :file:`conf.py`: the project has a template of its own.
	_CONF = CONF + dedent("""\
		pyTooling_ClassReference_Template = "Module.rst.jinja"
	""")

	def _writeTemplate(self, text: str) -> None:
		"""
		Write the template of the project.

		:param text: The template.
		"""
		self._path.joinpath("src").mkdir(exist_ok=True)
		self._path.joinpath("src", "Module.rst.jinja").write_text(text, encoding="utf-8")

	@testcase("Replaced blocks")
	def Extend(self) -> None:
		"""
		A template extending the one of this package replaces blocks, and a changed template changes the pages.

		Builds the page of a module with two versions of a template, the second time without a fresh environment.
		"""
		template = dedent("""\
			{% extends "pyTooling.Sphinx/ClassReference.rst.jinja" %}
			{% block overview %}
			First version of {{ name }}.

			{% endblock %}
		""")
		self._write("shapes.py", SHAPES)
		self._writeTemplate(template)
		self._buildPackage(self._CONF)

		self.assertListEqual([], self._warningLines())
		page = self._page("shapes")
		self.assertIn(f"First version of {self._name}.shapes.", page)
		self.assertNotIn("<strong>Functions</strong></p>\n<ul", page)
		self.assertIn("Shape.Move", self._objects("shapes"))

		self._writeTemplate(template.replace("First", "Second"))
		self._buildPackage(self._CONF, freshEnvironment=False)

		self.assertIn(f"Second version of {self._name}.shapes.", self._page("shapes"))

	@testcase("Whole page")
	def Replace(self) -> None:
		"""
		A template writes the whole page by its variables.

		Writes the page of a module with a template using each variable.
		"""
		self._write("shapes.py", SHAPES)
		self._writeTemplate(dedent("""\
			{{ title }}
			{{ "#" * title|length }}

			{{ isImported }} {{ modules|length }} modules

			{% if modules %}
			.. toctree::

			{% for document in modules %}
			   /{{ document }}
			{% endfor %}

			{% endif %}
			{% for entry in constants + variables %}
			{{ entry.Name }} is {{ entry.Value }}

			{% endfor %}
			{% for entry in functions + exceptions + classes %}
			{{ entry.Name }}: {{ entry.Summary }}

			{% endfor %}
			{% for entry in classes %}
			{{ entry.Options|length }} options, diagram: {{ entry.HasDiagram }}

			{% endfor %}
		"""))
		self._buildPackage(self._CONF)

		self.assertListEqual([], self._warningLines())
		page = self._page("shapes")
		for text in (
			"True 0 modules", "DEFAULT_SIZE is 10", "Numbers is None", "area: Compute the area of a shape.",
			"ShapeError: Raised for a wrong shape.", "2 options, diagram: False"
		):
			with self.subTest(text=text):
				self.assertIn(text, page)

	@testcase("Wrong templates")
	def Wrong(self) -> None:
		"""
		A missing template, a syntax error and a missing parent stop the build before reading.

		Loads three wrong templates, and compares the messages.
		"""
		with self.assertRaises(ClassReferenceError) as context:
			ClassReferencePages.LoadTemplate(self._path, "Missing.rst")

		self.assertEqual(
			"conf.py: pyTooling_ClassReference_Template: Template 'Missing.rst' doesn't exist.", str(context.exception)
		)

		for text, note in (
			("{% block a %}",            "TemplateSyntaxError: "),
			('{% extends "None.rst" %}', "TemplateNotFound: None.rst")
		):
			with self.subTest(text=text):
				self._writeTemplate(text)
				with self.assertRaises(ClassReferenceError) as context:
					ClassReferencePages.LoadTemplate(self._path / "src", "Module.rst.jinja")

				self.assertEqual(
					"conf.py: pyTooling_ClassReference_Template: Template 'Module.rst.jinja' can't be loaded.",
					str(context.exception)
				)
				self.assertIn(note, context.exception.__notes__[0])

	@testcase("Unknown variable")
	def UnknownVariable(self) -> None:
		"""
		A variable the page doesn't have is an error.

		Builds the pages with a template using an unknown variable.
		"""
		self._writeTemplate("{{ unknown }}\n")
		with self.assertRaises(ClassReferenceError) as context:
			self._buildPackage(self._CONF)

		self.assertEqual(
			f"Page of module '{self._name}' can't be written by template 'Module.rst.jinja'.", str(context.exception)
		)
		self.assertListEqual(["UndefinedError: 'unknown' is undefined"], context.exception.__notes__)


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
		self._buildPackage(self._CONF, parallel, freshEnvironment, classes={"inherited": True, "skip": ["builtins"]})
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


@testsuite("Inherited methods")
class Inherited(Package):
	"""Methods inherited from a class of another package."""

	def setUp(self) -> None:
		super().setUp()
		self._other = f"other_{uuid4().hex}"
		(self._path / f"{self._other}.py").write_text(dedent("""\
			class OtherError(Exception):
				\"\"\"An error.\"\"\"

			def create(self) -> None:
				\"\"\"
				A method created by a meta-class.

				:raises OtherError: If it isn't created.
				\"\"\"

			class Meta(type):
				def __new__(cls, name, bases, members):
					def Created(self) -> None:
						pass

					Created.__doc__ =    create.__doc__
					Created.__module__ = members["__module__"]
					return super().__new__(cls, name, bases, members | {"Created": Created})

			class Base(metaclass=Meta):
				def Method(self) -> None:
					\"\"\"
					A method.

					:raises OtherError: If it fails.
					:raises ValueError: If a value is wrong.
					:raises Unknown:    Never.
					\"\"\"

				@property
				def Property(self) -> int:
					\"\"\"
					A property.

					:returns:           A number.
					:raises OtherError: If it has no number.
					\"\"\"
			"""), encoding="utf-8")

	def tearDown(self) -> None:
		modules.pop(self._other, None)
		super().tearDown()

	@testcase("Links to exceptions")
	def Exceptions(self) -> None:
		"""
		The exceptions in the doc-string of an inherited method and property, and of a method created by a meta-class of
		another package are links, shown without their module.

		Builds the page of a class derived from a class of another package, whose inventory has the exception. Checks the
		links, and that a built-in and an unknown exception keep their names.
		"""
		inventory = self._path / "Other.inv"
		inventory.write_bytes(
			b"# Sphinx inventory version 2\n# Project: Other\n# Version: 1.0\n"
			b"# The remainder of this file is compressed using zlib.\n" +
			compress(f"{self._other}.OtherError py:exception 1 api.html#$ -\n".encode("utf-8"))
		)
		self._write("Module.py", dedent(f"""\
			from {self._other} import Base

			__all__ = ["Derived"]

			class Derived(Base):
				\"\"\"A derived class.\"\"\"

				def Own(self) -> None:
					\"\"\"
					An own method.

					:raises KeyError: If a key is missing.
					\"\"\"
			"""))
		self._buildPackage(
			conf=(
				f"{CONF}extensions.append('sphinx.ext.intersphinx')\n"
				f"intersphinx_mapping = {{'other': ('https://example.org/', {str(inventory)!r})}}\n"
			),
			classes={"inherited": True}
		)

		html =  self._page("Module")
		link =  f'href="https://example.org/api.html#{self._other}.OtherError"'
		names = findall(rf'<a [^>]*{link}[^>]*>(.*?)</a>', html)
		self.assertEqual(["OtherError"] * 3, [sub("<[^>]*>", "", name) for name in names])
		for name in ("ValueError", "Unknown", "KeyError"):
			with self.subTest(exception=name):
				self.assertIn(f"<strong>{name}</strong>", html)


@testsuite("Fields of type hints")
class Fields(Package):
	"""The fields created from type hints, like ``Parameters`` and ``Return type``."""

	#: A module with classes and a function having type hints.
	_MODULE = dedent('''\
		from typing import Optional as Nullable

		__all__ = ["reset", "measure", "FieldError", "Initialized", "Inheriting", "Described", "Partly"]

		def reset(size: int) -> None:
			"""
			Reset.

			:param size: Size after the reset.
			"""

		def measure() -> int:
			"""Measure."""

		class FieldError(Exception):
			"""An error."""

			def __init__(self, reason: str) -> None:
				"""
				Initialize.

				:param reason: Reason of the error.
				"""

		class Initialized:
			"""A class with an initializer."""

			def __init__(self, width: int, *others: int) -> None:
				"""
				Initialize.

				:param width:  Width of it.
				:param others: Other widths.
				"""

			def Nothing(self) -> None:
				"""Return nothing."""

			def Value(self) -> int:
				"""Return a value."""

			def Maybe(self) -> Nullable[int]:
				"""Return a value or nothing."""

			@property
			def Width(self) -> int:
				"""
				The width.

				:returns: A width.
				"""

			def __exit__(self, exc_type: type) -> None:
				"""
				Exit the context.

				:param exc_type: Exception type
				:returns:        ``None``
				"""

		class Inheriting(Initialized):
			"""A class without an own initializer."""

		class Described:
			"""
			A class describing its parameter.

			:param width: Width described by the class.
			"""

			def __init__(self, width: int) -> None:
				"""Initialize."""

		class Partly:
			"""
			A class describing one of two parameters.

			:param width: Width described by the class.
			"""

			def __init__(self, width: int, height: int) -> None:
				"""Initialize."""
	''')

	def _fields(self, name: str) -> dict[str, str]:
		"""
		Return the fields of an object on the module's page, without the ones of its members.

		:param name: Name of the object in the module.
		:returns:    A dictionary of texts by the field's name.
		"""
		description = self._page("Module").partition(f'id="{self._name}.Module.{name}"')[2]
		# a class' fields are above its first member
		fields = description.partition('<dt class="sig')[0].partition('<dl class="field-list')[2]
		return {
			sub("<[^>]*>", "", field): " ".join(sub("<[^>]*>", "", text).split())
			for field, text in findall(r"(?s)<dt class=\"field-\w+\">(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", fields)
		}

	def _buildModule(self, conf: str, **options: Any) -> None:
		"""
		Build the page of the module, and check that there is no warning.

		:param conf:    Python code appended to :file:`conf.py`.
		:param options: Options of the classes and exceptions.
		"""
		self._write("Module.py", self._MODULE)
		self._buildPackage(conf=f"{CONF}{conf}", classes=options, exceptions=options)
		self.assertListEqual([], self._warningLines())

	@testcase("Parameters and return types")
	def TypeHints(self) -> None:
		"""
		A class doesn't repeat the parameters of its described initializer, and a return type ``None`` isn't shown. All
		other fields are kept.

		Builds the page of a module with and without ``sphinx_autodoc_typehints``, and with the type hints in the
		signature only, and in the description, too.
		"""
		for extension in (False, True):
			for typeHints in ("both", "signature"):
				with self.subTest(extension=extension, typeHints=typeHints):
					conf = f"autodoc_typehints = {typeHints!r}\n"
					if extension:
						conf += "extensions.append('sphinx_autodoc_typehints')\n"

					self._buildModule(conf, special=True, inherited=True, skip=["builtins"])

					# without the extension, the types are only in the signature
					hasTypes =   extension or typeHints == "both"
					integer =    " (int)" if hasTypes else ""
					returnType = {"Return type:": "int"} if hasTypes else {}

					self.assertDictEqual({"Parameters:": f"size{integer} – Size after the reset."}, self._fields("reset"))
					self.assertDictEqual(returnType, self._fields("measure"))

					for name in ("FieldError", "Initialized", "Inheriting"):
						self.assertDictEqual({}, self._fields(name))

					for name in ("Initialized", "Inheriting"):
						initializer = self._fields(f"{name}.__init__")
						self.assertListEqual(["Parameters:"], list(initializer))
						self.assertIn(f"width{integer} – Width of it.", initializer["Parameters:"])
						self.assertIn(f"others{integer} – Other widths.", initializer["Parameters:"])

					self.assertDictEqual({}, self._fields("Initialized.Nothing"))
					self.assertDictEqual(returnType, self._fields("Initialized.Value"))
					self.assertDictEqual({"Return type:": "int | None"} if hasTypes else {}, self._fields("Initialized.Maybe"))
					self.assertDictEqual({"Returns:": "A width."}, self._fields("Initialized.Width"))

					exit = self._fields("Initialized.__exit__")
					self.assertListEqual(["Parameters:", "Returns:"], list(exit))
					self.assertEqual("None", exit["Returns:"])

					for name in ("Described", "Partly"):
						self.assertDictEqual(
							{"Parameters:": f"width{integer} – Width described by the class."}, self._fields(name)
						)

	@testcase("Initializer isn't described")
	def NoInitializer(self) -> None:
		"""
		A class lists its parameters, if its initializer isn't described: nothing else names their types.

		Builds the page of a module without describing the special methods.
		"""
		self._buildModule("autodoc_typehints = 'both'\n")

		self.assertDictEqual({"Parameters:": "reason (str)"}, self._fields("FieldError"))
		self.assertDictEqual({"Parameters:": "width (int) others (int)"}, self._fields("Initialized"))

	@testcase("Other pages")
	def OtherPages(self) -> None:
		"""
		The fields on a page, which isn't part of the class reference, aren't changed.

		Describes a class and a function of the package on the index page.
		"""
		self._write("Module.py", self._MODULE)
		self._build(
			f"Index\n#####\n\n"
			f".. autoclass:: {self._name}.Module.Initialized\n   :special-members: __init__\n   :no-index:\n\n"
			f".. toctree::\n\n   api/{self._name}\n",
			conf=(
				f"{CONF}autodoc_typehints = 'both'\n"
				f"pyTooling_ClassReference_Packages = {{{self._name!r}: {{'directory': '../{self._name}', 'pages': 'api'}}}}\n"
			)
		)

		self.assertListEqual([], self._warningLines())
		html = self._html("index")
		self.assertEqual(2, html.count("Parameters<span"))
		self.assertEqual(1, html.count("Return type<span"))


@testsuite("External links")
class ExternalLinks(Package):
	"""The links of a class reference to other projects' documentations."""

	@testcase("No icons")
	def NoIcons(self) -> None:
		"""
		On the page of a module, a link to another project's documentation has no icon; on any other page, it has one.

		Builds the pages of a package, whose module's doc-string has such a link, and an index having the same link.
		"""
		inventory = self._path / "Other.inv"
		inventory.write_bytes(
			b"# Sphinx inventory version 2\n# Project: Other\n# Version: 1.0\n"
			b"# The remainder of this file is compressed using zlib.\n" + compress(b"Other.Thing py:class 1 api.html#$ -\n")
		)
		self._write("Module.py", '"""See :class:`Other.Thing`."""\n')
		self._build(
			f"Index\n#####\n\nSee :py:class:`Other.Thing`.\n\n.. toctree::\n\n   api/{self._name}\n",
			conf=(
				f"{CONF}extensions.append('sphinx.ext.intersphinx')\npyTooling_ExternalLink_Icons = 'all'\n"
				f"intersphinx_mapping = {{'other': ('https://docs.python.org/3/', {str(inventory)!r})}}\n"
				f"pyTooling_ClassReference_Packages = {{{self._name!r}: {{'directory': '../{self._name}', 'pages': 'api'}}}}\n"
			)
		)

		self.assertIn('href="https://docs.python.org/3/api.html#Other.Thing"', self._page("Module"))
		self.assertNotIn("pytooling-intersphinx-link", self._page("Module"))
		self.assertIn("pytooling-intersphinx-link", self._html("index"))
