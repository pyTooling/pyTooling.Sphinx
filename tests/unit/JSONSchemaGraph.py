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
Unit tests for :class:`~pyTooling.Sphinx.JSONSchemaGraph.JSONSchemaReader`, reading a JSON schema into the model of a
schema graph.
"""
from json                             import dumps
from pathlib                          import Path
from tempfile                         import TemporaryDirectory
from typing                           import Any, Iterable, Iterator
from unittest.mock                    import patch

from pyTooling                        import Resources
from pyTooling.Common                 import getResourceFile
from pyTooling.Sphinx.JSONSchemaGraph import JSONSchemaGraph, JSONSchemaReader
from pyTooling.Sphinx.SchemaDrawing   import SchemaBox, SchemaRow, SimpleTypes
from pyTooling.Sphinx.SchemaModel     import Schema, TypeKind
from pyTooling.Testing                import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Reading a JSON schema")
class Reader(Testcase):
	"""How the keywords of a JSON schema become types and members."""

	def _Read(self, document: Any, fileName: str = "Test.schema.json") -> Schema:
		"""
		Write a schema into a temporary directory and read it.

		:param document: The schema.
		:param fileName: Optional, the file's name. Default: ``Test.schema.json``.
		:returns:        The model.
		"""
		with TemporaryDirectory() as directory:
			schemaFile = Path(directory) / fileName
			schemaFile.write_text(dumps(document), encoding="utf-8")

			return JSONSchemaReader(schemaFile).Read()

	def _AssertRows(
		self,
		schema:      Schema,
		identifier:  str,
		*rows:       tuple[int, str, str, str],
		simpleTypes: SimpleTypes = SimpleTypes.Enumerations
	) -> None:
		"""
		Compare the rows of a type's box.

		:param schema:      The schema.
		:param identifier:  The type's ID.
		:param rows:        Per row its indentation, name, type and occurrence.
		:param simpleTypes: Optional, how simple types are drawn. Default: ``SimpleTypes.Enumerations``.
		"""
		schemaType = {schemaType.ID: schemaType for schemaType in schema.Types}[identifier]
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

		box = SchemaBox(schemaType, simpleTypes)
		self.assertListEqual(
			list(rows), [text for compartment in box.Compartments for text in iterate(compartment.Rows, 0)]
		)

	@testcase("Shipped schema")
	def Table(self) -> None:
		"""
		The schema itself and its definitions are types.

		Reads 'Table-v1.0.schema.json' of pyTooling and checks the kinds of its types, and the rows of 'row'.
		"""
		schema = JSONSchemaGraph._ReadSchema(getResourceFile(Resources, "Table-v1.0.schema.json"))

		self.assertDictEqual({
			"pyTooling table":     TypeKind.Object,
			"id":                  TypeKind.Value,
			"value":               TypeKind.Value,
			"kind":                TypeKind.Enumeration,
			"horizontalAlignment": TypeKind.Enumeration,
			"verticalAlignment":   TypeKind.Enumeration,
			"keyValuePairs":       TypeKind.Value,
			"columnGroup":         TypeKind.Object,
			"column":              TypeKind.Object,
			"rowGroup":            TypeKind.Object,
			"row":                 TypeKind.Object,
			"cell":                TypeKind.Object
		}, {schemaType.Name: schemaType.Kind for schemaType in schema.Types if schemaType.ID.count("/") <= 2})
		self._AssertRows(
			schema, "#/$defs/row",
			(0, "id",                  "id",                  "optional"),
			(0, "value",               "value",               "optional"),
			(0, "horizontalAlignment", "horizontalAlignment", "optional"),
			(0, "verticalAlignment",   "verticalAlignment",   "optional"),
			(0, "keyValuePairs",       "keyValuePairs",       "optional"),
			(0, "cells",               "(cell | null)[]",     "optional")
		)

	@testcase("Name of the schema")
	def Title(self) -> None:
		"""
		A schema without title is named by its file.

		Reads a schema with and without title.
		"""
		for document, name in (({"title": "A title"}, "A title"), ({}, "Test")):
			with self.subTest(name=name):
				self.assertEqual(name, self._Read(document).Types[0].Name)

	@testcase("Properties")
	def Properties(self) -> None:
		"""
		A property has its type, default value, restrictions and occurrence.

		Reads an object with a property per kind of type, and a required property without schema, and checks the rows with
		and without boxes for simple types.
		"""
		schema = self._Read({
			"type":       ["object", "null"],
			"required":   ["constant", "text", "other"],
			"properties": {
				"constant": {"const": 1},
				"text":     {"type": "string", "default": "a"},
				"union":    {"type": ["string", "null"]},
				"any":      True,
				"never":    False,
				"limited":  {"type": "integer", "minimum": 0},
				"list":     {"type": "array", "items": {"type": "integer", "minimum": 0}},
				"pair":     {"type": ["array", "null"], "items": {"type": "string"}, "minItems": 2, "maxItems": 2},
				"unit":     {"enum": ["mm", None]},
				"object":   {"properties": {}},
				"remote":   {"$ref": "https://example.org/Other.json"}
			}
		})

		self._AssertRows(
			schema, "#",
			(0, "constant", "integer = 1 (fixed)",   "required"),
			(0, "text",     "string = a",            "required"),
			(0, "union",    "string | null",         "optional"),
			(0, "any",      "any",                   "optional"),
			(0, "never",    "none",                  "optional"),
			(0, "limited",  "integer {minimum=0}",   "optional"),
			(0, "list",     "integer {minimum=0}[]", "optional"),
			(0, "pair",     "string[] | null {minItems=2, maxItems=2}", "optional"),
			(0, "unit",     "mm | null",             "optional"),
			(0, "object",   "object",                "optional"),
			(0, "remote",   "Other.json",            "optional"),
			(0, "other",    "any",                   "required"),
			(0, "*",        "any",                   "0..*"),
			(0, "type",     "object | null",         ""),
			simpleTypes=SimpleTypes.Inline
		)
		self._AssertRows(
			schema, "#/properties/limited",
			(0, "restricts", "integer", ""), (0, "minimum", "0", ""),
			simpleTypes=SimpleTypes.Boxes
		)
		self._AssertRows(schema, "#/properties/unit", (0, "mm", "", ""), (0, "null", "", ""))

	@testcase("Other properties")
	def AdditionalProperties(self) -> None:
		"""
		A pattern and any other property are rows, and a condition is named.

		Reads an object of anonymous objects, and checks its rows and the name of the anonymous type.
		"""
		schema = self._Read({"title": "Map", "additionalProperties": {
			"patternProperties": {"^x": {"type": "string"}}, "propertyNames": {"pattern": "[a-z]"}, "not": {}
		}, "propertyNames": {"maxLength": 3}})

		self._AssertRows(schema, "#", (0, "*", "object", "0..*"), (0, "propertyNames", "…", ""))
		self._AssertRows(
			schema, "#/additionalProperties",
			(0, "^x",            "string", "0..*"),
			(0, "*",             "any",    "0..*"),
			(0, "not",           "…",      ""),
			(0, "propertyNames", "[a-z]",  "")
		)
		self.assertEqual("Map/*", schema.Types[1].Name)

	@testcase("Open and closed objects")
	def OpenObjects(self) -> None:
		"""
		An object allowing any other property has a row '*', and a closed one has none.

		Reads objects stating it in each way, and a union of objects, which has no properties of its own.
		"""
		properties = {"a": {"type": "string"}}
		schema =     self._Read({"$defs": {
			"Missing":     {"properties": properties},
			"True":        {"properties": properties, "additionalProperties": True},
			"False":       {"properties": properties, "additionalProperties": False},
			"Unevaluated": {"properties": properties, "unevaluatedProperties": False},
			"Integers":    {"properties": properties, "additionalProperties": {"type": "integer"}},
			"Union":       {"oneOf": [{"$ref": "#/$defs/True"}, {"$ref": "#/$defs/False"}]}
		}})

		for name, rows in (
			("Missing",     [(0, "*", "any", "0..*")]),
			("True",        [(0, "*", "any", "0..*")]),
			("False",       []),
			("Unevaluated", []),
			("Integers",    [(0, "*", "integer", "0..*")])
		):
			with self.subTest(name=name):
				self._AssertRows(schema, f"#/$defs/{name}", (0, "a", "string", "optional"), *rows)

		self._AssertRows(schema, "#/$defs/Union", (0, "oneOf", "", ""), (1, "True", "", ""), (1, "False", "", ""))

	@testcase("Arrays")
	def Arrays(self) -> None:
		"""
		An array of objects is a type.

		Reads such an array, and an array of numbers, and checks their kinds and rows.
		"""
		schema = self._Read({"definitions": {
			"Item":    {"properties": {"items": {"$ref": "#/definitions/Items"}}},
			"Items":   {"items": {"$ref": "#/definitions/Item"}},
			"Numbers": {"items": {"type": "number"}}
		}})

		self.assertListEqual(
			[TypeKind.Value, TypeKind.Object, TypeKind.Array, TypeKind.Value],
			[schemaType.Kind for schemaType in schema.Types]
		)
		self._AssertRows(schema, "#/definitions/Items", (0, "Item", "", "0..*"))
		self._AssertRows(schema, "#/definitions/Numbers", (0, "number", "", "0..*"))

	@testcase("Tuples")
	def Tuples(self) -> None:
		"""
		An array of listed items is a tuple with a row per item.

		Reads tuples without further items, stated by 'items' and by 'maxItems', tuples with further items, and a tuple with
		bounds the occurrences don't state. Checks the kinds and rows.
		"""
		items =  [{"type": "number"}, {"type": "string"}]
		schema = self._Read({"$defs": {
			"Closed":  {"prefixItems": items, "items": False, "minItems": 1},
			"Bounded": {"prefixItems": items, "minItems": 2, "maxItems": 2},
			"Open":    {"prefixItems": items},
			"Typed":   {"prefixItems": items, "items": {"type": "boolean"}, "minItems": 3, "maxItems": 5}
		}})

		self.assertListEqual([TypeKind.Tuple] * 4, [schemaType.Kind for schemaType in schema.Types[1:]])
		self._AssertRows(schema, "#/$defs/Closed", (0, "number", "", "required"), (0, "string", "", "optional"))
		self._AssertRows(schema, "#/$defs/Bounded", (0, "number", "", "required"), (0, "string", "", "required"))
		self._AssertRows(
			schema, "#/$defs/Open", (0, "number", "", "optional"), (0, "string", "", "optional"), (0, "any", "", "0..*")
		)
		self._AssertRows(
			schema, "#/$defs/Typed",
			(0, "number", "", "required"), (0, "string", "", "required"), (0, "boolean", "", "0..*"),
			(0, "minItems", "3", ""), (0, "maxItems", "5", "")
		)

	@testcase("Alternatives")
	def Compositors(self) -> None:
		"""
		The alternatives of a union are rows, unless at most one of them is an object.

		Reads unions of objects, of an object and null, and of required properties, and checks the rows.
		"""
		schema = self._Read({
			"properties": {
				"self":     {"anyOf": [{"$ref": "#"}, {"type": "null"}]},
				"escaped":  {"$ref": "#/$defs/a~1b"},
				"required": {"properties": {"a": {}}, "oneOf": [{"required": ["a"]}, {"not": {"required": ["a"]}}]}
			},
			"$defs": {"a/b": {"allOf": [{"$ref": "#"}, {"properties": {"c": {"type": "null"}}}]}}
		})

		self._AssertRows(
			schema, "#",
			(0, "self",     "Test | null", "optional"),
			(0, "escaped",  "a/b",         "optional"),
			(0, "required", "object",      "optional"),
			(0, "*",        "any",         "0..*")
		)
		self._AssertRows(schema, "#/$defs/a~1b", (0, "allOf", "", ""), (1, "Test", "", ""), (1, "object", "", ""))
		self._AssertRows(
			schema, "#/properties/required",
			(0, "a", "any", "optional"), (0, "*", "any", "0..*"),
			(0, "oneOf", "", ""), (1, "required a", "", ""), (1, "not …", "", "")
		)

	@testcase("One of the properties")
	def OneOf(self) -> None:
		"""
		An object having one of its properties is a kind of its own, whose properties are the alternatives.

		Reads an object with exactly one property, an object with at most one, and objects whose alternatives leave out a
		property, or require two. Checks the kinds, and the rows of the first two.
		"""
		properties = {"a": {"type": "string"}, "b": {"type": "integer"}}
		required =   [{"required": ["a"]}, {"required": ["b"]}]
		schema =     self._Read({"$defs": {
			"One":     {"properties": properties, "oneOf": required, "additionalProperties": False},
			"None":    {"properties": properties, "oneOf": [*required, {"not": {"anyOf": required}}]},
			"Partial": {"properties": {**properties, "c": {}}, "oneOf": required},
			"Both":    {"properties": properties, "oneOf": [{"required": ["a"]}, {"required": ["a", "b"]}]}
		}})

		self.assertListEqual(
			[TypeKind.OneOf, TypeKind.OneOf, TypeKind.Object, TypeKind.Object],
			[schemaType.Kind for schemaType in schema.Types[1:]]
		)
		self._AssertRows(schema, "#/$defs/One", (0, "a", "string", ""), (0, "b", "integer", ""))
		self._AssertRows(
			schema, "#/$defs/None",
			(0, "a", "string", ""), (0, "b", "integer", ""), (0, "none", "", ""), (0, "*", "any", "0..*")
		)

	@testcase("Base types")
	def BaseTypes(self) -> None:
		"""
		A single reference in 'allOf' is the base type of an object.

		Reads objects extending another one, one of them over two levels, and objects whose 'allOf' holds more than a
		reference, or refers to a value. Checks the base types and the rows.
		"""
		schema = self._Read({"$defs": {
			"Base":    {"properties": {"a": {"type": "string"}, "b": {"type": "integer"}}, "required": ["a"]},
			"Derived": {
				"allOf": [{"$ref": "#/$defs/Base", "description": "What each has."}], "required": ["b", "c"],
				"properties": {"a": True, "b": True, "c": {"type": "string"}}, "additionalProperties": False
			},
			"Leaf":    {
				"allOf": [{"$ref": "#/$defs/Derived"}], "properties": {"a": {}, "b": {"const": 1}, "d": {"type": "null"}},
				"additionalProperties": False
			},
			"Both":    {"allOf": [{"$ref": "#/$defs/Base"}, {"required": ["b"]}]},
			"Count":   {"type": "integer", "minimum": 0},
			"Size":    {"allOf": [{"$ref": "#/$defs/Count"}], "maximum": 8}
		}})

		types = {schemaType.Name: schemaType for schemaType in schema.Types}
		self.assertIs(types["Base"], types["Derived"].BaseType)
		self.assertIs(types["Derived"], types["Leaf"].BaseType)
		for name in ("Base", "Both", "Size"):
			with self.subTest(type=name):
				self.assertIsNone(types[name].BaseType)

		self._AssertRows(
			schema, "#/$defs/Derived",
			(0, "extends", "Base", ""), (0, "b", "any", "required"), (0, "c", "string", "required")
		)
		self._AssertRows(
			schema, "#/$defs/Leaf",
			(0, "extends", "Derived", ""), (0, "b", "integer = 1 (fixed)", "optional"), (0, "d", "null", "optional")
		)
		self._AssertRows(schema, "#/$defs/Both", (0, "allOf", "", ""), (1, "Base", "", ""), (1, "required b", "", ""))

	@testcase("Circular base types")
	def BaseTypes_Circular(self) -> None:
		"""
		Objects extending each other are read.

		Reads two objects, each with the other one as base type, and checks the base types.
		"""
		schema = self._Read({"$defs": {
			"A": {"allOf": [{"$ref": "#/$defs/B"}], "properties": {"a": True}},
			"B": {"allOf": [{"$ref": "#/$defs/A"}], "properties": {"b": True}}
		}})

		types = {schemaType.Name: schemaType for schemaType in schema.Types}
		self.assertIs(types["B"], types["A"].BaseType)
		self.assertIs(types["A"], types["B"].BaseType)

	@testcase("Maps")
	def Maps(self) -> None:
		"""
		An object stating only the type of its values is a map.

		Reads maps, one of them with restricted names, and objects, which state a name, a pattern or alternatives, too.
		Checks the kinds, and the rows of the maps.
		"""
		values = {"type": "integer"}
		schema = self._Read({
			"$defs": {
				"Map":     {"additionalProperties": values},
				"Names":   {"additionalProperties": values, "propertyNames": {"pattern": "^a"}, "minProperties": 1},
				"Named":   {"additionalProperties": values, "properties": {"a": {}}},
				"Needed":  {"additionalProperties": values, "required": ["a"]},
				"Pattern": {"additionalProperties": values, "patternProperties": {"^a": {}}},
				"Both":    {"additionalProperties": values, "anyOf": [{"required": ["a"]}, {"required": ["b"]}]}
			}
		})

		types = {schemaType.Name: schemaType for schemaType in schema.Types}
		for name in ("Map", "Names"):
			with self.subTest(type=name):
				self.assertIs(TypeKind.Map, types[name].Kind)

		for name in ("Named", "Needed", "Pattern", "Both"):
			with self.subTest(type=name):
				self.assertIs(TypeKind.Object, types[name].Kind)

		self._AssertRows(schema, "#/$defs/Map", (0, "*", "integer", "0..*"))
		self._AssertRows(
			schema, "#/$defs/Names",
			(0, "*", "integer", "0..*"), (0, "minProperties", "1", ""), (0, "propertyNames", "^a", "")
		)

	@testcase("Nullable boxes")
	def NullableBoxes(self) -> None:
		"""
		A property, which has a box or is null, names the kind of the box, and keeps the other types.

		Reads properties of two JSON types, whose schemas are drawn as a map, one of its properties, an object and a
		tuple, and checks the rows.
		"""
		values = {"type": "string"}
		schema = self._Read({
			"properties": {
				"map":    {"type": ["object", "null"], "additionalProperties": values, "minProperties": 1},
				"oneOf":  {
					"type": ["null", "object"], "properties": {"a": values, "b": values},
					"oneOf": [{"required": ["a"]}, {"required": ["b"]}]
				},
				"object": {"type": ["object", "null"], "properties": {"a": values}},
				"tuple":  {"type": ["array", "null"], "prefixItems": [values, values], "items": False}
			},
			"additionalProperties": False
		})

		self._AssertRows(
			schema, "#",
			(0, "map",    "map | null",    "optional"),
			(0, "oneOf",  "null | oneOf",  "optional"),
			(0, "object", "object | null", "optional"),
			(0, "tuple",  "tuple | null",  "optional")
		)

	@testcase("Maps in a row")
	def Maps_Row(self) -> None:
		"""
		A map without a name and restrictions is written in the row of its property, which refers to the type of its values.

		Reads properties with maps of named and anonymous types, of arrays and maps, and with a map as one of two types.
		Checks the rows, and the types they refer to.
		"""
		def mapOf(values: Any) -> dict[str, Any]:
			return {"type": "object", "description": "A map.", "additionalProperties": values}

		file =   {"$ref": "#/$defs/File"}
		kind =   {"enum": ["a", "b"]}
		schema = self._Read({
			"properties": {
				"named":    mapOf(file),
				"plain":    mapOf({"type": "integer"}),
				"any":      mapOf({}),
				"kinds":    mapOf(kind),
				"lists":    mapOf({"type": "array", "items": file}),
				"maps":     mapOf(mapOf(file)),
				"array":    {"type": "array", "items": mapOf(kind)},
				"union":    mapOf({"anyOf": [file, {"type": "null"}]}),
				"nullable": {**mapOf(file), "type": ["object", "null"]},
				"either":   {"anyOf": [mapOf(file), {"type": "null"}]},
				"bounded":  {**mapOf(file), "minProperties": 1}
			},
			"additionalProperties": False,
			"$defs": {"File": {"properties": {"path": {"type": "string"}}}}
		})

		self._AssertRows(
			schema, "#",
			(0, "named",    "map of File",                "optional"),
			(0, "plain",    "map of integer",             "optional"),
			(0, "any",      "map of any",                 "optional"),
			(0, "kinds",    "map of enumeration",         "optional"),
			(0, "lists",    "map of File[]",              "optional"),
			(0, "maps",     "map of map of File",         "optional"),
			(0, "array",    "(map of enumeration)[]",     "optional"),
			(0, "union",    "map of (File | null)",       "optional"),
			(0, "nullable", "(map of File) | null",       "optional"),
			(0, "either",   "(map of File) | null",       "optional"),
			(0, "bounded",  "map",                        "optional")
		)
		types =   {schemaType.ID: schemaType for schemaType in schema.Types}
		members = {member.Name: member for member in types["#"].Content}
		for name in ("named", "lists", "maps", "union", "nullable", "either"):
			with self.subTest(property=name):
				self.assertIs(types["#/$defs/File"], members[name].Type)

		self.assertIs(TypeKind.Enumeration, members["kinds"].Type.Kind)
		self.assertIs(TypeKind.Map, members["bounded"].Type.Kind)
		self.assertIsNone(members["plain"].Type)

	@testcase("Constructs left out")
	def Warnings(self) -> None:
		"""
		Unknown keywords, keywords beside a reference and references to other files are warned about.

		Reads a schema having them, and a schema shipped by pyTooling, which has none, and checks the warnings.
		"""
		document = {
			"unevaluatedProperties": {"type": "string"},
			"properties": {
				"a": {"$ref": "#/$defs/A", "description": "A reference.", "minimum": 1},
				"b": {"items": [{"type": "string"}]},
				"c": {"additionalProperties": {"$ref": "Other.json"}},
				"d": {"properties": {}, "unevaluatedProperties": False}
			},
			"$defs": {"A": {"anyOf": [{"type": "string", "contentEncoding": "base64"}]}}
		}
		with patch("pyTooling.Sphinx.JSONSchemaGraph.getLogger") as getLogger:
			self._Read(document)
			JSONSchemaReader(getResourceFile(Resources, "PackageOverrides-v0.2.schema.json")).Read()

		calls = getLogger.return_value.warning.call_args_list
		self.assertListEqual([
			"Keywords aren't drawn: unevaluatedProperties (as a schema), items (as a list), contentEncoding.",
			"Keywords beside a reference aren't drawn: minimum.",
			"References to other files aren't followed: Other.json."
		], [call.args[0] for call in calls])
		self.assertTrue(calls[0].kwargs["location"].endswith("Test.schema.json"))

	@testcase("Mistakes")
	def Mistakes(self) -> None:
		"""
		A wrong parameter, a file without a JSON object and an unknown reference are rejected.

		Opens or reads such schemas, and checks the exceptions and messages.
		"""
		for schemaFile, exceptionType, message in (
			(None,     ValueError, "Parameter 'schemaFile' is None."),
			("a.json", TypeError,  "Parameter 'schemaFile' is not of type 'Path'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					JSONSchemaReader(schemaFile)
				self.assertEqual(message, str(context.exception))

		for document, message in (
			([],                                            "JSON schema is not an object."),
			({"properties": {"a": {"$ref": "#/$defs/A"}}},  "JSON schema has a reference to an unknown schema.")
		):
			with self.subTest(message=message):
				with self.assertRaises(ValueError) as context:
					self._Read(document)
				self.assertEqual(message, str(context.exception))
