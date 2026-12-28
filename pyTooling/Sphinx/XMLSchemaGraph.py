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
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
A Sphinx directive drawing the types of an XML schema, and the reader of the schema.

:class:`XMLSchemaReader` reads a schema file with :mod:`xmlschema` into the model of
:mod:`pyTooling.Sphinx.SchemaModel`, which the directive :class:`XMLSchemaGraph` draws:

.. code-block:: ReST

   .. xmlschema-graph:: ../../pyTooling/Resources/TestReport-v0.1.xsd
      :caption: The types of TestReport-v0.1.xsd.

.. attention::

   :mod:`xmlschema` is imported when the directive **runs**, not when this module is imported, so a project using the
   extension for its roles alone doesn't need it installed.

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaGraph`
      |rarr| The directive's base-class, shared by every schema language.
   :mod:`pyTooling.Sphinx.SchemaDrawing`
      |rarr| The boxes, and the layout and drawing of the graph.
"""
from __future__                   import annotations

from pathlib                      import Path
from re                           import escape as re_escape, sub as re_sub
from typing                       import TYPE_CHECKING, Optional as Nullable, Union

from pyTooling.Common             import getFullyQualifiedName
from pyTooling.Decorators         import export
from pyTooling.Exceptions         import MissingDependencyError
from pyTooling.MetaClasses        import ExtendedType
from pyTooling.Sphinx.SchemaGraph import SchemaDiagram
from pyTooling.Sphinx.SchemaModel import CompositorKind, ConstraintKind, DerivationKind, MemberKind, Schema, \
                                         SchemaCompositor, SchemaConstraint, SchemaMember, SchemaType, TypeKind

if TYPE_CHECKING:  # pragma: no cover
	from xmlschema            import XMLSchema
	from xmlschema.validators import XsdAnyAttribute, XsdAnyElement, XsdAttribute, XsdComplexType, XsdComponent, \
	                                 XsdElement, XsdGroup, XsdSimpleType, XsdType


__all__ = ["XSD_NAMESPACE"]

XSD_NAMESPACE = "http://www.w3.org/2001/XMLSchema"
"""The namespace of the builtin types."""


@export
class XMLSchemaReader(metaclass=ExtendedType, slots=True):
	"""
	Reads an XML schema into the model of a schema graph.

	Every global element and every global type of the schema is a type of the model, and every type they refer to, also
	an anonymous one: it's named by the element or attribute using it. A builtin type is only named, with the prefix
	``xsd:``.

	An identity constraint (``key``, ``keyref``, ``unique``) belongs to the global element or the anonymous type of the
	element stating it. An element of a named type has no type of its own: its constraints belong to the type containing
	the element, and their paths start with the element's name. An element of a substitution group is derived from the
	group's head.
	"""

	_xmlSchema: XMLSchema                              #: The schema, as :mod:`xmlschema` reads it.
	_schema:    Schema                                 #: The model.
	_types:     dict[XsdComponent, SchemaType]         #: The model's types by the schema's component.
	_unread:    list[tuple[XsdComponent, SchemaType]]  #: The types whose members aren't read yet.

	def __init__(self, schemaFile: Path) -> None:
		"""
		Initializes a reader by opening an XML schema.

		:param schemaFile:              Path of the schema to read.
		:raises ValueError:             If parameter 'schemaFile' is None.
		:raises TypeError:              If parameter 'schemaFile' is not of type :class:`~pathlib.Path`.
		:raises MissingDependencyError: If :mod:`xmlschema` isn't installed.
		"""
		if schemaFile is None:
			raise ValueError("Parameter 'schemaFile' is None.")
		elif not isinstance(schemaFile, Path):
			ex = TypeError("Parameter 'schemaFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(schemaFile)}'.")
			raise ex

		try:
			from xmlschema import XMLSchema
		except ImportError as ex:  # pragma: no cover
			raise MissingDependencyError(dependency="xmlschema", package="pyTooling.Sphinx") from ex

		self._xmlSchema = XMLSchema(str(schemaFile))
		self._schema =    Schema()
		self._types =     {}
		self._unread =    []

	def Read(self) -> Schema:
		"""
		Read the schema's global elements and types, and the types they refer to.

		:returns: The model.
		"""
		for element in self._xmlSchema.elements.values():
			self._CreateElement(element)

		for xsdType in self._xmlSchema.types.values():
			self._CreateType(xsdType)

		# Reading the members of a type appends the types they refer to.
		for component, schemaType in self._unread:
			xsdType = component.type if schemaType.Kind is TypeKind.Element else component
			if xsdType.is_complex() and (xsdType is component or xsdType.name is None):
				self._ReadComplexType(xsdType, schemaType)
			elif xsdType is component:
				self._ReadSimpleType(xsdType, schemaType)
			else:
				self._CreateMember(MemberKind.Unnamed, "", xsdType, (None, None), schemaType)

		self._unread.clear()

		return self._schema

	def _Name(self, component: XsdComponent) -> str:
		"""
		Return the name of a component as a drawing writes it.

		:param component: The element, attribute, group or type.
		:returns:         The local name in the schema's namespace, the local name with a prefix in another one, or an empty
		                  text for an anonymous type.
		"""
		if component.name is None:
			return ""
		elif component.name.startswith(f"{{{XSD_NAMESPACE}}}"):
			return f"xsd:{component.local_name}"
		elif component.name == component.local_name or component.target_namespace == self._xmlSchema.target_namespace:
			return component.local_name

		return component.prefixed_name

	def _CreateElement(self, element: XsdElement) -> SchemaType:
		"""
		Return the type of the model for a global element, created on the first call.

		:param element: The global element.
		:returns:       The type of kind :attr:`TypeKind.Element <pyTooling.Sphinx.SchemaModel.TypeKind.Element>`.
		"""
		if (schemaType := self._types.get(element, None)) is None:
			name =       self._Name(element)
			schemaType = SchemaType(
				f"<{name}>", name, TypeKind.Element, element.abstract, self._Documentation(element), parent=self._schema
			)
			self._types[element] = schemaType
			self._unread.append((element, schemaType))
			self._CreateConstraints(element, schemaType)
			if element.substitution_group is not None:
				head = self._CreateElement(self._xmlSchema.maps.elements[element.substitution_group])
				schemaType.DeriveFrom(DerivationKind.Substitution, head.Name, head)

		return schemaType

	def _CreateConstraints(self, element: XsdElement, schemaType: SchemaType, elementName: str = "") -> None:
		"""
		Create the identity constraints of an element.

		The prefix of the schema's namespace is left out in their paths, as in the names of elements.

		:param element:     The element.
		:param schemaType:  The type of the model holding the constraints.
		:param elementName: Optional, the element's name, which the path of the selected elements starts with, if the type
		                    contains the element. Default: an empty text.
		"""
		namespaces = self._xmlSchema.namespaces.items()
		prefixes =   [prefix for prefix, uri in namespaces if prefix != "" and uri == self._xmlSchema.target_namespace]

		def removePrefix(path: str) -> str:
			"""
			Nested function removing the prefix of the schema's namespace.

			:param path: The path.
			:returns:    The path without prefix.
			"""
			for prefix in prefixes:
				path = re_sub(rf"(?<![\w.-]){re_escape(prefix)}:", "", path)

			return path

		for identity in element.identities:
			kind =     ConstraintKind(identity.elem.tag.rpartition("}")[2])
			selector = removePrefix(identity.selector.path)
			if elementName != "":
				paths =    (path.strip() for path in selector.split("|"))
				selector = "|".join(
					elementName if path == "." else f"{elementName}{path[1:] if path.startswith('./') else f'/{path}'}"
					for path in paths
				)

			SchemaConstraint(
				kind, identity.local_name, selector, [removePrefix(field.path) for field in identity.fields],
				identity.refer.local_name if kind is ConstraintKind.KeyReference else None, parent=schemaType
			)

	def _CreateType(self, xsdType: XsdType, user: str = "", parentID: str = "") -> Nullable[SchemaType]:
		"""
		Return the type of the model for a type, created on the first call.

		:param xsdType:  The type.
		:param user:     Optional, the name of the element or attribute using the type, which names an anonymous type.
		                 Default: an empty text.
		:param parentID: Optional, the identifier of the type holding this element or attribute. Default: an empty text.
		:returns:        The type, or ``None`` for a builtin type.
		"""
		if xsdType.name is not None and xsdType.name.startswith(f"{{{XSD_NAMESPACE}}}"):
			return None

		if (schemaType := self._types.get(xsdType, None)) is None:
			if xsdType.is_complex():
				kind = TypeKind.ComplexType
			elif xsdType.enumeration is None:
				kind = TypeKind.SimpleType
			else:
				kind = TypeKind.Enumeration

			name =       self._Name(xsdType) or user
			identifier = f"{parentID}/{name}" if xsdType.name is None else name
			while identifier in self._schema:
				identifier += "'"

			schemaType = SchemaType(
				identifier, name, kind, xsdType.abstract, self._Documentation(xsdType), parent=self._schema
			)
			self._types[xsdType] = schemaType
			self._unread.append((xsdType, schemaType))

		return schemaType

	def _CreateMember(
		self,
		kind:       MemberKind,
		name:       str,
		xsdType:    XsdType,
		occurrence: tuple[Nullable[int], Nullable[int]],
		parent:     Union[SchemaType, SchemaCompositor],
		component:  Nullable[Union[XsdElement, XsdAttribute]] = None
	) -> None:
		"""
		Create a member of a type with the type it refers to.

		:param kind:       What the member is.
		:param name:       The member's name.
		:param xsdType:    The member's type.
		:param occurrence: The smallest and the largest number of occurrences.
		:param parent:     The type or compositor holding the member.
		:param component:  Optional, the element or attribute, which has a default value. Default: ``None``.
		"""
		owner = parent
		while isinstance(owner, SchemaCompositor):
			owner = owner.Parent

		if kind is MemberKind.Element and component.ref is not None and (
			(xsdType.is_complex() and xsdType.name is None) or component.ref.name in self._xmlSchema.maps.substitution_groups
		):
			schemaType = self._CreateElement(component.ref)
			typeName =   schemaType.Name
		else:
			isCreated =  xsdType not in self._types
			schemaType = self._CreateType(xsdType, name or owner.Name, owner.ID)
			typeName =   self._Name(xsdType)
			if kind is MemberKind.Element and component.ref is None:
				if typeName != "":
					self._CreateConstraints(component, owner, name)
				elif isCreated:
					self._CreateConstraints(component, schemaType)

		default = None
		isFixed = False
		if component is not None:
			isFixed = component.fixed is not None
			default = component.fixed if isFixed else component.default

		SchemaMember(kind, name, typeName, schemaType, *occurrence, default, isFixed, parent=parent)

	def _ReadComplexType(self, xsdType: XsdComplexType, schemaType: SchemaType) -> None:
		"""
		Read the attributes, the text and the child elements of a complex type.

		An extended type gets only the members it adds to its base type.

		:param xsdType:    The complex type.
		:param schemaType: The type of the model, which gets the members.
		"""
		from xmlschema.validators import XsdAnyAttribute, XsdGroup

		baseAttributes = {}
		baseContent =    None
		baseType =       xsdType.base_type
		if baseType is not None and baseType.is_complex() and (base := self._CreateType(baseType)) is not None:
			if xsdType.derivation == "extension":
				schemaType.DeriveFrom(DerivationKind.Extension, base.Name, base)
				baseAttributes = baseType.attributes
				baseContent =    baseType.content
			else:
				schemaType.DeriveFrom(DerivationKind.Restriction, base.Name, base)

		for name, attribute in xsdType.attributes.items():
			if attribute is baseAttributes.get(name, None):
				continue
			elif isinstance(attribute, XsdAnyAttribute):
				# A type restricting its base type without a wildcard has one accepting no namespace.
				if len(attribute.namespace) > 0:
					SchemaMember(MemberKind.Wildcard, "@*", self._Namespaces(attribute), None, 0, None, parent=schemaType)
			elif attribute.use != "prohibited":
				self._CreateMember(
					MemberKind.Attribute, self._Name(attribute), attribute.type,
					(1 if attribute.use == "required" else 0, 1), schemaType, attribute
				)

		content = xsdType.content
		if not isinstance(content, XsdGroup):
			if baseContent is None:
				self._CreateMember(MemberKind.Text, "text()", content, (None, None), schemaType)
		else:
			if xsdType.mixed:
				SchemaMember(MemberKind.Text, "text()", "mixed", None, None, None, parent=schemaType)

			if content is not baseContent:
				self._ReadGroup(content, schemaType, baseContent)

	def _ReadGroup(
		self,
		group:       XsdGroup,
		parent:      Union[SchemaType, SchemaCompositor],
		baseContent: Nullable[XsdGroup] = None
	) -> None:
		"""
		Read the elements and groups of a content model.

		An unnamed sequence occurring once isn't kept: its elements are put into its parent.

		:param group:       The sequence, choice, all or reference of a group.
		:param parent:      The type or compositor holding the group.
		:param baseContent: Optional, the content of a base type, which is left out. Default: ``None``.
		"""
		from xmlschema.validators import XsdAnyElement, XsdGroup

		content = group
		name =    None
		if group.ref is not None:
			name =    self._Name(group)
			content = group.ref

		kind = CompositorKind(content.model)
		if name is not None or kind is not CompositorKind.Sequence or group.occurs != (1, 1):
			parent = SchemaCompositor(kind, name, *group.occurs, parent=parent)

		for particle in content:
			if particle is baseContent:
				continue
			elif isinstance(particle, XsdGroup):
				if len(particle) > 0:
					self._ReadGroup(particle, parent)
			elif isinstance(particle, XsdAnyElement):
				SchemaMember(
					MemberKind.Wildcard, "*", self._Namespaces(particle), None, *particle.occurs, parent=parent
				)
			else:
				self._CreateMember(
					MemberKind.Element, self._Name(particle), particle.type, particle.occurs, parent, particle
				)

	def _ReadSimpleType(self, xsdType: XsdSimpleType, schemaType: SchemaType) -> None:
		"""
		Read the values of an enumeration, the restrictions of a simple type, the items of a list or the types of a union.

		:param xsdType:    The simple type.
		:param schemaType: The type of the model, which gets the members.
		"""
		from xmlschema.validators import XsdList, XsdUnion

		if isinstance(xsdType, XsdList):
			self._CreateMember(MemberKind.Unnamed, "", xsdType.item_type, (0, None), schemaType)
			return
		elif isinstance(xsdType, XsdUnion):
			union = SchemaCompositor(CompositorKind.Union, None, None, None, parent=schemaType)
			for memberType in xsdType.member_types:
				self._CreateMember(MemberKind.Unnamed, "", memberType, (None, None), union)

		if xsdType.base_type is not None:
			base = self._CreateType(xsdType.base_type, f"{schemaType.Name}'", schemaType.ID)
			schemaType.DeriveFrom(DerivationKind.Restriction, self._Name(xsdType.base_type), base)

		if schemaType.Kind is TypeKind.Enumeration:
			for value in xsdType.enumeration:
				SchemaMember(MemberKind.Value, str(value), "", None, None, None, parent=schemaType)

		for name, facet in xsdType.facets.items():
			if (localName := name.removeprefix(f"{{{XSD_NAMESPACE}}}")) == "pattern":
				for pattern in facet.regexps:
					SchemaMember(MemberKind.Restriction, localName, pattern, None, None, None, parent=schemaType)
			elif localName != "enumeration":
				SchemaMember(MemberKind.Restriction, localName, str(facet.value), None, None, None, parent=schemaType)

	def _Namespaces(self, wildcard: Union[XsdAnyElement, XsdAnyAttribute]) -> str:
		"""
		Return the namespaces a wildcard accepts.

		They are written as in the schema: ``##other``, ``##local`` for no namespace, ``##targetNamespace`` for the schema's
		own one, or the namespace's URI. :mod:`xmlschema` holds them in a set, so they are sorted.

		:param wildcard: The wildcard.
		:returns:        The namespaces, separated by spaces, or an empty text for any namespace.
		"""
		names = {"##any": "", "": "##local"}
		if self._xmlSchema.target_namespace != "":
			names[self._xmlSchema.target_namespace] = "##targetNamespace"

		return " ".join(sorted(names.get(namespace, namespace) for namespace in wildcard.namespace))

	@staticmethod
	def _Documentation(component: XsdComponent) -> str:
		"""
		Return the documentation of a component as one paragraph.

		:param component: The element or type.
		:returns:         The text with single spaces, or an empty text.
		"""
		if (annotation := component.annotation) is None:
			return ""

		return " ".join(word for element in annotation.documentation for word in "".join(element.itertext()).split())


@export
class XMLSchemaGraph(SchemaDiagram):
	"""
	The ``xmlschema-graph`` directive: an XML schema, drawn from the schema itself.

	The argument is the path of the schema relative to the document using the directive. The options are those of
	:class:`~pyTooling.Sphinx.SchemaGraph.SchemaDiagram`.
	"""

	directiveName: str = "xmlschema-graph"  #: Name the directive is invoked by.

	@classmethod
	def _ReadSchema(cls, schemaFile: Path) -> Schema:
		"""
		Read an XML schema.

		:param schemaFile: Path of the schema to read.
		:returns:          The model.
		"""
		return XMLSchemaReader(schemaFile).Read()
