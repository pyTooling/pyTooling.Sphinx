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
Unit tests for the box of :mod:`pyTooling.Sphinx.CondensedClass`: the model of a class, its box, and the directive.
"""
from ast                             import parse
from re                              import findall
from textwrap                        import dedent
from typing                          import Iterable

from pyTooling.Testing               import Testcase, testsuite, testcase

from pyTooling.Sphinx.ClassDrawing   import ClassBox
from pyTooling.Sphinx.ClassModel     import BaseMember, ClassInterface, ClassKind, MethodKind, MethodMember, \
                                            PropertyMember, Variable
from pyTooling.Sphinx.CondensedClass import CondensedClass, MemberKind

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


def readClass(source: str, kinds: MemberKind = MemberKind.All, excluded: Iterable[str] = ()) -> ClassInterface:
	"""
	Read the first class of a source text.

	:param source:   The source text.
	:param kinds:    Optional, the kinds of member to read. Default: ``MemberKind.All``.
	:param excluded: Optional, names not to read. Default: no names.
	:returns:        The interface of the class.
	"""
	directive =  object.__new__(CondensedClass)
	definition = next(statement for statement in parse(source).body if hasattr(statement, "bases"))

	return directive._ReadInterface(definition, kinds, frozenset(excluded), source)


@testsuite("Model of a class")
class Model(Testcase):
	"""The interface of a class, and how it's read from the source."""

	@testcase("Members")
	def Members(self) -> None:
		"""
		Each kind of public member is read as it's written.

		Reads a class with each kind of member, and checks the class, its variables, properties and methods.
		"""
		host = readClass(SOURCE)

		self.assertEqual("Host", host.Name)
		self.assertIs(ClassKind.Class, host.Kind)
		self.assertTrue(host.IsAbstract)
		self.assertTupleEqual(("RootMixin", "Generic[T]"), host.Bases)
		self.assertListEqual(
			[("SCHEME", "dict[str, int]", '{"a": 1}'), ("PORT", None, "80")],
			[(variable.Name, variable.TypeName, variable.Value) for variable in host.Variables]
		)
		self.assertListEqual(
			[("Name", "str", True), ("Port", "int", False)],
			[(member.Name, member.TypeName, member.IsReadOnly) for member in host.Properties]
		)
		self.assertListEqual(
			[
				("__init__", "None", MethodKind.Instance, False),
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
				["text: str"],
				["text: str", "*parts: str"],
				[]
			],
			[[str(parameter) for parameter in method.Parameters] for method in host.Methods]
		)

	@testcase("Selected members")
	def Selected(self) -> None:
		"""Only the selected kinds of member are read, and no excluded one."""
		host = readClass(SOURCE, MemberKind.Methods | MemberKind.Properties, ("Open", "Name"))

		self.assertTupleEqual((), host.Variables)
		self.assertListEqual(["Port"], [member.Name for member in host.Properties])
		self.assertListEqual(["Parse", "Escape"], [method.Name for method in host.Methods])

	@testcase("Kinds of classes")
	def Kinds(self) -> None:
		"""A class is a mixin, an enumeration or an exception by its keyword, its name and its base classes."""
		for source, kind, isAbstract in (
			("class A: ...",                                ClassKind.Class,       False),
			("@abstractclass\nclass A: ...",                ClassKind.Class,       True),
			("class A(B, mixin=True): ...",                 ClassKind.Mixin,       False),
			("class A(B, mixin=False): ...",                ClassKind.Class,       False),
			("class NameMixin: ...",                        ClassKind.Mixin,       False),
			("class A(Enum): ...",                          ClassKind.Enumeration, False),
			("class A(enum.IntFlag): ...",                  ClassKind.Enumeration, False),
			("class A(ToolingException, KeyError): ...",    ClassKind.Exception,   False),
			("class A(CriticalWarning): ...",               ClassKind.Exception,   False)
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
			 "Parameter 'member' is not of type 'Variable', 'PropertyMember' or 'MethodMember'."),
			(lambda: ClassBox(None),                           ValueError, "Parameter 'classInterface' is None."),
			(lambda: ClassBox(1),                              TypeError,
			 "Parameter 'classInterface' is not of type 'ClassInterface'."),
			(lambda: ClassBox(ClassInterface("a"), None),      ValueError, "Parameter 'width' is None."),
			(lambda: ClassBox(ClassInterface("a"), "1"),       TypeError,  "Parameter 'width' is not of type 'int'."),
			(lambda: ClassBox(ClassInterface("a"), 0),         ValueError, "Parameter 'width' isn't positive.")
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
		host = readClass(SOURCE)
		box =  ClassBox(host, 30)

		self.assertIs(host, box.Class)
		self.assertEqual("Host", box.Name)
		self.assertEqual("«abstract class»", box.Kind)
		self.assertListEqual([
			("extends", "RootMixin"),
			("",        "Generic[T]"),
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


@testsuite("Class in a document")
class Rendering(Project):
	"""What the 'condensed-class' directive puts into a built page."""

	@staticmethod
	def _document(options: str = "") -> str:
		"""
		Return a document with a 'condensed-class' directive.

		:param options: Optional, the option lines, each ending in a line break.
		:returns:       The document.
		"""
		return f"Index\n#####\n\n.. condensed-class:: pyTooling.URI.Host\n{options}"

	@testcase("Code")
	def Code(self) -> None:
		"""Without option ':style:', the class is a code block."""
		self._build(self._document())

		self.assertListEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn('<div class="highlight-Python', html)
		self.assertNotIn("<svg", html)

	@testcase("Drawing")
	def Drawing(self) -> None:
		"""
		With ':style: box', the class is a drawing in an automatic zoom box, and in a figure, if it has a caption.

		Builds the page with and without a caption, and checks the texts of the drawing.
		"""
		self._build(self._document("   :style: box\n"))

		self.assertListEqual([], self._warningLines())
		html =  self._html("index")
		texts = findall(r"<text[^>]*>([^<]*)</text>", html)
		for text in ("Host", "«class»", "RootMixin", "properties", "Hostname", "read-only", "methods", "Copy"):
			with self.subTest(text=text):
				self.assertIn(text, texts)

		self.assertIn('data-automatic=""', html)
		self.assertNotIn("<figure", html)

		self._build(self._document("   :style: box\n   :caption: A host.\n   :no-zoom-box:\n"))

		self.assertListEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn("<figure", html)
		self.assertNotIn('class="pytooling-zoom', html)

	@testcase("Text")
	def Text(self) -> None:
		"""Other formats than HTML and LaTeX write the box as code."""
		self._build(self._document("   :style: box\n"), "text")

		self.assertIn(
			"class Host(RootMixin):", (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		)
