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
A schema's types, independent of the schema language: the model a schema graph is drawn from.

A :class:`Schema` holds its types in the order they were found. A :class:`SchemaType` has a name, a kind and content:
:class:`SchemaMember` instances - its attributes and elements -, nested in a :class:`SchemaCompositor` per sequence,
choice or union. A member or a derived type refers to another :class:`SchemaType`, so the types form a graph.

A reader per schema language fills the model, e.g. :class:`~pyTooling.Sphinx.XMLSchemaGraph.XMLSchemaReader`, and
:class:`~pyTooling.Sphinx.SchemaDrawing.SchemaGraphBuilder` draws it.

.. code-block:: python

   schema =  Schema()
   country = SchemaType("Country", "Country", TypeKind.Enumeration, parent=schema)
   SchemaMember(MemberKind.Value, "DE", parent=country)

   address = SchemaType("Address", "Address", TypeKind.ComplexType, parent=schema)
   SchemaMember(MemberKind.Element, "Country", "Country", country, parent=address)

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaDrawing`
      |rarr| The drawing of this model.
   :mod:`pyTooling.Sphinx.SchemaGraph`
      |rarr| The directives' base-classes.
"""
from __future__            import annotations

from enum                  import Enum
from typing                import Iterable, Optional as Nullable, Union

from pyTooling.Common      import StringEnum, getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Sphinx      import SphinxExtensionError


@export
class SchemaModelError(SphinxExtensionError):
	"""Base-class of the exceptions raised by the model of a schema."""


@export
class DuplicateTypeError(SchemaModelError):
	"""The exception raised, if a schema has a type of the same identifier already."""


@export
class TypeKind(StringEnum):
	"""What a type of a schema is. A member's value is the name the schema language gives it."""

	Element =     "element"      #: XML: a global element, thus a document's root or the target of a reference.
	ComplexType = "complexType"  #: XML: a type with attributes and child elements.
	SimpleType =  "simpleType"   #: XML: a restricted, listed or united simple type.
	Enumeration = "enumeration"  #: A type listing its values.
	Object =      "object"       #: JSON: an object with properties.
	OneOf =       "oneOf"        #: JSON: an object with one of its properties.
	Map =         "map"          #: JSON: an object with properties of any name, whose values have the same type.
	Array =       "array"        #: JSON: an array of objects.
	Tuple =       "tuple"        #: JSON: an array of listed items, whose types depend on their positions.
	Value =       "value"        #: JSON: any other type: a restricted value or a union.


@export
class DerivationKind(StringEnum):
	"""How a type is derived from its base type."""

	Extension =    "extends"      #: The type adds members to those of its base type.
	Restriction =  "restricts"    #: The type narrows its base type.
	Substitution = "substitutes"  #: XML: the element can be used in place of another global element.


@export
class ConstraintKind(StringEnum):
	"""What an identity constraint states. A member's value is the name the schema language gives it."""

	Key =          "key"     #: The fields are present and unique.
	KeyReference = "keyref"  #: The fields have the values of a key.
	Unique =       "unique"  #: The fields are unique, if they are present.


@export
class MemberKind(Enum):
	"""What a member of a type is."""

	Attribute =   0  #: XML: an attribute.
	Element =     1  #: XML: a child element. JSON: a property.
	Text =        2  #: XML: the text of an element with simple content.
	Wildcard =    3  #: Any other element, attribute or property.
	Value =       4  #: A value of an enumeration.
	Restriction = 5  #: A restriction of a simple type: its keyword as name, and its value as type name.
	Unnamed =     6  #: A type without a member's name: a global element's type, a list's item or an alternative.


@export
class CompositorKind(StringEnum):
	"""How the content of a compositor is combined. A member's value is the name the schema language gives it."""

	Sequence = "sequence"  #: XML: each of the content, in this order.
	Choice =   "choice"    #: XML: one of the content.
	All =      "all"       #: XML: each of the content, in any order.
	Union =    "union"     #: XML: a value of one of the simple types.
	AllOf =    "allOf"     #: JSON: every schema applies.
	AnyOf =    "anyOf"     #: JSON: at least one schema applies.
	OneOf =    "oneOf"     #: JSON: exactly one schema applies.


@export
class BaseWithOccurrence(metaclass=ExtendedType, slots=True):
	"""
	Base-class for the content of a type, which occurs a number of times.

	A derived class adds itself to the content of its parent, after it checked its parameters.
	"""

	_parent:  Nullable[Union[SchemaType, SchemaCompositor]]  #: The type or compositor holding it.
	_minimum: Nullable[int]                                  #: Smallest number of occurrences.
	_maximum: Nullable[int]                                  #: Largest number of occurrences, or ``None``.

	def __init__(
		self,
		minimum: Nullable[int] = 1,
		maximum: Nullable[int] = 1,
		*,
		parent:  Nullable[Union[SchemaType, SchemaCompositor]] = None
	) -> None:
		"""
		Initializes the content of a type with its number of occurrences.

		:param minimum:     Optional, smallest number of occurrences, or ``None`` for content that isn't counted.
		                    Default: ``1``.
		:param maximum:     Optional, largest number of occurrences, or ``None`` for any number. Default: ``1``.
		:param parent:      Optional, the type or compositor holding it. Default: ``None``.
		:raises TypeError:  If parameter 'minimum' is not of type :class:`int`.
		:raises ValueError: If parameter 'minimum' is negative.
		:raises TypeError:  If parameter 'maximum' is not of type :class:`int`.
		:raises ValueError: If parameter 'maximum' is negative.
		:raises TypeError:  If parameter 'parent' is not of type :class:`SchemaType` or :class:`SchemaCompositor`.
		"""
		for name, limit in (
			("minimum", minimum),
			("maximum", maximum)
		):
			if limit is not None:
				if not isinstance(limit, int):
					ex = TypeError(f"Parameter '{name}' is not of type 'int'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(limit)}'.")
					raise ex
				elif limit < 0:
					ex = ValueError(f"Parameter '{name}' is negative.")
					ex.add_note(f"Got value '{limit}'.")
					raise ex

		if parent is not None and not isinstance(parent, (SchemaType, SchemaCompositor)):
			ex = TypeError("Parameter 'parent' is not of type 'SchemaType' or 'SchemaCompositor'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._parent =  parent
		self._minimum = minimum
		self._maximum = maximum

	@readonly
	def Parent(self) -> Nullable[Union[SchemaType, SchemaCompositor]]:
		"""
		Read-only property to access the type or compositor holding it (:attr:`_parent`).

		:returns: The parent, or ``None``.
		"""
		return self._parent

	@readonly
	def Minimum(self) -> Nullable[int]:
		"""
		Read-only property to access the smallest number of occurrences (:attr:`_minimum`).

		:returns: The number, or ``None`` for content that isn't counted.
		"""
		return self._minimum

	@readonly
	def Maximum(self) -> Nullable[int]:
		"""
		Read-only property to access the largest number of occurrences (:attr:`_maximum`).

		:returns: The number, or ``None`` for any number.
		"""
		return self._maximum

	@readonly
	def Occurrence(self) -> str:
		"""
		Read-only property to return the number of occurrences as a text.

		Content occurring once is ``required``, and content occurring at most once ``optional``. Any other number is written
		as number or range, e.g. ``3`` or ``2..*``.

		:returns: The text, which is empty for content that isn't counted.
		"""
		if self._minimum is None:
			return ""
		elif self._maximum == 1:
			return "optional" if self._minimum == 0 else "required"
		elif self._minimum == self._maximum:
			return str(self._minimum)

		return f"{self._minimum}..{'*' if self._maximum is None else self._maximum}"


@export
class SchemaMember(BaseWithOccurrence):
	"""A member of a type: an attribute, a child element, a value, or a restriction."""

	_kind:     MemberKind            #: What the member is.
	_name:     str                   #: The member's name.
	_typeName: str                   #: The name of the member's type.
	_type:     Nullable[SchemaType]  #: The member's type, if it's a type of the schema.
	_default:  Nullable[str]         #: The default value.
	_isFixed:  bool                  #: ``True``, if the default value is the only one.

	def __init__(
		self,
		kind:       MemberKind,
		name:       str,
		typeName:   str = "",
		schemaType: Nullable[SchemaType] = None,
		minimum:    Nullable[int] = 1,
		maximum:    Nullable[int] = 1,
		default:    Nullable[str] = None,
		isFixed:    bool = False,
		*,
		parent:     Nullable[Union[SchemaType, SchemaCompositor]] = None
	) -> None:
		"""
		Initializes a member of a type.

		:param kind:        What the member is.
		:param name:        The member's name; empty for an unnamed type.
		:param typeName:    Optional, the name of the member's type. Default: an empty text.
		:param schemaType:  Optional, the member's type, if it's a type of the schema. Default: ``None``.
		:param minimum:     Optional, smallest number of occurrences, or ``None`` for a member that isn't counted.
		                    Default: ``1``.
		:param maximum:     Optional, largest number of occurrences, or ``None`` for any number. Default: ``1``.
		:param default:     Optional, the default value. Default: ``None``.
		:param isFixed:     Optional, if ``True``, the default value is the only one. Default: ``False``.
		:param parent:      Optional, the type or compositor holding the member. Default: ``None``.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`MemberKind`.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'typeName' is None.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		:raises TypeError:  If parameter 'schemaType' is not of type :class:`SchemaType`.
		:raises TypeError:  If parameter 'minimum' is not of type :class:`int`.
		:raises ValueError: If parameter 'minimum' is negative.
		:raises TypeError:  If parameter 'maximum' is not of type :class:`int`.
		:raises ValueError: If parameter 'maximum' is negative.
		:raises TypeError:  If parameter 'default' is not of type :class:`str`.
		:raises ValueError: If parameter 'isFixed' is None.
		:raises TypeError:  If parameter 'isFixed' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`SchemaType` or :class:`SchemaCompositor`.
		"""
		super().__init__(minimum, maximum, parent=parent)

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, MemberKind):
			ex = TypeError("Parameter 'kind' is not of type 'MemberKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		for parameterName, text in (
			("name",     name),
			("typeName", typeName)
		):
			if text is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(text, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex

		if schemaType is not None and not isinstance(schemaType, SchemaType):
			ex = TypeError("Parameter 'schemaType' is not of type 'SchemaType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(schemaType)}'.")
			raise ex

		if default is not None and not isinstance(default, str):
			ex = TypeError("Parameter 'default' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(default)}'.")
			raise ex

		if isFixed is None:
			raise ValueError("Parameter 'isFixed' is None.")
		elif not isinstance(isFixed, bool):
			ex = TypeError("Parameter 'isFixed' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isFixed)}'.")
			raise ex

		self._kind =     kind
		self._name =     name
		self._typeName = typeName
		self._type =     schemaType
		self._default =  default
		self._isFixed =  isFixed

		if parent is not None:
			parent._content.append(self)

	@readonly
	def Kind(self) -> MemberKind:
		"""
		Read-only property to access what the member is (:attr:`_kind`).

		:returns: The kind.
		"""
		return self._kind

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the member's name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def TypeName(self) -> str:
		"""
		Read-only property to access the name of the member's type (:attr:`_typeName`).

		:returns: The type's name, or an empty text.
		"""
		return self._typeName

	@readonly
	def Type(self) -> Nullable[SchemaType]:
		"""
		Read-only property to access the member's type (:attr:`_type`).

		:returns: The type, or ``None``, if it isn't a type of the schema.
		"""
		return self._type

	@readonly
	def Default(self) -> Nullable[str]:
		"""
		Read-only property to access the default value (:attr:`_default`).

		:returns: The value, or ``None``.
		"""
		return self._default

	@readonly
	def IsFixed(self) -> bool:
		"""
		Read-only property to access whether the default value is the only one (:attr:`_isFixed`).

		:returns: ``True``, if the member has no other value.
		"""
		return self._isFixed


@export
class SchemaCompositor(BaseWithOccurrence):
	"""A sequence, choice or union in a type's content, holding members and further compositors."""

	_kind:    CompositorKind                               #: How the content is combined.
	_name:    Nullable[str]                                #: The name of the group the content is taken from.
	_content: list[Union[SchemaMember, SchemaCompositor]]  #: The members and compositors, in their order.

	def __init__(
		self,
		kind:    CompositorKind,
		name:    Nullable[str] = None,
		minimum: Nullable[int] = 1,
		maximum: Nullable[int] = 1,
		*,
		parent:  Nullable[Union[SchemaType, SchemaCompositor]] = None
	) -> None:
		"""
		Initializes a compositor without content.

		:param kind:        How the content is combined.
		:param name:        Optional, the name of the group the content is taken from. Default: ``None``.
		:param minimum:     Optional, smallest number of occurrences. Default: ``1``.
		:param maximum:     Optional, largest number of occurrences, or ``None`` for any number. Default: ``1``.
		:param parent:      Optional, the type or compositor holding the compositor. Default: ``None``.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`CompositorKind`.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises TypeError:  If parameter 'minimum' is not of type :class:`int`.
		:raises ValueError: If parameter 'minimum' is negative.
		:raises TypeError:  If parameter 'maximum' is not of type :class:`int`.
		:raises ValueError: If parameter 'maximum' is negative.
		:raises TypeError:  If parameter 'parent' is not of type :class:`SchemaType` or :class:`SchemaCompositor`.
		"""
		super().__init__(minimum, maximum, parent=parent)

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, CompositorKind):
			ex = TypeError("Parameter 'kind' is not of type 'CompositorKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		if name is not None and not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		self._kind =    kind
		self._name =    name
		self._content = []

		if parent is not None:
			parent._content.append(self)

	@readonly
	def Kind(self) -> CompositorKind:
		"""
		Read-only property to access how the content is combined (:attr:`_kind`).

		:returns: The kind.
		"""
		return self._kind

	@readonly
	def Name(self) -> Nullable[str]:
		"""
		Read-only property to access the name of the group the content is taken from (:attr:`_name`).

		:returns: The name, or ``None``.
		"""
		return self._name

	@readonly
	def Content(self) -> tuple[Union[SchemaMember, SchemaCompositor], ...]:
		"""
		Read-only property to return the members and compositors (:attr:`_content`).

		:returns: A tuple containing the members and compositors, in their order.
		"""
		return tuple(self._content)


@export
class SchemaConstraint(metaclass=ExtendedType, slots=True):
	"""An identity constraint: some fields of the selected elements identify them, or refer to such elements."""

	_parent:   Nullable[SchemaType]  #: The type holding it.
	_kind:     ConstraintKind        #: What the constraint states.
	_name:     str                   #: The constraint's name.
	_selector: str                   #: The path of the selected elements.
	_fields:   tuple[str, ...]       #: The paths of the fields, relative to a selected element.
	_keyName:  Nullable[str]         #: The name of the key a reference refers to.

	def __init__(
		self,
		kind:     ConstraintKind,
		name:     str,
		selector: str,
		fields:   Iterable[str],
		keyName:  Nullable[str] = None,
		*,
		parent:   Nullable[SchemaType] = None
	) -> None:
		"""
		Initializes an identity constraint.

		:param kind:        What the constraint states.
		:param name:        The constraint's name.
		:param selector:    The path of the selected elements.
		:param fields:      The paths of the fields, relative to a selected element.
		:param keyName:     Optional, the name of the key a reference refers to. Default: ``None``.
		:param parent:      Optional, the type holding the constraint. Default: ``None``.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`ConstraintKind`.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'selector' is None.
		:raises TypeError:  If parameter 'selector' is not of type :class:`str`.
		:raises ValueError: If parameter 'fields' is None.
		:raises TypeError:  If parameter 'fields' is a string or not iterable.
		:raises TypeError:  If an element of parameter 'fields' is not of type :class:`str`.
		:raises TypeError:  If parameter 'keyName' is not of type :class:`str`.
		:raises TypeError:  If parameter 'parent' is not of type :class:`SchemaType`.
		"""
		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, ConstraintKind):
			ex = TypeError("Parameter 'kind' is not of type 'ConstraintKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		for parameterName, text in (
			("name",     name),
			("selector", selector)
		):
			if text is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(text, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex

		if fields is None:
			raise ValueError("Parameter 'fields' is None.")
		elif isinstance(fields, str) or not isinstance(fields, Iterable):
			ex = TypeError("Parameter 'fields' is not an iterable of paths.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fields)}'.")
			raise ex

		fieldList = []
		for field in fields:
			if not isinstance(field, str):
				ex = TypeError("An element of parameter 'fields' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(field)}'.")
				raise ex

			fieldList.append(field)

		if keyName is not None and not isinstance(keyName, str):
			ex = TypeError("Parameter 'keyName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(keyName)}'.")
			raise ex

		if parent is not None and not isinstance(parent, SchemaType):
			ex = TypeError("Parameter 'parent' is not of type 'SchemaType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
			raise ex

		self._parent =   parent
		self._kind =     kind
		self._name =     name
		self._selector = selector
		self._fields =   tuple(fieldList)
		self._keyName =  keyName

		if parent is not None:
			parent._constraints.append(self)

	@readonly
	def Parent(self) -> Nullable[SchemaType]:
		"""
		Read-only property to access the type holding the constraint (:attr:`_parent`).

		:returns: The type, or ``None``.
		"""
		return self._parent

	@readonly
	def Kind(self) -> ConstraintKind:
		"""
		Read-only property to access what the constraint states (:attr:`_kind`).

		:returns: The kind.
		"""
		return self._kind

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the constraint's name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Selector(self) -> str:
		"""
		Read-only property to access the path of the selected elements (:attr:`_selector`).

		:returns: The path.
		"""
		return self._selector

	@readonly
	def Fields(self) -> tuple[str, ...]:
		"""
		Read-only property to access the paths of the fields (:attr:`_fields`).

		:returns: A tuple containing the paths, relative to a selected element.
		"""
		return self._fields

	@readonly
	def KeyName(self) -> Nullable[str]:
		"""
		Read-only property to access the name of the key a reference refers to (:attr:`_keyName`).

		:returns: The name, or ``None``, if the constraint isn't a reference.
		"""
		return self._keyName


@export
class SchemaType(metaclass=ExtendedType, slots=True):
	"""A type of a schema, drawn as a box."""

	_parent:        Nullable[Schema]                             #: The schema.
	_id:            str                                          #: Identifies the type in the schema.
	_name:          str                                          #: The type's name.
	_kind:          TypeKind                                     #: What the type is.
	_isAbstract:    bool                                         #: ``True``, if no document can use the type itself.
	_derivation:    Nullable[DerivationKind]                     #: How the type is derived from its base type.
	_baseName:      str                                          #: The name of the base type.
	_baseType:      Nullable[SchemaType]                         #: The base type, if it's a type of the schema.
	_documentation: str                                          #: What the schema says about the type.
	_constraints:   list[SchemaConstraint]                       #: The identity constraints, in their order.
	_content:       list[Union[SchemaMember, SchemaCompositor]]  #: The members and compositors, in their order.

	def __init__(
		self,
		identifier:    str,
		name:          str,
		kind:          TypeKind,
		isAbstract:    bool = False,
		documentation: str = "",
		*,
		parent:        Nullable[Schema] = None
	) -> None:
		"""
		Initializes a type without members and without base type.

		:param identifier:          Identifies the type in the schema.
		:param name:                The type's name.
		:param kind:                What the type is.
		:param isAbstract:          Optional, if ``True``, no document can use the type itself. Default: ``False``.
		:param documentation:       Optional, what the schema says about the type. Default: an empty text.
		:param parent:              Optional, the schema. Default: ``None``.
		:raises ValueError:         If parameter 'identifier' is None.
		:raises TypeError:          If parameter 'identifier' is not of type :class:`str`.
		:raises ValueError:         If parameter 'name' is None.
		:raises TypeError:          If parameter 'name' is not of type :class:`str`.
		:raises ValueError:         If parameter 'kind' is None.
		:raises TypeError:          If parameter 'kind' is not of type :class:`TypeKind`.
		:raises ValueError:         If parameter 'isAbstract' is None.
		:raises TypeError:          If parameter 'isAbstract' is not of type :class:`bool`.
		:raises ValueError:         If parameter 'documentation' is None.
		:raises TypeError:          If parameter 'documentation' is not of type :class:`str`.
		:raises TypeError:          If parameter 'parent' is not of type :class:`Schema`.
		:raises DuplicateTypeError: If the schema has a type of this identifier already.
		"""
		for parameterName, text in (
			("identifier",    identifier),
			("name",          name),
			("documentation", documentation)
		):
			if text is None:
				raise ValueError(f"Parameter '{parameterName}' is None.")
			elif not isinstance(text, str):
				ex = TypeError(f"Parameter '{parameterName}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(text)}'.")
				raise ex

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, TypeKind):
			ex = TypeError("Parameter 'kind' is not of type 'TypeKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		if isAbstract is None:
			raise ValueError("Parameter 'isAbstract' is None.")
		elif not isinstance(isAbstract, bool):
			ex = TypeError("Parameter 'isAbstract' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isAbstract)}'.")
			raise ex

		if parent is not None:
			if not isinstance(parent, Schema):
				ex = TypeError("Parameter 'parent' is not of type 'Schema'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(parent)}'.")
				raise ex
			elif identifier in parent:
				ex = DuplicateTypeError("Schema has a type of this identifier already.")
				ex.add_note(f"Got identifier '{identifier}'.")
				raise ex

		self._parent =        parent
		self._id =            identifier
		self._name =          name
		self._kind =          kind
		self._isAbstract =    isAbstract
		self._derivation =    None
		self._baseName =      ""
		self._baseType =      None
		self._documentation = documentation
		self._constraints =   []
		self._content =       []

		if parent is not None:
			parent._types[identifier] = self

	@readonly
	def Parent(self) -> Nullable[Schema]:
		"""
		Read-only property to access the schema (:attr:`_parent`).

		:returns: The schema, or ``None``.
		"""
		return self._parent

	@readonly
	def ID(self) -> str:
		"""
		Read-only property to access what identifies the type in the schema (:attr:`_id`).

		:returns: The identifier.
		"""
		return self._id

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the type's name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Kind(self) -> TypeKind:
		"""
		Read-only property to access what the type is (:attr:`_kind`).

		:returns: The kind.
		"""
		return self._kind

	@readonly
	def IsAbstract(self) -> bool:
		"""
		Read-only property to access whether no document can use the type itself (:attr:`_isAbstract`).

		:returns: ``True``, if only derived types are used.
		"""
		return self._isAbstract

	@readonly
	def Derivation(self) -> Nullable[DerivationKind]:
		"""
		Read-only property to access how the type is derived from its base type (:attr:`_derivation`).

		:returns: The derivation, or ``None`` without a base type.
		"""
		return self._derivation

	@readonly
	def BaseName(self) -> str:
		"""
		Read-only property to access the name of the base type (:attr:`_baseName`).

		:returns: The name, which is empty without a base type.
		"""
		return self._baseName

	@readonly
	def BaseType(self) -> Nullable[SchemaType]:
		"""
		Read-only property to access the base type (:attr:`_baseType`).

		:returns: The type, or ``None``, if it isn't a type of the schema.
		"""
		return self._baseType

	@readonly
	def Documentation(self) -> str:
		"""
		Read-only property to access what the schema says about the type (:attr:`_documentation`).

		:returns: The text, which is empty, if it says nothing.
		"""
		return self._documentation

	@readonly
	def Constraints(self) -> tuple[SchemaConstraint, ...]:
		"""
		Read-only property to return the identity constraints (:attr:`_constraints`).

		:returns: A tuple containing the constraints, in their order.
		"""
		return tuple(self._constraints)

	@readonly
	def Content(self) -> tuple[Union[SchemaMember, SchemaCompositor], ...]:
		"""
		Read-only property to return the members and compositors (:attr:`_content`).

		:returns: A tuple containing the members and compositors, in their order.
		"""
		return tuple(self._content)

	def DeriveFrom(self, derivation: DerivationKind, baseName: str, baseType: Nullable[SchemaType] = None) -> None:
		"""
		State the type's base type.

		:param derivation:  How the type is derived from its base type.
		:param baseName:    The name of the base type.
		:param baseType:    Optional, the base type, if it's a type of the schema. Default: ``None``.
		:raises ValueError: If parameter 'derivation' is None.
		:raises TypeError:  If parameter 'derivation' is not of type :class:`DerivationKind`.
		:raises ValueError: If parameter 'baseName' is None.
		:raises TypeError:  If parameter 'baseName' is not of type :class:`str`.
		:raises TypeError:  If parameter 'baseType' is not of type :class:`SchemaType`.
		"""
		if derivation is None:
			raise ValueError("Parameter 'derivation' is None.")
		elif not isinstance(derivation, DerivationKind):
			ex = TypeError("Parameter 'derivation' is not of type 'DerivationKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(derivation)}'.")
			raise ex

		if baseName is None:
			raise ValueError("Parameter 'baseName' is None.")
		elif not isinstance(baseName, str):
			ex = TypeError("Parameter 'baseName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(baseName)}'.")
			raise ex

		if baseType is not None and not isinstance(baseType, SchemaType):
			ex = TypeError("Parameter 'baseType' is not of type 'SchemaType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(baseType)}'.")
			raise ex

		self._derivation = derivation
		self._baseName =   baseName
		self._baseType =   baseType


@export
class Schema(metaclass=ExtendedType, slots=True):
	"""The types of a schema."""

	_types: dict[str, SchemaType]  #: The types by their identifiers, in the order they were found.

	def __init__(self) -> None:
		"""
		Initializes a schema without types.
		"""
		self._types = {}

	@readonly
	def Types(self) -> tuple[SchemaType, ...]:
		"""
		Read-only property to return the schema's types (:attr:`_types`).

		:returns: A tuple containing the types, in the order they were found.
		"""
		return tuple(self._types.values())

	def __contains__(self, identifier: str) -> bool:
		"""
		Return whether the schema has a type of an identifier.

		:param identifier: The identifier.
		:returns:          ``True``, if a type has this identifier.
		"""
		return identifier in self._types
