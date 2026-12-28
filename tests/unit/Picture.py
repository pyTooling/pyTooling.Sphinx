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
Unit tests for :mod:`pyTooling.Sphinx.Picture`: the options shared by the directives drawing a picture.
"""
from pyTooling.Sphinx.Picture import LegendPosition, PictureFormat, legendAboveOrBelow
from pyTooling.Sphinx.Shields import ShieldFormat
from pyTooling.Sphinx.Tree    import LegendPosition as TreeLegendPosition
from pyTooling.Testing        import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Picture format")
class Format(Testcase):
	"""Option ':format:' of the directives drawing a picture."""

	@testcase("Values")
	def Values(self) -> None:
		"""
		The option names a category or a file format; without a value, the directive picks the format.

		Parses each value and no value, and checks the members.
		"""
		for value, member in (
			("auto",   PictureFormat.Auto),
			("raster", PictureFormat.Raster),
			("vector", PictureFormat.Vector),
			("png",    PictureFormat.PNG),
			("svg",    PictureFormat.SVG),
			(None,     PictureFormat.Auto),
		):
			with self.subTest(value=value):
				self.assertIs(member, PictureFormat.Parse(value))

	@testcase("Former names")
	def FormerNames(self) -> None:
		"""
		The names of the badges' format and of the tree's legend position can still be imported.

		Checks that both are the same class as the new one.
		"""
		self.assertIs(PictureFormat, ShieldFormat)
		self.assertIs(LegendPosition, TreeLegendPosition)


@testsuite("Legend position")
class Legend(Testcase):
	"""Option ':legend:': where the legend is drawn."""

	@testcase("Positions")
	def Positions(self) -> None:
		"""
		The legend is above, below, in a corner, or not drawn; without a value, it is below.

		Parses each position and no value, and checks the members.
		"""
		for value, position in (
			("top",          LegendPosition.Top),
			("bottom",       LegendPosition.Bottom),
			("top-left",     LegendPosition.TopLeft),
			("top-right",    LegendPosition.TopRight),
			("bottom-left",  LegendPosition.BottomLeft),
			("bottom-right", LegendPosition.BottomRight),
			("none",         LegendPosition.Hidden),
			(None,           LegendPosition.Bottom),
		):
			with self.subTest(value=value):
				self.assertIs(position, LegendPosition.Parse(value))

	@testcase("Unknown position")
	def Unknown(self) -> None:
		"""
		Any other value is rejected, and the note lists the positions.

		Parses 'left' and checks the ValueError and its note.
		"""
		with self.assertRaises(ValueError) as context:
			LegendPosition.Parse("left")

		self.assertEqual("'left' is not a valid LegendPosition.", str(context.exception))
		self.assertEqual(
			["Allowed values: top, bottom, top-left, top-right, bottom-left, bottom-right, none."],
			context.exception.__notes__
		)

	@testcase("Above or below")
	def AboveOrBelow(self) -> None:
		"""
		A legend of a tree or table is above, below, or not drawn.

		Converts each of these positions and no value, and checks the members.
		"""
		for value, position in (
			("top",    LegendPosition.Top),
			("bottom", LegendPosition.Bottom),
			("none",   LegendPosition.Hidden),
			(None,     LegendPosition.Bottom),
		):
			with self.subTest(value=value):
				self.assertIs(position, legendAboveOrBelow(value))

	@testcase("No corner")
	def NoCorner(self) -> None:
		"""
		A legend of a tree or table can't be in a corner.

		Converts each corner and an unknown value, and checks the ValueError.
		"""
		for value in ("top-left", "top-right", "bottom-left", "bottom-right"):
			with self.subTest(value=value):
				with self.assertRaises(ValueError) as context:
					legendAboveOrBelow(value)

				self.assertEqual(
					f"The legend can't be in a corner: '{value}'. Use 'top', 'bottom' or 'none'.", str(context.exception)
				)

		with self.assertRaises(ValueError) as context:
			legendAboveOrBelow("left")

		self.assertEqual("'left' is not a valid LegendPosition.", str(context.exception))
