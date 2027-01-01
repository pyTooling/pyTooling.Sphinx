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
from contextlib                      import contextmanager
from importlib                       import import_module, invalidate_caches
from pathlib                         import Path
from re                              import findall
from sys                             import modules, path as sys_path
from tempfile                        import TemporaryDirectory
from textwrap                        import dedent
from typing                          import Any, Generator, Optional as Nullable, get_args, get_origin, get_type_hints

from pyTooling.Cartesian2D           import Offset2D
from pyTooling.Testing               import Testcase, testsuite, testcase

from pyTooling.Sphinx                import SphinxExtensionError, parseBoolean
from pyTooling.Sphinx.ClassDiagram   import parseMethodKinds, parseNames, parseVisibility
from pyTooling.Sphinx.ClassDrawing   import ClassBox, createClassGraph
from pyTooling.Sphinx.ClassModel     import BaseMember, ClassInterface, ClassKind, FieldMember, MemberSelection, \
                                            MethodKind, MethodMember, PropertyMember, Variable, Visibility
from pyTooling.Sphinx.ClassReader    import ClassGraphReader, ClassReader, ParsedSources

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
	reader._moduleName = "pyTooling.Common"
	reader._sources =    ParsedSources()
	reader._source =     source
	reader._definition = next(statement for statement in parse(source).body if hasattr(statement, "bases"))

	return reader.Read()


@contextmanager
def writePackage(files: dict[str, str]) -> Generator[Path, None, None]:
	"""
	Write a package 'classDiagramExample', which can be imported in the context.

	:param files: The content of the package's files by their names.
	:returns:     A context manager returning the directory of the package.
	"""
	with TemporaryDirectory() as directory:
		package = Path(directory) / "classDiagramExample"
		package.mkdir()
		for fileName, source in files.items():
			(package / fileName).write_text(source, encoding="utf-8")

		sys_path.insert(0, directory)
		invalidate_caches()
		try:
			yield package
		finally:
			sys_path.remove(directory)
			for name in [name for name in modules if name.partition(".")[0] == "classDiagramExample"]:
				del modules[name]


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
		with writePackage({
			"__init__.py": "from .Base import Root as Base\n",
			"Base.py":     "class Root:\n\tclass Inner: ...\n",
			"Derived.py":  dedent("""\
				import classDiagramExample
				import classDiagramExample.Base as module
				from classDiagramExample import Base as Renamed
				from . import Base
				from .Base import Root
				from .Unknown import Lost

				class A(Renamed): ...
				class B(module.Root): ...
				class C(classDiagramExample.Base.Root): ...
				class D(Base.Root.Inner, dict): ...
				class E(Lost, create(), A): ...
				class F(F): ...
				class Root(Root): ...
			""")
		}):
			for name, ancestors, missing in (
				("A",    ["Base.Root"],              ()),
				("B",    ["Base.Root"],              ()),
				("C",    ["Base.Root"],              ()),
				("D",    ["Base.Root.Inner"],        ()),
				("E",    ["Derived.A", "Base.Root"], ("Lost", "create()")),
				("F",    [],                         ("F", )),
				("Root", ["Base.Root"],              ())
			):
				with self.subTest(name=name):
					readers, names = ClassReader(f"classDiagramExample.Derived.{name}").FindAncestors()

					self.assertListEqual(
						ancestors, [reader.DottedName.removeprefix("classDiagramExample.") for reader in readers]
					)
					self.assertTupleEqual(missing, names)

	@testcase("Classes a type refers to")
	def Types(self) -> None:
		"""
		The classes are found in each form of a type, through imports and aliases.

		Writes a package, and finds the classes in types written in one of its modules.
		"""
		with writePackage({
			"__init__.py": "from .Cells import Cell as Exported\n",
			"Cells.py":    "from typing import Union\nclass Cell: ...\nclass Column: ...\nAny = Union['Cell', Column]\n",
			"Rows.py":     dedent("""\
				import enum
				from typing import Annotated, Any as Anything, Callable, Literal, Optional as Nullable, Self, TypeVar, Union
				from pathlib import Path
				from classDiagramExample import Cells, Exported
				from .Cells import Any, Cell
				from .Unknown import Lost

				T = TypeVar("T", bound="Cell")
				_Row: type = Nullable["Row"]
				Recursive = Union[Cell, list["Recursive"]]

				class Row:
					class Kind: ...
				class Table(Generic[T]): ...
			""")
		}):
			reader = ClassReader("classDiagramExample.Rows.Row")
			for typeName, classes, missing in (
				("int",                                  [],                            ()),
				("Path",                                 [],                            ()),
				("Nullable[enum.Enum]",                  [],                            ()),
				("Cell",                                 ["Cells.Cell"],                ()),
				("'Cell'",                               ["Cells.Cell"],                ()),
				("Nullable['Cells.Cell']",               ["Cells.Cell"],                ()),
				("Exported | None",                      ["Cells.Cell"],                ()),
				("tuple[Cell, ...]",                     ["Cells.Cell"],                ()),
				("dict[str, list[Cell]]",                ["Cells.Cell"],                ()),
				("Table[Cell]",                          ["Rows.Table", "Cells.Cell"],  ()),
				("Union[Table, Cells.Cell, Cell]",       ["Rows.Table", "Cells.Cell"],  ()),
				("Any",                                  ["Cells.Cell", "Cells.Column"], ()),
				("Recursive",                            ["Cells.Cell"],                ()),
				("_Row",                                 ["Rows.Row"],                  ()),
				("list[Self]",                           ["Rows.Row"],                  ()),
				("Kind",                                 ["Rows.Row.Kind"],             ()),
				("Row.Kind",                             ["Rows.Row.Kind"],             ()),
				("T",                                    [],                            ()),
				("Literal['Cell']",                      [],                            ()),
				("Callable[[Cell], Table]",              [],                            ()),
				("Annotated[Cell, 'Lost']",              ["Cells.Cell"],                ()),
				("Union[Lost, 'a b', Row.Other, Cell]",  ["Cells.Cell"],                ("Lost", "a b", "Row.Other"))
			):
				with self.subTest(typeName=typeName):
					readers, names = reader.FindTypes(typeName)

					self.assertListEqual(
						classes, [found.DottedName.removeprefix("classDiagramExample.") for found in readers]
					)
					self.assertTupleEqual(missing, names)

	@testcase("Types as Python evaluates them")
	def Types_Python(self) -> None:
		"""
		The classes found in an annotation are those Python's own evaluation returns.

		Compares the types of the properties of each class in two modules of pyTooling with ``typing.get_type_hints``.
		"""
		def collect(annotation: Any) -> set[str]:
			"""
			Nested function for recursion.

			:param annotation: The evaluated type.
			:returns:          The names of pyTooling's classes in this type.
			"""
			names = set().union(*(collect(argument) for argument in get_args(annotation)))
			cls =   get_origin(annotation) or annotation
			if isinstance(cls, type) and cls.__module__.startswith("pyTooling."):
				names.add(f"{cls.__module__}.{cls.__qualname__}")

			return names

		sources = ParsedSources()
		count =   0
		for moduleName in ("pyTooling.Table", "pyTooling.Graph"):
			module = import_module(moduleName)
			for className, cls in vars(module).items():
				if not isinstance(cls, type) or cls.__module__ != moduleName or cls.__name__ != className:
					continue

				reader = ClassReader(f"{moduleName}.{className}", sources)
				for member in reader.Read().Properties:
					with self.subTest(className=className, member=member.Name):
						getter =   getattr(cls, member.Name).fget
						expected = collect(get_type_hints(getter)["return"])
						readers, missing = reader.FindTypes(member.TypeName)

						self.assertSetEqual(expected, {found.DottedName for found in readers})
						self.assertTupleEqual((), missing)
						count += len(expected)

		self.assertGreaterEqual(count, 40)

	@testcase("Files of the source")
	def Sources(self) -> None:
		"""
		A file is read once, in the encoding it states.

		Reads a class from a file with a byte order mark, and another class of the same file.
		"""
		with writePackage({"__init__.py": "\ufeff_TEXT = 'ä'\nclass A:\n\tx: 'ä'\nclass B: ...\n"}) as package:
			sources = ParsedSources()
			field =   ClassReader("classDiagramExample.A", sources).Read().Fields[0]
			(package / "__init__.py").write_text("", encoding="utf-8")
			_ =       ClassReader("classDiagramExample.B", sources)

			self.assertEqual("'ä'", field.TypeName)
			self.assertTupleEqual((package / "__init__.py", ), sources.Files)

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

	def _References(self, classes: tuple[ClassInterface, ...]) -> list[tuple[str, str, list[str]]]:
		"""
		Return the references of classes.

		:param classes: The classes.
		:returns:       Per field and property referring to a class: the names of its class, of itself, and of the classes.
		"""
		return [
			(classInterface.Name, member.Name, [referred.Name for referred in member.References])
			for classInterface in classes
			for member in (*classInterface.Fields, *classInterface.Properties) if len(member.References) > 0
		]

	@testcase("Several classes")
	def Several(self) -> None:
		"""
		A field or property refers to a class, which was read, too, and to no other one.

		Reads classes of :mod:`pyTooling.Table`, and compares their references.
		"""
		reader =  ClassGraphReader()
		classes = reader.Read(("pyTooling.Table.RowGroup", "pyTooling.Table.Row", "pyTooling.Table.RowGroup"))

		self.assertListEqual(["RowGroup", "Row"], [classInterface.Name for classInterface in classes])
		self.assertListEqual([
			("RowGroup", "_rows",   ["Row"]),
			("RowGroup", "Rows",    ["Row"]),
			("Row",      "_parent", ["RowGroup"]),
			("Row",      "Parent",  ["RowGroup"])
		], self._References(classes))
		self.assertTupleEqual((), reader.Problems)
		self.assertListEqual(["Table"], [file.parent.name for file in reader.SourceFiles])

	@testcase("Classes up to a distance")
	def Depth(self) -> None:
		"""
		The classes are read, which are referred to up to the given distance.

		Reads :class:`pyTooling.Table.Table` with an increasing distance, with and without inherited members.
		"""
		selection = MemberSelection(exclude=("Parent", "Root", "Column*", "*Alignment", "Kind"))
		for depth, inherited, names in (
			(0, True,  ["Table"]),
			(1, True,  ["Table", "RowGroup", "Row"]),
			(2, True,  ["Table", "RowGroup", "Row", "Cell"]),
			(9, True,  ["Table", "RowGroup", "Row", "Cell"]),
			(9, False, ["Table", "RowGroup", "Row"])
		):
			with self.subTest(depth=depth, inherited=inherited):
				classes = ClassGraphReader(selection, inherited).Read(("pyTooling.Table.Table", ), depth)

				self.assertListEqual(names, [classInterface.Name for classInterface in classes])

	@testcase("Excluded classes")
	def Excluded(self) -> None:
		"""
		An excluded class isn't added, neither are classes only it refers to. A named class is read in any case.

		Reads :class:`pyTooling.Table.RowGroup` and the classes up to a distance of 2.
		"""
		selection = MemberSelection(exclude=("Parent", "Root", "*Alignment"))
		for exclude, names in (
			(None,                                    ["RowGroup", "Row", "GroupKind", "Cell"]),
			(("GroupKind", ),                         ["RowGroup", "Row", "Cell"]),
			(("pyTooling.Table.GroupKind", "C?ll"),   ["RowGroup", "Row"]),
			(("Row", ),                               ["RowGroup", "GroupKind"]),
			(("Group", "Table.Cell"),                 ["RowGroup", "Row", "GroupKind", "Cell"]),
			(("pyTooling.Table.*", ),                 ["RowGroup"])
		):
			with self.subTest(exclude=exclude):
				classes = ClassGraphReader(selection, True).Read(("pyTooling.Table.RowGroup", ), 2, exclude)

				self.assertListEqual(names, [classInterface.Name for classInterface in classes])

	@testcase("Missing classes")
	def Problems(self) -> None:
		"""
		A type, which isn't found, is named, if it can be one of the classes, or if it leads to a further class.

		Reads a class with types and a base class, whose modules don't exist.
		"""
		with writePackage({"__init__.py": "", "Tables.py": dedent("""\
			from .Unknown import Lost, Row as Other, Root

			class Table(Root):
				a: Lost
				b: Nullable["Row"]
		"""), "Rows.py": "class Row:\n\tc: Table\n"}):
			base = "Base class 'Root' of class 'Table' isn't found. Its members are missing."
			lost = "Type 'Lost' of member 'a' of class 'Table' isn't found. It has no edge."
			row =  "Type 'Row' of member 'b' of class 'Table' isn't found. It has no edge."
			cell = "Type 'Table' of member 'c' of class 'Row' isn't found. It has no edge."
			null = "Type 'Nullable' of member 'b' of class 'Table' isn't found. It has no edge."
			for names, depth, exclude, inherited, problems in (
				(("Tables.Table", ),            0, None,                 False, ()),
				(("Tables.Table", ),            0, None,                 True,  (base, )),
				(("Tables.Table", "Rows.Row"),  0, None,                 False, (row, cell)),
				(("Tables.Table", ),            1, None,                 False, (lost, null, row)),
				(("Tables.Table", ),            1, ("Lost", "Nullable"), False, (row, ))
			):
				with self.subTest(names=names, depth=depth, exclude=exclude, inherited=inherited):
					reader = ClassGraphReader(None, inherited)
					_ =      reader.Read([f"classDiagramExample.{name}" for name in names], depth, exclude)

					self.assertTupleEqual(problems, reader.Problems)

	@testcase("Reading again")
	def Again(self) -> None:
		"""A reader returns the same classes again, and neither references nor base classes are doubled."""
		reader =  ClassGraphReader(None, True)
		classes = reader.Read(("pyTooling.Table.RowGroup", ), 1)

		self.assertTupleEqual(classes, reader.Read(("pyTooling.Table.RowGroup", ), 1))
		self.assertTupleEqual((classes[1], ), classes[0].Fields[0].References)
		self.assertListEqual(
			["BaseGroup", "Base", "KeyValuePairsMixin"], [ancestor.Name for ancestor in classes[0].Ancestors]
		)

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
			(lambda: FieldMember("a").AddReference(None),      ValueError, "Parameter 'referredClass' is None."),
			(lambda: PropertyMember("a").AddReference("b"),    TypeError,
			 "Parameter 'referredClass' is not of type 'ClassInterface'."),
			(lambda: ClassReader("pyTooling.URI.Host", 1),     TypeError,
			 "Parameter 'sources' is not of type 'ParsedSources'."),
			(lambda: ClassReader("pyTooling.URI.Host").FindTypes(None), ValueError, "Parameter 'typeName' is None."),
			(lambda: ClassReader("pyTooling.URI.Host").FindTypes(1), TypeError, "Parameter 'typeName' is not of type 'str'."),
			(lambda: ParsedSources().Read(None),               ValueError, "Parameter 'sourceFile' is None."),
			(lambda: ParsedSources().Read("a.py"),             TypeError,  "Parameter 'sourceFile' is not of type 'Path'."),
			(lambda: ClassGraphReader(1),                      TypeError,
			 "Parameter 'selection' is not of type 'MemberSelection'."),
			(lambda: ClassGraphReader(None, None),             ValueError, "Parameter 'inherited' is None."),
			(lambda: ClassGraphReader(None, 1),                TypeError,  "Parameter 'inherited' is not of type 'bool'."),
			(lambda: ClassGraphReader().Read(None),            ValueError, "Parameter 'dottedNames' is None."),
			(lambda: ClassGraphReader().Read("a"),             TypeError,
			 "Parameter 'dottedNames' is a string, not an iterable of names."),
			(lambda: ClassGraphReader().Read(1),               TypeError,  "Parameter 'dottedNames' is not iterable."),
			(lambda: ClassGraphReader().Read((), None),        ValueError, "Parameter 'depth' is None."),
			(lambda: ClassGraphReader().Read((), "1"),         TypeError,  "Parameter 'depth' is not of type 'int'."),
			(lambda: ClassGraphReader().Read((), -1),          ValueError, "Parameter 'depth' is negative."),
			(lambda: ClassGraphReader().Read((), 0, "a"),      TypeError,
			 "Parameter 'exclude' is a string, not an iterable of names."),
			(lambda: ClassGraphReader().Read((), 0, 1),        TypeError,  "Parameter 'exclude' is not iterable."),
			(lambda: createClassGraph(None),                   ValueError, "Parameter 'classes' is None."),
			(lambda: createClassGraph(1),                      TypeError,  "Parameter 'classes' is not iterable."),
			(lambda: createClassGraph((1, )),                  TypeError,
			 "Parameter 'classInterface' is not of type 'ClassInterface'."),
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

		self.assertIs(host, box.Type)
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


@testsuite("Links of a box")
class Links(Testcase):
	"""The areas of a drawn box, which can be links."""

	@staticmethod
	def _Classes() -> tuple[ClassInterface, ClassInterface]:
		"""
		Return a class and its base class with their names in a documentation.

		:returns: A 2-tuple consisting of:

		          * The derived class.
		          * The base class.
		"""
		base = ClassInterface("Base", dottedName="zoo.Base")
		base.AddTypeName("Food", ("shop.Food", ))
		base.AddMember(PropertyMember("Diet", "Food"))

		derived = ClassInterface("Cat", bases=("Base", "list[Base]"), dottedName="zoo.Cat")
		derived.AddTypeName("Base", ("zoo.Base", "Base"))
		derived.AddTypeName("os.Path", ("os.Path", ))
		derived.AddMember(FieldMember("_cats", "dict[Cat, Base2]"))
		derived.AddMember(MethodMember("Meow", (Variable("to", "Base", "Base()"), Variable("*")), "Optional[os.Path]"))
		derived.AddMember(MethodMember("Hide", (Variable("Cat", 'Literal["Cat"]'), ), "Food"))
		derived.AddAncestor(base)

		return derived, base

	@testcase("Areas")
	def Areas(self) -> None:
		"""
		Each name of a class, member, base class and type is an area, and the areas don't overlap.

		Draws a class at an offset, and compares the links with the texts. A monospaced character is 5.4 points wide, and
		a text starts 7.2 points right of the box.
		"""
		derived, _ = self._Classes()
		box =   ClassBox(derived, MemberSelection(fields=Visibility.Friend))
		links = list(box.IterateLinks(box.Draw(Offset2D(100, 200))))

		self.assertListEqual([
			("zoo.Cat", ),
			("zoo.Base", "Base"),
			("zoo.Base", "Base"),
			("zoo.Cat._cats", ),
			("zoo.Cat", ),
			("zoo.Cat.Meow", ),
			("zoo.Base", "Base"),
			("os.Path", ),
			("zoo.Cat.Hide", ),
			("zoo.Base", ),
			("zoo.Base.Diet", "zoo.Cat.Diet"),
			("shop.Food", )
		], [dottedNames for _, dottedNames in links])

		areas =  [area for area, _ in links]
		header = areas[0]
		self.assertTupleEqual((100, 200), (header.MinX, header.MinY))
		self.assertAlmostEqual(box.Size.Width, header.Width)
		self.assertAlmostEqual(2 * box.RowPosition(None), header.Height)

		# the second column is behind 'extends', the longest text of the first one, and a gap of two characters
		column = 107.2 + 7 * 5.4 + 2 * 5.4
		for index, position, length in (
			(1, 0,                              4),
			(2, len("list["),                   4),
			(4, len("dict["),                   3),
			(6, len("(to: "),                   4),
			(7, len("(to: Base = Base(), *) → Optional["), 7),
			(11, 0,                             4)
		):
			with self.subTest(index=index):
				self.assertAlmostEqual(column + position * 5.4, areas[index].MinX)
				self.assertAlmostEqual(length * 5.4, areas[index].Width)

		for index in (3, 5, 8, 10):
			with self.subTest(index=index):
				self.assertEqual(100, areas[index].MinX)
				self.assertAlmostEqual(column - 5.4, areas[index].MaxX)
				self.assertAlmostEqual(box.Style.RowHeight, areas[index].Height)

		for index, area in enumerate(areas):
			for other in areas[index + 1:]:
				self.assertTrue(
					area.MaxX <= other.MinX or other.MaxX <= area.MinX or area.MaxY <= other.MinY + 1e-9, f"{area} {other}"
				)

	@testcase("Nested parameters")
	def Parameters(self) -> None:
		"""The types of parameters in rows of their own are links, and the names of the parameters aren't."""
		derived, _ = self._Classes()
		box =   ClassBox(derived, MemberSelection(include=("Meow", ), methods=Visibility.Nothing), 10)
		links = [dottedNames for _, dottedNames in box.IterateLinks(box.Draw())]

		self.assertListEqual([("zoo.Cat.Meow", ), ("os.Path", ), ("zoo.Base", "Base")], links[3:6])

	@testcase("No names")
	def Names_None(self) -> None:
		"""A class without a name in a documentation has no links."""
		classInterface = ClassInterface("A", bases=("Base", ))
		classInterface.AddMember(Variable("NAME", "A"))
		classInterface.AddMember(MethodMember("Copy", returnType="A"))
		box =            ClassBox(classInterface)

		self.assertListEqual([], list(box.IterateLinks(box.Draw())))

	@testcase("Names of types")
	def TypeNames(self) -> None:
		"""A type is found through the imports of the module, and built-in types and module 'typing' are left out."""
		with writePackage({
			"__init__.py": "from ._rows import Row\n",
			"_rows.py":    "class Row: ...\nclass Table: ...\n",
			"Tables.py":   dedent("""\
				import pathlib
				from typing import Callable, Literal, Optional as Nullable, TypeVar
				from notInstalled.Lost import Lost
				from ....Outside import Outside
				from . import Row
				from ._rows import Table
				T =    TypeVar("T")
				_Row = Row
				class Table(Table):
					class Part: ...
			""")
		}):
			reader = ClassReader("classDiagramExample.Tables.Table")

			for typeName, expected in (
				("Nullable[Row]",              {"Row": ("classDiagramExample._rows.Row", "classDiagramExample.Row")}),
				("Callable[['Row'], int]",     {"Row": ("classDiagramExample._rows.Row", "classDiagramExample.Row")}),
				("Table",                      {"Table": ("classDiagramExample._rows.Table", )}),
				("dict[str, pathlib.Path]",    {"pathlib.Path": ("pathlib.Path", )}),
				("list[Lost] | Part",          {
					"Lost": ("notInstalled.Lost.Lost", ), "Part": ("classDiagramExample.Tables.Table.Part", )
				}),
				("T",                          {"T": ("classDiagramExample.Tables.T", )}),
				("_Row",                       {
					"_Row": ("classDiagramExample.Tables._Row", "classDiagramExample._rows.Row")
				}),
				("Literal['Row']",             {}),
				("Outside | Unknown",          {}),
				("*Row",                       {})
			):
				with self.subTest(typeName=typeName):
					self.assertDictEqual(expected, reader.FindTypeNames(typeName))

	@testcase("Names of a class")
	def ClassNames(self) -> None:
		"""The reader of several classes finds the names of the selected members' types, if it's asked to."""
		name = "classDiagramExample.Rows.Row"
		base = {"Base": ("classDiagramExample.Rows.Base", )}
		cell = {"Cell": ("classDiagramExample.Rows.Cell", )}
		with writePackage({
			"__init__.py": "",
			"Rows.py":     dedent("""\
				class Base: ...
				class Cell: ...
				class Row(Base):
					def Find(self, cell: Cell) -> bool: ...
			""")
		}):
			for typeNames, selection, expected in (
				(False, None,                                        {}),
				(True,  None,                                        base | cell),
				(True,  MemberSelection(methods=Visibility.Nothing), base)
			):
				with self.subTest(typeNames=typeNames, selection=selection):
					row, = ClassGraphReader(selection, typeNames=typeNames).Read((name, ))
					self.assertEqual(name, row.DottedName)
					self.assertDictEqual(expected, row.TypeNames)

	@testcase("Wrong parameters")
	def Parameters_Wrong(self) -> None:
		"""Wrong names are rejected."""
		classInterface = ClassInterface("A")
		for name, dottedNames, exceptionType, message in (
			(None, ("a", ), ValueError, "Parameter 'name' is None."),
			(1,    ("a", ), TypeError,  "Parameter 'name' is not of type 'str'."),
			("",   ("a", ), ValueError, "Parameter 'name' is empty."),
			("A",  None,    ValueError, "Parameter 'dottedNames' is None."),
			("A",  "a",     TypeError,  "Parameter 'dottedNames' is a string, not an iterable of names."),
			("A",  1,       TypeError,  "Parameter 'dottedNames' is not iterable."),
			("A",  (1, ),   TypeError,  "An element of parameter 'dottedNames' is not of type 'str'.")
		):
			with self.subTest(name=name, dottedNames=dottedNames):
				with self.assertRaises(exceptionType) as context:
					classInterface.AddTypeName(name, dottedNames)

				self.assertEqual(message, str(context.exception))

		with self.assertRaises(TypeError) as context:
			_ = ClassInterface("A", dottedName=1)

		self.assertEqual("Parameter 'dottedName' is not of type 'str'.", str(context.exception))

		reader = ClassReader("pyTooling.URI.Host")
		for typeName, exceptionType, message in (
			(None, ValueError, "Parameter 'typeName' is None."),
			(1,    TypeError,  "Parameter 'typeName' is not of type 'str'.")
		):
			with self.subTest(typeName=typeName):
				with self.assertRaises(exceptionType) as context:
					_ = reader.FindTypeNames(typeName)

				self.assertEqual(message, str(context.exception))

		for typeNames, exceptionType, message in (
			(None, ValueError, "Parameter 'typeNames' is None."),
			(1,    TypeError,  "Parameter 'typeNames' is not of type 'bool'.")
		):
			with self.subTest(typeNames=typeNames):
				with self.assertRaises(exceptionType) as context:
					_ = ClassGraphReader(typeNames=typeNames)

				self.assertEqual(message, str(context.exception))


@testsuite("Graph of classes")
class Graphs(Testcase):
	"""The graph of several classes, filled without reading Python code."""

	@staticmethod
	def _Classes() -> tuple[ClassInterface, ClassInterface]:
		"""
		Return two records: a node with a color and a link to the next node, and the color.

		:returns: A 2-tuple consisting of:

		          * The record of the node.
		          * The record of the color.
		"""
		node =  ClassInterface("node")
		color = ClassInterface("color")
		link =  FieldMember("following", "node_pointer")
		paint = FieldMember("colors", "color_vector(0 to 3)")
		link.AddReference(node)
		paint.AddReference(color)
		paint.AddReference(color)
		node.AddMember(link)
		node.AddMember(paint)
		color.AddMember(FieldMember("red", "natural"))

		return node, color

	@testcase("Vertices and edges")
	def Graph(self) -> None:
		"""A shown field has an edge to the class it refers to; a reference to its own class has none."""
		node, color = self._Classes()
		graph =       createClassGraph((node, color, node), MemberSelection(fields=Visibility.Public))

		self.assertTupleEqual((color, ), node.Fields[1].References)
		self.assertListEqual([node, color], [vertex.ID for vertex in graph.IterateVertices()])
		self.assertListEqual(
			[(node, 1, color)], [(edge.Source.ID, edge.Value, edge.Destination.ID) for edge in graph.IterateEdges()]
		)
		box = graph.GetVertexByID(node).Value
		self.assertListEqual([(node, ), (color, )], [row.Types for row in box.References])
		self.assertListEqual(["following", "colors"], [row.Cells[0].Text for row in box.References])

	@testcase("Hidden members")
	def Hidden(self) -> None:
		"""A member, which isn't shown, has no edge."""
		self.assertEqual(0, createClassGraph(self._Classes()).EdgeCount)

	@testcase("Field and property")
	def FieldAndProperty(self) -> None:
		"""If a field and its property are shown, a reference of both starts at the field, also if it's inherited."""
		base =  ClassInterface("Base")
		table = ClassInterface("Table")
		row =   ClassInterface("Row")
		cell =  ClassInterface("Cell")
		for owner, member, references in (
			(base,  FieldMember("_header_cell", "Cell"),           (cell, )),
			(table, FieldMember("_rows", "list[Row]"),             (row, )),
			(table, FieldMember("_parent", "Table"),               (table, )),
			(table, PropertyMember("Rows", "tuple[Row, Cell]"),    (row, cell)),
			(table, PropertyMember("LastRow", "Row"),              (row, )),
			(table, PropertyMember("Parent", "Table"),             (table, )),
			(table, PropertyMember("HeaderCell", "Cell"),          (cell, ))
		):
			for reference in references:
				member.AddReference(reference)

			owner.AddMember(member)

		table.AddAncestor(base)
		for fields, expected in (
			(Visibility.Friend, [
				("_rows", (row, )), ("_parent", (table, )), ("Rows", (cell, )), ("LastRow", (row, )), ("_header_cell", (cell, ))
			]),
			(Visibility.Nothing, [
				("Rows", (row, cell)), ("LastRow", (row, )), ("Parent", (table, )), ("HeaderCell", (cell, ))
			])
		):
			with self.subTest(fields=fields):
				box = ClassBox(table, MemberSelection(fields=fields))
				self.assertListEqual(expected, [(reference.Cells[0].Text, reference.Types) for reference in box.References])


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
		self.assertIn('data-save="Diagram of class Host"', html)

		self._Texts("   :no-save-button:\n")
		self.assertNotIn("data-save", self._html("index"))

	def _Build(self, directive: str) -> list[str]:
		"""
		Build a page with a directive, and return the texts of its drawing.

		:param directive: The directive with its options and content.
		:returns:         The texts.
		"""
		self._build(f"Index\n#####\n\n{directive}")

		return findall(r"<text[^>]*>([^<]*)</text>", self._html("index"))

	@testcase("Several classes")
	def Several(self) -> None:
		"""
		The classes are named by the argument, the content, or both, and the page depends on the source files.

		Builds a page per way to name two classes, and compares the names of the drawn classes.
		"""
		for directive in (
			".. class-diagram::\n\n   pyTooling.Table.RowGroup\n   pyTooling.Table.Row\n",
			".. class-diagram::\n   :module: pyTooling.Table\n\n   RowGroup\n\n   Row\n",
			".. class-diagram:: RowGroup\n   :module: pyTooling.Table\n\n   Row\n",
			".. class-diagram:: Table.RowGroup\n   :module: pyTooling\n   :direction: left-to-right\n\n   Table.Row\n"
		):
			with self.subTest(directive=directive):
				texts = self._Build(directive)

				self.assertListEqual([], self._warningLines())
				self.assertIn("RowGroup", texts)
				self.assertIn("BaseWithCells", texts)
				self.assertEqual(2, texts.count("«class»"))
				self.assertIn("Diagram of classes RowGroup, Row", self._html("index"))

	@testcase("Direction")
	def Direction(self) -> None:
		"""The classes are below each other by default, and beside each other by option or configuration."""
		def size() -> tuple[float, float]:
			"""
			Nested function reading the size of the drawing.

			:returns: A 2-tuple consisting of:

			          * The width.
			          * The height.
			"""
			sizes = findall(r'<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"', self._html("index"))
			return tuple(float(value) for value in sizes[0])

		directive = ".. class-diagram::\n   :module: pyTooling.Table\n{0}\n   RowGroup\n   Row\n"
		self._Build(directive.format(""))
		width, height = size()
		self._Build(directive.format("   :direction: left-to-right\n"))
		wide, low =     size()

		self.assertGreater(wide, width)
		self.assertLess(low, height)

		self._build(
			f"Index\n#####\n\n{directive.format('')}", pyTooling_ClassDiagram={"direction": "left-to-right"}
		)
		self.assertTupleEqual((wide, low), size())

	@testcase("Depth")
	def Depth(self) -> None:
		"""Further classes are added up to a distance."""
		options = "   :exclude-members: Parent, Root, *Alignment\n   :depth:"
		self.assertEqual(2, self._Build(f".. class-diagram:: pyTooling.Table.RowGroup\n{options} 1\n").count("«class»"))
		self.assertEqual(1, self._Build(f".. class-diagram:: pyTooling.Table.RowGroup\n{options} 0\n").count("«class»"))

		options += " 1\n   :exclude: Row\n"
		self.assertEqual(1, self._Build(f".. class-diagram:: pyTooling.Table.RowGroup\n{options}").count("«class»"))

	@testcase("No class")
	def Several_None(self) -> None:
		"""A directive naming no class is an error at its line."""
		self._build("Index\n#####\n\n.. class-diagram::\n   :depth: 1\n")

		self.assertIn("index.rst:4: ERROR: class-diagram: No class is named.", self._warnings.getvalue())

	@testcase("Missing type")
	def Problems(self) -> None:
		"""
		A type, which can't be followed, is a warning at the directive's line, and the source files are dependencies.

		Draws a class of a package, one of whose modules doesn't exist.
		"""
		with writePackage({
			"__init__.py": "from .Rows import Row\n",
			"Tables.py":   "from . import Row\nfrom .Lost import Lost\nclass Table:\n\trow: Row\n\tlost: Lost\n",
			"Rows.py":     "class Row: ...\n"
		}):
			app = self._build(
				"Index\n#####\n\n.. class-diagram:: classDiagramExample.Tables.Table\n   :fields:\n   :depth: 1\n"
			)

			self.assertIn(
				"index.rst:4: WARNING: class-diagram: Type 'Lost' of member 'lost' of class 'Table' isn't found. It has "
				"no edge.",
				self._warnings.getvalue()
			)
			dependencies = {name for file in app.env.dependencies["index"] if (name := Path(file).name).endswith(".py")}
			self.assertSetEqual({"__init__.py", "Tables.py", "Rows.py"}, dependencies)

	@testcase("Defaults in the configuration")
	def Configuration(self) -> None:
		"""The configuration sets the defaults of the options, and an option of the directive has priority."""
		defaults = {"fields": "friend", "methods": "none"}
		texts =    self._Texts(defaults=defaults)
		self.assertIn("_hostname", texts)
		self.assertNotIn("Copy", texts)

		texts = self._Texts("   :methods: public\n   :exclude-members: Unicode*\n", defaults)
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

	def _Links(self, options: str = "", **config: Any) -> list[tuple[str, str]]:
		"""
		Build a page with a class and the description of some members, and return the links of the drawing.

		The base class is described on another page.

		:param options: Optional, the option lines of the directive.
		:param config:  Configuration values.
		:returns:       A list of 2-tuples consisting of:

		                * The target of the link.
		                * The attribute ``tabindex``, or an empty string.
		"""
		with writePackage({
			"__init__.py": "",
			"Animals.py":  "class Animal:\n\tage: int\n\tname: str\n",
			"Cats.py":     dedent("""\
				from .Animals import Animal
				class Cat(Animal):
					friend: Animal
					secret: int
					def Meow(self, to: "Cat") -> None: ...
			""")
		}):
			self._build(
				"Index\n#####\n\n.. class-diagram:: classDiagramExample.Cats.Cat\n   :fields:\n   :inherited:\n"
				f"{options}\n"
				".. py:class:: classDiagramExample.Cats.Cat\n\n"
				"   .. py:method:: Meow(to)\n\n   .. py:attribute:: friend\n\n   .. py:attribute:: name\n",
				documents={"Animals": (
					"Animals\n#######\n\n"
					".. py:class:: classDiagramExample.Animals.Animal\n\n   .. py:attribute:: age\n"
				)},
				**config
			)

		return findall(r'<a class="pytooling-drawing-link" href="([^"]*)"(?: tabindex="(-1)")?>', self._html("index"))

	@testcase("Links")
	def Links(self) -> None:
		"""
		The texts are links to the descriptions on the same page and on another one.

		Builds a page, in which field 'secret' isn't described, and the inherited field 'name' is described in the derived
		class. ``nitpicky`` is set, and there is no warning.
		"""
		cats =   "#classDiagramExample.Cats.Cat"
		animal = "Animals.html#classDiagramExample.Animals.Animal"
		expected = [
			(cats,                 ""),
			(animal,               "-1"),
			(f"{cats}.friend",     "-1"),
			(animal,               "-1"),
			(f"{cats}.Meow",       "-1"),
			(cats,                 "-1"),
			(animal,               "-1"),
			(f"{animal}.age",      "-1"),
			(f"{cats}.name",       "-1")
		]

		self.assertListEqual(expected, self._Links(nitpicky=True))
		self.assertListEqual([], self._warningLines())

	@testcase("No links")
	def Links_None(self) -> None:
		"""The option and the configuration leave the links out, and the option has priority."""
		defaults = {"links": "no"}
		self.assertListEqual([], self._Links("   :links: no\n"))
		self.assertListEqual([], self._Links(pyTooling_ClassDiagram=defaults))
		self.assertEqual(9, len(self._Links("   :links:\n", pyTooling_ClassDiagram=defaults)))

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
