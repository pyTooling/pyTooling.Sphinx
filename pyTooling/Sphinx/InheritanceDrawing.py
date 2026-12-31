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
# Copyright 2026-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
The drawing of a class hierarchy: a compact box per class, and an edge from a base-class to each class derived from it.

:func:`createHierarchyGraph` creates the graph of :class:`HierarchyBox` objects, and :class:`HierarchyGraphBuilder`
draws it.

.. code-block:: python

   mixin =  HierarchyClass("example.NamedMixin", ClassKind.Mixin)
   base =   HierarchyClass("example.Base", isAbstract=True)
   node =   HierarchyClass("example.Node", baseClasses=(base, mixin), isNamed=True)

   graph =  createHierarchyGraph((base, mixin, node), parts=1)
   canvas = HierarchyGraphBuilder().Draw(graph)

.. seealso::

   :mod:`pyTooling.Sphinx.ClassHierarchy`
      |rarr| The model of a hierarchy.
   :mod:`pyTooling.Sphinx.StructureGraph`
      |rarr| The layout and drawing, which all diagrams of boxes have in common.
"""
from __future__                             import annotations

from typing                                 import ClassVar, Iterable, Optional as Nullable

from pyTooling.Cartesian2D.Components.Style import StructureStyle
from pyTooling.Cartesian2D.Drawing          import ArrowMarker, CurrentColor, Font, FontStyle, LineStyle, Marker, \
                                                   Stroke
from pyTooling.Cartesian2D.Groups           import Canvas2D
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Decorators                   import InheritDocString, export
from pyTooling.Graph                        import Edge, Graph, Vertex
from pyTooling.Graph.Layout                 import EdgeRoute, GraphLayout, Port, VertexPlacement
from pyTooling.Graph.Layout.Drawing         import CanvasBuilder
from pyTooling.Sphinx.ClassDrawing          import ClassBox
from pyTooling.Sphinx.ClassHierarchy        import HierarchyClass
from pyTooling.Sphinx.ClassModel            import ClassKind
from pyTooling.Sphinx.SchemaDrawing         import SCHEMA_FONT
from pyTooling.Sphinx.StructureGraph        import ReferenceBox, StructureGraphBuilder


@export
class HierarchyBox(ReferenceBox[HierarchyClass]):
	"""
	The box of a class in a hierarchy: its name, what it is, and optionally the module it's defined in.

	A class, which is nothing special, has no kind. A kind, which the name ends with, isn't repeated, like ``mixin`` for
	``NamedMixin``. The name of an abstract class is in italics. The colors are the ones of a
	:class:`~pyTooling.Sphinx.ClassDrawing.ClassBox`; a class of another package has no color.
	"""

	_KIND_SUFFIXES: ClassVar[dict[ClassKind, tuple[str, ...]]] = {
		ClassKind.Class:           ("", ),
		ClassKind.DataClass:       (),
		ClassKind.Mixin:           ("Mixin", ),
		ClassKind.Enumeration:     ("Enum", ),
		ClassKind.Exception:       ("Error", "Exception"),
		ClassKind.Warning:         ("Warning", ),
		ClassKind.CriticalWarning: ("CriticalWarning", )
	}  #: Endings of a name, which state the kind of the class.

	def __init__(self, hierarchyClass: HierarchyClass, parts: int = 0) -> None:
		"""
		Initializes the box of a class.

		:param hierarchyClass: The class.
		:param parts:          Optional, number of parts of the dotted name shown, counted from its end. A negative number
		                       is the number of parts left out at its beginning. The class' own name is always shown.
		                       Default: ``0``, the whole name.
		:raises ValueError:    If parameter 'hierarchyClass' is None.
		:raises TypeError:     If parameter 'hierarchyClass' is not of type
		                       :class:`~pyTooling.Sphinx.ClassHierarchy.HierarchyClass`.
		:raises ValueError:    If parameter 'parts' is None.
		:raises TypeError:     If parameter 'parts' is not of type :class:`int`.
		"""
		if hierarchyClass is None:
			raise ValueError("Parameter 'hierarchyClass' is None.")
		elif not isinstance(hierarchyClass, HierarchyClass):
			ex = TypeError("Parameter 'hierarchyClass' is not of type 'HierarchyClass'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hierarchyClass)}'.")
			raise ex

		if parts is None:
			raise ValueError("Parameter 'parts' is None.")
		elif not isinstance(parts, int):
			ex = TypeError("Parameter 'parts' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(parts)}'.")
			raise ex

		kind =       hierarchyClass.Kind
		isAbstract = hierarchyClass.IsAbstract
		words =      ["abstract"] if isAbstract else []
		if not hierarchyClass.Name.endswith(self._KIND_SUFFIXES[kind]):
			words.append(kind.value)

		module = ".".join(hierarchyClass.DottedName.split(".")[-parts:][:-1])
		super().__init__(
			hierarchyClass,
			hierarchyClass.Name,
			f"«{' '.join(words)}»" if len(words) > 0 else None,
			module if module != "" else None,
			style=StructureStyle(
				SCHEMA_FONT,
				nameFont=Font(
					SCHEMA_FONT.Family, SCHEMA_FONT.Size, bold=True,
					fontStyle=FontStyle.Italic if isAbstract else FontStyle.Upright
				),
				headerFill=None if hierarchyClass.IsExternal else ClassBox._HEADER_FILLS[kind],
				outline=None
			)
		)


@export
def createHierarchyGraph(classes: Iterable[HierarchyClass], parts: int = 0) -> Graph:
	"""
	Create the graph of a hierarchy: a vertex per class, and an edge from a base-class to each class derived from it.

	A vertex' ID is the class, and its value the :class:`HierarchyBox`. If classes have the same name, their boxes show as
	many parts of their dotted names as needed to distinguish them.

	:param classes:     The classes. A base-class, which isn't one of them, isn't drawn.
	:param parts:       Optional, number of parts of the dotted names shown, see :class:`HierarchyBox`. Default: ``0``,
	                    the whole names.
	:returns:           The graph.
	:raises ValueError: If parameter 'classes' is None.
	:raises TypeError:  If parameter 'classes' is not iterable.
	:raises ValueError: If an element of parameter 'classes' is None.
	:raises TypeError:  If an element of parameter 'classes' is not of type
	                    :class:`~pyTooling.Sphinx.ClassHierarchy.HierarchyClass`.
	:raises ValueError: If parameter 'parts' is None.
	:raises TypeError:  If parameter 'parts' is not of type :class:`int`.
	"""
	if classes is None:
		raise ValueError("Parameter 'classes' is None.")
	elif not isinstance(classes, Iterable):
		ex = TypeError("Parameter 'classes' is not iterable.")
		ex.add_note(f"Got type '{getFullyQualifiedName(classes)}'.")
		raise ex

	graph =     Graph()
	namesakes = {}
	for hierarchyClass in dict.fromkeys(classes):
		box = HierarchyBox(hierarchyClass, parts)
		namesakes.setdefault((box.Name, box.Description), []).append(Vertex(hierarchyClass, box, graph=graph))

	for vertices in namesakes.values():
		if len(vertices) == 1:
			continue

		names = [vertex.ID.DottedName.split(".") for vertex in vertices]
		count = 2
		while count < max(map(len, names)) and len({tuple(name[-count:]) for name in names}) < len(names):
			count += 1

		for vertex in vertices:
			vertex.Value = HierarchyBox(vertex.ID, count)

	for vertex in graph.IterateVertices():
		for baseClass in vertex.ID.BaseClasses:
			if graph.ContainsVertexByID(baseClass):
				graph.GetVertexByID(baseClass).EdgeToVertex(vertex)

	return graph


@export
class HierarchyGraphBuilder(StructureGraphBuilder):
	"""
	Lays out a graph of :class:`HierarchyBox` objects, and draws it.

	An edge has a hollow arrowhead at the base-class, as in UML. The box of a class the hierarchy was asked for has a
	thick outline, if at most half of the classes are such ones. The box of a class of another package has a dashed
	outline.
	"""

	_CHANNEL_MARGIN:  ClassVar[float] = 14                                            #: Has room for an arrowhead.
	_BASE_MARKER:     ClassVar[Marker] = ArrowMarker(8, 8, filled=False)              #: Arrowhead at a base-class.
	_NAMED_STROKE:    ClassVar[Stroke] = Stroke(2, CurrentColor())                    #: Outline of a class asked for.
	_EXTERNAL_STROKE: ClassVar[Stroke] = Stroke(1, CurrentColor(), LineStyle.Dashed)  #: Outline of an external class.

	_marksNamed: bool  #: ``True``, if the outline of a class the hierarchy was asked for is thick.

	@InheritDocString(StructureGraphBuilder)
	def Build(self, layout: GraphLayout) -> Canvas2D[float]:
		named =            sum(1 for placement in layout.Placements if placement.Vertex.ID.IsNamed)
		self._marksNamed = 2 * named <= len(layout.Placements)

		return super().Build(layout)

	@InheritDocString(StructureGraphBuilder)
	def _RequestPort(self, vertex: Vertex, edge: Edge) -> Nullable[Port]:
		return None

	@InheritDocString(CanvasBuilder)
	def _EdgeStartMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		return self._BASE_MARKER

	@InheritDocString(CanvasBuilder)
	def _EdgeEndMarker(self, route: EdgeRoute) -> Nullable[Marker]:
		return None

	@InheritDocString(CanvasBuilder)
	def _VertexStroke(self, placement: VertexPlacement) -> Stroke:
		hierarchyClass: HierarchyClass = placement.Vertex.ID
		if hierarchyClass.IsNamed and self._marksNamed:
			return self._NAMED_STROKE

		return self._EXTERNAL_STROKE if hierarchyClass.IsExternal else self._vertexStroke
