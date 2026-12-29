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
The language-neutral half of drawing a schema as a graph in a Sphinx document.

:class:`SchemaDiagram` is the directive's base-class: its argument becomes a path - of a file next to the document, or
of a resource file of a package -, the file becomes a build dependency, and the schema's types are drawn as boxes. A
schema language adds a module reading its schemas into a :class:`~pyTooling.Sphinx.SchemaModel.Schema`, and a subclass
naming the directive. :func:`createSchemaGraph` creates the graph of the boxes.

:class:`SchemaGraph` and :class:`DotGraph` are the former base-class and its graph, which
:mod:`sphinx.ext.graphviz` draws. A directive of another extension can still derive from them.

.. seealso::

   :mod:`pyTooling.Sphinx.XMLSchemaGraph`
      |rarr| The ``xmlschema-graph`` directive, drawing an XML schema.
   :mod:`pyTooling.Sphinx.SchemaDrawing`
      |rarr| The boxes, and the layout and drawing of the graph.
   :mod:`pyTooling.Graph.GraphViz`
      |rarr| The DOT model :class:`DotGraph` is built on.
   :mod:`pyTooling.Sphinx`
      |rarr| The extension this belongs to, and what else it brings.
"""
from __future__                     import annotations

from importlib                      import import_module
from pathlib                        import Path
from typing                         import Any, Iterable, Mapping, Optional as Nullable, Sequence

from docutils                       import nodes
from docutils.parsers.rst           import directives
from sphinx.ext.graphviz            import figure_wrapper, graphviz
from sphinx.util.logging            import getLogger

from pyTooling.Common               import StringEnum, getFullyQualifiedName, getResourceFile, getTypeName
from pyTooling.Decorators           import export
from pyTooling.Exceptions           import ToolingException
from pyTooling.Graph                import Graph as DirectedGraph, Vertex
from pyTooling.Graph.GraphViz       import AttributeValue, Graph, Node, RecordField, RecordLabel
from pyTooling.Graph.Layout         import LayoutDirection, collectNeighbourhood
from pyTooling.Sphinx               import BaseDirective, SphinxExtensionError, strip
from pyTooling.Sphinx.Drawing       import DrawingFormat
from pyTooling.Sphinx.Node          import Drawing
from pyTooling.Sphinx.SchemaDrawing import SchemaBox, SchemaGraphBuilder, SchemaRow, SimpleTypes
from pyTooling.Sphinx.SchemaModel   import Schema


@export
class DotGraph(Graph):
	"""
	A Graphviz graph of a schema, with the look every schema graph shares.

	It flows from left to right, its nodes are records, and its nodes and edges use the same fonts, so two diagrams in
	one document look alike. A renderer adds records, nodes and edges as to any :class:`~pyTooling.Graph.GraphViz.Graph`.
	"""

	def __init__(self, identifier: str = "schema") -> None:
		"""
		Initialize an empty graph carrying the shared attributes.

		:param identifier:  Optional, the graph's identifier. Default: ``schema``.
		:raises ValueError: If parameter 'identifier' is None.
		:raises TypeError:  If parameter 'identifier' is not a string.
		"""
		super().__init__(identifier, attributes={"rankdir": "LR", "nodesep": 0.4})

		if identifier is None:
			raise ValueError("Parameter 'identifier' is None.")

		self._nodeDefaults["shape"]    = "record"
		self._nodeDefaults["fontname"] = "sans-serif"
		self._nodeDefaults["fontsize"] = 10
		self._edgeDefaults["fontname"] = "sans-serif"
		self._edgeDefaults["fontsize"] = 9

	def AddRecord(
		self,
		identifier: str,
		title: str,
		compartments: Sequence[Sequence[str]] = (),
		attributes: Nullable[Mapping[str, AttributeValue]] = None
	) -> Node:
		"""
		Add a record node: a titled box divided into compartments, one below the other.

		:param identifier:   Identifier of the node, which an edge names it by.
		:param title:        The record's title, written in guillemets.
		:param compartments: Optional, the rows of each compartment below the title.
		:param attributes:   Optional, further attributes of the node, by name.
		:returns:            The added node.
		:raises ValueError:  If parameter 'title' is None.
		:raises TypeError:   If parameter 'title' is not a string.
		"""
		if title is None:
			raise ValueError("Parameter 'title' is None.")
		elif not isinstance(title, str):
			ex = TypeError("Parameter 'title' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		fields: list[RecordField] = [f"«{title}»"]
		fields.extend(compartments)

		return self.AddNode(Node(identifier, RecordLabel(fields, flipped=True), attributes))

	def GetOrAddNode(self, identifier: str) -> Node:
		"""
		Return the node with the given identifier, adding a plain node first if there is none.

		An edge can point to a type the renderer has no record for, like a builtin or an anonymous type. Graphviz would
		create such a node implicitly; here it is added explicitly and drawn with the node defaults.

		:param identifier:  Identifier of the node.
		:returns:           The node with that identifier.
		:raises ValueError: If parameter 'identifier' is None.
		:raises TypeError:  If parameter 'identifier' is not a string.
		"""
		if self.ContainsNode(identifier):
			return self.GetNode(identifier)

		return self.AddNode(Node(identifier))


@export
class SchemaGraph(BaseDirective):
	"""
	Base-class of the directives drawing the schema file given as their argument.

	It holds everything that isn't the schema's language: the path is resolved against the document using the
	directive, or with ``:package:`` looked up as a resource file of that package, and registered as a dependency - so
	editing the schema rebuilds the page holding its diagram - and
	whatever :meth:`_RenderGraph` returns is handed to :mod:`sphinx.ext.graphviz`, wrapped in a figure when a caption
	was given. A derived class sets :attr:`~pyTooling.Sphinx.BaseDirective.directiveName` and
	overrides :meth:`_RenderGraph`.
	"""

	has_content =               False  #: A boolean; ``True`` if content is allowed.
	required_arguments =        1      #: Number of required directive arguments: the schema's path.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		"caption": strip,
		"package": strip,
	}

	def run(self) -> list[nodes.Node]:
		"""
		Read the schema and draw its graph.

		:returns: The node of :meth:`_CreateNode`, wrapped in a figure when a caption was given, or the message of whatever
		          went wrong while reading the schema.
		"""
		if (package := self.options.get("package", None)) is None:
			relativePath, absolutePath = self.env.relfn2path(self.arguments[0])
			self.env.note_dependency(relativePath)
			schemaFile = Path(absolutePath)
		else:
			try:
				resourcePackage = import_module(package)
			except ImportError as ex:
				return self._internalError(
					nodes.container(),
					__name__,
					f"{self.directiveName}: Couldn't import package '{package}'.",
					ex
				)

			try:
				schemaFile = getResourceFile(resourcePackage, self.arguments[0])
			except ToolingException as ex:
				return self._internalError(
					nodes.container(),
					__name__,
					f"{self.directiveName}: Couldn't find schema '{self.arguments[0]}' in package '{package}'.",
					ex
				)
			self.env.note_dependency(str(schemaFile))

		try:
			node = self._CreateNode(schemaFile)
		except OSError as ex:
			message = f"{self.directiveName}: Couldn't read schema '{schemaFile}'."
			getLogger(__name__).error(
				f"{message}\n  {getTypeName(ex)}: {ex}",
				location=self.get_location(), type="pyTooling", subtype="schema_graph"
			)
			return [nodes.container("", nodes.paragraph(text=message))]
		except Exception as ex:
			return self._internalError(
				nodes.container(),
				__name__,
				f"{self.directiveName}: Couldn't draw schema '{schemaFile}'.",
				ex
			)

		self.set_source_info(node)
		if (caption := self.options.get("caption", None)) is not None:
			return [figure_wrapper(self, node, caption)]

		return [node]

	def _CreateNode(self, schemaFile: Path) -> nodes.Element:
		"""
		Create the node drawing the schema: the DOT of :meth:`_RenderGraph`, drawn by :mod:`sphinx.ext.graphviz`.

		:param schemaFile: Path of the schema to draw.
		:returns:          A ``graphviz`` node.
		"""
		node =            graphviz()
		node["code"] =    self._RenderGraph(schemaFile)
		node["options"] = {"docname": self.env.docname}
		node["alt"] =     f"Diagram of {schemaFile.name}"

		return node

	@classmethod
	def _RenderGraph(cls, schemaFile: Path) -> str:
		"""
		Render the schema as a graph.

		:param schemaFile:           Path of the schema to render.
		:returns:                    The graph in the DOT language.
		:raises NotImplementedError: If a derived class doesn't override it.
		"""
		raise NotImplementedError(f"{cls.directiveName}: '_RenderGraph' is not implemented.")


@export
class SchemaDirection(StringEnum):
	"""The direction, in which the edges of a schema's graph point, as option ``:direction:`` states it."""

	TopToBottom = "top-to-bottom"  #: A referred type is below the types using it.
	LeftToRight = "left-to-right"  #: A referred type is right of the types using it.

	DEFAULT = TopToBottom          #: Without a value, the graph is drawn downwards.


@export
def parseTypeNames(option: Nullable[str]) -> list[str]:
	"""
	Option converter reading names of types, separated by commas or white space.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The names.
	:raises ValueError: If the option names nothing.
	"""
	if option is None or len(names := option.replace(",", " ").split()) == 0:
		raise ValueError("No name given.")

	return names


@export
def createSchemaGraph(
	schema:        Schema,
	exclude:       Nullable[Iterable[str]] = None,
	simpleTypes:   SimpleTypes = SimpleTypes.Boxes,
	documentation: bool = False
) -> DirectedGraph:
	"""
	Create the graph of a schema: a vertex per type having a box, and an edge per row referring to such a type.

	A vertex' ID is the type's ID, and its value the :class:`~pyTooling.Sphinx.SchemaDrawing.SchemaBox`. An edge's value
	is the ID of the row it starts at. A reference of a type to itself has no edge.

	:param schema:        The schema.
	:param exclude:       Optional, the names or IDs of types left out. Default: ``None``.
	:param simpleTypes:   Optional, how simple types are drawn. Default: ``SimpleTypes.Boxes``.
	:param documentation: Optional, if ``True``, a type's documentation is written below its name. Default: ``False``.
	:returns:             The graph.
	:raises ValueError:   If parameter 'schema' is None.
	:raises TypeError:    If parameter 'schema' is not of type :class:`~pyTooling.Sphinx.SchemaModel.Schema`.
	:raises TypeError:    If parameter 'exclude' is a :class:`str`, not an iterable of names.
	:raises TypeError:    If parameter 'exclude' is not iterable.
	:raises ValueError:   If parameter 'exclude' names a type, which isn't in the schema.
	:raises ValueError:   If parameter 'simpleTypes' is None.
	:raises TypeError:    If parameter 'simpleTypes' is not of type :class:`~pyTooling.Sphinx.SchemaDrawing.SimpleTypes`.
	:raises ValueError:   If parameter 'documentation' is None.
	:raises TypeError:    If parameter 'documentation' is not of type :class:`bool`.
	"""
	if schema is None:
		raise ValueError("Parameter 'schema' is None.")
	elif not isinstance(schema, Schema):
		ex = TypeError("Parameter 'schema' is not of type 'Schema'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(schema)}'.")
		raise ex

	excluded = set()
	if exclude is not None:
		if isinstance(exclude, str):
			ex = TypeError("Parameter 'exclude' is a string, not an iterable of names.")
			ex.add_note(f"Got value '{exclude}'.")
			raise ex
		elif not isinstance(exclude, Iterable):
			ex = TypeError("Parameter 'exclude' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(exclude)}'.")
			raise ex

		for name in exclude:
			types = [schemaType for schemaType in schema.Types if name == schemaType.Name or name == schemaType.ID]
			if len(types) == 0:
				ex = ValueError("Parameter 'exclude' names a type, which isn't in the schema.")
				ex.add_note(f"Got name '{name}'.")
				raise ex

			excluded.update(types)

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

	graph =    DirectedGraph()
	vertices = {}
	for schemaType in schema.Types:
		if schemaType not in excluded and simpleTypes.HasBox(schemaType):
			vertices[schemaType] = Vertex(schemaType.ID, SchemaBox(schemaType, simpleTypes, documentation), graph=graph)

	for schemaType, vertex in vertices.items():
		for row in vertex.Value.References:
			if row.Type is not schemaType and row.Type in vertices:
				vertex.EdgeToVertex(vertices[row.Type], edgeValue=row.ID)

	return graph


@export
def selectTypes(graph: DirectedGraph, start: Iterable[str], depth: Nullable[int] = None) -> list[Vertex]:
	"""
	Select the types reached from start types in the graph of a schema.

	:param graph:       The graph of :func:`createSchemaGraph`.
	:param start:       The names or IDs of the start types. A name an element and a type have is the element's.
	:param depth:       Optional, the number of references followed from a start type. Default: ``None``, as many as there
	                    are.
	:returns:           The vertices.
	:raises ValueError: If parameter 'graph' is None.
	:raises TypeError:  If parameter 'graph' is not of type :class:`~pyTooling.Graph.Graph`.
	:raises ValueError: If parameter 'start' is None.
	:raises TypeError:  If parameter 'start' is a :class:`str`, not an iterable of names.
	:raises TypeError:  If parameter 'start' is not iterable.
	:raises ValueError: If parameter 'start' names a type, which isn't in the graph.
	:raises TypeError:  If parameter 'depth' is not of type :class:`int`.
	:raises ValueError: If parameter 'depth' is negative.
	"""
	if graph is None:
		raise ValueError("Parameter 'graph' is None.")
	elif not isinstance(graph, DirectedGraph):
		ex = TypeError("Parameter 'graph' is not of type 'Graph'.")
		ex.add_note(f"Got type '{getFullyQualifiedName(graph)}'.")
		raise ex

	if start is None:
		raise ValueError("Parameter 'start' is None.")
	elif isinstance(start, str):
		ex = TypeError("Parameter 'start' is a string, not an iterable of names.")
		ex.add_note(f"Got value '{start}'.")
		raise ex
	elif not isinstance(start, Iterable):
		ex = TypeError("Parameter 'start' is not iterable.")
		ex.add_note(f"Got type '{getFullyQualifiedName(start)}'.")
		raise ex

	if depth is not None:
		if not isinstance(depth, int):
			ex = TypeError("Parameter 'depth' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(depth)}'.")
			raise ex
		elif depth < 0:
			ex = ValueError("Parameter 'depth' is negative.")
			ex.add_note(f"Got value '{depth}'.")
			raise ex

	reached = set()
	for name in start:
		for vertex in graph.IterateVertices():
			if name == vertex.Value.Type.Name or name == vertex.ID:
				reached |= collectNeighbourhood(vertex, graph.VertexCount if depth is None else depth, inbound=False)
				break
		else:
			ex = ValueError("Parameter 'start' names a type, which isn't in the graph.")
			ex.add_note(f"Got name '{name}'.")
			raise ex

	return [vertex for vertex in graph.IterateVertices() if vertex in reached]


@export
class SchemaDiagram(SchemaGraph):
	"""
	Base-class of the directives drawing a schema's types as boxes, connected from a member's row to the member's type.

	A derived class sets :attr:`~pyTooling.Sphinx.BaseDirective.directiveName` and overrides :meth:`_ReadSchema`.

	``:start:`` names the types drawn with the types they refer to, and ``:depth:`` limits how far references are
	followed. ``:exclude:`` leaves types out, ``:simple-types:`` states which simple types have a box, and
	``:documentation:`` writes a type's documentation into its box. ``:direction:`` is the direction of the edges,
	``:format:`` the drawing's :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`, and ``:alt:`` its alternative text.
	"""

	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		**SchemaGraph.option_spec,
		"alt":           strip,
		"start":         parseTypeNames,
		"depth":         directives.nonnegative_int,
		"exclude":       parseTypeNames,
		"simple-types":  SimpleTypes.Parse,
		"documentation": directives.flag,
		"direction":     SchemaDirection.Parse,
		"format":        DrawingFormat.Parse,
	}

	def _CreateNode(self, schemaFile: Path) -> Drawing:
		"""
		Read the schema, lay out its types, and create the node of the drawing.

		:param schemaFile:            Path of the schema to draw.
		:returns:                     The node, whose text lists the types and their members.
		:raises SphinxExtensionError: If there is no type to draw. |br|
		                              Option ``:simple-types:`` or ``:exclude:`` leaves out each of them.
		"""
		graph = createSchemaGraph(
			self._ReadSchema(schemaFile),
			self.options.get("exclude", None),
			self.options.get("simple-types", SimpleTypes.DEFAULT),
			"documentation" in self.options
		)
		if (start := self.options.get("start", None)) is not None:
			vertices = selectTypes(graph, start, self.options.get("depth", None))
		else:
			vertices = list(graph.IterateVertices())
			if "depth" in self.options:
				getLogger(__name__).warning(
					f"{self.directiveName}: Option ':depth:' without option ':start:' is ignored.",
					location=self.get_location(), type="pyTooling", subtype="schema_graph"
				)

		if len(vertices) == 0:
			ex = SphinxExtensionError("Schema has no type to draw.")
			ex.add_note("Option ':simple-types:' or ':exclude:' leaves out each of them.")
			raise ex

		isDownwards = self.options.get("direction", SchemaDirection.DEFAULT) is SchemaDirection.TopToBottom
		builder =     SchemaGraphBuilder(LayoutDirection.TopToBottom if isDownwards else LayoutDirection.LeftToRight)

		lines = []

		def addRows(rows: Iterable[SchemaRow], depth: int) -> None:
			"""
			Nested function for recursion.

			:param rows:  The rows, whose texts are added.
			:param depth: Number of rows they are nested in, and the box.
			"""
			for row in rows:
				texts = (text for text in (row.Name, row.TypeName, row.Occurrence) if text != "")
				lines.append(f"{'  ' * depth}{'  '.join(texts)}")
				addRows(row.Rows, depth + 1)

		for vertex in vertices:
			box = vertex.Value
			lines.append(f"{box.Name} {box.Kind}")
			for compartment in box.Compartments:
				addRows(compartment.Rows, 1)

		return Drawing.FromCanvas(
			builder.Draw(graph, vertices),
			self.options.get("format", DrawingFormat.DEFAULT),
			self.options.get("alt", f"Diagram of {schemaFile.name}"),
			location=self.get_location(),
			cacheDirectory=Path(self.env.doctreedir),
			text="\n".join(lines)
		)

	@classmethod
	def _ReadSchema(cls, schemaFile: Path) -> Schema:
		"""
		Read the schema.

		:param schemaFile: Path of the schema to read.
		:returns:          The schema's types.
		"""
		raise NotImplementedError(f"{cls.directiveName}: '_ReadSchema' is not implemented.")
