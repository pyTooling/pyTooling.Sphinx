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
Unit tests for the language-neutral half of the schema graphs: the graph of a schema's boxes, and the former
:class:`~pyTooling.Sphinx.SchemaGraph.DotGraph`.
"""
from textwrap                       import dedent

from pyTooling.Sphinx.SchemaDrawing import SimpleTypes
from pyTooling.Sphinx.SchemaGraph   import DotGraph, SchemaDirection, SchemaDiagram, createSchemaGraph, \
                                           parseTypeNames, selectTypes
from pyTooling.Sphinx.SchemaModel   import DerivationKind, MemberKind, Schema, SchemaMember, SchemaType, TypeKind
from pyTooling.Testing              import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Schema graph")
class Graphs(Testcase):
	"""The graph every schema graph is drawn as."""

	@testcase("Shared look")
	def SharedAttributes(self) -> None:
		"""
		An empty schema graph carries the attributes every schema graph shares.

		Renders an empty DotGraph and compares it with the expected DOT: left to right, the node separation, record nodes
		and the fonts of nodes and edges.
		"""
		self.assertEqual(dedent("""\
			digraph "schema" {
			  rankdir="LR";
			  nodesep=0.4;
			  node [shape="record", fontname="sans-serif", fontsize=10];
			  edge [fontname="sans-serif", fontsize=9];
			}
			"""), str(DotGraph()))

	@testcase("Graph identifier")
	def Identifier(self) -> None:
		"""
		A schema graph is written under the identifier it is given.

		Renders a DotGraph named 'other' and checks the DOT text starts with that identifier.
		"""
		self.assertTrue(str(DotGraph("other")).startswith('digraph "other" {'))

	@testcase("Identifier checks")
	def Identifier_Parameters(self) -> None:
		"""
		A missing or non-string identifier is rejected.

		Creates a DotGraph with None and with an integer, and checks the ValueError and TypeError and their messages.
		"""
		for identifier, exceptionType, message in (
			(None, ValueError, "Parameter 'identifier' is None."),
			(1,    TypeError,  "Parameter 'identifier' is not of type 'str'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					DotGraph(identifier)
				self.assertEqual(message, str(context.exception))

	@testcase("Record node")
	def Record(self) -> None:
		"""
		A record is its title in guillemets, followed by one compartment per sequence of rows.

		Adds a record with a title holding a '|', a compartment of two rows, an empty compartment and an attribute, and
		checks the node is returned, the title is escaped, the rows are left-aligned and the empty compartment is a space.
		"""
		graph = DotGraph()
		node = graph.AddRecord("t", "t|1", (("a", "b"), ()), {"style": "filled"})

		self.assertIs(node, graph.GetNode("t"))
		self.assertIn('  "t" [style="filled", label="{«t\\|1»|a\\lb\\l| }"];\n', str(graph))

	@testcase("Record title checks")
	def Record_Parameters(self) -> None:
		"""
		A missing or non-string record title is rejected.

		Adds a record with None and with an integer as title, and checks the ValueError and TypeError and their messages.
		"""
		graph = DotGraph()
		for title, exceptionType, message in (
			(None, ValueError, "Parameter 'title' is None."),
			(1,    TypeError,  "Parameter 'title' is not of type 'str'."),
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					graph.AddRecord("t", title)
				self.assertEqual(message, str(context.exception))

	@testcase("Node on demand")
	def GetOrAddNode(self) -> None:
		"""
		An edge's target without a record of its own becomes a plain node, once.

		Asks for an existing record and gets it back; asks twice for 'xsd:anyType' and gets the same new node, which is
		written as a plain node.
		"""
		graph = DotGraph()
		record = graph.AddRecord("t", "t")

		self.assertIs(record, graph.GetOrAddNode("t"))
		plain = graph.GetOrAddNode("xsd:anyType")
		self.assertIs(plain, graph.GetOrAddNode("xsd:anyType"))
		self.assertIn('  "xsd:anyType";\n', str(graph))


@testsuite("Graph of a schema")
class SchemaGraphs(Testcase):
	"""The graph, whose vertices are the boxes of a schema's types."""

	def _Schema(self) -> Schema:
		"""
		Create a schema: element 'Root' of type 'root', which refers to itself, to 'leaf' and to enumeration 'color'.

		:returns: The schema.
		"""
		schema =  Schema()
		element = SchemaType("<Root>", "Root", TypeKind.Element, parent=schema)
		root =    SchemaType("root", "root", TypeKind.ComplexType, parent=schema)
		color =   SchemaType("color", "color", TypeKind.Enumeration, parent=schema)
		leaf =    SchemaType("leaf", "leaf", TypeKind.ComplexType, parent=schema)
		leaf.DeriveFrom(DerivationKind.Extension, "root", root)
		SchemaMember(MemberKind.Unnamed, "", "root", root, None, None, parent=element)
		SchemaMember(MemberKind.Attribute, "color", "color", color, parent=root)
		SchemaMember(MemberKind.Element, "Root", "root", root, 0, None, parent=root)
		SchemaMember(MemberKind.Element, "Leaf", "leaf", leaf, 0, None, parent=root)

		return schema

	@testcase("Vertices and edges")
	def Graph(self) -> None:
		"""
		A type is a vertex, and a row referring to another type is an edge.

		Creates the graph and checks the vertices, and per edge its source, its row's ID and its destination.
		"""
		graph = createSchemaGraph(self._Schema())

		self.assertListEqual(["<Root>", "root", "color", "leaf"], [vertex.ID for vertex in graph.IterateVertices()])
		self.assertListEqual(
			[("<Root>", 0, "root"), ("root", 0, "color"), ("root", 2, "leaf"), ("leaf", 0, "root")],
			[(edge.Source.ID, edge.Value, edge.Destination.ID) for edge in graph.IterateEdges()]
		)

	@testcase("Types without box")
	def SimpleTypes(self) -> None:
		"""
		A simple type drawn inline has no vertex.

		Creates the graph with ``SimpleTypes.Inline`` and checks the vertices.
		"""
		graph = createSchemaGraph(self._Schema(), simpleTypes=SimpleTypes.Inline)

		self.assertListEqual(["<Root>", "root", "leaf"], [vertex.ID for vertex in graph.IterateVertices()])

	@testcase("Excluded types")
	def Exclude(self) -> None:
		"""
		An excluded type has no vertex, but the row referring to it is kept.

		Creates the graph without 'leaf' and checks the vertices and the rows of 'root'.
		"""
		graph = createSchemaGraph(self._Schema(), exclude=["leaf"])

		self.assertListEqual(["<Root>", "root", "color"], [vertex.ID for vertex in graph.IterateVertices()])
		self.assertListEqual(
			["@color", "Root", "Leaf"], [row.Name for row in graph.GetVertexByID("root").Value.IterateRows()]
		)

	@testcase("Selected types")
	def Select(self) -> None:
		"""
		The types reached from start types are selected, up to a depth.

		Selects from 'leaf' without a depth, with depth 0 and 1, and from element '<Root>' with depth 1.
		"""
		graph = createSchemaGraph(self._Schema())
		for start, depth, selected in (
			(["leaf"],          None, ["root", "color", "leaf"]),
			(["leaf"],          0,    ["leaf"]),
			(["leaf"],          1,    ["root", "leaf"]),
			(["<Root>"],        1,    ["<Root>", "root"]),
			(["Root"],          0,    ["<Root>"]),
			(["color", "leaf"], 0,    ["color", "leaf"])
		):
			with self.subTest(start=start, depth=depth):
				self.assertListEqual(selected, [vertex.ID for vertex in selectTypes(graph, start, depth)])

	@testcase("Parameter checks")
	def Parameters(self) -> None:
		"""
		A missing or wrong parameter is rejected.

		Calls 'createSchemaGraph' and 'selectTypes' with wrong parameters, and checks the exceptions and messages.
		"""
		schema = self._Schema()
		graph =  createSchemaGraph(schema)
		boxes =  SimpleTypes.Boxes
		for function, arguments, exceptionType, message in (
			(createSchemaGraph, (None, ), ValueError, "Parameter 'schema' is None."),
			(createSchemaGraph, ("a", ), TypeError, "Parameter 'schema' is not of type 'Schema'."),
			(createSchemaGraph, (schema, 1), TypeError, "Parameter 'exclude' is not iterable."),
			(createSchemaGraph, (schema, "ab"), TypeError, "Parameter 'exclude' is a string, not an iterable of names."),
			(createSchemaGraph, (schema, ["a"]), ValueError, "Parameter 'exclude' names a type, which isn't in the schema."),
			(createSchemaGraph, (schema, None, None), ValueError, "Parameter 'simpleTypes' is None."),
			(createSchemaGraph, (schema, None, "boxes"), TypeError, "Parameter 'simpleTypes' is not of type 'SimpleTypes'."),
			(createSchemaGraph, (schema, None, boxes, None), ValueError, "Parameter 'documentation' is None."),
			(createSchemaGraph, (schema, None, boxes, 1), TypeError, "Parameter 'documentation' is not of type 'bool'."),
			(selectTypes, (None, ["a"]), ValueError, "Parameter 'graph' is None."),
			(selectTypes, (schema, ["a"]), TypeError, "Parameter 'graph' is not of type 'Graph'."),
			(selectTypes, (graph, None), ValueError, "Parameter 'start' is None."),
			(selectTypes, (graph, 1), TypeError, "Parameter 'start' is not iterable."),
			(selectTypes, (graph, "root"), TypeError, "Parameter 'start' is a string, not an iterable of names."),
			(selectTypes, (graph, ["a"]), ValueError, "Parameter 'start' names a type, which isn't in the graph."),
			(selectTypes, (graph, [], "1"), TypeError, "Parameter 'depth' is not of type 'int'."),
			(selectTypes, (graph, [], -1), ValueError, "Parameter 'depth' is negative.")
		):
			with self.subTest(function=function.__name__, message=message):
				with self.assertRaises(exceptionType) as context:
					function(*arguments)
				self.assertEqual(message, str(context.exception))

	@testcase("Names in an option")
	def ParseTypeNames(self) -> None:
		"""
		Names of types are separated by commas or white space.

		Parses such options, and checks an option without a name is rejected.
		"""
		self.assertListEqual(["a", "b", "c"], parseTypeNames("a, b c"))
		for option in (None, "", " , "):
			with self.subTest(option=option):
				with self.assertRaises(ValueError) as context:
					parseTypeNames(option)
				self.assertEqual("No name given.", str(context.exception))

	@testcase("Base-class")
	def BaseClass(self) -> None:
		"""
		A directive has to override the reading of its schema, and draws downwards by default.

		Calls the base-class' method, and parses an empty direction.
		"""
		class Diagram(SchemaDiagram):
			"""A directive not reading its schema."""

			directiveName = "diagram"

		with self.assertRaises(NotImplementedError) as context:
			Diagram._ReadSchema(None)

		self.assertEqual("diagram: '_ReadSchema' is not implemented.", str(context.exception))
		self.assertIs(SchemaDirection.TopToBottom, SchemaDirection.Parse(None))
