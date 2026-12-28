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
Options shared by the directives drawing a picture: its format, and the position of its legend.

A picture is e.g. a badge of :mod:`pyTooling.Sphinx.Shields`, or a graph drawn by an extension using pyTooling.Sphinx.
Every directive reads option ``:format:`` as :class:`PictureFormat`, and option ``:legend:`` as :class:`LegendPosition`,
so the options have the same values everywhere. A directive, whose legend can't be in a corner, reads the position by
:func:`legendAboveOrBelow`.
"""
from __future__           import annotations

from typing               import Optional as Nullable

from pyTooling.Common     import StringEnum
from pyTooling.Decorators import export


@export
class PictureFormat(StringEnum):
	"""
	The format of a picture, as a directive's option ``:format:`` states it.

	``raster`` and ``vector`` name a category of formats, of which the directive picks one. ``png`` and ``svg`` name a
	file format exactly.
	"""

	Auto =   "auto"    #: The directive picks the format per builder.
	Raster = "raster"  #: A raster format the directive picks, for every builder.
	Vector = "vector"  #: A vector format the directive picks, for every builder.
	PNG =    "png"     #: PNG, for every builder.
	SVG =    "svg"     #: SVG, for every builder.

	DEFAULT = Auto     #: An option without a value picks the format per builder.


@export
class LegendPosition(StringEnum):
	"""
	Where a legend is drawn, as a directive's option ``:legend:`` states it.

	A tree's legend gets the CSS class ``tree-legend-<value>``, a unit test summary's legend
	``report-unittest-legend-<value>``. They have no legend in a corner, see :func:`legendAboveOrBelow`.
	"""

	Top =         "top"           #: Above the picture, tree or table.
	Bottom =      "bottom"        #: Below the picture, tree or table.
	TopLeft =     "top-left"      #: In the picture's top left corner.
	TopRight =    "top-right"     #: In the picture's top right corner.
	BottomLeft =  "bottom-left"   #: In the picture's bottom left corner.
	BottomRight = "bottom-right"  #: In the picture's bottom right corner.
	Hidden =      "none"          #: Not at all.

	DEFAULT =     Bottom          #: An option without a value draws the legend below the picture, tree or table.


@export
def legendAboveOrBelow(option: Nullable[str]) -> LegendPosition:
	"""
	Option converter reading the position of a legend, which can't be in a corner.

	The legend of a table or a tree is such a legend: only a picture has corners.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The position: above, below, or not at all.
	:raises ValueError: If the value is no position.
	:raises ValueError: If the value names a corner.
	"""
	position = LegendPosition.Parse(option)
	if position is LegendPosition.Top or position is LegendPosition.Bottom or position is LegendPosition.Hidden:
		return position

	raise ValueError(f"The legend can't be in a corner: '{option}'. Use 'top', 'bottom' or 'none'.")
