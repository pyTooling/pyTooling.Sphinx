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
from typing                           import Any

from pyTooling                        import Resources
from pyTooling.Common                 import getResourceFile
from pyTooling.Sphinx.JSONSchemaGraph import JSONSchemaGraph, JSONSchemaReader
from pyTooling.Sphinx.SchemaDrawing   import SchemaBox, SimpleTypes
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
		type = {type.ID: type for type in schema.Types}[identifier]
		self.assertListEqual(list(rows), [row[0:4] for row in SchemaBox(type, simpleTypes).Rows])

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
		}, {type.Name: type.Kind for type in schema.Types if type.ID.count("/") <= 2})
		self._AssertRows(
			schema, "#/$defs/row",
			(0, "id",                  "id",                  "0..1"),
			(0, "value",               "value",               "0..1"),
			(0, "horizontalAlignment", "horizontalAlignment", "0..1"),
			(0, "verticalAlignment",   "verticalAlignment",   "0..1"),
			(0, "keyValuePairs",       "keyValuePairs",       "0..1"),
			(0, "cells",               "(cell | null)[]",     "0..1")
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

		Reads an object with a property per kind of type, and checks the rows with and without boxes for simple types.
		"""
		schema = self._Read({
			"required":   ["constant", "text"],
			"properties": {
				"constant": {"const": 1},
				"text":     {"type": "string", "default": "a"},
				"union":    {"type": ["string", "null"]},
				"any":      True,
				"never":    False,
				"limited":  {"type": "integer", "minimum": 0},
				"list":     {"type": "array", "items": {"type": "integer", "minimum": 0}},
				"unit":     {"enum": ["mm", None]},
				"object":   {"properties": {}},
				"remote":   {"$ref": "https://example.org/Other.json"}
			}
		})

		self._AssertRows(
			schema, "#",
			(0, "constant", "integer = 1 (fixed)",   "1"),
			(0, "text",     "string = a",            "1"),
			(0, "union",    "string | null",         "0..1"),
			(0, "any",      "any",                   "0..1"),
			(0, "never",    "none",                  "0..1"),
			(0, "limited",  "integer {minimum=0}",   "0..1"),
			(0, "list",     "integer {minimum=0}[]", "0..1"),
			(0, "unit",     "mm | null",             "0..1"),
			(0, "object",   "object",                "0..1"),
			(0, "remote",   "Other.json",            "0..1"),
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
			(0, "not",           "…",      ""),
			(0, "propertyNames", "[a-z]",  "")
		)
		self.assertEqual("Map/*", schema.Types[1].Name)

	@testcase("Arrays")
	def Arrays(self) -> None:
		"""
		An array of listed items or of objects is a type.

		Reads such definitions, and an array of numbers, and checks their kinds and rows.
		"""
		schema = self._Read({"definitions": {
			"Pair":    {"prefixItems": [{"type": "number"}, {"$ref": "#/definitions/Item"}], "items": False, "minItems": 1},
			"Item":    {"properties": {"items": {"$ref": "#/definitions/Items"}}},
			"Items":   {"items": {"$ref": "#/definitions/Item"}},
			"Numbers": {"items": {"type": "number"}}
		}})

		self.assertListEqual(
			[TypeKind.Value, TypeKind.Array, TypeKind.Object, TypeKind.Array, TypeKind.Value],
			[type.Kind for type in schema.Types]
		)
		self._AssertRows(
			schema, "#/definitions/Pair", (0, "number", "", "1"), (0, "Item", "", "0..1"), (0, "minItems", "1", "")
		)
		self._AssertRows(schema, "#/definitions/Items", (0, "Item", "", "0..*"))
		self._AssertRows(schema, "#/definitions/Numbers", (0, "number", "", "0..*"))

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
			(0, "self",     "Test | null", "0..1"),
			(0, "escaped",  "a/b",         "0..1"),
			(0, "required", "object",      "0..1")
		)
		self._AssertRows(schema, "#/$defs/a~1b", (0, "allOf", "", ""), (1, "Test", "", ""), (1, "object", "", ""))
		self._AssertRows(
			schema, "#/properties/required",
			(0, "a", "any", "0..1"), (0, "oneOf", "", ""), (1, "required a", "", ""), (1, "not …", "", "")
		)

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
