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
Unit tests for :mod:`pyTooling.Sphinx.ClassDiagram`: the model of a class, reading it, its box, and the directive.
"""
from ast                             import parse
from importlib                       import import_module, invalidate_caches
from pathlib                         import Path
from re                              import findall
from sys                             import path as sys_path
from tempfile                        import TemporaryDirectory
from textwrap                        import dedent
from typing                          import Any, Optional as Nullable

from pyTooling.Testing               import Testcase, testsuite, testcase

from pyTooling.Sphinx                import SphinxExtensionError, parseBoolean
from pyTooling.Sphinx.ClassDiagram   import parseMethodKinds, parseNames, parseVisibility
from pyTooling.Sphinx.ClassDrawing   import ClassBox
from pyTooling.Sphinx.ClassModel     import BaseMember, ClassInterface, ClassKind, FieldMember, MemberSelection, \
                                            MethodKind, MethodMember, PropertyMember, Variable, Visibility
from pyTooling.Sphinx.ClassReader    import ClassReader

from tests.unit.Extension            import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


SOURCE = dedent("""\
	@export
	class Host(RootMixin, Generic[T], metaclass=ExtendedType):
		_FORMAT: ClassVar[str] = "x"
		SCHEME:  ClassVar[dict[str, int]] = {"a": 1}
		PORT =   80
		_name:   str

		def __init__(self, name: str, /, port: Nullable[int] = None, *, strict=False, **options: Any) -> None: ...
		def _Check(self) -> None: ...
		@readonly
		def Name(self) -> str: ...
		@property
		def Port(self) -> int: ...
		@Port.setter
		def Port(self, value: int) -> None: ...
		@classmethod
		def Parse(cls, text: str) -> Self: ...
		@staticmethod
		def Escape(text: str, *parts: str): ...
		@abstractmethod
		def Open(self) -> None: ...
""")
"""Source of a class with each kind of member."""


def readClass(source: str) -> ClassInterface:
	"""
	Read the first class of a source text.

	:param source: The source text.
	:returns:      The model of the class.
	"""
	reader =             object.__new__(ClassReader)
	reader._dottedName = "pyTooling.Common.Example"
	reader._source =     source
	reader._definition = next(statement for statement in parse(source).body if hasattr(statement, "bases"))

	return reader.Read()


@testsuite("Model of a class")
class Model(Testcase):
	"""The model of a class, and how it's read from the source."""

	@testcase("Members")
	def Members(self) -> None:
		"""
		Each member is read as it's written.

		Reads a class with each kind of member, and checks the class, its fields, variables, properties and methods.
		"""
		host = readClass(SOURCE)

		self.assertEqual("Host", host.Name)
		self.assertIs(ClassKind.Class, host.Kind)
		self.assertTrue(host.IsAbstract)
		self.assertTupleEqual(("RootMixin", "Generic[T]"), host.Bases)
		self.assertListEqual(
			[("_FORMAT", "str", '"x"'), ("SCHEME", "dict[str, int]", '{"a": 1}'), ("PORT", None, "80")],
			[(variable.Name, variable.TypeName, variable.Value) for variable in host.Variables]
		)
		self.assertListEqual([("_name", "str", None)], [(field.Name, field.TypeName, field.Value) for field in host.Fields])
		self.assertListEqual(
			[("Name", "str", True), ("Port", "int", False)],
			[(member.Name, member.TypeName, member.IsReadOnly) for member in host.Properties]
		)
		self.assertListEqual(
			[
				("__init__", "None", MethodKind.Instance, False),
				("_Check",   "None", MethodKind.Instance, False),
				("Parse",    "Self", MethodKind.Class,    False),
				("Escape",   None,   MethodKind.Static,   False),
				("Open",     "None", MethodKind.Instance, True)
			],
			[(method.Name, method.TypeName, method.Kind, method.IsAbstract) for method in host.Methods]
		)

	@testcase("Parameters")
	def Parameters(self) -> None:
		"""
		The parameters are read without ``self`` and ``cls``, and with their separators.

		Reads a class, and compares the parameters of its methods as texts.
		"""
		host = readClass(SOURCE)

		self.assertListEqual(
			[
				["name: str", "/", "port: Nullable[int] = None", "*", "strict=False", "**options: Any"],
				[],
				["text: str"],
				["text: str", "*parts: str"],
				[]
			],
			[[str(parameter) for parameter in method.Parameters] for method in host.Methods]
		)

	@testcase("Fields of a dataclass")
	def DataClass(self) -> None:
		"""In a dataclass, an annotated name with a value is a field, but no class variable."""
		point = readClass("@dataclass(frozen=True)\nclass Point:\n\tx: int\n\ty: int = 0\n\tCOUNT: ClassVar[int] = 2\n")

		self.assertIs(ClassKind.DataClass, point.Kind)
		self.assertListEqual([("x", None), ("y", "0")], [(field.Name, field.Value) for field in point.Fields])
		self.assertListEqual(["COUNT"], [variable.Name for variable in point.Variables])

	@testcase("Visibility")
	def Visibilities(self) -> None:
		"""The underscores of a name state the visibility."""
		for name, visibility in (
			("Name",     Visibility.Public),
			("_name",    Visibility.Friend),
			("__name",   Visibility.Private),
			("__name__", Visibility.Dunder),
			("____",     Visibility.Private),
			("__init__", Visibility.Init)
		):
			with self.subTest(name=name):
				self.assertIs(visibility, BaseMember(name).Visibility)

	@testcase("Reading visibilities")
	def Visibilities_Parse(self) -> None:
		"""Names of visibilities are combined, and a wrong name is rejected."""
		for text, visibility in (
			("public",            Visibility.Public),
			("Public, friend",    Visibility.Public | Visibility.Friend),
			("init,dunder,",      Visibility.Init | Visibility.Dunder),
			("none",              Visibility.Nothing),
			("all",               Visibility.Everything)
		):
			with self.subTest(text=text):
				self.assertEqual(visibility, Visibility.Parse(text))

		for text, message in (
			("",               "No name given. Known names: public, friend, private, dunder, init, none, all."),
			("public, hidden", "Unknown name 'hidden'. Known names: public, friend, private, dunder, init, none, all.")
		):
			with self.subTest(text=text):
				with self.assertRaises(ValueError) as context:
					_ = Visibility.Parse(text)

				self.assertEqual(message, str(context.exception))

	@testcase("Selected members")
	def Selected(self) -> None:
		"""
		A selection states the members shown by their visibility, kind and name.

		Applies selections to a class with each kind of member, and compares the names of the selected members.
		"""
		host =    readClass(SOURCE)
		nothing = {name: Visibility.Nothing for name in ("fields", "variables", "properties", "methods")}
		for options, names in (
			({}, ["SCHEME", "PORT", "Name", "Port", "__init__", "Parse", "Escape", "Open"]),
			(nothing, []),
			({**nothing, "fields": Visibility.Friend}, ["_name"]),
			({**nothing, "variables": Visibility.Everything}, ["_FORMAT", "SCHEME", "PORT"]),
			({**nothing, "methods": Visibility.Friend | Visibility.Init}, ["__init__", "_Check"]),
			({**nothing, "methods": Visibility.Public, "methodKinds": (MethodKind.Class, )}, ["Parse"]),
			({**nothing, "include": ("_*", )}, ["_name", "_FORMAT", "__init__", "_Check"]),
			({**nothing, "include": ("_*", ), "exclude": ("__*__", "_F?RMAT")}, ["_name", "_Check"])
		):
			with self.subTest(options=options):
				selection = MemberSelection(**options)
				members =   (*host.Fields, *host.Variables, *host.Properties, *host.Methods)

				self.assertListEqual(names, [member.Name for member in members if selection.Selects(member)])

	@testcase("Finding a class")
	def Reader(self) -> None:
		"""A class is found by its name with its module, and a wrong name is rejected."""
		reader = ClassReader("pyTooling.URI.Host")

		self.assertEqual("__init__.py", reader.SourceFile.name)
		self.assertListEqual(["_hostname", "_port"], [field.Name for field in reader.Read().Fields])

		for name, exceptionType, message in (
			(None,                  ValueError, "Parameter 'dottedName' is None."),
			(1,                     TypeError,  "Parameter 'dottedName' is not of type 'str'."),
			("noModule.Host",       ValueError, "No module of 'noModule.Host' could be found."),
			("pyTooling.URI.Hosts", ValueError, "'Hosts' is no class of the module or of the class containing it.")
		):
			with self.subTest(name=name):
				with self.assertRaises(exceptionType) as context:
					_ = ClassReader(name)

				self.assertEqual(message, str(context.exception))

	@testcase("Order of the base classes")
	def Ancestors(self) -> None:
		"""The base classes are found in the order Python looks for a member."""
		for moduleName, className in (
			("pyTooling.URI",                   "Host"),
			("pyTooling.Table",                 "Row"),
			("pyTooling.Graph",                 "Vertex"),
			("pyTooling.Sphinx.ClassDiagram",   "ClassDiagram"),
			("pyTooling.Graph.Layout",          "PortSide")
		):
			with self.subTest(className=className):
				ancestors, missing = ClassReader(f"{moduleName}.{className}").FindAncestors()
				expected =           [
					f"{base.__module__}.{base.__qualname__}"
					for base in getattr(import_module(moduleName), className).__mro__[1:]
					if base.__module__ not in ("builtins", "enum", "typing")
				]

				self.assertListEqual(expected, [ancestor.DottedName for ancestor in ancestors])
				self.assertTupleEqual((), missing)

	@testcase("Critical warnings")
	def Ancestors_CriticalWarning(self) -> None:
		"""A warning is critical, if a base class of its base classes is."""
		for name, kind in (
			("pyTooling.Dependency.BrokenRequirementWarning",     ClassKind.CriticalWarning),
			("pyTooling.Dependency.UnparsableRequirementWarning", ClassKind.CriticalWarning),
			("pyTooling.Warning.DirectoryCreatedWarning",         ClassKind.Warning)
		):
			with self.subTest(name=name):
				self.assertIs(kind, ClassReader(name).Read().Kind)

	@testcase("Finding base classes")
	def Ancestors_Imports(self) -> None:
		"""
		A base class is found through each form of an import, and a missing one is named.

		Writes a package, whose classes import their base classes in different ways.
		"""
		with TemporaryDirectory() as directory:
			package = Path(directory) / "classDiagramExample"
			package.mkdir()
			for fileName, source in (
				("__init__.py", "from .Base import Root as Base\n"),
				("Base.py",     "class Root:\n\tclass Inner: ...\n"),
				("Derived.py",  dedent("""\
					import classDiagramExample
					import classDiagramExample.Base as module
					from classDiagramExample import Base as Renamed
					from . import Base
					from .Unknown import Lost

					class A(Renamed): ...
					class B(module.Root): ...
					class C(classDiagramExample.Base.Root): ...
					class D(Base.Root.Inner, dict): ...
					class E(Lost, create(), A): ...
					class F(F): ...
				"""))
			):
				(package / fileName).write_text(source, encoding="utf-8")

			sys_path.insert(0, directory)
			invalidate_caches()
			try:
				for name, ancestors, missing in (
					("A", ["Base.Root"],              ()),
					("B", ["Base.Root"],              ()),
					("C", ["Base.Root"],              ()),
					("D", ["Base.Root.Inner"],        ()),
					("E", ["Derived.A", "Base.Root"], ("Lost", "create()")),
					("F", [],                         ("F", ))
				):
					with self.subTest(name=name):
						readers, names = ClassReader(f"classDiagramExample.Derived.{name}").FindAncestors()

						self.assertListEqual(
							ancestors, [reader.DottedName.removeprefix("classDiagramExample.") for reader in readers]
						)
						self.assertTupleEqual(missing, names)
			finally:
				sys_path.remove(directory)

	@testcase("Inherited members")
	def Inherited(self) -> None:
		"""A member is inherited from the first class having it, if it's neither overridden nor private."""
		derived = readClass("class A(B):\n\tx: int\n\tdef F(self): ...\n")
		first =   readClass("class B(C):\n\ty: int\n\t__z: int\n\tdef F(self): ...\n\tdef G(self): ...\n")
		second =  readClass("class C:\n\tx: int\n\tdef G(self): ...\n\t@property\n\tdef H(self): ...\n")
		derived.AddAncestor(first)
		derived.AddAncestor(second)

		self.assertTupleEqual((first, second), derived.Ancestors)
		inherited = derived.InheritedMembers()
		self.assertListEqual(["y", "G"], [member.Name for member in inherited[first]])
		self.assertListEqual(["H"], [member.Name for member in inherited[second]])

		box = ClassBox(derived)
		self.assertListEqual(
			[None, "methods", "inherited from B", "inherited from C"],
			[compartment.Headline for compartment in box.Compartments]
		)

	@testcase("Kinds of classes")
	def Kinds(self) -> None:
		"""The kind of a class follows from its decorator, its keyword, its name and its base classes."""
		for source, kind, isAbstract in (
			("class A: ...",                                 ClassKind.Class,           False),
			("@abstractclass\nclass A: ...",                 ClassKind.Class,           True),
			("class A(B, mixin=True): ...",                  ClassKind.Mixin,           False),
			("class A(B, mixin=False): ...",                 ClassKind.Class,           False),
			("class NameMixin: ...",                         ClassKind.Mixin,           False),
			("class A(Enum): ...",                           ClassKind.Enumeration,     False),
			("class A(enum.IntFlag): ...",                   ClassKind.Enumeration,     False),
			("class A(ToolingException, KeyError): ...",     ClassKind.Exception,       False),
			("class AError(BWarningError): ...",             ClassKind.Exception,       False),
			("class A(Warning): ...",                        ClassKind.Warning,         False),
			("class AWarning(B, ModelWarning): ...",         ClassKind.Warning,         False),
			("class Warning(BaseException): ...",            ClassKind.Warning,         False),
			("class A(CriticalWarning): ...",                ClassKind.CriticalWarning, False),
			("class AWarning(B, ModelCriticalWarning): ...", ClassKind.CriticalWarning, False),
			("class EarlyWarning(System): ...",              ClassKind.Class,           False),
			("@dataclass\nclass A(B): ...",                  ClassKind.DataClass,       False),
			("@dataclass(slots=True)\nclass A: ...",         ClassKind.DataClass,       False)
		):
			with self.subTest(source=source):
				classInterface = readClass(source)

				self.assertIs(kind, classInterface.Kind)
				self.assertEqual(isAbstract, classInterface.IsAbstract)

	@testcase("Parameter checks")
	def Checks(self) -> None:
		"""A wrong parameter raises an exception naming it."""
		for call, exceptionType, message in (
			(lambda: BaseMember(None),                         ValueError, "Parameter 'name' is None."),
			(lambda: BaseMember(1),                            TypeError,  "Parameter 'name' is not of type 'str'."),
			(lambda: BaseMember(""),                           ValueError, "Parameter 'name' is empty."),
			(lambda: BaseMember("a", 1),                       TypeError,  "Parameter 'typeName' is not of type 'str'."),
			(lambda: Variable("a", None, 1),                   TypeError,  "Parameter 'value' is not of type 'str'."),
			(lambda: PropertyMember("a", None, None),          ValueError, "Parameter 'isReadOnly' is None."),
			(lambda: PropertyMember("a", None, 1),             TypeError,  "Parameter 'isReadOnly' is not of type 'bool'."),
			(lambda: MethodMember("a", 1),                     TypeError,  "Parameter 'parameters' is not iterable."),
			(lambda: MethodMember("a", (1, )),                 TypeError,
			 "An element of parameter 'parameters' is not of type 'Variable'."),
			(lambda: MethodMember("a", None, 1),               TypeError,  "Parameter 'returnType' is not of type 'str'."),
			(lambda: MethodMember("a", kind=None),             ValueError, "Parameter 'kind' is None."),
			(lambda: MethodMember("a", kind="x"),              TypeError,  "Parameter 'kind' is not of type 'MethodKind'."),
			(lambda: MethodMember("a", isAbstract=None),       ValueError, "Parameter 'isAbstract' is None."),
			(lambda: MethodMember("a", isAbstract=1),          TypeError,  "Parameter 'isAbstract' is not of type 'bool'."),
			(lambda: ClassInterface("a", None),                ValueError, "Parameter 'kind' is None."),
			(lambda: ClassInterface("a", 1),                   TypeError,  "Parameter 'kind' is not of type 'ClassKind'."),
			(lambda: ClassInterface("a", bases="b"),           TypeError,
			 "Parameter 'bases' is a string, not an iterable of names."),
			(lambda: ClassInterface("a", bases=1),             TypeError,  "Parameter 'bases' is not iterable."),
			(lambda: ClassInterface("a", bases=(1, )),         TypeError,
			 "An element of parameter 'bases' is not of type 'str'."),
			(lambda: ClassInterface("a", isAbstract=None),     ValueError, "Parameter 'isAbstract' is None."),
			(lambda: ClassInterface("a", isAbstract=1),        TypeError,  "Parameter 'isAbstract' is not of type 'bool'."),
			(lambda: ClassInterface("a").AddMember(None),      ValueError, "Parameter 'member' is None."),
			(lambda: ClassInterface("a").AddMember(1),         TypeError,
			 "Parameter 'member' is not of type 'FieldMember', 'Variable', 'PropertyMember' or 'MethodMember'."),
			(lambda: ClassInterface("a").AddAncestor(None),    ValueError, "Parameter 'ancestor' is None."),
			(lambda: ClassInterface("a").AddAncestor("a"),     TypeError,
			 "Parameter 'ancestor' is not of type 'ClassInterface'."),
			(lambda: MemberSelection(fields=None),             ValueError, "Parameter 'fields' is None."),
			(lambda: MemberSelection(variables=1),             TypeError,
			 "Parameter 'variables' is not of type 'Visibility'."),
			(lambda: MemberSelection(properties=None),         ValueError, "Parameter 'properties' is None."),
			(lambda: MemberSelection(methods="all"),           TypeError,
			 "Parameter 'methods' is not of type 'Visibility'."),
			(lambda: MemberSelection(methodKinds=1),           TypeError,  "Parameter 'methodKinds' is not iterable."),
			(lambda: MemberSelection(methodKinds=("x", )),     TypeError,
			 "An element of parameter 'methodKinds' is not of type 'MethodKind'."),
			(lambda: MemberSelection(include="a"),             TypeError,
			 "Parameter 'include' is a string, not an iterable of names."),
			(lambda: MemberSelection(exclude="a"),             TypeError,
			 "Parameter 'exclude' is a string, not an iterable of names."),
			(lambda: ClassBox(None),                           ValueError, "Parameter 'classInterface' is None."),
			(lambda: ClassBox(1),                              TypeError,
			 "Parameter 'classInterface' is not of type 'ClassInterface'."),
			(lambda: ClassBox(ClassInterface("a"), 1),         TypeError,
			 "Parameter 'selection' is not of type 'MemberSelection'."),
			(lambda: ClassBox(ClassInterface("a"), None, None), ValueError, "Parameter 'width' is None."),
			(lambda: ClassBox(ClassInterface("a"), None, "1"), TypeError,  "Parameter 'width' is not of type 'int'."),
			(lambda: ClassBox(ClassInterface("a"), None, 0),   ValueError, "Parameter 'width' isn't positive.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = call()

				self.assertEqual(message, str(context.exception))


@testsuite("Box of a class")
class Box(Testcase):
	"""How the members of a class are arranged in rows."""

	def _Texts(self, box: ClassBox) -> list[tuple[str, ...]]:
		"""
		Return the headlines and rows of a box.

		:param box: The box.
		:returns:   Per headline and row its texts, with ``""`` for an empty cell.
		"""
		texts = []
		for compartment in box.Compartments:
			if compartment.Headline is not None:
				texts.append((compartment.Headline, ))

			texts.extend(
				tuple("" if cell is None else cell.Text for cell in row.Cells) for row in compartment.IterateRows()
			)

		return texts

	@testcase("Rows")
	def Rows(self) -> None:
		"""
		A compartment per kind of member, and nested rows for a long signature.

		Draws a class, and compares the header and the rows.
		"""
		host =      readClass(SOURCE)
		selection = MemberSelection(fields=Visibility.Friend)
		box =       ClassBox(host, selection, 30)

		self.assertIs(host, box.Class)
		self.assertIs(selection, box.Selection)
		self.assertEqual("Host", box.Name)
		self.assertEqual("«abstract class»", box.Kind)
		self.assertListEqual([
			("extends", "RootMixin"),
			("",        "Generic[T]"),
			("fields", ),
			("_name",     "str",                            ""),
			("class variables", ),
			("SCHEME",    'dict[str, int] = {"a": 1}',      ""),
			("PORT",      "= 80",                           ""),
			("properties", ),
			("Name",      "str",                            "read-only"),
			("Port",      "int",                            "read/write"),
			("methods", ),
			("__init__",  "(…) → None",                     ""),
			("name",      "str",                            ""),
			("/",         "",                               ""),
			("port",      "Nullable[int] = None",           ""),
			("*",         "",                               ""),
			("strict",    "= False",                        ""),
			("**options", "Any",                            ""),
			("Parse",     "(text: str) → Self",             "classmethod"),
			("Escape",    "(text: str, *parts: str)",       "staticmethod"),
			("Open",      "() → None",                      "abstract")
		], self._Texts(box))

	@testcase("Enumeration")
	def Enumeration(self) -> None:
		"""An enumeration has values, and no compartment for a kind of member it doesn't have."""
		box = ClassBox(readClass("class Color(Enum):\n\tRed = 0\n\tGreen = 1\n"))

		self.assertEqual("«enumeration»", box.Kind)
		self.assertListEqual(
			[("extends", "Enum"), ("values", ), ("Red", "= 0", ""), ("Green", "= 1", "")], self._Texts(box)
		)

	@testcase("Long value")
	def LongValue(self) -> None:
		"""A long value is shortened, and a class without members has no compartment."""
		box = ClassBox(readClass(f"class A:\n\tTEXT = \"{'word ' * 20}\"\n"))

		self.assertTrue(self._Texts(box)[1][1].endswith(" …"))
		self.assertLess(len(self._Texts(box)[1][1]), 50)
		self.assertTupleEqual((), ClassBox(ClassInterface("Empty")).Compartments)


@testsuite("Options of the directive")
class Options(Testcase):
	"""The option converters of the directive 'class-diagram'."""

	@testcase("Converters")
	def Converters(self) -> None:
		"""The values are read, and a wrong one is rejected."""
		self.assertIs(Visibility.Public, parseVisibility(None))
		self.assertIs(Visibility.Friend, parseVisibility("friend"))
		self.assertListEqual([MethodKind.Class, MethodKind.Static], parseMethodKinds("classmethod, staticmethod"))
		self.assertListEqual(["_*", "Name"], parseNames("_*, Name,"))

		for value, expected in (
			(None,    True),
			("Yes",   True),
			("true",  True),
			("on",    True),
			("no",    False),
			("false", False),
			("Off",   False)
		):
			with self.subTest(value=value):
				self.assertIs(expected, parseBoolean(value))

		with self.assertRaises(ValueError) as context:
			_ = parseBoolean("maybe")

		self.assertEqual(
			"'maybe' not supported for a boolean value (yes/true/on, no/false/off).",
			str(context.exception)
		)

		for converter in (parseMethodKinds, parseNames):
			with self.subTest(converter=converter.__name__):
				with self.assertRaises(ValueError) as context:
					_ = converter(None)

				self.assertEqual("No name given.", str(context.exception))


@testsuite("Class in a document")
class Rendering(Project):
	"""What the 'class-diagram' directive puts into a built page."""

	@staticmethod
	def _document(options: str = "", name: str = "pyTooling.URI.Host") -> str:
		"""
		Return a document with a 'class-diagram' directive in its line 4.

		:param options: Optional, the option lines, each ending in a line break.
		:param name:    Optional, name of the class.
		:returns:       The document.
		"""
		return f"Index\n#####\n\n.. class-diagram:: {name}\n{options}"

	def _Texts(self, options: str = "", defaults: Nullable[dict[str, Any]] = None) -> list[str]:
		"""
		Build a page, and return the texts of its drawing.

		:param options:  Optional, the option lines of the directive.
		:param defaults: Optional, the defaults of the configuration.
		:returns:        The texts.
		"""
		self._build(self._document(options), pyTooling_ClassDiagram={} if defaults is None else defaults)

		self.assertListEqual([], self._warningLines())
		return findall(r"<text[^>]*>([^<]*)</text>", self._html("index"))

	@testcase("Drawing")
	def Drawing(self) -> None:
		"""The class is a drawing in an automatic zoom box, and in a figure, if it has a caption."""
		texts = self._Texts()
		for text in ("Host", "«class»", "RootMixin", "properties", "Hostname", "read-only", "methods", "Copy"):
			with self.subTest(text=text):
				self.assertIn(text, texts)

		html = self._html("index")
		self.assertNotIn("_hostname", texts)
		self.assertIn('data-automatic=""', html)
		self.assertNotIn("<figure", html)

		self._Texts("   :caption: A host.\n   :no-zoom-box:\n")
		html = self._html("index")
		self.assertIn("<figure", html)
		self.assertNotIn('class="pytooling-zoom', html)

	@testcase("Defaults in the configuration")
	def Configuration(self) -> None:
		"""The configuration sets the defaults of the options, and an option of the directive has priority."""
		defaults = {"fields": "friend", "methods": "none"}
		texts =    self._Texts(defaults=defaults)
		self.assertIn("_hostname", texts)
		self.assertNotIn("Copy", texts)

		texts = self._Texts("   :methods: public\n   :exclude: Unicode*\n", defaults)
		self.assertIn("_hostname", texts)
		self.assertIn("Copy", texts)
		self.assertNotIn("__str__", texts)
		self.assertNotIn("UnicodeHostname", texts)

	@testcase("Inherited members")
	def Inherited(self) -> None:
		"""Inherited members are shown by the option or the configuration, and the option has priority."""
		self.assertNotIn("inherited from Base", self._Texts())
		self.assertIn("inherited from Base", self._Texts("   :fields: friend\n   :inherited:\n"))

		defaults = {"inherited": "yes", "fields": "friend"}
		self.assertIn("inherited from Base", self._Texts(defaults=defaults))
		self.assertNotIn("inherited from Base", self._Texts("   :inherited: no\n", defaults))

	@testcase("Wrong configuration")
	def Configuration_Wrong(self) -> None:
		"""An unknown option and a wrong value in the configuration end the build."""
		for defaults, message in (
			({"caption": "A"},     "conf.py: pyTooling_ClassDiagram: Unknown option 'caption'."),
			({"fields": "hidden"}, "conf.py: pyTooling_ClassDiagram: Wrong value for option 'fields'."),
			({"fields": 1},        "conf.py: pyTooling_ClassDiagram: Wrong value for option 'fields'.")
		):
			with self.subTest(defaults=defaults):
				with self.assertRaises(SphinxExtensionError) as context:
					self._build(self._document(), pyTooling_ClassDiagram=defaults)

				self.assertEqual(message, str(context.exception).splitlines()[0])

	@testcase("Unknown class")
	def Unknown(self) -> None:
		"""A class, which can't be found, is an error at the directive's line."""
		self._build(self._document(name="pyTooling.URI.Hosts"))

		self.assertIn(
			"index.rst:4: ERROR: class-diagram: 'Hosts' is no class of the module or of the class containing it.",
			self._warnings.getvalue()
		)

	@testcase("Text")
	def Text(self) -> None:
		"""Other formats than HTML and LaTeX write the box as a listing."""
		self._build(self._document("   :methods: init\n"), "text")

		text = (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		self.assertIn("Host «class»\n", text)
		self.assertIn("properties\n", text)
		self.assertRegex(text, r"Hostname  str  read-only\n")

	@testcase("Condensed class")
	def CondensedClass(self) -> None:
		"""The directive 'condensed-class' still writes a class as code."""
		self._build("Index\n#####\n\n.. condensed-class:: pyTooling.URI.Host\n   :width: 40\n")

		self.assertListEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<div class="highlight-Python', html)
		self.assertIn("hostname", html)
		self.assertNotIn("<svg", html)
