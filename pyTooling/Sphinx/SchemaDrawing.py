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

A :class:`SchemaBox` arranges a type's name, kind, documentation and members in rows and columns.
:class:`SchemaGraphBuilder` lays out a graph, whose vertices hold such boxes, and draws it.
:func:`~pyTooling.Sphinx.SchemaGraph.createSchemaGraph` creates this graph from a schema.

.. code-block:: python

   graph =  createSchemaGraph(XMLSchemaReader(Path("TestReport-v0.1.xsd")).Read())
   canvas = SchemaGraphBuilder().Draw(graph)

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaModel`
      |rarr| The model of a schema.
"""
from __future__                     import annotations

from functools                      import partial
from textwrap                       import wrap
from typing                         import ClassVar, Iterable, NamedTuple, Optional as Nullable, Sequence, Union

from pyTooling.Cartesian2D          import ArcCorner, Element2D, Offset2D, Point2D, Size2D
from pyTooling.Cartesian2D.Drawing  import Circle, CorneredPolygon, CurrentColor, Fill, Font, FontStyle, \
                                           LineSegment2D, Path, Polygon, Polyline, RGBAColor, Stroke, Text, \
                                           TextAlignment, VerticalAnchor
from pyTooling.Cartesian2D.Groups   import Canvas2D, Group2D
from pyTooling.Common               import StringEnum, getFullyQualifiedName
from pyTooling.Decorators           import export, readonly
from pyTooling.Graph                import Edge, Graph, Vertex
from pyTooling.Graph.Layout         import EdgeRoute, GraphLayout, LayoutDirection, Port, PortSide, VertexPlacement
from pyTooling.Graph.Layout.Drawing import CanvasBuilder
from pyTooling.Graph.Layout.Layered import CycleBreaking, LayeredLayout, NodePlacement
from pyTooling.MetaClasses          import ExtendedType
from pyTooling.Sphinx.SchemaModel   import CompositorKind, MemberKind, SchemaCompositor, SchemaMember, SchemaType, \
                                           TypeKind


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
class SchemaBoxRow(NamedTuple):
	"""A row in the box of a type: a member, a compositor, or the base type."""

	Indent:     int                   #: Number of compositors around the row.
	Name:       str                   #: Text of the first column.
	TypeName:   str                   #: Text of the second column.
	Occurrence: str                   #: Text of the third column.
	Type:       Nullable[SchemaType]  #: The type the row refers to, if this type has a box.
	IsMember:   bool                  #: ``False`` for a compositor, the base type, and the number of values left out.
	IsSection:  bool                  #: ``True``, if a separator is above the row.


@export
class SchemaBox(metaclass=ExtendedType, slots=True):
	"""
	The box of a type: a header with its name and kind, its documentation, and a row per member.

	The texts are in :data:`SCHEMA_FONT`, so the box' size and its columns follow from the number of characters. All
	positions are relative to the box' top left corner.
	"""

	ROW_HEIGHT:      ClassVar[float] = 1.5 * SCHEMA_FONT.Size  #: Height of a row.
	HEADER_HEIGHT:   ClassVar[float] = 1.9 * SCHEMA_FONT.Size  #: Height of the header.
	LINE_HEIGHT:     ClassVar[float] = SCHEMA_FONT.Size        #: Height of a line of the documentation.
	PADDING:         ClassVar[float] = 0.8 * SCHEMA_FONT.Size  #: Distance of a text from the box' left and right side.
	COLUMN_GAP:      ClassVar[int] = 2                         #: Characters between two columns, and of an indentation.
	SMALL:           ClassVar[float] = 0.8                     #: Size of the small font, relative to the font.
	_MAXIMUM_VALUES: ClassVar[int] = 12                        #: Largest number of listed values of an enumeration.
	_MAXIMUM_LINES:  ClassVar[int] = 4                         #: Largest number of lines of a documentation.
	_MINIMUM_WIDTH:  ClassVar[int] = 30                        #: Smallest width of a box with documentation.
	_MAXIMUM_TEXT:   ClassVar[int] = 32                        #: Largest number of characters of a value or restriction.

	_type:           SchemaType                                #: The drawn type.
	_simpleTypes:    SimpleTypes                               #: How simple types are drawn.
	_rows:           list[SchemaBoxRow]                        #: The rows, from top to bottom.
	_brackets:       list[tuple[int, int, int]]                #: Per compositor its indentation, first and last row.
	_documentation:  list[str]                                 #: Lines of the documentation.
	_typeColumn:     float                                     #: Position of the second column.
	_size:           Size2D[float]                             #: Size of the box.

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

		self._type =          schemaType
		self._simpleTypes =   simpleTypes
		self._rows =          rows = []
		self._brackets =      []
		self._documentation = []

		if schemaType.Derivation is not None:
			base = schemaType.BaseType
			rows.append(SchemaBoxRow(
				0, schemaType.Derivation.value, schemaType.BaseName, "",
				base if base is not None and simpleTypes.HasBox(base) else None, False, False
			))

		self._AddRows(schemaType.Content, 0)

		nameWidth =       max((self.COLUMN_GAP * row.Indent + len(row.Name) for row in rows), default=0)
		typeWidth =       max((len(row.TypeName) for row in rows), default=0)
		occurrenceWidth = max((len(row.Occurrence) for row in rows), default=0)
		width =           max(
			sum(width + self.COLUMN_GAP for width in (nameWidth, typeWidth, occurrenceWidth) if width > 0) - self.COLUMN_GAP,
			len(schemaType.Name) + self.COLUMN_GAP + len(self.KindLabel)
		)
		if documentation and schemaType.Documentation != "":
			width =               max(width, self._MINIMUM_WIDTH)
			self._documentation = wrap(
				schemaType.Documentation, int(width / self.SMALL), max_lines=self._MAXIMUM_LINES, placeholder=" …"
			)

		characterWidth =   SCHEMA_FONT.CharacterWidth * SCHEMA_FONT.Size
		self._typeColumn = self.PADDING + (nameWidth + self.COLUMN_GAP) * characterWidth
		self._size =       Size2D(2 * self.PADDING + width * characterWidth, self.RowPosition(len(rows) - 0.5))

	@readonly
	def Type(self) -> SchemaType:
		"""
		Read-only property to access the drawn type (:attr:`_type`).

		:returns: The type.
		"""
		return self._type

	@readonly
	def Rows(self) -> tuple[SchemaBoxRow, ...]:
		"""
		Read-only property to return the rows (:attr:`_rows`).

		:returns: A tuple containing the rows, from top to bottom.
		"""
		return tuple(self._rows)

	@readonly
	def Brackets(self) -> tuple[tuple[int, int, int], ...]:
		"""
		Read-only property to return the rows held by compositors (:attr:`_brackets`).

		:returns: A tuple containing a 3-tuple per compositor consisting of:

		          * The number of compositors around the compositor.
		          * The index of the compositor's row.
		          * The index of the last row it holds.
		"""
		return tuple(self._brackets)

	@readonly
	def Documentation(self) -> tuple[str, ...]:
		"""
		Read-only property to return the lines of the documentation (:attr:`_documentation`).

		:returns: A tuple containing the lines, which is empty, if no documentation is drawn.
		"""
		return tuple(self._documentation)

	@readonly
	def TypeColumn(self) -> float:
		"""
		Read-only property to access the horizontal position of the second column (:attr:`_typeColumn`).

		:returns: The position of the column's left side.
		"""
		return self._typeColumn

	@readonly
	def Size(self) -> Size2D[float]:
		"""
		Read-only property to access the size of the box (:attr:`_size`).

		:returns: The size.
		"""
		return self._size

	@readonly
	def KindLabel(self) -> str:
		"""
		Read-only property to return the name of the type's kind as written in the header.

		:returns: The name in guillemets, with ``abstract`` before it for an abstract type.
		"""
		return f"«{'abstract ' if self._type.IsAbstract else ''}{self._type.Kind.value}»"

	@readonly
	def HeaderHeight(self) -> float:
		"""
		Read-only property to return the height of the header with the documentation below it.

		:returns: The height.
		"""
		if len(self._documentation) == 0:
			return self.HEADER_HEIGHT

		return self.HEADER_HEIGHT + (len(self._documentation) + 0.5) * self.LINE_HEIGHT

	def RowPosition(self, index: float) -> float:
		"""
		Return the vertical position of a row's center.

		:param index: Index of the row.
		:returns:     The position.
		"""
		return self.HeaderHeight + (index + 0.5) * self.ROW_HEIGHT

	def _AddRows(self, content: Iterable[Union[SchemaMember, SchemaCompositor]], indent: int) -> None:
		"""
		Add a row per member and compositor, and the rows of a compositor's content.

		A compositor occurring once has no occurrence, neither has an alternative of a choice: it isn't required.

		:param content: The members and compositors.
		:param indent:  Number of compositors around them.
		"""
		rows =         self._rows
		valueCount =   0
		hasAttribute = False
		for index, item in enumerate(content):
			isAttribute =  isinstance(item, SchemaMember) and (item.Kind is MemberKind.Attribute or item.Name == "@*")
			isSection =    indent == 0 and len(rows) > 0 and (index == 0 or (hasAttribute and not isAttribute))
			hasAttribute = isAttribute
			occurrence =   item.Occurrence
			if occurrence == "required" and (
				isinstance(item, SchemaCompositor) or getattr(item.Parent, "Kind", None) is CompositorKind.Choice
			):
				occurrence = ""

			if isinstance(item, SchemaCompositor):
				first = len(rows)
				name =  item.Kind.value if item.Name is None else f"{item.Kind.value} {item.Name}"
				rows.append(SchemaBoxRow(indent, name, "", occurrence, None, False, isSection))
				self._AddRows(item.Content, indent + 1)
				self._brackets.append((indent, first, len(rows) - 1))
				continue
			elif item.Kind is MemberKind.Value:
				valueCount += 1
				if valueCount > self._MAXIMUM_VALUES:
					continue

			name =     f"@{item.Name}" if item.Kind is MemberKind.Attribute else item.Name
			typeName = self._TypeText(item)
			if item.Kind is MemberKind.Unnamed:
				name =     typeName
				typeName = ""

			schemaType = item.Type if item.Type is not None and self._simpleTypes.HasBox(item.Type) else None
			rows.append(SchemaBoxRow(indent, name, typeName, occurrence, schemaType, True, isSection))

		if valueCount > self._MAXIMUM_VALUES:
			more = f"… {valueCount - self._MAXIMUM_VALUES} more"
			rows.append(SchemaBoxRow(indent, more, "", "", None, False, False))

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
		if member.Kind is MemberKind.Restriction:
			text = self._Shorten(text)
		elif schemaType is not None and self._simpleTypes.HasBox(schemaType):
			isSimple = schemaType.Kind is TypeKind.SimpleType or schemaType.Kind is TypeKind.Value
			text =     text or (schemaType.BaseName if isSimple else "") or schemaType.Kind.value
		elif schemaType is not None and (self._simpleTypes is SimpleTypes.Inline or text == ""):
			text = self._Describe(schemaType)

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
class SchemaGraphBuilder(CanvasBuilder):
	"""
	Lays out a graph of :class:`SchemaBox` instances, and draws it.

	A vertex' value is a box, an edge's value is the index of the row it starts at. A row referring to a type has a dot on
	the box' right side, where its edge starts; a ring instead of a dot states, that this type isn't drawn. A row
	referring to the box' own type has a loop.

	Lines and texts are in :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, thus in the text color of the page, and
	the colors of the headers are translucent, so the drawing fits a light and a dark page.
	"""

	_HEADER_FILLS: ClassVar[dict[TypeKind, Fill]] = {
		TypeKind.Element:     Fill(RGBAColor(230, 159, 0, 0.35)),
		TypeKind.ComplexType: Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.Object:      Fill(RGBAColor(0, 114, 178, 0.25)),
		TypeKind.SimpleType:  Fill(RGBAColor(0, 158, 115, 0.25)),
		TypeKind.Enumeration: Fill(RGBAColor(0, 158, 115, 0.25)),
		TypeKind.Value:       Fill(RGBAColor(0, 158, 115, 0.25)),
	}  #: Color of a box' header, by the kind of the type.
	_MUTED_FILL:     ClassVar[Fill] = Fill(RGBAColor(118, 118, 118))                #: Texts of less importance.
	_THIN_STROKE:    ClassVar[Stroke] = Stroke(0.5, RGBAColor(128, 128, 128, 0.7))  #: Separators and brackets in a box.
	_SIMPLE_STROKE:  ClassVar[Stroke] = Stroke(1, RGBAColor(0, 158, 115))           #: Edges to simple types.
	_SIMPLE_KINDS:   ClassVar[tuple[TypeKind, ...]] = (
		TypeKind.SimpleType, TypeKind.Enumeration, TypeKind.Value
	)  #: The kinds of simple types.
	_DOT_SIZE:       ClassVar[float] = 2                                            #: Radius of a row's dot.
	_LOOP_SIZE:      ClassVar[float] = 2.8                                          #: Radius of a row's loop.

	_direction: LayoutDirection  #: Direction the edges point in.

	def __init__(self, direction: LayoutDirection = LayoutDirection.TopToBottom) -> None:
		"""
		Initializes a builder for a direction.

		:param direction:   Optional, direction the edges point in: downwards or to the right. Default:
		                    ``LayoutDirection.TopToBottom``.
		:raises ValueError: If parameter 'direction' is None.
		:raises TypeError:  If parameter 'direction' is not of type :class:`~pyTooling.Graph.Layout.LayoutDirection`.
		"""
		super().__init__(
			vertexStroke=Stroke(1, CurrentColor()),
			labelFill=Fill(CurrentColor()),
			edgeStroke=Stroke(1, CurrentColor()),
			junctionSize=4,
			vertexCorner=ArcCorner(4),
			edgeCorner=ArcCorner(5)
		)

		if direction is None:
			raise ValueError("Parameter 'direction' is None.")
		elif not isinstance(direction, LayoutDirection):
			ex = TypeError("Parameter 'direction' is not of type 'LayoutDirection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(direction)}'.")
			raise ex

		self._direction = direction

	def Draw(self, graph: Graph, vertices: Nullable[Sequence[Vertex]] = None) -> Canvas2D[float]:
		"""
		Lay out the boxes, and draw them.

		:param graph:    The graph of the boxes.
		:param vertices: Optional, the drawn vertices. Default: ``None``, every vertex.
		:returns:        The drawing.
		"""
		layout = self._CreateLayout(frozenset()).Compute(graph, vertices)

		# WORKAROUND: pyTooling <= 10.10 merges an edge closing a cycle into a bus through the box it points to. So these
		# edges get a port of their own, once they are known.
		if len(reversedEdges := frozenset(route.Edge for route in layout.Routes if route.IsReversed)) > 0:
			layout = self._CreateLayout(reversedEdges).Compute(graph, vertices)

		return self.Build(layout)

	def Build(self, layout: GraphLayout) -> Canvas2D[float]:
		"""
		Build a canvas from the layout of the boxes.

		:param layout: The layout to draw.
		:returns:      A new canvas.
		"""
		canvas =  super().Build(layout)
		minimum = layout.BoundingBox
		for placement in layout.Placements:
			box = placement.BoundingBox
			canvas.AddChild(Group2D(
				Offset2D(box.MinX - minimum.MinX + self._margin, box.MinY - minimum.MinY + self._margin),
				self._DrawBox(placement.Vertex, layout)
			))

		return canvas

	def _CreateLayout(self, reversedEdges: frozenset[Edge]) -> LayeredLayout:
		"""
		Return the layout algorithm with the settings of a schema's graph.

		:param reversedEdges: The edges closing a cycle.
		:returns:             The layout algorithm.
		"""
		return LayeredLayout(
			direction=self._direction,
			cycleBreaking=CycleBreaking.DepthFirst,
			nodePlacement=NodePlacement.BrandesKoepfCompacted,
			vertexSpacing=16,
			channelMargin=10,
			modelOrder=True,
			mergeEdges=True,
			label=lambda vertex: "",
			size=lambda vertex: vertex.Value.Size,
			port=partial(self._RequestPort, reversedEdges)
		)

	def _RequestPort(self, reversedEdges: frozenset[Edge], vertex: Vertex, edge: Edge) -> Port:
		"""
		Return the port of an edge's end: on the right side at its row, or at the header of the type it refers to.

		:param reversedEdges: The edges closing a cycle, which get a port of their own at the header.
		:param vertex:        The vertex.
		:param edge:          The edge.
		:returns:             The port.
		"""
		isReversed = edge in reversedEdges
		if vertex is edge.Source:
			return Port(PortSide.East, offset=vertex.Value.RowPosition(edge.Value))
		elif self._direction.IsHorizontal:
			return Port(PortSide.West, offset=SchemaBox.HEADER_HEIGHT * (0.8 if isReversed else 0.4))
		elif isReversed:
			return Port(PortSide.North, offset=0.8 * vertex.Value.Size.Width)

		return Port(PortSide.North)

	def _EdgeStroke(self, route: EdgeRoute) -> Stroke:
		"""
		Return the line of an edge, which has a color of its own, if it refers to a simple type.

		:param route: The edge's route.
		:returns:     The stroke.
		"""
		return self._SIMPLE_STROKE if route.Edge.Destination.Value.Type.Kind in self._SIMPLE_KINDS else self._edgeStroke

	def _DrawEdge(
		self,
		route:       EdgeRoute,
		start:       Point2D[float],
		end:         Point2D[float],
		arrowLength: float,
		layout:      GraphLayout,
		xOffset:     float,
		yOffset:     float
	) -> Group2D[float]:
		"""
		Return the group an edge becomes, whose arrowhead isn't filled, if it refers to a base type, as in UML.

		:param route:       The edge's route.
		:param start:       Position of the source's port.
		:param end:         Position of the destination's port.
		:param arrowLength: Length of the arrowhead.
		:param layout:      The layout.
		:param xOffset:     Offset of the layout's x-coordinates on the canvas.
		:param yOffset:     Offset of the layout's y-coordinates on the canvas.
		:returns:           The group.
		"""
		group = super()._DrawEdge(route, start, end, arrowLength, layout, xOffset, yOffset)
		edge =  route.Edge
		if edge.Value == 0 and edge.Source.Value.Type.Derivation is not None:
			line, arrowhead, *junctions = group.Children
			for child in (arrowhead, *junctions):
				group.RemoveChild(child)

			group.AddChild(Polygon(arrowhead.Points, stroke=self._EdgeStroke(route)))
			for junction in junctions:
				group.AddChild(junction)

		return group

	def _DrawBox(self, vertex: Vertex, layout: GraphLayout) -> list[Element2D[float]]:
		"""
		Draw the texts and lines in a box.

		:param vertex: The vertex, whose value is the box.
		:param layout: The layout, which tells the drawn vertices.
		:returns:      The shapes and texts, relative to the box' top left corner.
		"""
		box:        SchemaBox              = vertex.Value
		schemaType: SchemaType             = box.Type
		width:      float                  = box.Size.Width
		right:      float                  = width - box.PADDING
		shapes:     list[Element2D[float]] = []

		family = SCHEMA_FONT.Family
		size =   SCHEMA_FONT.Size
		small =  Font(family, box.SMALL * size)
		italic = Font(family, size, fontStyle=FontStyle.Italic)
		bold =   Font(family, size, bold=True, fontStyle=FontStyle.Italic if schemaType.IsAbstract else FontStyle.Upright)

		def addText(x: float, y: float, content: str, font: Font, fill: Fill, isRight: bool = False) -> None:
			"""
			Nested function adding a text, centered vertically.

			:param x:       Horizontal position of the text's left or right side.
			:param y:       Vertical position of the text's center.
			:param content: The text.
			:param font:    The text's font.
			:param fill:    The text's color.
			:param isRight: Optional, if ``True``, the text ends at the position. Default: ``False``.
			"""
			shapes.append(Text(
				Point2D(x, y), content, font=font, fill=fill, anchor=VerticalAnchor.Middle,
				alignment=TextAlignment.Right if isRight else TextAlignment.Left
			))

		def addLine(x1: float, y1: float, x2: float, y2: float) -> None:
			"""
			Nested function adding a thin line.

			:param x1: Horizontal position of the start.
			:param y1: Vertical position of the start.
			:param x2: Horizontal position of the end.
			:param y2: Vertical position of the end.
			"""
			shapes.append(LineSegment2D(Point2D(x1, y1), Point2D(x2, y2), stroke=self._THIN_STROKE))

		rows =       box.Rows
		hasContent = box.Size.Height > box.HEADER_HEIGHT
		corners =    {0: self._vertexCorner, 1: self._vertexCorner} if hasContent else {None: self._vertexCorner}
		shapes.append(CorneredPolygon(
			(Point2D(0, 0), Point2D(width, 0), Point2D(width, box.HEADER_HEIGHT), Point2D(0, box.HEADER_HEIGHT)),
			corners, fill=self._HEADER_FILLS[schemaType.Kind]
		))
		addText(box.PADDING, box.HEADER_HEIGHT / 2, schemaType.Name, bold, self._labelFill)
		addText(right, box.HEADER_HEIGHT / 2, box.KindLabel, small, self._labelFill, True)
		for index, line in enumerate(box.Documentation):
			addText(box.PADDING, box.HEADER_HEIGHT + (index + 0.75) * box.LINE_HEIGHT, line, small, self._MUTED_FILL)

		if len(rows) > 0:
			addLine(0, box.HeaderHeight, width, box.HeaderHeight)

		indentation = box.COLUMN_GAP * SCHEMA_FONT.CharacterWidth * size
		for indent, first, last in box.Brackets:
			x =      box.PADDING + (indent + 0.25) * indentation
			bottom = box.RowPosition(last)
			addLine(x, box.RowPosition(first) + size / 2, x, bottom)
			addLine(x, bottom, x + indentation / 2, bottom)

		for index, row in enumerate(rows):
			y = box.RowPosition(index)
			if row.IsSection:
				addLine(0, y - box.ROW_HEIGHT / 2, width, y - box.ROW_HEIGHT / 2)

			font =     SCHEMA_FONT if row.IsMember else italic
			nameFill = self._labelFill if row.IsMember else self._MUTED_FILL
			typeFill = self._MUTED_FILL if row.Type is None else self._labelFill
			addText(box.PADDING + row.Indent * indentation, y, row.Name, font, nameFill)
			if row.TypeName != "":
				addText(box.TypeColumn, y, row.TypeName, SCHEMA_FONT, typeFill)

			if row.Occurrence != "":
				addText(right, y, row.Occurrence, SCHEMA_FONT, nameFill, True)

			if row.Type is schemaType:
				shapes.extend(self._DrawLoop(width, y))
			elif row.Type is not None:
				isDrawn = any(
					edge.Value == index and layout.ContainsVertex(edge.Destination) for edge in vertex.IterateOutboundEdges()
				)
				shapes.append(Circle(
					Point2D(width, y), self._DOT_SIZE, stroke=self._edgeStroke, fill=self._labelFill if isDrawn else None
				))

		return shapes

	def _DrawLoop(self, x: float, y: float) -> tuple[Path[float], Polygon[float]]:
		"""
		Draw the loop of a row referring to the box' own type.

		:param x: Horizontal position of the box' right side.
		:param y: Vertical position of the row's center.
		:returns: A 2-tuple consisting of:

		          * The loop.
		          * The arrowhead.
		"""
		size =   self._LOOP_SIZE
		length = 1.5 * size
		right =  x + length + size
		loop =   Polyline(
			(Point2D(x, y - size), Point2D(right, y - size), Point2D(right, y + size), Point2D(x + length, y + size))
		)
		arrowhead = Polygon((
			Point2D(x, y + size), Point2D(x + length, y + size / 4), Point2D(x + length, y + 7 * size / 4)
		), fill=Fill(self._edgeStroke.Color))

		return Path(loop.CutAllCorners(ArcCorner(size)).Segments, stroke=self._edgeStroke), arrowhead
