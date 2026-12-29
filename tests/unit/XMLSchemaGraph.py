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
Unit tests for :class:`~pyTooling.Sphinx.XMLSchemaGraph.XMLSchemaReader`, reading an XML schema into the model of a
schema graph.
"""
from pathlib                         import Path
from tempfile                        import TemporaryDirectory
from textwrap                        import dedent
from typing                          import Iterable, Iterator

from pyTooling                       import Resources
from pyTooling.Common                import getResourceFile
from pyTooling.Sphinx.SchemaDrawing  import SchemaBox, SchemaRow, SimpleTypes
from pyTooling.Sphinx.SchemaModel    import DerivationKind, Schema, SchemaType, TypeKind
from pyTooling.Sphinx.XMLSchemaGraph import XMLSchemaGraph, XMLSchemaReader
from pyTooling.Testing               import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class SchemaTestcase(Testcase):
	"""Base-class comparing the rows of a type."""

	_schema: Schema  #: The schema, shared by the testcases.

	def _Type(self, identifier: str) -> SchemaType:
		"""
		Return a type of the schema.

		:param identifier: The type's ID.
		:returns:          The type.
		"""
		return {schemaType.ID: schemaType for schemaType in self._schema.Types}[identifier]

	def _AssertRows(self, identifier: str, *rows: tuple[int, str, str, str]) -> None:
		"""
		Compare the rows of a type's box.

		:param identifier: The type's ID.
		:param rows:       Per row its indentation, name, type and occurrence.
		"""
		def iterate(rows: Iterable[SchemaRow], indent: int) -> Iterator[tuple[int, str, str, str]]:
			"""
			Nested function for recursion.

			:param rows:   The rows.
			:param indent: Number of rows they are nested in.
			:returns:      An iterator of the nesting depth and the texts.
			"""
			for row in rows:
				yield indent, row.Name, row.TypeName, row.Occurrence
				yield from iterate(row.Rows, indent + 1)

		(compartment, ) = SchemaBox(self._Type(identifier)).Compartments
		self.assertListEqual(list(rows), list(iterate(compartment.Rows, 0)))


@testsuite("Shipped XML schema")
class TestReport(SchemaTestcase):
	"""The XML schema pyTooling ships, which the documentation draws."""

	@classmethod
	def setUpClass(cls) -> None:
		"""Read the schema once for all testcases of this class."""
		cls._schema = XMLSchemaGraph._ReadSchema(getResourceFile(Resources, "TestReport-v0.1.xsd"))

	@testcase("Types")
	def Types(self) -> None:
		"""
		The global element and every global type are types of the model.

		Checks their IDs and kinds.
		"""
		self.assertDictEqual({
			"<TestReport>":     TypeKind.Element,
			"preservingstring": TypeKind.SimpleType,
			"status":           TypeKind.Enumeration,
			"testcase":         TypeKind.ComplexType,
			"testsuite":        TypeKind.ComplexType,
			"testreport":       TypeKind.ComplexType,
		}, {schemaType.ID: schemaType.Kind for schemaType in self._schema.Types})

	@testcase("Documentation")
	def Documentation(self) -> None:
		"""
		A type's documentation is one paragraph.

		Checks the documentation of the global element, of 'status', and of 'testcase', which has none.
		"""
		self.assertEqual("The results of one test session.", self._Type("<TestReport>").Documentation)
		self.assertEqual("The outcome of a testcase.", self._Type("status").Documentation)
		self.assertEqual("", self._Type("testcase").Documentation)

	@testcase("Global element")
	def Element(self) -> None:
		"""
		A global element with a named type has a row referring to it.

		Checks the row of 'TestReport'.
		"""
		self._AssertRows("<TestReport>", (0, "testreport", "", ""))

	@testcase("Attributes, group and elements")
	def ComplexType(self) -> None:
		"""
		A complex type has a row per attribute and element, the elements of a named group below the group's row.

		Checks the rows of 'testsuite', which contains itself, and the types its last rows refer to.
		"""
		self._AssertRows(
			"testsuite",
			(0, "@name",          "xsd:string",             "required"),
			(0, "@tests",         "xsd:nonNegativeInteger", "optional"),
			(0, "@duration",      "xsd:float",              "optional"),
			(0, "sequence names", "",                       ""),
			(1, "Title",          "xsd:string",             "optional"),
			(1, "Summary",        "xsd:string",             "optional"),
			(1, "Description",    "preservingstring",       "optional"),
			(0, "Testsuite",      "testsuite",              "0..*"),
			(0, "Testcase",       "testcase",               "0..*")
		)
		self.assertListEqual(
			[self._Type("testsuite"), self._Type("testcase")],
			[row.Type for row in SchemaBox(self._Type("testsuite")).IterateRows()][-2:]
		)

	@testcase("Enumeration")
	def Enumeration(self) -> None:
		"""
		An enumeration has a row per value below its base type.

		Checks the rows of 'status'.
		"""
		self._AssertRows(
			"status",
			(0, "restricts",          "xsd:string", ""),
			(0, "passed",             "",           ""),
			(0, "failed",             "",           ""),
			(0, "errored",            "",           ""),
			(0, "skipped",            "",           ""),
			(0, "expectedToFail",     "",           ""),
			(0, "unexpectedlyPassed", "",           "")
		)


@testsuite("XML schema details")
class Details(SchemaTestcase):
	"""The parts of an XML schema that the shipped schema doesn't exercise."""

	_SOURCE = dedent("""\
		<?xml version="1.0" encoding="UTF-8"?>
		<xs:schema
			xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns="urn:a" targetNamespace="urn:a" elementFormDefault="qualified">
			<xs:simpleType name="color">
				<xs:restriction base="xs:string"><xs:pattern value="#[0-9A-F]{6}"/><xs:maxLength value="7"/></xs:restriction>
			</xs:simpleType>
			<xs:simpleType name="colors"><xs:list itemType="color"/></xs:simpleType>
			<xs:simpleType name="someColors">
				<xs:restriction base="colors"><xs:maxLength value="3"/></xs:restriction>
			</xs:simpleType>
			<xs:simpleType name="either"><xs:union memberTypes="color xs:integer"/></xs:simpleType>
			<xs:complexType name="shape" abstract="true">
				<xs:sequence><xs:element name="Label" type="xs:string" minOccurs="0"/></xs:sequence>
				<xs:attribute name="fill" type="color" default="#FFFFFF"/>
				<xs:attribute name="unit" type="xs:string" fixed="mm"/>
				<xs:anyAttribute namespace="##other"/>
			</xs:complexType>
			<xs:complexType name="circle">
				<xs:complexContent><xs:extension base="shape">
					<xs:choice maxOccurs="unbounded">
						<xs:element name="Radius" type="price"/>
						<xs:any namespace="##other"/>
					</xs:choice>
					<xs:attribute name="line">
						<xs:simpleType>
							<xs:restriction base="xs:string"><xs:enumeration value="solid"/></xs:restriction>
						</xs:simpleType>
					</xs:attribute>
				</xs:extension></xs:complexContent>
			</xs:complexType>
			<xs:complexType name="plain">
				<xs:complexContent><xs:restriction base="shape">
					<xs:sequence/><xs:attribute name="fill" use="prohibited"/>
				</xs:restriction></xs:complexContent>
			</xs:complexType>
			<xs:complexType name="same"><xs:complexContent><xs:extension base="circle"/></xs:complexContent></xs:complexType>
			<xs:complexType name="price">
				<xs:simpleContent>
					<xs:extension base="xs:decimal"><xs:attribute name="currency" type="xs:string"/></xs:extension>
				</xs:simpleContent>
			</xs:complexType>
			<xs:element name="Drawing">
				<xs:complexType mixed="true">
					<xs:sequence>
						<xs:element ref="Drawing" minOccurs="0"/>
						<xs:element name="Any"/>
						<xs:element name="Page" maxOccurs="2">
							<xs:complexType><xs:attribute name="size" type="either"/></xs:complexType>
						</xs:element>
					</xs:sequence>
				</xs:complexType>
			</xs:element>
			<xs:element name="Count" type="xs:integer"/>
		</xs:schema>
		""")  #: The schema.

	@classmethod
	def setUpClass(cls) -> None:
		"""Write the schema into a temporary directory, and read it once for all testcases of this class."""
		with TemporaryDirectory() as directory:
			schemaFile = Path(directory) / "Details.xsd"
			schemaFile.write_text(cls._SOURCE, encoding="utf-8")
			cls._schema = XMLSchemaReader(schemaFile).Read()

	@testcase("Reference and anonymous type")
	def Element(self) -> None:
		"""
		A reference refers to the global element, and an anonymous type is named by the element using it.

		Checks the rows of 'Drawing' and of the type of its element 'Page', and the row of an element of builtin type.
		"""
		self._AssertRows(
			"<Drawing>",
			(0, "text()",  "mixed",       ""),
			(0, "Drawing", "Drawing",     "optional"),
			(0, "Any",     "xsd:anyType", "required"),
			(0, "Page",    "complexType", "1..2")
		)
		self._AssertRows("<Drawing>/Page", (0, "@size", "either", "optional"))
		self._AssertRows("<Count>", (0, "xsd:integer", "", ""))

	@testcase("Default, fixed value and wildcard")
	def Attributes(self) -> None:
		"""
		An attribute's default or fixed value follows its type, and any attribute is a wildcard.

		Checks the rows and the kind of the abstract type 'shape'.
		"""
		self._AssertRows(
			"shape",
			(0, "@fill", "color = #FFFFFF",         "optional"),
			(0, "@unit", "xsd:string = mm (fixed)", "optional"),
			(0, "@*",    "##other",                 "0..*"),
			(0, "Label", "xsd:string",              "optional")
		)
		self.assertEqual("«abstract complexType»", SchemaBox(self._Type("shape")).Kind)

	@testcase("Extended and restricted type")
	def Derivation(self) -> None:
		"""
		An extending type has only the members it adds, a restricting type all of its members.
		An alternative of a choice isn't required.

		Checks the rows of 'circle', 'same', which adds nothing, 'plain', and the text of 'price'.
		"""
		self._AssertRows(
			"circle",
			(0, "extends", "shape",       ""),
			(0, "@line",   "enumeration", "optional"),
			(0, "choice",  "",            "1..*"),
			(1, "Radius",  "price",       ""),
			(1, "*",       "##other",     "")
		)
		self._AssertRows("same", (0, "extends", "circle", ""))
		self._AssertRows("plain", (0, "restricts", "shape", ""), (0, "@unit", "xsd:string = mm (fixed)", "optional"))
		self._AssertRows("price", (0, "@currency", "xsd:string", "optional"), (0, "text()", "xsd:decimal", ""))
		self.assertIs(DerivationKind.Extension, self._Type("circle").Derivation)
		self.assertIs(self._Type("shape"), self._Type("circle").BaseType)

	@testcase("Simple types")
	def SimpleTypes(self) -> None:
		"""
		A simple type has a row per restriction, a list one for its items, and a union one per type.

		Checks the rows of 'color', 'colors', 'someColors' and 'either', and the anonymous enumeration of 'circle'.
		"""
		self._AssertRows(
			"color",
			(0, "restricts", "xsd:string",   ""),
			(0, "pattern",   "#[0-9A-F]{6}", ""),
			(0, "maxLength", "7",            "")
		)
		self._AssertRows("colors", (0, "color", "", "0..*"))
		self._AssertRows(
			"someColors",
			(0, "restricts", "colors", ""),
			(0, "maxLength", "3",      "")
		)
		self._AssertRows("either", (0, "union", "", ""), (1, "color", "", ""), (1, "xsd:integer", "", ""))
		self._AssertRows("circle/line", (0, "restricts", "xsd:string", ""), (0, "solid", "", ""))

	@testcase("Namespaces of a wildcard")
	def Wildcard(self) -> None:
		"""
		The namespaces of a wildcard are written as in the schema, several ones sorted.

		Reads a wildcard element per value of attribute 'namespace', and checks the type text of its row; then does the same
		in a schema without namespace.
		"""
		for targetNamespace, values in (
			(' targetNamespace="urn:t"', (
				(None,                              ""),
				("##any",                           ""),
				("##other",                         "##other"),
				("##local",                         "##local"),
				("##targetNamespace",               "##targetNamespace"),
				("urn:t",                           "##targetNamespace"),
				("urn:b urn:a",                     "urn:a urn:b"),
				("urn:b ##local ##targetNamespace", "##local ##targetNamespace urn:b")
			)),
			("", (
				("##local",       "##local"),
				("urn:c ##local", "##local urn:c")
			))
		):
			types = []
			for index, (value, _) in enumerate(values):
				attribute = "" if value is None else f' namespace="{value}"'
				types.append(
					f'<xs:complexType name="t{index}"><xs:sequence><xs:any{attribute}/></xs:sequence></xs:complexType>'
				)

			start =  f'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"{targetNamespace}>'
			source = f"{start}{''.join(types)}</xs:schema>"
			with TemporaryDirectory() as directory:
				schemaFile = Path(directory) / "Wildcards.xsd"
				schemaFile.write_text(source, encoding="utf-8")
				schema = XMLSchemaReader(schemaFile).Read()

			for schemaType, (value, text) in zip(schema.Types, values):
				with self.subTest(targetNamespace=targetNamespace, value=value):
					(row, ) = SchemaBox(schemaType).IterateRows()
					self.assertTupleEqual(("*", text, "required"), (row.Name, row.TypeName, row.Occurrence))

	@testcase("Parameter checks")
	def Parameters(self) -> None:
		"""
		A missing or wrong path is rejected.

		Creates readers with wrong parameters, and checks the exceptions and messages.
		"""
		for schemaFile, exceptionType, message in (
			(None,    ValueError, "Parameter 'schemaFile' is None."),
			("a.xsd", TypeError,  "Parameter 'schemaFile' is not of type 'Path'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					XMLSchemaReader(schemaFile)
				self.assertEqual(message, str(context.exception))

	_LIBRARY = dedent("""\
		<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:l="urn:l" xmlns:o="urn:o" targetNamespace="urn:l">
			<xs:element name="Item" type="l:Medium" abstract="true"/>
			<xs:element name="Book" type="l:Medium" substitutionGroup="l:Item"/>
			<xs:element name="Root">
				<xs:complexType><xs:sequence>
					<xs:element ref="l:Item" maxOccurs="unbounded"/>
					<xs:element name="Named" type="l:Medium">
						<xs:unique name="U"><xs:selector xpath=".|./l:a|.//l:b|*"/><xs:field xpath="@a"/></xs:unique>
					</xs:element>
					<xs:element name="Anonymous">
						<xs:complexType><xs:attribute name="a" type="xs:string"/></xs:complexType>
						<xs:unique name="V"><xs:selector xpath="."/><xs:field xpath="@a"/></xs:unique>
					</xs:element>
				</xs:sequence></xs:complexType>
				<xs:key name="K"><xs:selector xpath="l:Item"/><xs:field xpath="@a"/><xs:field xpath="l:b/@o:c"/></xs:key>
				<xs:keyref name="R" refer="l:K"><xs:selector xpath="*"/><xs:field xpath="@d"/><xs:field xpath="@e"/></xs:keyref>
			</xs:element>
			<xs:complexType name="Medium"><xs:attribute name="a" type="xs:string"/></xs:complexType>
		</xs:schema>
		""")  #: A schema with identity constraints and a substitution group.

	def _Library(self) -> dict[str, SchemaType]:
		"""
		Read the schema with identity constraints.

		:returns: The types by their ID.
		"""
		with TemporaryDirectory() as directory:
			schemaFile = Path(directory) / "Library.xsd"
			schemaFile.write_text(self._LIBRARY, encoding="utf-8")

			return {schemaType.ID: schemaType for schemaType in XMLSchemaReader(schemaFile).Read().Types}

	@testcase("Identity constraints")
	def Constraints(self) -> None:
		"""
		The identity constraints are the first rows of the element's box.

		Reads constraints of a global element, of an element of a named type, whose path starts with the element's name, and
		of an element of an anonymous type, and checks the rows and the key's fields.
		"""
		types = self._Library()

		self.assertTupleEqual(("@a", "b/@o:c"), types["<Root>"].Constraints[0].Fields)
		self.assertListEqual(
			[
				("key K",     "Item / @a, b/@o:c"),
				("keyref R",  "* / @d, @e → K"),
				("unique U",  "Named|Named/a|Named//b|Named/* /"),
				("",          " @a"),
				("Item",      "Item"),
				("Named",     "Medium"),
				("Anonymous", "complexType")
			],
			[(row.Name, row.TypeName) for row in SchemaBox(types["<Root>"]).IterateRows()]
		)
		self.assertListEqual(
			[("unique V", ". / @a", False), ("@a", "xsd:string", True)],
			[(row.Name, row.TypeName, row.IsSection) for row in SchemaBox(types["<Root>/Anonymous"]).IterateRows()]
		)
		self.assertTupleEqual((), types["Medium"].Constraints)

	@testcase("Substitution group")
	def Substitution(self) -> None:
		"""
		An element of a substitution group is derived from the head, and a reference to the head refers to the element.

		Checks the base of 'Book', and the type 'Item' of the root's content.
		"""
		types = self._Library()

		self.assertIs(DerivationKind.Substitution, types["<Book>"].Derivation)
		self.assertIs(types["<Item>"], types["<Book>"].BaseType)
		self.assertIs(types["<Item>"], types["<Root>"].Content[0].Type)
		self.assertEqual("substitutes", SchemaBox(types["<Book>"]).BaseRow.Name)

	@testcase("Simple types inline")
	def SimpleTypes_Inline(self) -> None:
		"""
		A simple type without box is described in the member's row.

		Checks the type text of three attributes with ``SimpleTypes.Inline``.
		"""
		for identifier, index, text in (
			("shape",          0, "xsd:string {#[0-9A-F]{6}, maxLength=7} = #FFFFFF"),
			("circle",         1, "solid"),
			("<Drawing>/Page", 0, "color | xsd:integer"),
		):
			with self.subTest(identifier=identifier):
				row = tuple(SchemaBox(self._Type(identifier), SimpleTypes.Inline).IterateRows())[index]
				self.assertEqual(text, row.TypeName)
				self.assertIsNone(row.Type)
