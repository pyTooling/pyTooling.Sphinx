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
# Copyright 2023-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Workarounds for Sphinx and docutils problems.
"""
from typing                            import Any, Optional as Nullable

from docutils                          import nodes
from docutils.nodes                    import table
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util.logging               import getLogger
from sphinx.writers.text               import column_width

from pyTooling.Decorators              import export


@export
class FixLatexTableWidths(SphinxPostTransform):
	"""
	A post-transform giving the report tables in LaTeX the column widths their directives state.

	Without class ``colwidths-given``, Sphinx' LaTeX writer computes the widths itself and ignores the ones the table's
	column specifications state, which squeezes a wide table - such as a unit test or code coverage report - into the
	page.
	"""

	default_priority = 500                                                    #: Priority among the post-transforms.
	formats =          ("latex", )                                            #: Output formats the transform runs for.
	tableClasses =     ("report-unittest-table", "report-codecov-table")      #: CSS classes of the tables it fixes.

	def run(self, **kwargs: Any) -> None:
		"""
		Add class ``colwidths-given`` to every report table that hasn't it yet.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		for tableNode in self.document.findall(table):
			if (cssClasses := tableNode.get("classes", None)) is None:
				continue

			if any(tableClass in cssClasses for tableClass in self.tableClasses):
				if "colwidths-given" not in cssClasses:
					cssClasses.append("colwidths-given")

					getLogger(__name__).info(
						"Applied 'colwidths-given' to a table via FixLatexTableWidths transform.", location=tableNode
					)


@export
class FixTextTables(SphinxPostTransform):
	"""
	A post-transform making the tables of the directives readable in the text builder.

	Sphinx' text writer writes a text, which is a direct child of a cell, letter by letter. It also takes the relative
	column widths of a table as numbers of characters. So such texts are put into paragraphs, and the columns get the
	width of their content. A table, whose cells have paragraphs only, isn't changed.
	"""

	default_priority = 500         #: Priority among the post-transforms.
	formats =          ("text", )  #: Output formats the transform runs for.
	maximumWidth =     60          #: The largest width of a column in characters. A longer text is wrapped.

	def run(self, **kwargs: Any) -> None:
		"""
		Fix each table, which has a text or an inline element directly in a cell.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		for tableGroup in self.document.findall(nodes.tgroup):
			wrapped = [self._WrapTexts(entry) for entry in tableGroup.findall(nodes.entry)]
			if any(wrapped):
				self._SetColumnWidths(tableGroup)

	@staticmethod
	def _WrapTexts(entry: nodes.entry) -> bool:
		"""
		Put consecutive texts and inline elements of a cell into a paragraph.

		:param entry: The cell.
		:returns:     ``True``, if the cell was changed.
		"""
		children:  list[nodes.Node] = []
		paragraph: Nullable[nodes.paragraph] = None
		for child in entry.children:
			if not isinstance(child, (nodes.Text, nodes.Inline)):
				paragraph = None
				children.append(child)
				continue

			if paragraph is None:
				children.append(paragraph := nodes.paragraph())

			paragraph += child

		if len(children) == 0 or all(new is old for new, old in zip(children, entry.children)):
			return False

		entry[:] = children
		return True

	def _SetColumnWidths(self, tableGroup: nodes.tgroup) -> None:
		"""
		Set the width of each column to its longest line. A cell spanning columns doesn't count.

		:param tableGroup: The table's column group.
		"""
		columns = [child for child in tableGroup.children if isinstance(child, nodes.colspec)]
		widths =  [1] * len(columns)
		for section in tableGroup.children:
			if not isinstance(section, (nodes.thead, nodes.tbody)):
				continue

			rowSpans = [0] * len(columns)
			for row in section.children:
				column = 0
				for entry in row.children:
					while rowSpans[column] > 0:
						rowSpans[column] -= 1
						column += 1

					span = entry.get("morecols", 0) + 1
					if span == 1:
						widths[column] = max(widths[column], *(column_width(line) for line in entry.astext().split("\n")))

					for index in range(column, column + span):
						rowSpans[index] = entry.get("morerows", 0)

					column += span

				for index in range(column, len(columns)):
					rowSpans[index] = max(rowSpans[index] - 1, 0)

		for column, width in zip(columns, widths):
			column["colwidth"] = min(width, self.maximumWidth)
