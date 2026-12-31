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
Unit tests for :mod:`pyTooling.Sphinx.StructureGraph`: the graph of boxes, whose rows refer to other boxes.
"""
from pyTooling.Cartesian2D.Components.Structure import Compartment, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle
from pyTooling.Cartesian2D.Drawing              import Circle, Path
from pyTooling.Graph                            import Edge
from pyTooling.Testing                          import Testcase, testsuite, testcase

from pyTooling.Sphinx.StructureGraph            import ReferenceBox, ReferenceRow, StructureGraphBuilder, \
                                                       createStructureGraph


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class NamedBox(ReferenceBox[str]):
	"""The box of a type described by its name, with a row per reference."""

	def __init__(self, name: str, *references: tuple[str, ...]) -> None:
		"""
		Initializes a box with its rows.

		:param name:       Name of the type.
		:param references: Per row the names of the types it refers to.
		"""
		super().__init__(name, name, "«type»", style=StructureStyle(outline=None))

		rows = [ReferenceRow((TextCell("row"), ), types, rowID=index) for index, types in enumerate(references)]
		self._references.extend(rows)
		Compartment(rows=rows, parent=self)


@testsuite("Graph of boxes")
class Structure(Testcase):
	"""The graph of the boxes, and its drawing."""

	@testcase("Vertices and edges")
	def Graph(self) -> None:
		"""
		An edge connects a row with the box of each type it refers to.

		Creates the graph of three boxes, whose rows refer to several types, to their own type, and to a type without box.
		"""
		first =  NamedBox("A", ("B", "C"), ("A", "B"), ("D", ))
		second = NamedBox("B", ("A", ))
		graph =  createStructureGraph({1: first, 2: second, 3: NamedBox("C")})

		self.assertEqual("A", first.Type)
		self.assertListEqual([("B", "C"), ("A", "B"), ("D", )], [row.Types for row in first.References])
		self.assertListEqual([1, 2, 3], [vertex.ID for vertex in graph.IterateVertices()])
		self.assertIs(first, graph.GetVertexByID(1).Value)
		self.assertListEqual(
			[(1, 0, 2), (1, 0, 3), (1, 1, 2), (2, 0, 1)],
			[(edge.Source.ID, edge.Value, edge.Destination.ID) for edge in graph.IterateEdges()]
		)

	@testcase("Dots, rings and loops")
	def Dots(self) -> None:
		"""
		A row has a dot, a ring or a loop, and a row referring to its own and another type has two of them.

		Draws two boxes, and checks per row, if its circle is filled, and the number of loops.
		"""
		graph =  createStructureGraph({1: NamedBox("A", ("B", "D"), ("A", ), ("A", "D")), 2: NamedBox("B")})
		canvas = StructureGraphBuilder().Draw(graph)
		box =    next(child for child in canvas.Children if isinstance(child.Value, NamedBox) and child.Value.Name == "A")

		self.assertListEqual(
			[True, False], [shape.Fill is not None for shape in box.Children if isinstance(shape, Circle)]
		)
		self.assertEqual(2, sum(1 for shape in box.Children if isinstance(shape, Path)))
		self.assertEqual(1, sum(1 for child in canvas.Children if isinstance(child.Value, Edge)))

	@testcase("Parameter checks")
	def Parameters(self) -> None:
		"""A missing or wrong parameter is rejected."""
		for boxes, exceptionType, message in (
			(None,     ValueError, "Parameter 'boxes' is None."),
			([],       TypeError,  "Parameter 'boxes' is not a mapping."),
			({1: "a"}, TypeError,  "A value of parameter 'boxes' is not of type 'ReferenceBox'.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					_ = createStructureGraph(boxes)

				self.assertEqual(message, str(context.exception))
