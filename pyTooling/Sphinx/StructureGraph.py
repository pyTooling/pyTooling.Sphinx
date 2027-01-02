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
The graph of boxes, whose rows refer to other boxes, and its drawing: the common part of schema and class diagrams.

A :class:`ReferenceBox` shows a type of a model, e.g. a type of a schema or a class. A :class:`ReferenceRow` knows the
types it refers to. :func:`createStructureGraph` connects such a row with the boxes of these types, and
:class:`StructureGraphBuilder` lays out the graph and draws it.

.. seealso::

   :mod:`pyTooling.Sphinx.SchemaDrawing`
      |rarr| The boxes of a schema's types.
   :mod:`pyTooling.Sphinx.ClassDrawing`
      |rarr| The boxes of classes.
"""
from __future__                                 import annotations

from typing                                     import ClassVar, Generic, Hashable, Iterable, Mapping, \
                                                       Optional as Nullable, Sequence, TypeVar

from pyTooling.Cartesian2D                      import ArcCorner, Offset2D, Point2D
from pyTooling.Cartesian2D.Components.Structure import Cell, Row, StructureBox
from pyTooling.Cartesian2D.Components.Style     import StructureStyle
from pyTooling.Cartesian2D.Drawing              import ArrowMarker, Circle, CurrentColor, Fill, Marker, Path, \
                                                       Polyline, Stroke
from pyTooling.Cartesian2D.Groups               import Canvas2D, Group2D
from pyTooling.Common                           import getFullyQualifiedName
from pyTooling.Decorators                       import export, readonly
from pyTooling.Graph                            import Edge, Graph, Vertex
from pyTooling.Graph.Layout                     import GraphLayout, LayoutDirection, Port, PortSide
from pyTooling.Graph.Layout.Drawing             import CanvasBuilder
from pyTooling.Graph.Layout.Layered             import CycleBreaking, LayeredLayout, NodePlacement


__all__ = ["ModelType"]

ModelType = TypeVar("ModelType", bound=Hashable)
"""The class, by which a model describes a type."""


@export
class ReferenceRow(Row, Generic[ModelType]):
	"""A row, which can refer to types having a box of their own."""

	_types: tuple[ModelType, ...]  #: The types the row refers to.

	def __init__(
		self,
		cells:     Iterable[Nullable[Cell]],
		types:     Nullable[Iterable[ModelType]] = None,
		*,
		rowID:     Nullable[Hashable] = None,
		rows:      Nullable[Iterable[Row]] = None,
		isSection: bool = False
	) -> None:
		"""
		Initializes a row from its cells, the types it refers to, and nested rows.

		:param cells:     Cells from left to right, ``None`` for an empty one.
		:param types:     Optional, the types the row refers to. Default: ``None``, no types.
		:param rowID:     Optional, ID of the row, unique in its box. A row referring to a type needs one. Default:
		                  ``None``, no ID.
		:param rows:      Optional, nested rows from top to bottom. Default: ``None``, no nested rows.
		:param isSection: Optional, if ``True``, a line is above the row. Default: ``False``.
		"""
		super().__init__(cells, rowID=rowID, rows=rows, isSection=isSection)

		self._types = () if types is None else tuple(types)

	@readonly
	def Types(self) -> tuple[ModelType, ...]:
		"""
		Read-only property to access the types the row refers to (:attr:`_types`).

		:returns: A tuple containing the types.
		"""
		return self._types


@export
class ReferenceBox(StructureBox, Generic[ModelType]):
	"""The box of a type. Its rows can refer to other types, and to this one."""

	_type:       ModelType                      #: The drawn type.
	_references: list[ReferenceRow[ModelType]]  #: The rows referring to a type.

	def __init__(
		self,
		drawnType:   ModelType,
		name:        str,
		kind:        str,
		description: Nullable[str] = None,
		*,
		style:       StructureStyle
	) -> None:
		"""
		Initializes the box of a type without rows.

		:param drawnType:   The type.
		:param name:        Name on the left of the header.
		:param kind:        Kind on the right of the header.
		:param description: Optional, text below the name. Default: ``None``, no description.
		:param style:       Style of the box.
		"""
		super().__init__(name, kind, description, style=style)

		self._type =       drawnType
		self._references = []

	@readonly
	def Type(self) -> ModelType:
		"""
		Read-only property to access the drawn type (:attr:`_type`).

		:returns: The type.
		"""
		return self._type

	@readonly
	def References(self) -> tuple[ReferenceRow[ModelType], ...]:
		"""
		Read-only property to return the rows referring to a type (:attr:`_references`).

		:returns: A tuple containing the rows, from top to bottom.
		"""
		return tuple(self._references)


@export
def createStructureGraph(boxes: Mapping[Hashable, ReferenceBox[ModelType]]) -> Graph:
	"""
	Create the graph of boxes: a vertex per box, and an edge from a row to the box of each type the row refers to.

	A vertex' value is the box, and an edge's value is the ID of the row it starts at. A reference of a type to itself
	has no edge, neither has a reference to a type without box.

	:param boxes:       The boxes by the IDs of their vertices.
	:returns:           The graph.
	:raises ValueError: If parameter 'boxes' is None.
	:raises TypeError:  If parameter 'boxes' is not a mapping.
	:raises TypeError:  If a value of parameter 'boxes' is not of type :class:`ReferenceBox`.
	"""
	if boxes is None:
		raise ValueError("Parameter 'boxes' is None.")
	elif not isinstance(boxes, Mapping):
		ex = TypeError("Parameter 'boxes' is not a mapping.")
		ex.add_note(f"Got type '{getFullyQualifiedName(boxes)}'.")
		raise ex

	graph =    Graph()
	vertices = {}
	for vertexID, box in boxes.items():
		if not isinstance(box, ReferenceBox):
			ex = TypeError("A value of parameter 'boxes' is not of type 'ReferenceBox'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(box)}'.")
			raise ex

		vertices[box.Type] = Vertex(vertexID, box, graph=graph)

	for drawnType, vertex in vertices.items():
		for row in vertex.Value.References:
			for referredType in row.Types:
				if referredType is not drawnType and referredType in vertices:
					vertex.EdgeToVertex(vertices[referredType], edgeValue=row.ID)

	return graph


@export
class StructureGraphBuilder(CanvasBuilder):
	"""
	Lays out a graph of :class:`ReferenceBox` instances, and draws it.

	A vertex' value is a box, an edge's value is the ID of the row it starts at. A row referring to other types has a
	dot on the box' right side, where its edges start; a ring instead of a dot states, that none of these types is drawn.
	A row referring to the type of its own box has a loop.

	Lines and texts are in :class:`~pyTooling.Cartesian2D.Drawing.CurrentColor`, thus in the text color of the page, and
	the colors of the headers are translucent, so the drawing fits a light and a dark page.
	"""

	_LOOP_MARKER:    ClassVar[Marker] = ArrowMarker(4, 4)  #: Arrowhead of a row's loop.
	_DOT_SIZE:       ClassVar[float] = 2                   #: Radius of a row's dot.
	_LOOP_SIZE:      ClassVar[float] = 2.8                 #: Radius of a row's loop.
	_CHANNEL_MARGIN: ClassVar[float] = 10                  #: Distance between the boxes and an edge running along them.
	_TYPE_SIDES:     ClassVar[dict[LayoutDirection, PortSide]] = {
		LayoutDirection.TopToBottom: PortSide.North,
		LayoutDirection.BottomToTop: PortSide.South,
		LayoutDirection.LeftToRight: PortSide.West,
		LayoutDirection.RightToLeft: PortSide.East
	}  #: Side of a box, on which an edge to its type ends, by the direction of the edges.

	_direction: LayoutDirection  #: Direction the edges point in.
	_rowSide:   PortSide         #: Side of a box, on which an edge starts at a row.
	_typeSide:  PortSide         #: Side of a box, on which an edge to its type ends.

	def __init__(self, direction: LayoutDirection = LayoutDirection.TopToBottom) -> None:
		"""
		Initializes a builder for a direction.

		:param direction:   Optional, direction the edges point in. Default: ``LayoutDirection.TopToBottom``.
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
		self._rowSide =   PortSide.West if direction is LayoutDirection.RightToLeft else PortSide.East
		self._typeSide =  self._TYPE_SIDES[direction]

	def Draw(self, graph: Graph, vertices: Nullable[Sequence[Vertex]] = None) -> Canvas2D[float]:
		"""
		Lay out the boxes, and draw them.

		:param graph:    The graph of the boxes.
		:param vertices: Optional, the drawn vertices. Default: ``None``, every vertex.
		:returns:        The drawing.
		"""
		return self.Build(LayeredLayout(
			direction=self._direction,
			cycleBreaking=CycleBreaking.DepthFirst,
			nodePlacement=NodePlacement.BrandesKoepfCompacted,
			vertexSpacing=16,
			channelMargin=self._CHANNEL_MARGIN,
			modelOrder=True,
			mergeEdges=True,
			label=lambda vertex: "",
			size=lambda vertex: vertex.Value.Size,
			port=self._RequestPort
		).Compute(graph, vertices))

	def Build(self, layout: GraphLayout) -> Canvas2D[float]:
		"""
		Build a canvas from the layout of the boxes.

		:param layout: The layout to draw.
		:returns:      A new canvas.
		"""
		canvas =  super().Build(layout)
		minimum = layout.BoundingBox
		for placement in layout.Placements:
			box =    placement.BoundingBox
			offset = Offset2D(box.MinX - minimum.MinX + self._margin, box.MinY - minimum.MinY + self._margin)
			canvas.AddChild(self._DrawBox(placement.Vertex, layout, offset))

		return canvas

	def _RequestPort(self, vertex: Vertex, edge: Edge) -> Port:
		"""
		Return the port of an edge's end: at its row, or at the header of the type it refers to.

		:param vertex: The vertex.
		:param edge:   The edge.
		:returns:      The port.
		"""
		if vertex is edge.Source:
			return Port(self._rowSide, offset=vertex.Value.RowPosition(edge.Value))
		elif self._direction.IsHorizontal:
			return Port(self._typeSide, offset=vertex.Value.RowPosition(None))

		return Port(self._typeSide)

	def _DrawBox(self, vertex: Vertex, layout: GraphLayout, offset: Offset2D[float]) -> Group2D[float]:
		"""
		Draw a box, and a dot, ring or loop at each row referring to types.

		:param vertex: The vertex, whose value is the box.
		:param layout: The layout, which tells the drawn vertices.
		:param offset: Position of the box' top left corner.
		:returns:      The group of the box.
		"""
		box: ReferenceBox = vertex.Value
		group = box.Draw(offset)
		drawn = {edge.Value for edge in vertex.IterateOutboundEdges() if layout.ContainsVertex(edge.Destination)}
		for row in box.References:
			position = Point2D(0 if self._rowSide is PortSide.West else box.Size.Width, box.RowPosition(row.ID))
			others =   sum(1 for referredType in row.Types if referredType is not box.Type)
			if others < len(row.Types):
				group.AddChild(self._DrawLoop(position))

			if others > 0:
				group.AddChild(Circle(
					position, self._DOT_SIZE, stroke=self._edgeStroke, fill=self._labelFill if row.ID in drawn else None
				))

		return group

	def _DrawLoop(self, position: Point2D[float]) -> Path[float]:
		"""
		Draw the loop of a row referring to the box' own type.

		:param position: Position of the row's center on the side of the box, where its edges start.
		:returns:        The loop with its arrowhead.
		"""
		size =    self._LOOP_SIZE
		border =  position.X
		outside = border + (-3 if self._rowSide is PortSide.West else 3) * size
		upper =   position.Y - size
		lower =   position.Y + size
		loop =    Polyline(
			(Point2D(border, upper), Point2D(outside, upper), Point2D(outside, lower), Point2D(border, lower))
		)

		return Path(loop.CutAllCorners(ArcCorner(size)).Segments, stroke=self._edgeStroke, endMarker=self._LOOP_MARKER)
