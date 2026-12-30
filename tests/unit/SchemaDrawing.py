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
Unit tests for :mod:`pyTooling.Sphinx.SchemaDrawing`: the boxes of a schema's types, and their drawing.
"""
from typing                             import Iterator

from pyTooling.Cartesian2D              import Element2D
from pyTooling.Cartesian2D.Drawing      import Circle, CorneredPolygon, Path, Text
from pyTooling.Cartesian2D.Groups       import Canvas2D, Group2D
from pyTooling.Cartesian2D.Render.SVG   import SVGRenderer
from pyTooling.Cartesian2D.Render.TikZ  import TikZRenderer
from pyTooling.Graph                    import Edge
from pyTooling.Graph.Layout             import LayoutDirection
from pyTooling.Sphinx.SchemaDrawing     import SchemaBox, SchemaGraphBuilder, SimpleTypes
from pyTooling.Sphinx.SchemaGraph       import createSchemaGraph, selectTypes
from pyTooling.Sphinx.SchemaModel       import CompositorKind, ConstraintKind, DerivationKind, MemberKind, Schema, \
                                               SchemaCompositor, SchemaConstraint, SchemaMember, SchemaType, TypeKind
from pyTooling.Testing                  import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Box of a type")
class Boxes(Testcase):
	"""How a type's members are arranged in rows."""

	@testcase("Size")
	def Size(self) -> None:
		"""
		The box is as large as its texts.

		Creates the box of a type without members, whose name are 4 characters, a gap of 2, and the kind 8 small characters,
		and the box with a member. Checks the sizes: a character is 5.4 wide, a small one 4.32, the padding 7.2, the header
		17.1 high and a row 13.5.
		"""
		schemaType = SchemaType("a", "Type", TypeKind.Object)
		size =       SchemaBox(schemaType).Size

		self.assertAlmostEqual(6 * 5.4 + 8 * 4.32 + 14.4, size.Width)
		self.assertAlmostEqual(17.1, size.Height)

		SchemaMember(MemberKind.Element, "aMember", "aType", minimum=0, parent=schemaType)
		box = SchemaBox(schemaType)

		self.assertAlmostEqual((7 + 2 + 5 + 2 + 8) * 5.4 + 14.4, box.Size.Width)
		self.assertAlmostEqual(17.1 + 13.5, box.Size.Height)
		self.assertTupleEqual((), box.References)

	@testcase("Sections and brackets")
	def Sections(self) -> None:
		"""
		A separator is below the base type and below the attributes, and the content of a compositor is nested.

		Creates a derived type with an attribute, and an element in nested compositors, and checks both.
		"""
		schemaType = SchemaType("a", "Type", TypeKind.ComplexType)
		schemaType.DeriveFrom(DerivationKind.Extension, "Base")
		SchemaMember(MemberKind.Attribute, "a", parent=schemaType)
		choice =   SchemaCompositor(CompositorKind.Choice, None, 0, 1, parent=schemaType)
		sequence = SchemaCompositor(CompositorKind.Sequence, parent=choice)
		SchemaMember(MemberKind.Element, "b", parent=sequence)
		box = SchemaBox(schemaType)

		self.assertListEqual(["extends", "@a", "choice", "sequence", "b"], [row.Name for row in box.IterateRows()])
		self.assertListEqual([False, True, True, False, False], [row.IsSection for row in box.IterateRows()])

		base, attribute, outer = box.Compartments[0].Rows
		self.assertIs(base, box.BaseRow)
		self.assertTupleEqual((), attribute.Rows)
		self.assertEqual("sequence", outer.Rows[0].Name)
		self.assertEqual("b", outer.Rows[0].Rows[0].Name)

	@testcase("References")
	def References(self) -> None:
		"""
		A row referring to a type having a box has an ID; the row of a base type without box has none.

		Creates a type derived from a builtin type, with an element of a type and one of a builtin type.
		"""
		other =      SchemaType("b", "Other", TypeKind.ComplexType)
		schemaType = SchemaType("a", "Type", TypeKind.ComplexType)
		schemaType.DeriveFrom(DerivationKind.Extension, "xsd:string")
		SchemaMember(MemberKind.Element, "builtin", "xsd:int", parent=schemaType)
		SchemaMember(MemberKind.Element, "other", "Other", other, parent=schemaType)
		box = SchemaBox(schemaType)

		self.assertIsNone(box.BaseRow.ID)
		self.assertIsNone(box.BaseRow.Type)
		self.assertEqual(1, len(box.References))
		self.assertEqual(0, box.References[0].ID)
		self.assertIs(other, box.References[0].Type)
		self.assertAlmostEqual(17.1 + 2.5 * 13.5, box.RowPosition(0))

	@testcase("Documentation")
	def Documentation(self) -> None:
		"""
		A documentation is shortened to 150 characters.

		Creates the box of a type with a long documentation, without and with drawing it, and with one of several lines.
		"""
		schemaType = SchemaType("a", "Type", TypeKind.ComplexType, documentation="Lorem ipsum " * 30)

		self.assertIsNone(SchemaBox(schemaType).Description)

		description = SchemaBox(schemaType, documentation=True).Description
		self.assertLessEqual(len(description), 150)
		self.assertTrue(description.endswith(" …"))

		schemaType = SchemaType("a", "Type", TypeKind.ComplexType, documentation="Lorem\n    ipsum\n")
		self.assertEqual("Lorem ipsum", SchemaBox(schemaType, documentation=True).Description)

	@testcase("Long texts")
	def Shorten(self) -> None:
		"""
		A long pattern is continued in further rows, a long default is shortened, and a long enumeration says how many
		values are left out.

		Creates a type with patterns of 40 and 200 characters, an empty and a long default, and an enumeration of 15 values.
		"""
		schemaType = SchemaType("a", "Type", TypeKind.SimpleType)
		SchemaMember(MemberKind.Restriction, "pattern", "x" * 40, minimum=None, parent=schemaType)
		SchemaMember(MemberKind.Restriction, "pattern", "y" * 200, minimum=None, parent=schemaType)
		SchemaMember(MemberKind.Attribute, "a", "string", default="", parent=schemaType)
		SchemaMember(MemberKind.Attribute, "b", "string", default="z" * 40, parent=schemaType)

		self.assertListEqual([
			("pattern", "x" * 32),
			("",        "x" * 8),
			("pattern", "y" * 32),
			("",        "y" * 32),
			("",        "y" * 32),
			("",        "y" * 31 + "…"),
			("@a",      'string = ""'),
			("@b",      f"string = {'z' * 31}…")
		], [(row.Name, row.TypeName) for row in SchemaBox(schemaType).IterateRows()])

		enumeration = SchemaType("b", "Enumeration", TypeKind.Enumeration)
		for value in range(15):
			SchemaMember(MemberKind.Value, str(value), minimum=None, parent=enumeration)

		names = [row.Name for row in SchemaBox(enumeration).IterateRows()]
		self.assertEqual(13, len(names))
		self.assertEqual("… 3 more", names[-1])

	@testcase("Union drawn inline")
	def Describe(self) -> None:
		"""
		A union drawn inline names its types, and describes those without a name.

		Creates an attribute of a union of a named type, an anonymous pattern and a constant, and checks its row.
		"""
		pattern = SchemaType("p", "", TypeKind.Value)
		pattern.DeriveFrom(DerivationKind.Restriction, "string")
		SchemaMember(MemberKind.Restriction, "pattern", "[a-z]", minimum=None, parent=pattern)
		union = SchemaType("u", "u", TypeKind.Value)
		anyOf = SchemaCompositor(CompositorKind.AnyOf, minimum=None, parent=union)
		SchemaMember(MemberKind.Unnamed, "", "number", minimum=None, parent=anyOf)
		SchemaMember(MemberKind.Unnamed, "", "", pattern, None, parent=anyOf)
		SchemaMember(MemberKind.Unnamed, "", "string", None, None, default="A", isFixed=True, parent=anyOf)
		schemaType = SchemaType("t", "t", TypeKind.Object)
		SchemaMember(MemberKind.Element, "a", "", union, parent=schemaType)

		box = SchemaBox(schemaType, SimpleTypes.Enumerations)
		self.assertListEqual(["number | string {[a-z]} | strin…"], [row.TypeName for row in box.IterateRows()])

	@testcase("Anonymous types")
	def Anonymous(self) -> None:
		"""
		An anonymous type is written as its base type, if it's a simple type, otherwise as its kind.

		Creates a member per anonymous type, and checks its row.
		"""
		for kind, baseName, text in (
			(TypeKind.SimpleType,  "xsd:string", "xsd:string"),
			(TypeKind.Value,       "string",     "string"),
			(TypeKind.Value,       "",           "value"),
			(TypeKind.Enumeration, "string",     "enumeration"),
			(TypeKind.ComplexType, "Base",       "complexType")
		):
			with self.subTest(kind=kind, baseName=baseName):
				anonymous = SchemaType("a", "a", kind)
				if baseName != "":
					anonymous.DeriveFrom(DerivationKind.Restriction, baseName)

				schemaType = SchemaType("t", "t", TypeKind.Object)
				SchemaMember(MemberKind.Element, "a", "", anonymous, parent=schemaType)

				self.assertListEqual([text], [row.TypeName for row in SchemaBox(schemaType).IterateRows()])

	@testcase("Types with box")
	def HasBox(self) -> None:
		"""
		The option decides which simple types have a box; any other type has one.

		Checks each value of the option with a type per kind.
		"""
		for kind, boxes, enumerations, inline in (
			(TypeKind.Element,     True, True,  True),
			(TypeKind.ComplexType, True, True,  True),
			(TypeKind.Object,      True, True,  True),
			(TypeKind.Enumeration, True, True,  False),
			(TypeKind.SimpleType,  True, False, False),
			(TypeKind.Value,       True, False, False)
		):
			with self.subTest(kind=kind):
				schemaType = SchemaType("a", "Type", kind)
				self.assertIs(boxes, SimpleTypes.Boxes.HasBox(schemaType))
				self.assertIs(enumerations, SimpleTypes.Enumerations.HasBox(schemaType))
				self.assertIs(inline, SimpleTypes.Inline.HasBox(schemaType))

	@testcase("Parameter checks")
	def Parameters(self) -> None:
		"""
		A missing or wrong parameter is rejected.

		Creates boxes and a builder with wrong parameters, and checks the exceptions and messages.
		"""
		schemaType = SchemaType("a", "Type", TypeKind.ComplexType)
		boxes =      SimpleTypes.Boxes
		for cls, arguments, exceptionType, message in (
			(SchemaBox, (None, ), ValueError, "Parameter 'schemaType' is None."),
			(SchemaBox, ("a", ), TypeError, "Parameter 'schemaType' is not of type 'SchemaType'."),
			(SchemaBox, (schemaType, None), ValueError, "Parameter 'simpleTypes' is None."),
			(SchemaBox, (schemaType, "inline"), TypeError, "Parameter 'simpleTypes' is not of type 'SimpleTypes'."),
			(SchemaBox, (schemaType, boxes, None), ValueError, "Parameter 'documentation' is None."),
			(SchemaBox, (schemaType, boxes, 1), TypeError, "Parameter 'documentation' is not of type 'bool'."),
			(SchemaGraphBuilder, (None, ), ValueError, "Parameter 'direction' is None."),
			(SchemaGraphBuilder, ("down", ), TypeError, "Parameter 'direction' is not of type 'LayoutDirection'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					cls(*arguments)
				self.assertEqual(message, str(context.exception))


@testsuite("Drawing of a schema")
class Drawings(Testcase):
	"""The drawing of the boxes and of the edges between them."""

	def _Schema(self) -> Schema:
		"""
		Create a schema: type 'tree' containing itself, a 'leaf' derived from it, and enumeration 'color'.

		:returns: The schema.
		"""
		schema = Schema()
		tree =   SchemaType("tree", "tree", TypeKind.ComplexType, True, parent=schema)
		leaf =   SchemaType("leaf", "leaf", TypeKind.ComplexType, parent=schema)
		color =  SchemaType("color", "color", TypeKind.Enumeration, parent=schema)
		leaf.DeriveFrom(DerivationKind.Extension, "tree", tree)
		SchemaMember(MemberKind.Value, "red", minimum=None, parent=color)
		choice = SchemaCompositor(CompositorKind.Choice, None, 0, None, parent=tree)
		SchemaMember(MemberKind.Element, "Tree", "tree", tree, parent=choice)
		SchemaMember(MemberKind.Element, "Color", "color", color, parent=choice)

		return schema

	def _Iterate(self, element: Canvas2D | Group2D) -> Iterator[Element2D]:
		"""
		Iterate the shapes and texts of a drawing, also those in groups.

		:param element: The canvas or group.
		:returns:       An iterator of the elements.
		"""
		for child in element.Children:
			if isinstance(child, Group2D):
				yield from self._Iterate(child)
			else:
				yield child

	@testcase("Texts")
	def Texts(self) -> None:
		"""
		Every name, type and occurrence is written, but an alternative of a choice isn't required.

		Draws the schema in each direction and checks the texts of the abstract type 'tree'.
		"""
		for direction in LayoutDirection:
			with self.subTest(direction=direction):
				canvas = SchemaGraphBuilder(direction).Draw(createSchemaGraph(self._Schema()))
				texts =  [element.Content for element in self._Iterate(canvas) if isinstance(element, Text)]

				start = texts.index("«abstract complexType»") - 1
				self.assertListEqual(
					["tree", "«abstract complexType»", "choice", "0..*", "Tree", "tree", "Color", "color"],
					texts[start:start + 8]
				)

	@testcase("Derived type and member of a type")
	def Arrowheads_Mixed(self) -> None:
		"""
		The hollow arrowhead of a derived type and the filled one of a member are at different positions.

		Draws a type, which another one extends and contains, in both directions, and checks both arrowheads.
		"""
		schema =  Schema()
		base =    SchemaType("base", "base", TypeKind.ComplexType, parent=schema)
		derived = SchemaType("derived", "derived", TypeKind.ComplexType, parent=schema)
		SchemaConstraint(ConstraintKind.Unique, "U", ".", ("@a", ), parent=derived)
		derived.DeriveFrom(DerivationKind.Extension, "base", base)
		SchemaMember(MemberKind.Element, "Child", "base", base, parent=derived)

		box = SchemaBox(derived)
		self.assertListEqual(["unique U", "extends", "Child"], [row.Name for row in box.IterateRows()])
		self.assertEqual("extends", box.BaseRow.Name)
		self.assertIsNone(SchemaBox(base).BaseRow)
		for direction in (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight):
			with self.subTest(direction=direction):
				canvas =     SchemaGraphBuilder(direction).Draw(createSchemaGraph(schema))
				arrowheads = [group.Children[1] for group in canvas.Children if isinstance(group.Value, Edge)]

				self.assertEqual(2, len(arrowheads))
				self.assertEqual(1, sum(1 for arrowhead in arrowheads if arrowhead.Fill is None))
				tips = {(arrowhead.Points[0].X, arrowhead.Points[0].Y) for arrowhead in arrowheads}
				self.assertEqual(2, len(tips))

	@testcase("Dots, rings and loops")
	def Dots(self) -> None:
		"""
		A row referring to a drawn type has a dot, to a type left out a ring, and to its own type a loop.

		Draws the whole schema, then 'tree' alone, and checks the circles and the number of loops, which are the paths in
		the group of a box.
		"""
		graph = createSchemaGraph(self._Schema())
		for vertices, dots in (
			(None,                            [True, True]),
			(selectTypes(graph, ["tree"], 0), [False])
		):
			with self.subTest(dots=dots):
				canvas =   SchemaGraphBuilder().Draw(graph, vertices)
				elements = list(self._Iterate(canvas))
				loops =    [
					shape for group in canvas.Children if isinstance(group.Value, SchemaBox)
					for shape in group.Children if isinstance(shape, Path)
				]

				self.assertListEqual(
					dots, [shape.Fill is not None for shape in elements if isinstance(shape, Circle) and shape.Stroke is not None]
				)
				self.assertEqual(1, len(loops))

	@testcase("Sides of a box")
	def Sides(self) -> None:
		"""
		An edge starts at a member's row, and its arrowhead ends at the side of the type facing the member's box.

		Draws an edge from 'a' to 'b' in each direction, and compares its ends, the row's dot and the loop with the boxes.
		"""
		schema = Schema()
		typeA =  SchemaType("a", "a", TypeKind.Object, parent=schema)
		typeB =  SchemaType("b", "b", TypeKind.Object, parent=schema)
		SchemaMember(MemberKind.Element, "Other", "b", typeB, parent=typeA)
		SchemaMember(MemberKind.Element, "Self", "a", typeA, parent=typeA)
		graph = createSchemaGraph(schema)
		for direction in LayoutDirection:
			with self.subTest(direction=direction):
				canvas =    SchemaGraphBuilder(direction).Draw(graph)
				outlines =  {child.Value.ID: child.BoundingBox for child in canvas.Children if type(child) is CorneredPolygon}
				edge =      next(child for child in canvas.Children if isinstance(child.Value, Edge))
				boxes =     {child.Value.Name: child for child in canvas.Children if isinstance(child.Value, SchemaBox)}
				box =       boxes["a"]
				dot =       next(shape for shape in box.Children if isinstance(shape, Circle))
				loop =      next(shape for shape in box.Children if isinstance(shape, Path))
				start =     edge.Children[0].Segments[0].Start
				arrowhead = edge.Children[1].BoundingBox
				if direction is LayoutDirection.RightToLeft:
					self.assertAlmostEqual(outlines["a"].MinX, start.X)
					self.assertEqual(0, dot.Center.X)
					self.assertLess(loop.BoundingBox.MinX, 0)
				else:
					self.assertAlmostEqual(outlines["a"].MaxX, start.X)
					self.assertEqual(box.Value.Size.Width, dot.Center.X)
					self.assertGreater(loop.BoundingBox.MaxX, box.Value.Size.Width)

				if direction is LayoutDirection.TopToBottom:
					self.assertAlmostEqual(outlines["b"].MinY, arrowhead.MaxY, delta=2)
				elif direction is LayoutDirection.BottomToTop:
					self.assertAlmostEqual(outlines["b"].MaxY, arrowhead.MinY, delta=2)
				elif direction is LayoutDirection.LeftToRight:
					self.assertAlmostEqual(outlines["b"].MinX, arrowhead.MaxX, delta=2)
				else:
					self.assertAlmostEqual(outlines["b"].MaxX, arrowhead.MinX, delta=2)

	@testcase("Arrowhead of a base type")
	def BaseType(self) -> None:
		"""
		The arrowhead at a base type isn't filled, any other one is.

		Draws the schema and checks the arrowheads: from 'leaf' to 'tree', and from 'tree' to 'color'.
		"""
		canvas =     SchemaGraphBuilder().Draw(createSchemaGraph(self._Schema()))
		arrowheads = {
			(group.Value.Source.ID, group.Value.Destination.ID): group.Children[1]
			for group in canvas.Children if isinstance(group.Value, Edge)
		}

		self.assertEqual(2, len(arrowheads))
		self.assertIsNone(arrowheads["leaf", "tree"].Fill)
		self.assertIsNotNone(arrowheads["tree", "color"].Fill)

	@testcase("Base type without box")
	def BaseTypeWithoutBox(self) -> None:
		"""
		The arrowhead at a member's type is filled, if the base type has no box.

		Draws a type derived from a builtin type, with an element of another type.
		"""
		schema = Schema()
		other =  SchemaType("other", "other", TypeKind.ComplexType, parent=schema)
		tree =   SchemaType("tree", "tree", TypeKind.ComplexType, parent=schema)
		tree.DeriveFrom(DerivationKind.Extension, "xsd:string")
		SchemaMember(MemberKind.Element, "Other", "other", other, parent=tree)
		canvas = SchemaGraphBuilder().Draw(createSchemaGraph(schema))

		(edge, ) = (group for group in canvas.Children if isinstance(group.Value, Edge))
		self.assertIsNotNone(edge.Children[1].Fill)

	@testcase("Cycle")
	def Cycle(self) -> None:
		"""
		No line of an edge closing a cycle crosses the box it points to.

		Draws types 'a' -> 'b' -> 'c', where 'c' and 'd' refer to 'b', in each direction, and compares the points of every
		line with the interior of every box.
		"""
		schema = Schema()
		types =  {name: SchemaType(name, name, TypeKind.Object, parent=schema) for name in "abcd"}
		for source, destination in ("ab", "bc", "bd", "cb", "db"):
			SchemaMember(MemberKind.Element, "member", destination, types[destination], parent=types[source])

		graph = createSchemaGraph(schema)
		for direction in LayoutDirection:
			with self.subTest(direction=direction):
				canvas = SchemaGraphBuilder(direction).Draw(graph)
				boxes =  [child.BoundingBox for child in canvas.Children if type(child) is CorneredPolygon]
				lines =  [
					child.Children[0] for child in canvas.Children
					if isinstance(child, Group2D) and isinstance(child.Value, Edge)
				]
				self.assertEqual(4, len(boxes))
				self.assertEqual(5, len(lines))
				for line in lines:
					points = [point for segment in line.Segments for point in (segment.Start, segment.End)]
					for start, end in zip(points, points[1:]):
						for box in boxes:
							self.assertFalse(
								min(start.X, end.X) < box.MaxX - 1 and max(start.X, end.X) > box.MinX + 1
								and min(start.Y, end.Y) < box.MaxY - 1 and max(start.Y, end.Y) > box.MinY + 1
							)

	@testcase("Colors")
	def Colors(self) -> None:
		"""
		An edge to a simple type or an enumeration has the color of this kind.

		Draws an object referring to an object, a simple type and an enumeration. Checks that the edges have three colors.
		"""
		schema = Schema()
		root =   SchemaType("root", "root", TypeKind.Object, parent=schema)
		for kind in (TypeKind.Object, TypeKind.SimpleType, TypeKind.Enumeration):
			schemaType = SchemaType(kind.value, kind.value, kind, parent=schema)
			SchemaMember(MemberKind.Element, kind.value, kind.value, schemaType, parent=root)

		canvas = SchemaGraphBuilder().Draw(createSchemaGraph(schema))

		colors = [
			child.Children[0].Stroke.Color for child in canvas.Children
			if isinstance(child, Group2D) and isinstance(child.Value, Edge)
		]
		self.assertEqual(3, len(colors))
		self.assertEqual(3, len(set(colors)))

	@testcase("Output formats")
	def Render(self) -> None:
		"""
		The drawing is in the text color of the page, and fits every vector format.

		Renders the schema as SVG and as TikZ picture.
		"""
		canvas = SchemaGraphBuilder().Draw(createSchemaGraph(self._Schema()))

		self.assertIn('stroke="currentColor"', SVGRenderer(canvas).Render())
		self.assertIn("complexType", TikZRenderer(canvas).Render())
