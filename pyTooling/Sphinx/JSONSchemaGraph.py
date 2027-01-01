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

from sphinx.util.logging          import getLogger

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
	named by its ``title``. An array is written as its items' type followed by ``[]``, and a map without restrictions as
	``map of`` its values' type. A condition, e.g. ``not`` or
	``if``, becomes a restriction with the value ``…``.

	Any other keyword, a keyword beside a reference, and a reference to another file aren't part of the model. If a schema
	has some, a warning ``pyTooling.schema_graph`` names them.
	"""

	_ANNOTATIONS:  ClassVar[frozenset[str]] = frozenset((
		"$schema", "$id", "$anchor", "$comment", "$defs", "definitions", "title", "description", "default", "examples",
		"deprecated", "readOnly", "writeOnly"
	))  #: Keywords, which don't restrict a value.
	_BOUNDS:       ClassVar[tuple[str, ...]] = (
		"minItems", "maxItems", "uniqueItems"
	)  #: Keywords restricting an array, which are written behind the items' type.

	_RESTRICTIONS: ClassVar[tuple[str, ...]] = (
		"format", "pattern", "minLength", "maxLength", "minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum",
		"multipleOf", "minItems", "maxItems", "uniqueItems", "minProperties", "maxProperties"
	)  #: Keywords restricting a value, whose value is written.
	_CONDITIONS:   ClassVar[tuple[str, ...]] = (
		"not", "if", "then", "else", "dependentRequired", "dependentSchemas", "contains"
	)  #: Keywords restricting a value, whose value isn't written.
	_COMPOSITORS:  ClassVar[tuple[CompositorKind, ...]] = (
		CompositorKind.AllOf, CompositorKind.AnyOf, CompositorKind.OneOf
	)  #: Keywords combining schemas.
	_BOX_KINDS:    ClassVar[tuple[TypeKind, ...]] = (
		TypeKind.Object, TypeKind.OneOf, TypeKind.Map, TypeKind.Array, TypeKind.Tuple
	)  #: Kinds of types with members.
	_OBJECT_KINDS: ClassVar[tuple[TypeKind, ...]] = (
		TypeKind.Object, TypeKind.OneOf, TypeKind.Map
	)  #: Kinds of types with properties.

	_TYPE_NAMES:   ClassVar[dict[type, str]] = {
		str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null", list: "array", dict: "object"
	}  #: The name of a constant's type in JSON, by its type in Python.

	_schemaFile: Path                                     #: Path of the schema.
	_document:   dict[str, Any]                           #: The schema, as :mod:`json` reads it.
	_schema:     Schema                                   #: The model.
	_types:      dict[str, SchemaType]                    #: The model's types by JSON pointer.
	_unread:     list[tuple[dict[str, Any], SchemaType]]  #: The types whose members aren't read yet.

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

		self._schemaFile = schemaFile
		self._schema =     Schema()
		self._types =      {}
		self._unread =     []

	def Read(self) -> Schema:
		"""
		Read the schema, its definitions, and the anonymous types they hold.

		:returns: The model.
		"""
		self._ReportOmissions()

		fileName = self._schemaFile.name.removesuffix(".json").removesuffix(".schema")
		self._CreateType("#", self._document.get("title", fileName), self._document)
		for keyword in ("$defs", "definitions"):
			for name, definition in self._document.get(keyword, {}).items():
				self._CreateType(f"#/{keyword}/{self._Escape(name)}", name, definition)

		# Reading the members of a type appends the anonymous types it holds.
		for definition, schemaType in self._unread:
			self._ReadType(definition, schemaType)

		self._unread.clear()

		return self._schema

	def _ReportOmissions(self) -> None:
		"""
		Warn about the keywords and references of the schema, which aren't part of the model.
		"""
		drawn = self._ANNOTATIONS | frozenset((
			*self._RESTRICTIONS, *self._CONDITIONS, *(kind.value for kind in self._COMPOSITORS), "$ref", "type", "enum",
			"const", "properties", "required", "patternProperties", "additionalProperties", "propertyNames", "items",
			"prefixItems"
		))
		keywords:   list[str] = []
		siblings:   list[str] = []
		references: list[str] = []

		definitions = [self._document]
		for definition in definitions:
			if not isinstance(definition, dict):
				continue

			keywords.extend(keyword for keyword in definition if keyword not in drawn and keyword != "unevaluatedProperties")
			if definition.get("unevaluatedProperties", False) is not False:
				keywords.append("unevaluatedProperties (as a schema)")

			if (reference := definition.get("$ref", None)) is not None:
				siblings.extend(keyword for keyword in definition if keyword != "$ref" and keyword not in self._ANNOTATIONS)
				if not reference.startswith("#"):
					references.append(reference)

			for keyword in ("$defs", "definitions", "properties", "patternProperties"):
				definitions.extend(definition.get(keyword, {}).values())

			for keyword in ("prefixItems", *(kind.value for kind in self._COMPOSITORS)):
				definitions.extend(definition.get(keyword, ()))

			if isinstance(items := definition.get("items", None), list):
				keywords.append("items (as a list)")
			else:
				definitions.append(items)

			definitions.append(definition.get("additionalProperties", None))

		for message, names in (
			("Keywords aren't drawn", keywords),
			("Keywords beside a reference aren't drawn", siblings),
			("References to other files aren't followed", references)
		):
			if len(names) > 0:
				getLogger(__name__).warning(
					f"{message}: {', '.join(dict.fromkeys(names))}.",
					location=str(self._schemaFile), type="pyTooling", subtype="schema_graph"
				)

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

		A schema with properties, or a union with one, is an object, or ``oneOf``, if the object has one of its properties.
		If only the type of any property is stated, but no name, it's a map.
		An array of listed items is a tuple, and an array of objects is an array. Any other schema without listed values is
		a value.

		:param definition: The schema.
		:param visited:    Optional, the references followed so far. Default: an empty tuple.
		:returns:          The kind.
		"""
		if not isinstance(definition, dict):
			return TypeKind.Value
		elif (reference := definition.get("$ref", None)) is not None:
			if reference in visited or not reference.startswith("#"):
				return TypeKind.Value

			return self._KindOf(self._Resolve(reference)[1], (*visited, reference))
		elif "enum" in definition:
			return TypeKind.Enumeration
		elif "prefixItems" in definition:
			return TypeKind.Tuple
		elif self._KindOf(definition.get("items", None), visited) in self._BOX_KINDS:
			return TypeKind.Array
		elif self._IsOneProperty(definition):
			return TypeKind.OneOf
		elif (
			"properties" in definition or "patternProperties" in definition or len(definition.get("required", ())) > 0
		):
			return TypeKind.Object
		elif isinstance(definition.get("additionalProperties", None), dict):
			isCombined = any(kind.value in definition for kind in self._COMPOSITORS)
			return TypeKind.Object if isCombined else TypeKind.Map

		for kind in self._COMPOSITORS:
			for alternative in definition.get(kind.value, ()):
				if self._KindOf(alternative, visited) in self._BOX_KINDS:
					return TypeKind.Object

		return TypeKind.Value

	@staticmethod
	def _IsOneProperty(definition: dict[str, Any]) -> bool:
		"""
		Return whether an object has exactly one of its properties, or at most one.

		Each alternative of its ``oneOf`` requires another property, and each property is required by an alternative. One
		more alternative may state, that the object has none of them.

		:param definition: The schema of the object.
		:returns:          ``True``, if ``oneOf`` states nothing else.
		"""
		properties =   definition.get("properties", {})
		alternatives = definition.get("oneOf", ())
		if len(properties) < 2 or len(alternatives) < 2 or len(definition.get("required", ())) > 0:
			return False

		required = [{"required": [name]} for name in properties]
		rest =     [alternative for alternative in alternatives if alternative not in required]
		if len(alternatives) - len(rest) != len(properties) or any(alternatives.count(item) != 1 for item in required):
			return False

		return len(rest) == 0 or (len(rest) == 1 and JSONSchemaReader._IsNoProperty(rest[0], required))

	@staticmethod
	def _IsNoProperty(alternative: Any, required: list[dict[str, list[str]]]) -> bool:
		"""
		Return whether an alternative states, that an object has none of its properties.

		:param alternative: The alternative.
		:param required:    A schema per property, which requires the property.
		:returns:           ``True`` for ``not`` with an ``anyOf`` of these schemas.
		"""
		if not isinstance(alternative, dict) or alternative.keys() != {"not"} or not isinstance(alternative["not"], dict):
			return False

		excluded = alternative["not"].get("anyOf", ())

		return alternative["not"].keys() == {"anyOf"} and len(excluded) == len(required) and all(
			item in excluded for item in required
		)

	def _BaseOf(self, definition: dict[str, Any]) -> Nullable[dict[str, Any]]:
		"""
		Return the reference to the base type of an object.

		An object has a base type, if ``allOf`` holds nothing but a reference to another object.

		:param definition: The schema of the object.
		:returns:          The schema holding the reference, or ``None``, if the object has no base type.
		"""
		schemas = definition.get("allOf", ())
		if len(schemas) != 1 or not isinstance(schemas[0], dict) or schemas[0].keys() - self._ANNOTATIONS != {"$ref"}:
			return None

		for schema in (definition, schemas[0]):
			if self._KindOf(schema) not in self._OBJECT_KINDS:
				return None

		return schemas[0]

	def _InheritedProperties(self, definition: dict[str, Any]) -> set[str]:
		"""
		Return the properties declared by the base type of an object, and by the base types of this one.

		:param definition: The schema of the object.
		:returns:          The names of the properties, empty for an object without base type.
		"""
		names =   set()
		visited = set()
		while (base := self._BaseOf(definition)) is not None and (reference := base["$ref"]) not in visited:
			visited.add(reference)
			definition = self._Resolve(reference)[1]
			names.update(definition.get("properties", {}))

		return names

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

		                   * The type's name, with ``[]`` for an array and ``map of`` for a map; an empty text for an
		                     anonymous type.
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

		types =    definition.get("type", "any")
		types =    [types] if isinstance(types, str) else types
		keywords = definition.keys() - self._ANNOTATIONS
		if isinstance(definition.get("items", None), dict) and keywords <= {"type", "items", *self._BOUNDS}:
			itemName, itemType = self._TypeOf(definition["items"], f"{pointer}/items", name)
			isGrouped =          " | " in itemName or itemName.startswith("map of ")
			names =              [f"({itemName})[]" if isGrouped else f"{itemName}[]"]
			names.extend(typeText for typeText in types if typeText != "array" and typeText != "any")
			typeName = " | ".join(names)
			bounds =   [f"{bound}={self._Text(definition[bound])}" for bound in self._BOUNDS if bound in definition]
			return typeName if len(bounds) == 0 else f"{typeName} {{{', '.join(bounds)}}}", itemType

		if isinstance(definition.get("additionalProperties", None), dict) and keywords <= {"type", "additionalProperties"}:
			valueName, valueType = self._TypeOf(
				definition["additionalProperties"], f"{pointer}/additionalProperties", name
			)

			typeName = f"map of ({valueName})" if " | " in valueName else f"map of {valueName}"
			others =   [typeText for typeText in types if typeText != "object" and typeText != "any"]

			return typeName if len(others) == 0 else " | ".join((f"({typeName})", *others)), valueType

		for kind in (CompositorKind.AnyOf, CompositorKind.OneOf):
			if keywords == {kind.value}:
				alternatives = [
					self._TypeOf(alternative, f"{pointer}/{kind.value}/{index}", name)
					for index, alternative in enumerate(definition[kind.value])
					if isinstance(alternative, dict) and ("type" in alternative or "$ref" in alternative)
				]
				alternativeTypes = [schemaType for _, schemaType in alternatives if schemaType is not None]
				if len(alternatives) == len(definition[kind.value]):
					typeName = " | ".join(
						f"({typeName})" if typeName.startswith("map of ") else typeName for typeName, _ in alternatives
					)
					if len(alternativeTypes) == 0:
						return typeName, None
					elif len(alternativeTypes) == 1 and alternativeTypes[0].Kind in self._BOX_KINDS:
						return typeName, alternativeTypes[0]

		if keywords <= {"type"}:
			return " | ".join(types), None

		schemaType = self._CreateType(pointer, name, definition)
		if len(types) == 1 or schemaType.Kind not in self._BOX_KINDS:
			return "", schemaType

		boxType = "object" if schemaType.Kind in self._OBJECT_KINDS else "array"
		return " | ".join(schemaType.Kind.value if typeText == boxType else typeText for typeText in types), schemaType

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
			typeName =   self._TYPE_NAMES[type(keywords["const"])]
			schemaType = None
		elif kind is MemberKind.Unnamed and len(keywords) > 0 and set(keywords) <= {"required", "not", "$comment"}:
			texts = []
			if "required" in keywords:
				texts.append(f"required {', '.join(keywords['required'])}")

			if "not" in keywords:
				texts.append("not …")

			typeName =   " ".join(texts)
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

		An object declaring properties allows any other property, unless it states ``additionalProperties`` or
		``unevaluatedProperties``. The properties of an object having one of them aren't counted, and ``none`` is a row of
		its own, if the object may have none.

		A property, which is declared by the base type and only repeated without a schema, isn't a member.

		A tuple allows any further item, unless it states ``items`` or ``maxItems``. A bound isn't a restriction, if the
		occurrences of the items state it.

		:param definition: The schema.
		:param schemaType: The type of the model, which gets the members.
		"""
		pointer = schemaType.ID
		if schemaType.Kind not in self._BOX_KINDS and "type" in definition and "items" not in definition:
			types = definition["type"]
			schemaType.DeriveFrom(
				DerivationKind.Restriction, types if isinstance(types, str) else " | ".join(types)
			)

		if (base := self._BaseOf(definition)) is not None:
			schemaType.DeriveFrom(DerivationKind.Extension, *self._TypeOf(base, pointer, schemaType.Name))

		for value in definition.get("enum", ()):
			SchemaMember(MemberKind.Value, self._Text(value), "", None, None, None, parent=schemaType)

		required =   definition.get("required", ())
		properties = definition.get("properties", {})
		undeclared = {name: True for name in required if name not in properties}
		inherited =  self._InheritedProperties(definition)
		isOneOf =    schemaType.Kind is TypeKind.OneOf
		for name, member in {**properties, **undeclared}.items():
			if name in inherited and name not in required and (member is True or member == {}):
				continue

			occurrence = (None, None) if isOneOf else (1 if name in required else 0, 1)
			self._ReadMember(
				MemberKind.Element, name, member, occurrence, f"{pointer}/properties/{self._Escape(name)}", schemaType
			)

		if isOneOf and len(definition["oneOf"]) > len(properties):
			SchemaMember(MemberKind.Unnamed, "", "none", None, None, None, parent=schemaType)

		for pattern, member in definition.get("patternProperties", {}).items():
			self._ReadMember(
				MemberKind.Wildcard, pattern, member, (0, None), f"{pointer}/patternProperties/{self._Escape(pattern)}",
				schemaType
			)

		isOpen = (
			(isOneOf or schemaType.Kind is TypeKind.Object) and definition.get("unevaluatedProperties", True) is not False
			and any(keyword in definition for keyword in ("properties", "patternProperties", "required"))
		)
		if (additional := definition.get("additionalProperties", isOpen)) is not False:
			self._ReadMember(
				MemberKind.Wildcard, "*", additional, (0, None), f"{pointer}/additionalProperties", schemaType
			)

		prefixItems =  definition.get("prefixItems", ())
		itemCount =    len(prefixItems)
		minimumItems = definition.get("minItems", 0)
		maximumItems = definition.get("maxItems", None)
		for index, item in enumerate(prefixItems):
			occurrence = (1 if index < minimumItems else 0, 1)
			self._ReadMember(MemberKind.Unnamed, "", item, occurrence, f"{pointer}/prefixItems/{index}", schemaType)

		isTuple = schemaType.Kind is TypeKind.Tuple
		items =   definition.get("items", isTuple)
		if isTuple and maximumItems is not None and maximumItems <= itemCount:
			items = False

		if isinstance(items, dict) or items is True:
			self._ReadMember(MemberKind.Unnamed, "", items, (0, None), f"{pointer}/items", schemaType)

		for kind in self._COMPOSITORS:
			isDrawnAlready = (isOneOf and kind is CompositorKind.OneOf) or (base is not None and kind is CompositorKind.AllOf)
			if kind.value in definition and not isDrawnAlready:
				compositor = SchemaCompositor(kind, None, None, None, parent=schemaType)
				for index, alternative in enumerate(definition[kind.value]):
					self._ReadMember(
						MemberKind.Unnamed, "", alternative, (None, None), f"{pointer}/{kind.value}/{index}", compositor
					)

		stated = set()
		if isTuple and minimumItems <= itemCount:
			stated.add("minItems")

		if isTuple and maximumItems == itemCount:
			stated.add("maxItems")

		restrictions = [
			(name, self._Text(definition[name])) for name in self._RESTRICTIONS if name in definition and name not in stated
		]
		if schemaType.Kind in self._BOX_KINDS and isinstance(types := definition.get("type", None), list):
			restrictions.append(("type", " | ".join(types)))

		restrictions.extend((name, "…") for name in self._CONDITIONS if name in definition)
		if isinstance(names := definition.get("propertyNames", None), dict):
			isPattern = names.keys() - self._ANNOTATIONS == {"pattern"}
			restrictions.append(("propertyNames", names["pattern"] if isPattern else "…"))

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
