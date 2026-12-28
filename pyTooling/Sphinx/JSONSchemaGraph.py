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
A Sphinx directive drawing the types of a JSON schema, and the reader of the schema.

:class:`JSONSchemaReader` reads a schema file into the model of :mod:`pyTooling.Sphinx.SchemaModel`, which the directive
:class:`JSONSchemaGraph` draws:

.. code-block:: ReST

   .. jsonschema-graph:: ../../pyTooling/Resources/Table-v1.0.schema.json
      :caption: The types of Table-v1.0.schema.json.

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaGraph`
      |rarr| The directive's base-class, shared by every schema language.
   :mod:`pyTooling.Sphinx.SchemaDrawing`
      |rarr| The boxes, and the layout and drawing of the graph.
"""
from __future__                   import annotations

from json                         import dumps, loads
from pathlib                      import Path
from typing                       import Any, ClassVar, Optional as Nullable, Union
from urllib.parse                 import unquote

from pyTooling.Common             import getFullyQualifiedName
from pyTooling.Decorators         import export
from pyTooling.MetaClasses        import ExtendedType
from pyTooling.Sphinx.SchemaGraph import SchemaDiagram
from pyTooling.Sphinx.SchemaModel import CompositorKind, DerivationKind, MemberKind, Schema, SchemaCompositor, \
                                         SchemaMember, SchemaType, TypeKind


@export
class JSONSchemaReader(metaclass=ExtendedType, slots=True):
	"""
	Reads a JSON schema into the model of a schema graph.

	The schema itself, every definition (``$defs``, ``definitions``) and every anonymous type with members are types of
	the model. A type's ID is its JSON pointer, e.g. ``#/$defs/File``, and its name the last part; the schema itself is
	named by its ``title``. An array is written as its items' type followed by ``[]``. A keyword the model doesn't
	represent, e.g. ``not`` or ``if``, becomes a restriction with the value ``…``.
	"""

	_RESTRICTIONS: ClassVar[tuple[str, ...]] = (
		"format", "pattern", "minLength", "maxLength", "minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum",
		"multipleOf", "minItems", "maxItems", "uniqueItems", "minProperties", "maxProperties"
	)  #: Keywords restricting a value, whose value is written.
	_CONDITIONS:   ClassVar[tuple[str, ...]] = (
		"not", "if", "dependentRequired", "dependentSchemas", "contains"
	)  #: Keywords restricting a value, whose value isn't written.
	_COMPOSITORS:  ClassVar[tuple[CompositorKind, ...]] = (
		CompositorKind.AllOf, CompositorKind.AnyOf, CompositorKind.OneOf
	)  #: Keywords combining schemas.
	_BOX_KINDS:    ClassVar[tuple[TypeKind, ...]] = (
		TypeKind.Object, TypeKind.Array
	)  #: Kinds of types with members.

	_TYPE_NAMES:   ClassVar[dict[type, str]] = {
		str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null", list: "array", dict: "object"
	}  #: The name of a constant's type in JSON, by its type in Python.

	_document: dict[str, Any]                           #: The schema, as :mod:`json` reads it.
	_title:    str                                      #: The name of a schema without title.
	_schema:   Schema                                   #: The model.
	_types:    dict[str, SchemaType]                    #: The model's types by JSON pointer.
	_unread:   list[tuple[dict[str, Any], SchemaType]]  #: The types whose members aren't read yet.

	def __init__(self, schemaFile: Path) -> None:
		"""
		Initializes a reader by opening a JSON schema.

		:param schemaFile:  Path of the schema to read.
		:raises ValueError: If parameter 'schemaFile' is None.
		:raises TypeError:  If parameter 'schemaFile' is not of type :class:`~pathlib.Path`.
		:raises ValueError: If the file holds no JSON object.
		"""
		if schemaFile is None:
			raise ValueError("Parameter 'schemaFile' is None.")
		elif not isinstance(schemaFile, Path):
			ex = TypeError("Parameter 'schemaFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(schemaFile)}'.")
			raise ex

		with schemaFile.open("r", encoding="utf-8") as file:
			self._document = loads(file.read())

		if not isinstance(self._document, dict):
			raise ValueError("JSON schema is not an object.")

		self._title =  schemaFile.name.removesuffix(".json").removesuffix(".schema")
		self._schema = Schema()
		self._types =  {}
		self._unread = []

	def Read(self) -> Schema:
		"""
		Read the schema, its definitions, and the anonymous types they hold.

		:returns: The model.
		"""
		self._CreateType("#", self._document.get("title", self._title), self._document)
		for keyword in ("$defs", "definitions"):
			for name, definition in self._document.get(keyword, {}).items():
				self._CreateType(f"#/{keyword}/{self._Escape(name)}", name, definition)

		# Reading the members of a type appends the anonymous types it holds.
		for definition, schemaType in self._unread:
			self._ReadType(definition, schemaType)

		self._unread.clear()

		return self._schema

	@staticmethod
	def _Escape(name: str) -> str:
		"""
		Escape a name in a JSON pointer.

		:param name: The name.
		:returns:    The escaped name.
		"""
		return name.replace("~", "~0").replace("/", "~1")

	@staticmethod
	def _Text(value: Any) -> str:
		"""
		Return a value of the schema as text.

		:param value: The value.
		:returns:     A string as is, any other value in JSON.
		"""
		return value if isinstance(value, str) else dumps(value, ensure_ascii=False)

	def _Resolve(self, reference: str) -> tuple[str, Any]:
		"""
		Find the schema a reference refers to.

		:param reference:   The reference, a JSON pointer in the document.
		:returns:           A 2-tuple consisting of:

		                    * The last part of the pointer, which names the schema, or an empty text for the document.
		                    * The schema.
		:raises ValueError: If the document has no such schema.
		"""
		name =  ""
		value = self._document
		for part in reference.removeprefix("#").split("/")[1:]:
			name = unquote(part).replace("~1", "/").replace("~0", "~")
			try:
				value = value[int(name) if isinstance(value, list) else name]
			except (KeyError, IndexError, ValueError, TypeError) as cause:
				ex = ValueError("JSON schema has a reference to an unknown schema.")
				ex.add_note(f"Got reference '{reference}'.")
				raise ex from cause

		return name, value

	def _KindOf(self, definition: Any, visited: tuple[str, ...] = ()) -> TypeKind:
		"""
		Return the kind of a schema.

		:param definition: The schema.
		:param visited:    Optional, the references followed so far. Default: an empty tuple.
		:returns:          ``Object`` for a schema with properties, or a union with one; ``Array`` for an array of listed
		                   items or of objects; ``Enumeration``; or ``Value`` for any other schema.
		"""
		if not isinstance(definition, dict):
			return TypeKind.Value
		elif (reference := definition.get("$ref", None)) is not None:
			if reference in visited or not reference.startswith("#"):
				return TypeKind.Value

			return self._KindOf(self._Resolve(reference)[1], (*visited, reference))
		elif "enum" in definition:
			return TypeKind.Enumeration
		elif "prefixItems" in definition or self._KindOf(definition.get("items", None), visited) in self._BOX_KINDS:
			return TypeKind.Array
		elif (
			"properties" in definition or "patternProperties" in definition
			or isinstance(definition.get("additionalProperties", None), dict)
		):
			return TypeKind.Object

		for kind in self._COMPOSITORS:
			for alternative in definition.get(kind.value, ()):
				if self._KindOf(alternative, visited) in self._BOX_KINDS:
					return TypeKind.Object

		return TypeKind.Value

	def _CreateType(self, pointer: str, name: str, definition: Any) -> SchemaType:
		"""
		Return the type of the model for a schema, created on the first call.

		:param pointer:    The JSON pointer of the schema.
		:param name:       The type's name.
		:param definition: The schema.
		:returns:          The type.
		"""
		if (schemaType := self._types.get(pointer, None)) is None:
			keywords =      definition if isinstance(definition, dict) else {}
			documentation = " ".join(keywords.get("description", "").split())
			schemaType =    SchemaType(
				pointer, name, self._KindOf(definition), documentation=documentation, parent=self._schema
			)
			self._types[pointer] = schemaType
			self._unread.append((keywords, schemaType))

		return schemaType

	def _TypeOf(self, definition: Any, pointer: str, name: str) -> tuple[str, Nullable[SchemaType]]:
		"""
		Return the type a property, an item or an alternative has.

		:param definition: The schema of the property, item or alternative.
		:param pointer:    The JSON pointer of this schema.
		:param name:       The name of the property, which names an anonymous type.
		:returns:          A 2-tuple consisting of:

		                   * The type's name, with ``[]`` for an array; an empty text for an anonymous type.
		                   * The type of the model, or ``None`` for a type without members and restrictions.
		"""
		if not isinstance(definition, dict):
			return "none" if definition is False else "any", None
		elif (reference := definition.get("$ref", None)) is not None:
			if not reference.startswith("#"):
				return reference.rsplit("/", 1)[-1], None

			referredName, referred = self._Resolve(reference)
			schemaType =             self._types.get("#" if referredName == "" else reference, None)
			if schemaType is None:
				schemaType = self._CreateType(reference, referredName, referred)

			return schemaType.Name, schemaType
		elif isinstance(definition.get("items", None), dict) and "prefixItems" not in definition:
			itemName, itemType = self._TypeOf(definition["items"], f"{pointer}/items", name)
			return f"({itemName})[]" if " | " in itemName else f"{itemName}[]", itemType

		for kind in (CompositorKind.AnyOf, CompositorKind.OneOf):
			if "properties" not in definition and "prefixItems" not in definition and kind.value in definition:
				alternatives = [
					self._TypeOf(alternative, f"{pointer}/{kind.value}/{index}", name)
					for index, alternative in enumerate(definition[kind.value])
					if isinstance(alternative, dict) and ("type" in alternative or "$ref" in alternative)
				]
				types = [type for _, type in alternatives if type is not None]
				if len(alternatives) == len(definition[kind.value]):
					typeName = " | ".join(typeName for typeName, _ in alternatives)
					if len(types) == 0:
						return typeName, None
					elif len(types) == 1 and types[0].Kind in self._BOX_KINDS:
						return typeName, types[0]

		kind =     self._KindOf(definition)
		typeText = definition.get("type", "any")
		if isinstance(typeText, list):
			typeText = " | ".join(typeText)

		if kind is TypeKind.Value and not any(
			keyword in definition for keyword in (*self._RESTRICTIONS, *self._CONDITIONS, *self._COMPOSITORS)
		):
			return typeText, None

		return "", self._CreateType(pointer, name, definition)

	def _ReadMember(
		self,
		kind:       MemberKind,
		name:       str,
		definition: Any,
		occurrence: tuple[Nullable[int], Nullable[int]],
		pointer:    str,
		parent:     Union[SchemaType, SchemaCompositor]
	) -> None:
		"""
		Read a property, an item or an alternative.

		:param kind:       What the member is.
		:param name:       The member's name.
		:param definition: The member's schema.
		:param occurrence: The smallest and the largest number of occurrences.
		:param pointer:    The JSON pointer of the member's schema.
		:param parent:     The type or compositor holding the member.
		"""
		owner = parent
		while isinstance(owner, SchemaCompositor):
			owner = owner.Parent

		keywords = definition if isinstance(definition, dict) else {}
		default =  None
		if (isFixed := "const" in keywords) or "default" in keywords:
			default = self._Text(keywords["const" if isFixed else "default"])

		if isFixed:
			typeName =   keywords.get("type", self._TYPE_NAMES[type(keywords["const"])])
			schemaType = None
		elif kind is MemberKind.Unnamed and len(keywords) > 0 and set(keywords) <= {"required", "not", "$comment"}:
			typeName =   f"required {', '.join(keywords['required'])}" if "required" in keywords else "not …"
			schemaType = None
		else:
			anonymousName = name
			if kind is not MemberKind.Element:
				anonymousName = f"{owner.Name}/{'*' if kind is MemberKind.Wildcard else pointer.rsplit('/', 1)[-1]}"

			typeName, schemaType = self._TypeOf(definition, pointer, anonymousName)

		SchemaMember(kind, name, typeName, schemaType, *occurrence, default, isFixed, parent=parent)

	def _ReadType(self, definition: dict[str, Any], schemaType: SchemaType) -> None:
		"""
		Read the values, properties, items, alternatives and restrictions of a type.

		:param definition: The schema.
		:param schemaType: The type of the model, which gets the members.
		"""
		pointer = schemaType.ID
		if schemaType.Kind not in self._BOX_KINDS and "type" in definition and "items" not in definition:
			types = definition["type"]
			schemaType.DeriveFrom(
				DerivationKind.Restriction, types if isinstance(types, str) else " | ".join(types)
			)

		for value in definition.get("enum", ()):
			SchemaMember(MemberKind.Value, self._Text(value), "", None, None, None, parent=schemaType)

		required = definition.get("required", ())
		for name, member in definition.get("properties", {}).items():
			occurrence = (1 if name in required else 0, 1)
			self._ReadMember(
				MemberKind.Element, name, member, occurrence, f"{pointer}/properties/{self._Escape(name)}", schemaType
			)

		for pattern, member in definition.get("patternProperties", {}).items():
			self._ReadMember(
				MemberKind.Wildcard, pattern, member, (0, None), f"{pointer}/patternProperties/{self._Escape(pattern)}",
				schemaType
			)

		if isinstance(additional := definition.get("additionalProperties", None), dict):
			self._ReadMember(
				MemberKind.Wildcard, "*", additional, (0, None), f"{pointer}/additionalProperties", schemaType
			)

		prefixItems =  definition.get("prefixItems", ())
		minimumItems = definition.get("minItems", 0)
		for index, item in enumerate(prefixItems):
			occurrence = (1 if index < minimumItems else 0, 1)
			self._ReadMember(MemberKind.Unnamed, "", item, occurrence, f"{pointer}/prefixItems/{index}", schemaType)

		if isinstance(items := definition.get("items", None), dict):
			self._ReadMember(MemberKind.Unnamed, "", items, (0, None), f"{pointer}/items", schemaType)

		for kind in self._COMPOSITORS:
			if kind.value in definition:
				compositor = SchemaCompositor(kind, None, None, None, parent=schemaType)
				for index, alternative in enumerate(definition[kind.value]):
					self._ReadMember(
						MemberKind.Unnamed, "", alternative, (None, None), f"{pointer}/{kind.value}/{index}", compositor
					)

		restrictions = [(name, self._Text(definition[name])) for name in self._RESTRICTIONS if name in definition]
		restrictions.extend((name, "…") for name in self._CONDITIONS if name in definition)
		if isinstance(names := definition.get("propertyNames", None), dict):
			restrictions.append(("propertyNames", names.get("pattern", "…")))

		for name, value in restrictions:
			SchemaMember(MemberKind.Restriction, name, value, None, None, None, parent=schemaType)


@export
class JSONSchemaGraph(SchemaDiagram):
	"""
	The ``jsonschema-graph`` directive: a JSON schema, drawn from the schema itself.

	The argument is the path of the schema relative to the document using the directive. The options are those of
	:class:`~pyTooling.Sphinx.SchemaGraph.SchemaDiagram`.
	"""

	directiveName: str = "jsonschema-graph"  #: Name the directive is invoked by.

	@classmethod
	def _ReadSchema(cls, schemaFile: Path) -> Schema:
		"""
		Read a JSON schema.

		:param schemaFile: Path of the schema to read.
		:returns:          The model.
		"""
		return JSONSchemaReader(schemaFile).Read()
