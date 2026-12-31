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
The drawing of a schema: a box per type, with a row per member, and an edge from a member's row to the member's type.

A :class:`SchemaBox` shows a type's name, kind, documentation and members in rows and columns.
:class:`SchemaGraphBuilder` lays out a graph, whose vertices hold such boxes, and draws it. It's based on
:mod:`pyTooling.Sphinx.StructureGraph`.
:func:`~pyTooling.Sphinx.SchemaGraph.createSchemaGraph` creates this graph from a schema.

.. code-block:: python

   graph =  createSchemaGraph(XMLSchemaReader(Path("TestReport-v0.1.xsd")).Read())
   canvas = SchemaGraphBuilder().Draw(graph)

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaModel`
      |rarr| The model of a schema.
"""
from __future__                                 import annotations

from re                                         import Pattern, compile as re_compile
from textwrap                                   import shorten
from typing                                     import ClassVar, Hashable, Iterable, Optional as Nullable, Union

from pyTooling.Cartesian2D.Components.Structure import Compartment, Row, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle
from pyTooling.Cartesian2D.Drawing              import ArrowMarker, Fill, Font, FontStyle, Marker, RGBAColor, Stroke, \
                                                       TextAlignment
from pyTooling.Common                           import StringEnum, getFullyQualifiedName
from pyTooling.Decorators                       import export, readonly
from pyTooling.Graph                            import Edge, Vertex
from pyTooling.Graph.Layout                     import EdgeRoute, Port
from pyTooling.Sphinx.SchemaModel               import CompositorKind, MemberKind, SchemaCompositor, SchemaMember, \
                                                       SchemaType, TypeKind
from pyTooling.Sphinx.StructureGraph            import ReferenceBox, ReferenceRow, StructureGraphBuilder


__all__ = ["SCHEMA_FONT"]

SCHEMA_FONT = Font("monospace", 9)
"""The font of the names, types and occurrences in a schema's graph."""


@export
class SimpleTypes(StringEnum):
	"""How simple types are drawn, as option ``:simple-types:`` states it."""

	Boxes =        "boxes"         #: Each simple type of the schema has a box, but no builtin type.
	Enumerations = "enumerations"  #: An enumeration has a box, any other simple type is named in the member's row.
	Inline =       "inline"        #: No simple type has a box: its values or restrictions are in the member's row.

	DEFAULT = Boxes                #: Without a value, each simple type of the schema has a box.

	def HasBox(self, schemaType: SchemaType) -> bool:
		"""
		Return whether a type has a box of its own.

		:param schemaType: The type.
		:returns:          ``False`` for a simple type, which is drawn in the rows of the members using it.
		"""
		if self is SimpleTypes.Boxes:
			return True
		elif schemaType.Kind is TypeKind.Enumeration:
			return self is SimpleTypes.Enumerations

		return schemaType.Kind is not TypeKind.SimpleType and schemaType.Kind is not TypeKind.Value


@export
class SchemaRow(ReferenceRow[SchemaType]):
	"""A row in the box of a type: a member, a compositor, or the base type, and the type the row refers to."""

	_MUTED:      ClassVar[TextStyle] = TextStyle(fill=Fill(RGBAColor(118, 118, 118)))  #: Texts of less importance.
	_COMPOSITOR: ClassVar[TextStyle] = TextStyle(
		Font(SCHEMA_FONT.Family, SCHEMA_FONT.Size, fontStyle=FontStyle.Italic), Fill(RGBAColor(118, 118, 118))
	)  #: Name of a compositor, or of what else isn't a member.

	_name:       str  #: Text of the first column.
	_typeName:   str  #: Text of the second column.
	_occurrence: str  #: Text of the third column.

	def __init__(
		self,
		name:       str,
		typeName:   str = "",
		occurrence: str = "",
		schemaType: Nullable[SchemaType] = None,
		*,
		isMember:   bool = True,
		rowID:      Nullable[Hashable] = None,
		rows:       Nullable[Iterable[Row]] = None,
		isSection:  bool = False
	) -> None:
		"""
		Initializes a row from its texts.

		:param name:       Text of the first column.
		:param typeName:   Optional, text of the second column. Default: ``""``, an empty cell.
		:param occurrence: Optional, text of the third column. Default: ``""``, an empty cell.
		:param schemaType: Optional, the type the row refers to, if this type has a box. Default: ``None``, no type.
		:param isMember:   Optional, ``False`` for a compositor, the base type, and the number of values left out. Default:
		                   ``True``.
		:param rowID:      Optional, ID of the row, unique in its box. Default: ``None``, no ID.
		:param rows:       Optional, the rows of a compositor's content. Default: ``None``, no rows.
		:param isSection:  Optional, if ``True``, a line is above the row. Default: ``False``.
		"""
		muted = None if isMember else self._MUTED
		super().__init__(
			(
				None if name == "" else TextCell(name, None if isMember else self._COMPOSITOR),
				None if typeName == "" else TextCell(typeName, self._MUTED if schemaType is None else None),
				None if occurrence == "" else TextCell(occurrence, muted, alignment=TextAlignment.Right)
			),
			None if schemaType is None else (schemaType, ),
			rowID=rowID, rows=rows, isSection=isSection
		)

		self._name =       name
		self._typeName =   typeName
		self._occurrence = occurrence

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the text of the first column (:attr:`_name`).

		:returns: The name of the member or compositor, or an empty string for an empty cell.
		"""
		return self._name

	@readonly
	def TypeName(self) -> str:
		"""
		Read-only property to access the text of the second column (:attr:`_typeName`).

		:returns: The type's name, or a description of the type, or an empty string for an empty cell.
		"""
		return self._typeName

	@readonly
	def Occurrence(self) -> str:
		"""
		Read-only property to access the text of the third column (:attr:`_occurrence`).

		:returns: The occurrence, or an empty string for an empty cell.
		"""
		return self._occurrence

	@readonly
	def Type(self) -> Nullable[SchemaType]:
		"""
		Read-only property to return the type the row refers to.

		:returns: The type, or ``None``, if the row refers to no type, or this type has no box.
		"""
		return self._types[0] if len(self._types) > 0 else None


@export
class SchemaBox(ReferenceBox[SchemaType]):
	"""
	The box of a type: a header with its name and kind, its documentation, and a row per member.

	The rows of a compositor's content are nested in the compositor's row. A row referring to a type has an ID.
	"""

	_HEADER_FILLS: ClassVar[dict[TypeKind, Fill]] = {
		TypeKind.Element:     Fill(RGBAColor(230, 159, 0, 0.35)),
		TypeKind.ComplexType: Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.Object:      Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.Map:         Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.Array:       Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.Tuple:       Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.OneOf:       Fill(RGBAColor(204, 121, 167, 0.35)),
		TypeKind.SimpleType:  Fill(RGBAColor(0, 158, 115, 0.25)),
		TypeKind.Enumeration: Fill(RGBAColor(86, 180, 233, 0.35)),
		TypeKind.Value:       Fill(RGBAColor(0, 158, 115, 0.25)),
	}  #: Color of a box' header, by the kind of the type.
	_TYPE_TEXT:    ClassVar[Pattern[str]] = re_compile(
		r"(?P<prefix>(?:\(|map of )*)(?P<name>.*?)(?P<suffix>(?:(?:\)|\[\]).*)?)"
	)  #: A member's type: the name, and what an array or a map writes before and behind it.
	_MAXIMUM_VALUES:        ClassVar[int] = 12   #: Largest number of listed values of an enumeration.
	_MAXIMUM_DOCUMENTATION: ClassVar[int] = 150  #: Largest number of characters of a documentation.
	_MAXIMUM_TEXT:          ClassVar[int] = 32   #: Largest number of characters of a value or restriction in a row.
	_MAXIMUM_LINES:         ClassVar[int] = 4    #: Largest number of rows of a long text.

	_simpleTypes: SimpleTypes          #: How simple types are drawn.
	_baseRow:     Nullable[SchemaRow]  #: The row of the base type.

	def __init__(
		self,
		schemaType:    SchemaType,
		simpleTypes:   SimpleTypes = SimpleTypes.Boxes,
		documentation: bool = False
	) -> None:
		"""
		Initializes the box of a type by arranging its members in rows.

		:param schemaType:    The type.
		:param simpleTypes:   Optional, how simple types are drawn. Default: ``SimpleTypes.Boxes``.
		:param documentation: Optional, if ``True``, the type's documentation is written below its name. Default: ``False``.
		:raises ValueError:   If parameter 'schemaType' is None.
		:raises TypeError:    If parameter 'schemaType' is not of type :class:`~pyTooling.Sphinx.SchemaModel.SchemaType`.
		:raises ValueError:   If parameter 'simpleTypes' is None.
		:raises TypeError:    If parameter 'simpleTypes' is not of type :class:`SimpleTypes`.
		:raises ValueError:   If parameter 'documentation' is None.
		:raises TypeError:    If parameter 'documentation' is not of type :class:`bool`.
		"""
		if schemaType is None:
			raise ValueError("Parameter 'schemaType' is None.")
		elif not isinstance(schemaType, SchemaType):
			ex = TypeError("Parameter 'schemaType' is not of type 'SchemaType'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(schemaType)}'.")
			raise ex

		if simpleTypes is None:
			raise ValueError("Parameter 'simpleTypes' is None.")
		elif not isinstance(simpleTypes, SimpleTypes):
			ex = TypeError("Parameter 'simpleTypes' is not of type 'SimpleTypes'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(simpleTypes)}'.")
			raise ex

		if documentation is None:
			raise ValueError("Parameter 'documentation' is None.")
		elif not isinstance(documentation, bool):
			ex = TypeError("Parameter 'documentation' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(documentation)}'.")
			raise ex

		description = None
		if documentation and schemaType.Documentation != "":
			description = shorten(schemaType.Documentation, self._MAXIMUM_DOCUMENTATION, placeholder=" …")

		super().__init__(
			schemaType,
			schemaType.ID if schemaType.Name == "" else schemaType.Name,
			f"«{'abstract ' if schemaType.IsAbstract else ''}{schemaType.Kind.value}»",
			description,
			style=StructureStyle(
				SCHEMA_FONT,
				nameFont=Font(
					SCHEMA_FONT.Family, SCHEMA_FONT.Size, bold=True,
					fontStyle=FontStyle.Italic if schemaType.IsAbstract else FontStyle.Upright
				),
				headerFill=self._HEADER_FILLS[schemaType.Kind],
				outline=None
			)
		)

		self._simpleTypes = simpleTypes
		self._baseRow =     None

		rows = []
		for constraint in schemaType.Constraints:
			text = f"{constraint.Selector} / {', '.join(constraint.Fields)}"
			if constraint.KeyName is not None:
				text += f" → {constraint.KeyName}"

			rows.extend(self._CreateLines(f"{constraint.Kind.value} {constraint.Name}", text, isMember=False))

		if schemaType.Derivation is not None:
			self._baseRow = self._CreateRow(
				schemaType.Derivation.value, schemaType.BaseName, "", schemaType.BaseType, isMember=False,
				isSection=len(rows) > 0
			)
			rows.append(self._baseRow)

		rows.extend(self._CreateRows(schemaType.Content, len(rows) > 0))
		if len(rows) > 0:
			Compartment(rows=rows, parent=self)

	@readonly
	def BaseRow(self) -> Nullable[SchemaRow]:
		"""
		Read-only property to access the row of the base type (:attr:`_baseRow`).

		:returns: The row, or ``None``, if the type has no base type.
		"""
		return self._baseRow

	def _CreateRow(
		self,
		name:       str,
		typeName:   str,
		occurrence: str,
		schemaType: Nullable[SchemaType],
		*,
		isMember:   bool = True,
		isSection:  bool = False
	) -> SchemaRow:
		"""
		Create a row, which has an ID and is one of the :attr:`References`, if it refers to a type having a box.

		:param name:       Text of the first column.
		:param typeName:   Text of the second column.
		:param occurrence: Text of the third column.
		:param schemaType: The type the row refers to, or ``None``.
		:param isMember:   Optional, ``False`` for the row of the base type. Default: ``True``.
		:param isSection:  Optional, if ``True``, a line is above the row. Default: ``False``.
		:returns:          The row.
		"""
		if schemaType is None or not self._simpleTypes.HasBox(schemaType):
			return SchemaRow(name, typeName, occurrence, isMember=isMember, isSection=isSection)

		row = SchemaRow(
			name, typeName, occurrence, schemaType, isMember=isMember, rowID=len(self._references), isSection=isSection
		)
		self._references.append(row)

		return row

	def _CreateRows(
		self,
		content:   Iterable[Union[SchemaMember, SchemaCompositor]],
		isSection: bool = False,
		isNested:  bool = False
	) -> list[SchemaRow]:
		"""
		Create a row per member and compositor, and the rows of a compositor's content.

		A compositor occurring once has no occurrence, neither has an alternative of a choice: it isn't required. In an
		object having one of its properties, a line separates these from any other property.

		:param content:   The members and compositors.
		:param isSection: Optional, if ``True``, a line is above the first row. Default: ``False``.
		:param isNested:  Optional, if ``True``, the rows are the content of a compositor, which has no sections. Default:
		                  ``False``.
		:returns:         The rows.
		"""
		rows =         []
		valueCount =   0
		hasAttribute = False
		for item in content:
			isAttribute =  isinstance(item, SchemaMember) and (item.Kind is MemberKind.Attribute or item.Name == "@*")
			isSection =    isSection or (hasAttribute and not isAttribute and not isNested)
			hasAttribute = isAttribute
			isOneOf =      getattr(item.Parent, "Kind", None) is TypeKind.OneOf
			isSection =    isSection or (isOneOf and item.Kind is MemberKind.Wildcard)
			occurrence =   item.Occurrence
			if occurrence == "required" and (
				isinstance(item, SchemaCompositor) or getattr(item.Parent, "Kind", None) is CompositorKind.Choice
			):
				occurrence = ""

			if isinstance(item, SchemaCompositor):
				name = item.Kind.value if item.Name is None else f"{item.Kind.value} {item.Name}"
				rows.append(SchemaRow(
					name, "", occurrence, isMember=False, rows=self._CreateRows(item.Content, isNested=True), isSection=isSection
				))
				isSection = False
				continue
			elif item.Kind is MemberKind.Value:
				valueCount += 1
				if valueCount > self._MAXIMUM_VALUES:
					continue
			elif item.Kind is MemberKind.Restriction:
				rows.extend(self._CreateLines(item.Name, item.TypeName, isSection=isSection))
				isSection = False
				continue

			name =     item.Name
			typeName = self._TypeText(item)
			if item.Kind is MemberKind.Attribute:
				name =     f"@{name}"
			elif item.Kind is MemberKind.Wildcard or item.Kind is MemberKind.Value:
				name =     self._Shorten(name)
			elif item.Kind is MemberKind.Unnamed:
				name =     typeName
				typeName = ""

			isMember = not (isOneOf and item.Kind is MemberKind.Unnamed)
			rows.append(self._CreateRow(name, typeName, occurrence, item.Type, isMember=isMember, isSection=isSection))
			isSection = False

		if valueCount > self._MAXIMUM_VALUES:
			rows.append(SchemaRow(f"… {valueCount - self._MAXIMUM_VALUES} more", isMember=False))

		return rows

	def _CreateLines(self, name: str, text: str, *, isMember: bool = True, isSection: bool = False) -> list[SchemaRow]:
		"""
		Create a row, whose text is continued in further rows, if it's too long.

		:param name:      Text of the first column.
		:param text:      Text of the second column. A text longer than all rows ends with ``…``.
		:param isMember:  Optional, ``False`` for the rows of a constraint. Default: ``True``.
		:param isSection: Optional, if ``True``, a line is above the first row. Default: ``False``.
		:returns:         The rows.
		"""
		length = self._MAXIMUM_TEXT
		limit =  length * self._MAXIMUM_LINES
		if len(text) > limit:
			text = f"{text[:limit - 1]}…"

		rows = [SchemaRow(name, text[:length], isMember=isMember, isSection=isSection)]
		for start in range(length, len(text), length):
			rows.append(SchemaRow("", text[start:start + length], isMember=isMember))

		return rows

	def _TypeText(self, member: SchemaMember) -> str:
		"""
		Return what the second column says about a member.

		:param member: The member.
		:returns:      The type's name, the base type of an anonymous simple type, or the kind of any other anonymous type,
		               followed by the default value. An anonymous simple type without box, and every simple type with
		               :attr:`SimpleTypes.Inline`, is described by its values or restrictions.
		"""
		schemaType = member.Type
		text =       member.TypeName
		if schemaType is not None:
			# what an array and a map write before and behind the name is kept
			match =  self._TYPE_TEXT.fullmatch(text)
			prefix = match["prefix"]
			name =   match["name"]
			suffix = match["suffix"]
			if self._simpleTypes.HasBox(schemaType):
				isSimple = schemaType.Kind is TypeKind.SimpleType or schemaType.Kind is TypeKind.Value
				name =     name or (schemaType.BaseName if isSimple else "") or schemaType.Kind.value
			elif self._simpleTypes is SimpleTypes.Inline or name == "":
				name = self._Describe(schemaType)

			text = f"{prefix}{name}{suffix}"

		if member.Default is not None:
			default = '""' if member.Default == "" else self._Shorten(member.Default)
			text +=   f" = {default}{' (fixed)' if member.IsFixed else ''}"

		return text

	def _Describe(self, schemaType: SchemaType) -> str:
		"""
		Describe a simple type in one line.

		:param schemaType: The simple type.
		:returns:          The values or types separated by ``|``, otherwise the base type's name; then the restrictions.
		"""
		names =        []
		restrictions = []
		content =      list(schemaType.Content)
		for item in content:
			if isinstance(item, SchemaCompositor):
				content.extend(item.Content)
			elif item.Kind is MemberKind.Value:
				names.append(item.Name)
			elif item.Kind is MemberKind.Unnamed:
				name = item.TypeName if item.TypeName != "" and item.Default is None else self._TypeText(item)
				names.append(name if item.Occurrence == "" else f"{name} [{item.Occurrence}]")
			elif item.Name == "pattern":
				restrictions.append(item.TypeName)
			elif item.Name != "whiteSpace":
				restrictions.append(f"{item.Name}={item.TypeName}")

		text = self._Shorten(" | ".join(names)) if len(names) > 0 else schemaType.BaseName
		if len(restrictions) == 0:
			return text

		return f"{text} {{{self._Shorten(', '.join(restrictions))}}}"

	def _Shorten(self, text: str) -> str:
		"""
		Shorten a long text.

		:param text: The text.
		:returns:    The text, or its start followed by ``…``, if it's too long.
		"""
		return text if len(text) <= self._MAXIMUM_TEXT else f"{text[:self._MAXIMUM_TEXT - 1]}…"


@export
class SchemaGraphBuilder(StructureGraphBuilder):
	"""
	Lays out a graph of :class:`SchemaBox` instances, and draws it.

	An edge to a simple type has the color of this type, and an edge to a base type has a hollow arrowhead, as in UML.
	"""

	_TYPE_STROKES: ClassVar[dict[TypeKind, Stroke]] = {
		TypeKind.SimpleType:  Stroke(1, RGBAColor(0, 158, 115)),
		TypeKind.Enumeration: Stroke(1, RGBAColor(24, 120, 175)),
		TypeKind.Value:       Stroke(1, RGBAColor(0, 158, 115))
	}  #: Edges to a type having a color of its own, by the kind of the type.
	_BASE_MARKER:  ClassVar[Marker] = ArrowMarker(filled=False)  #: Arrowhead at a base type, as in UML.

	def _RequestPort(self, vertex: Vertex, edge: Edge) -> Port:
		"""
		Return the port of an edge's end: at its row, or at the header of the type it refers to.

		If a type is referred to by derived types and by members, the edges of the derived types have a port of their own,
		as their arrowhead is another one.

		:param vertex: The vertex.
		:param edge:   The edge.
		:returns:      The port.
		"""
		if vertex is edge.Source or len({self._IsDerivation(other) for other in vertex.IterateInboundEdges()}) == 1:
			return super()._RequestPort(vertex, edge)

		box: SchemaBox = vertex.Value
		isDerivation =   self._IsDerivation(edge)
		if self._direction.IsHorizontal:
			return Port(self._typeSide, offset=(0.5 if isDerivation else 1.5) * box.RowPosition(None))
		elif isDerivation:
			return Port(self._typeSide, offset=0.15 * box.Size.Width)

		return Port(self._typeSide)

	@staticmethod
	def _IsDerivation(edge: Edge) -> bool:
		"""
		Return whether an edge refers from a derived type to its base type.

		:param edge: The edge.
		:returns:    ``True``, if the edge starts at the row of the base type.
		"""
		baseRow = edge.Source.Value.BaseRow

		return baseRow is not None and edge.Value == baseRow.ID

	def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
		"""
		Return the line of an edge, which has the color of the type it refers to, if this is a simple type.

		:param route: The edge's route.
		:returns:     The stroke.
		"""
		return self._TYPE_STROKES.get(route.Edge.Destination.Value.Type.Kind, self._edgeStroke)

	def _EdgeEndMarker(self, route: EdgeRoute) -> Marker:
		"""
		Return the arrowhead of an edge, which isn't filled, if it refers to a base type, as in UML.

		:param route: The edge's route.
		:returns:     The marker.
		"""
		return self._BASE_MARKER if self._IsDerivation(route.Edge) else super()._EdgeEndMarker(route)
