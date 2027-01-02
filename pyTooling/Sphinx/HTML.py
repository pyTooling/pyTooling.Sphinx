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
Visitors writing pyTooling.Sphinx's nodes in HTML.

Each node has a ``visit_*`` and a ``depart_*`` function and a ``translate*`` pair of both, which
:data:`~pyTooling.Sphinx.NODES` registers.
"""
from re                    import sub as re_sub
from typing                import Any, Iterable

from docutils              import nodes
from sphinx.writers.html5  import HTML5Translator

from pyTooling.Decorators  import export
from pyTooling.Sphinx.Node import Abbreviation, CopyButton, CoverageScale, Landscape, ReportInfo, TreeDescription, \
                                  ReportColumnTitle, \
                                  TreeItem, TreeLabel, \
                                  TreeLegend, TreeLegendItem, TreeSeparator, COVERAGE_STATES, DOCUMENTATION_STATES, \
                                  CoverageListing, DocCoverageListing, Emoji, LineBreak, ReportIndentation, \
                                  TaskListCheckbox, FoldedDependencies, FoldedSummary, LicenseFinding, ZoomContainer, \
                                  OverrideJustification, OverrideNote, Drawing, DrawingLink, visitFunc, departFunc


__all__ = [
	"translateLandscape", "translateTreeItem", "translateTreeLabel", "translateTreeSeparator",
	"translateTreeDescription", "translateTreeLegend", "translateTreeLegendItem", "translateAbbreviation",
	"translateCoverageListing", "translateDocCoverageListing", "translateReportInfo", "translateReportColumnTitle",
	"translateCoverageScale", "translateCopyButton", "translateEmoji", "translateTaskListCheckbox",
	"translateLineBreak", "translateFoldedDependencies", "translateFoldedSummary", "translateLicenseFinding",
	"translateZoomContainer", "translateOverrideJustification", "translateDrawing", "COPY_ICONS", "INFO_ICON",
	"PIXELS_PER_POINT"
]

PIXELS_PER_POINT = 96 / 72
"""CSS pixels per point: an inch has 96 pixels and 72 points."""

_SVG = (
	'aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 24 24" fill="none" '
	'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
)
"""The attributes of a copy button's icons: hidden from a screen reader, as large as the text, and drawn as lines."""

INFO_ICON = f'<svg {_SVG}><circle cx="12" cy="12" r="9.5"/><path d="M12 11v6M12 7.2v.1"/></svg>'
"""The icon of the button explaining a report table, as inline SVG hidden from a screen reader: an *i* in a circle."""

COPY_ICONS = (
	f'<svg class="copy-icon" {_SVG}><rect x="8" y="8" width="12" height="12" rx="2"/>'
	'<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>'
	f'<svg class="copied-icon" {_SVG}><path d="M5 12l5 5L20 7"/></svg>'
)
"""
The icons of a copy button, as inline SVG hidden from a screen reader: two sheets of paper, and a check mark, which
the stylesheet shows instead while the button reports a copied text.
"""


@export
def visit_TreeItem(translator: HTML5Translator, node: TreeItem) -> None:
	"""
	Open an entry in HTML: a list item, and a ``<details>`` element if the entry has children.

	The root of a tree with descriptions states the width of the column of the entries' texts, as CSS custom property
	``--pyTooling-tree-column``, which its descendants inherit.

	:param translator: The HTML translator writing the page.
	:param node:       The entry.
	"""
	if node["columnWidth"] is None:
		translator.body.append(translator.starttag(node, "li", ""))
	else:
		translator.body.append(
			translator.starttag(node, "li", "", style=f"--pyTooling-tree-column: {node['columnWidth']}")
		)

	if node["expanded"] is not None:
		translator.body.append("<details open>" if node["expanded"] else "<details>")


@export
def depart_TreeItem(translator: HTML5Translator, node: TreeItem) -> None:
	"""
	Close an entry in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The entry.
	"""
	if node["expanded"] is not None:
		translator.body.append("</details>")
	translator.body.append("</li>\n")


@export
def visit_TreeLabel(translator: HTML5Translator, node: TreeLabel) -> None:
	"""
	Open an entry's text in HTML, behind its icons.

	An entry with children opens a ``<summary>`` and writes both expander icons, the stylesheet showing one of them.
	Any other entry writes an empty expander instead, so its text is aligned with its siblings'. Icons are hidden from
	a screen reader.

	In a tree with descriptions, the text ends with a :class:`~pyTooling.Sphinx.Node.TreeDescription`: the entry is a
	row, whose first column holds the icons and the text, and whose second column the description. The row states the
	entry's level as CSS custom property ``--pyTooling-tree-depth``, from which the stylesheet computes how wide the
	first column is at this level.

	:param translator: The HTML translator writing the page.
	:param node:       The entry's text.
	"""
	if node["expandedIcon"] is not None:
		translator.body.append("<summary>")

	if isinstance(node.children[-1], TreeDescription):
		translator.body.append(
			f'<span class="tree-row" style="--pyTooling-tree-depth: {node["level"]}"><span class="tree-label">'
		)

	if node["expandedIcon"] is None:
		translator.body.append('<span class="tree-expander" aria-hidden="true"></span>')
	else:
		for state, stateIcon in (("expanded", node["expandedIcon"]), ("collapsed", node["collapsedIcon"])):
			translator.body.append(
				f'<span class="tree-expander tree-{state}" aria-hidden="true">{translator.encode(stateIcon)}</span>'
			)

	if node["icon"] != "":
		translator.body.append(f'<span class="tree-icon" aria-hidden="true">{translator.encode(node["icon"])}</span>')

	translator.body.append('<span class="tree-text">')


@export
def depart_TreeLabel(translator: HTML5Translator, node: TreeLabel) -> None:
	"""
	Close an entry's text in HTML - or its row, in a tree with descriptions -, and its ``<summary>`` if the entry has
	children.

	:param translator: The HTML translator writing the page.
	:param node:       The entry's text.
	"""
	translator.body.append("</span>")
	if node["expandedIcon"] is not None:
		translator.body.append("</summary>")


@export
def visit_TreeSeparator(translator: HTML5Translator, node: TreeSeparator) -> None:
	"""
	Skip the separator between an entry's text and its description in HTML, which draws the description in a column of
	its own.

	:param translator: The HTML translator writing the page.
	:param node:       The separator.
	:raises SkipNode:  Always, so neither the separator's text nor its depart function is written.
	"""
	raise nodes.SkipNode()


@export
def depart_TreeSeparator(translator: HTML5Translator, node: TreeSeparator) -> None:
	"""
	Close the separator between an entry's text and its description in HTML, which is never called:
	:func:`visit_TreeSeparator` skips the node.

	:param translator: The HTML translator writing the page.
	:param node:       The separator.
	"""


@export
def visit_TreeDescription(translator: HTML5Translator, node: TreeDescription) -> None:
	"""
	Open an entry's description in HTML: close the entry's text and the first column, and open the second column.

	An entry without a description has an empty one, so every row of a tree with descriptions has both columns.

	:param translator: The HTML translator writing the page.
	:param node:       The description.
	"""
	translator.body.append('</span></span><span class="tree-description">')


@export
def depart_TreeDescription(translator: HTML5Translator, node: TreeDescription) -> None:
	"""
	Close an entry's description in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The description.
	"""
	translator.body.append("</span>")


@export
def visit_TreeLegend(translator: HTML5Translator, node: TreeLegend) -> None:
	"""
	Open a tree's legend in HTML: a paragraph, hidden from a screen reader like the icons it explains.

	:param translator: The HTML translator writing the page.
	:param node:       The legend.
	"""
	translator.body.append(translator.starttag(node, "p", "", **{"aria-hidden": "true"}))


@export
def depart_TreeLegend(translator: HTML5Translator, node: TreeLegend) -> None:
	"""
	Close a tree's legend in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The legend.
	"""
	translator.body.append("</p>\n")


@export
def visit_TreeLegendItem(translator: HTML5Translator, node: TreeLegendItem) -> None:
	"""
	Open an item of a tree's legend in HTML: its icon, and the text explaining it.

	:param translator: The HTML translator writing the page.
	:param node:       The legend's item.
	"""
	translator.body.append(
		f'<span class="tree-legend-item"><span class="tree-icon">{translator.encode(node["icon"])}</span>'
		'<span class="tree-text">'
	)


@export
def depart_TreeLegendItem(translator: HTML5Translator, node: TreeLegendItem) -> None:
	"""
	Close an item of a tree's legend in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The legend's item.
	"""
	translator.body.append("</span></span>")


@export
def visit_Landscape(translator: HTML5Translator, node: Landscape) -> None:
	"""
	Open a landscape container in HTML, which writes nothing: a web page has no page orientation.

	:param translator: The HTML translator writing the page.
	:param node:       The landscape container.
	"""


@export
def depart_Landscape(translator: HTML5Translator, node: Landscape) -> None:
	"""
	Close a landscape container in HTML, which writes nothing.

	:param translator: The HTML translator writing the page.
	:param node:       The landscape container.
	"""


translateLandscape: tuple[visitFunc, departFunc] = (visit_Landscape, depart_Landscape)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.Landscape` in HTML."""

translateTreeItem: tuple[visitFunc, departFunc] = (visit_TreeItem, depart_TreeItem)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TreeItem` in HTML."""

translateTreeLabel: tuple[visitFunc, departFunc] = (visit_TreeLabel, depart_TreeLabel)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TreeLabel` in HTML."""

translateTreeSeparator: tuple[visitFunc, departFunc] = (visit_TreeSeparator, depart_TreeSeparator)
"""Visit and depart function skipping a :class:`~pyTooling.Sphinx.Node.TreeSeparator` in HTML."""

translateTreeDescription: tuple[visitFunc, departFunc] = (visit_TreeDescription, depart_TreeDescription)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TreeDescription` in HTML."""

translateTreeLegend: tuple[visitFunc, departFunc] = (visit_TreeLegend, depart_TreeLegend)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TreeLegend` in HTML."""

translateTreeLegendItem: tuple[visitFunc, departFunc] = (visit_TreeLegendItem, depart_TreeLegendItem)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TreeLegendItem` in HTML."""


@export
def visit_Abbreviation(translator: HTML5Translator, node: Abbreviation) -> None:
	"""
	Open an abbreviation in HTML: an ``<abbr>`` element.

	:param translator: The HTML translator writing the page.
	:param node:       The abbreviation.
	"""
	translator.body.append(translator.starttag(node, "abbr", "", CLASS="pytooling-abbreviation"))


@export
def depart_Abbreviation(translator: HTML5Translator, node: Abbreviation) -> None:
	"""
	Close an abbreviation in HTML, behind the box the stylesheet shows on hover.

	The box shows the long form and, if the node carries one, the summary of the abbreviation's description. The short
	form is shown in front of the long form only if a title replaced it in the text.

	:param translator: The HTML translator writing the page.
	:param node:       The abbreviation.
	"""
	long = translator.encode(node["long"])
	short = "" if node.astext() == node["short"] else f'<strong>{translator.encode(node["short"])}</strong> '
	summary = node.get("summary", "")
	summary = f'<span class="pytooling-abbreviation-summary">{translator.encode(summary)}</span>' if summary != "" else ""
	translator.body.append(
		f'<span class="pytooling-abbreviation-box" role="tooltip">{short}{long}{summary}</span></abbr>'
	)


translateAbbreviation: tuple[visitFunc, departFunc] = (visit_Abbreviation, depart_Abbreviation)
"""Visit and depart function writing an :class:`~pyTooling.Sphinx.Node.Abbreviation` in HTML."""


@export
def writeOverrideNoteBox(translator: HTML5Translator, node: OverrideNote, boxClass: str) -> None:
	"""
	Write the box of a dependency table's note in HTML: a title bar with the sign and the label, then the note's
	paragraphs, lists and block quotes.

	The box is inside the table cell's paragraph, so it holds phrasing content only: the title bar, a paragraph, a list,
	a list item and a block quote are ``<span>`` elements with the classes ``pytooling-note-title``,
	``pytooling-note-paragraph``, ``pytooling-note-list`` (plus ``pytooling-note-ordered`` for an ordered list),
	``pytooling-note-item`` and ``pytooling-note-quote``, which the stylesheet displays as blocks and list items. An
	ordered list not starting at 1 sets the counter of its items in a ``style`` attribute. The inline content - text,
	inline code, emphasis, links and line breaks - is written by the translator, as anywhere on the page.

	:param translator: The HTML translator writing the page.
	:param node:       The note; its first child is the sign.
	:param boxClass:   The CSS class of the box, naming the note's kind.
	"""
	translator.body.append(
		f'<span class="{boxClass}" role="tooltip"><span class="pytooling-note-title">'
		f'<span class="pytooling-note-sign" aria-hidden="true">{translator.encode(node[0].astext())}</span>'
		f'{node._LABEL}</span>'
	)

	def writeBody(bodyElements: Iterable[nodes.Node]) -> None:
		"""
		Nested function for recursion.

		:param bodyElements: The paragraphs, lists and block quotes to write.
		"""
		for element in bodyElements:
			if isinstance(element, nodes.bullet_list):
				translator.body.append('<span class="pytooling-note-list">')
				for item in element.children:
					translator.body.append('<span class="pytooling-note-item">')
					writeBody(item.children)
					translator.body.append("</span>")

				translator.body.append("</span>")
			elif isinstance(element, nodes.enumerated_list):
				if (start := element.get("start", 1)) != 1:
					translator.body.append(
						'<span class="pytooling-note-list pytooling-note-ordered" '
						f'style="counter-reset: list-item {start - 1}">'
					)
				else:
					translator.body.append('<span class="pytooling-note-list pytooling-note-ordered">')

				for item in element.children:
					translator.body.append('<span class="pytooling-note-item">')
					writeBody(item.children)
					translator.body.append("</span>")

				translator.body.append("</span>")
			elif isinstance(element, nodes.block_quote):
				translator.body.append('<span class="pytooling-note-quote">')
				writeBody(element.children)
				translator.body.append("</span>")
			else:
				translator.body.append('<span class="pytooling-note-paragraph">')
				for child in element.children:
					child.walkabout(translator)

				translator.body.append("</span>")

	writeBody(node.children[1:])
	translator.body.append("</span>")


@export
def visit_LicenseFinding(translator: HTML5Translator, node: LicenseFinding) -> None:
	"""
	Write a license finding in HTML: a ``<span>``, which the keyboard can focus, holding the warning sign and the box the
	stylesheet shows on hover or keyboard focus (see :func:`writeOverrideNoteBox`).

	:param translator:    The HTML translator writing the page.
	:param node:          The finding.
	:raises SkipChildren: Always, as the box holds the finding's text.
	"""
	translator.body.append(translator.starttag(
		node, "span", "", CLASS="pytooling-finding", tabindex="0", role="note", **{"aria-label": node._LABEL}
	))
	translator.body.append(translator.encode(node[0].astext()))
	writeOverrideNoteBox(translator, node, "pytooling-finding-box")

	raise nodes.SkipChildren


@export
def depart_LicenseFinding(translator: HTML5Translator, node: LicenseFinding) -> None:
	"""
	Close a license finding in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The finding.
	"""
	translator.body.append("</span>")


translateLicenseFinding: tuple[visitFunc, departFunc] = (visit_LicenseFinding, depart_LicenseFinding)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.LicenseFinding` in HTML."""


@export
def visit_OverrideJustification(translator: HTML5Translator, node: OverrideJustification) -> None:
	"""
	Write an override's justification in HTML: a ``<span>``, which the keyboard can focus, holding the pencil and the box
	the stylesheet shows on hover or keyboard focus (see :func:`writeOverrideNoteBox`).

	:param translator:    The HTML translator writing the page.
	:param node:          The justification.
	:raises SkipChildren: Always, as the box holds the justification's text.
	"""
	translator.body.append(translator.starttag(
		node, "span", "", CLASS="pytooling-justification", tabindex="0", role="note", **{"aria-label": node._LABEL}
	))
	translator.body.append(translator.encode(node[0].astext()))
	writeOverrideNoteBox(translator, node, "pytooling-justification-box")

	raise nodes.SkipChildren


@export
def depart_OverrideJustification(translator: HTML5Translator, node: OverrideJustification) -> None:
	"""
	Close an override's justification in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The justification.
	"""
	translator.body.append("</span>")


translateOverrideJustification: tuple[visitFunc, departFunc] = (
	visit_OverrideJustification, depart_OverrideJustification
)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.OverrideJustification` in HTML."""


@export
def highlightTokens(translator: HTML5Translator, tokens: list[tuple[str, str]]) -> str:
	"""
	Write a listing line's tokens in HTML, each in a ``<span>`` of its Pygments class, so Sphinx' Pygments stylesheet
	colors it.

	:param translator: The HTML translator writing the page.
	:param tokens:     The line's tokens as ``(CSS class, text)`` pairs; a token without a class is written as text.
	:returns:          The line's HTML.
	"""
	return "".join(
		translator.encode(text) if cssClass == "" else f'<span class="{cssClass}">{translator.encode(text)}</span>'
		for cssClass, text in tokens
	)


@export
def writeListing(translator: HTML5Translator, node: nodes.Element, lines: list[str], states: dict[str, str]) -> None:
	"""
	Write a listing in HTML: a header with the file's path and a legend of the states, then the lines.

	The lines are a ``<pre>`` inside the ``<div>`` elements of Sphinx' highlighting, so Sphinx' Pygments stylesheet colors
	the tokens.

	:param translator: The HTML translator writing the page.
	:param node:       The listing, whose attribute ``path`` holds the file's path.
	:param lines:      The lines, each written as HTML.
	:param states:     The states the legend explains, by CSS class suffix: the label of each.
	"""
	classes = "highlight-default notranslate report-coverage-listing"
	legend = "".join(
		f'<span class="report-coverage-legend-{state or "none"}">{translator.encode(label)}</span>'
		for state, label in states.items()
	)
	translator.body.append(translator.starttag(node, "div", "", CLASS=classes))
	translator.body.append(
		f'<div class="report-coverage-header"><span class="report-coverage-path">{translator.encode(node["path"])}</span>'
		f'<span class="report-coverage-legend">{legend}</span></div>'
	)
	translator.body.append('<div class="highlight"><pre>')
	translator.body.extend(lines)
	translator.body.append("</pre></div></div>\n")


@export
def visit_CoverageListing(translator: HTML5Translator, node: CoverageListing) -> None:
	"""
	Write a source file's code coverage in HTML, completely.

	A header shows the file's path and a legend of the coverage states (see :func:`writeListing`). Each line is a
	``<span>`` with class ``report-line`` and ``report-line-<state>``, holding its number, its hits - if the report has
	any - and its tokens. A line, which ran without taking all its branches, says on hover how many were taken. The
	node's text - the plain source - isn't written again.

	:param translator: The HTML translator writing the page.
	:param node:       The listing.
	:raises SkipNode:  Always, so the node's text isn't written again.
	"""
	withHits = any(hits is not None for _, _, hits, _, _, _ in node["lines"])

	lines: list[str] = []
	for number, status, hits, branches, coveredBranches, tokens in node["lines"]:
		classes = "report-line" if status == "" else f"report-line report-line-{status}"
		attributes = f' id="L{number}"' if node["anchors"] else ""
		if status == "partial":
			attributes += f' title="{coveredBranches} of {branches} branches taken"'

		hitsText = "" if hits is None else f"{hits}"
		gutter = f'<span class="linenos">{number}</span>'
		if withHits:
			gutter += f'<span class="linenos report-hits">{hitsText}</span>'

		lines.append(f'<span class="{classes}"{attributes}>{gutter}{highlightTokens(translator, tokens)}\n</span>')

	writeListing(translator, node, lines, COVERAGE_STATES)

	raise nodes.SkipNode


@export
def depart_CoverageListing(translator: HTML5Translator, node: CoverageListing) -> None:
	"""
	Close a source file's code coverage in HTML, which writes nothing: :func:`visit_CoverageListing` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The listing.
	"""


translateCoverageListing: tuple[visitFunc, departFunc] = (visit_CoverageListing, depart_CoverageListing)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.CoverageListing` in HTML."""


@export
def visit_DocCoverageListing(translator: HTML5Translator, node: DocCoverageListing) -> None:
	"""
	Write a Python module's documentation coverage in HTML, completely.

	A header shows the module's path and a legend of the documentation states (see :func:`writeListing`). Each line is
	a ``<span>`` with class ``report-line`` and ``report-line-<state>``, holding its number and its tokens; an elided
	body's ``...`` has no number and the class ``report-line-elided``. The node's text - the condensed source - isn't
	written again.

	:param translator: The HTML translator writing the page.
	:param node:       The listing.
	:raises SkipNode:  Always, so the node's text isn't written again.
	"""
	lines: list[str] = []
	for number, status, tokens in node["lines"]:
		classes = "report-line" if status == "" else f"report-line report-line-{status}"
		if number is None:
			classes += " report-line-elided"

		gutter = f'<span class="linenos">{"" if number is None else number}</span>'
		lines.append(f'<span class="{classes}">{gutter}{highlightTokens(translator, tokens)}\n</span>')

	writeListing(translator, node, lines, DOCUMENTATION_STATES)

	raise nodes.SkipNode


@export
def visit_ReportInfo(translator: HTML5Translator, node: ReportInfo) -> None:
	"""
	Write the button explaining a report table in HTML, completely: a ``<button>``, and the box it opens.

	The box has the attribute ``popover``: the browser opens it above everything, and closes it by :kbd:`Esc` and by a
	click elsewhere. The script :file:`pyTooling.js` only puts it below the button.

	:param translator: The HTML translator writing the page.
	:param node:       The button.
	:raises SkipNode:  Always, as the button is written completely.
	"""
	encode =  translator.encode
	entries = "".join(f"<b>{encode(name)}</b><span>{encode(description)}</span>" for name, description in node["entries"])
	translator.body.append(
		f'<button type="button" class="report-info" popovertarget="{node["identifier"]}" title="Explain the table" '
		f'aria-label="Explain the table">{INFO_ICON}</button>'
		f'<span popover class="report-info-box" id="{node["identifier"]}">'
		f'<span class="report-info-summary">{encode(node["summary"])}</span>'
		f'<span class="report-info-entries">{entries}</span></span>'
	)

	raise nodes.SkipNode


@export
def depart_ReportInfo(translator: HTML5Translator, node: ReportInfo) -> None:
	"""
	Close the button explaining a report table in HTML, which writes nothing: :func:`visit_ReportInfo` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The button.
	"""


translateReportInfo: tuple[visitFunc, departFunc] = (visit_ReportInfo, depart_ReportInfo)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.ReportInfo` in HTML."""


@export
def visit_ReportColumnTitle(translator: HTML5Translator, node: ReportColumnTitle) -> None:
	"""
	Open the title of a report table's column in HTML: a ``<span>`` whose tooltip is the column's description.

	:param translator: The HTML translator writing the page.
	:param node:       The title.
	"""
	translator.body.append(f'<span class="report-column-title" title="{translator.attval(node["description"])}">')


@export
def depart_ReportColumnTitle(translator: HTML5Translator, node: ReportColumnTitle) -> None:
	"""
	Close the title of a report table's column in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The title.
	"""
	translator.body.append("</span>")


translateReportColumnTitle: tuple[visitFunc, departFunc] = (visit_ReportColumnTitle, depart_ReportColumnTitle)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.ReportColumnTitle` in HTML."""


@export
def visit_CoverageScale(translator: HTML5Translator, node: CoverageScale) -> None:
	"""
	Write a scale of coverage levels in HTML, completely: a ``<div>`` with the mark of the coverage, the bar, and the
	limits below it.

	Each level has the same width, as the upper ones are only 5 % wide. The bar is a ``<table>`` with the CSS class of the
	legend and a row per level, which the stylesheet puts side by side. So the rules coloring the rows of a legend color
	the bar, too, also the ones of a project's own levels. A screen reader reads the node's text.

	:param translator: The HTML translator writing the page.
	:param node:       The scale.
	:raises SkipNode:  Always, so the node's text isn't written again.
	"""
	encode = translator.encode
	levels = node["levels"]

	def position(value: float) -> float:
		"""
		Nested function returning the place of a coverage on the bar.

		:param value: The coverage in percent.
		:returns:     The distance from the left end in percent of the bar's width.
		"""
		for index, (lower, upper, _, _) in enumerate(levels):
			if value < upper or index + 1 == len(levels):
				return (index + min(1.0, (value - lower) / (upper - lower))) / len(levels) * 100

		return 100.0

	coverage = position(node["coverage"])
	limit =    position(node["limit"])

	names: list[list[Any]] = []  # neighboring levels with the same description have one name
	for _, _, _, description in levels:
		if len(names) > 0 and names[-1][0] == description:
			names[-1][1] += 1
		else:
			names.append([description, 1])

	# a limit of a level, which is close to the report's limit, has no room beside it
	labels: list[str] = []
	for index, (_, upper, _, _) in enumerate(levels, start=1):
		distance = abs(index / len(levels) * 100 - limit) * len(levels) / 100
		if distance >= 0.6:
			cssClass = "report-coverage-scale-last" if index == len(levels) else "report-coverage-scale-level"
			if distance < 1.5:
				cssClass += " report-coverage-scale-near"

			labels.append(f'<span class="{cssClass}" style="left: {index / len(levels) * 100:.2f}%">{upper}</span>')

	# the label of the coverage is on the side of its mark with more room
	side =  "left" if coverage > 50 else "right"
	place = f"right: {100 - coverage:.2f}%" if coverage > 50 else f"left: {coverage:.2f}%"
	parts = [
		f'<div class="report-coverage-scale-mark report-coverage-scale-mark-{side}" style="{place}">'
		f'Overall {node["coverage"]:.1f} %</div>',
		'<div class="report-coverage-scale-bar">',
		f'<table class="{encode(node["legend"])}"><tbody>',
		*(f'<tr class="{encode(cssClass)}"><td></td></tr>' for _, _, cssClass, _ in levels),
		"</tbody></table>",
		*(
			f'<span class="report-coverage-scale-name" style="flex-grow: {count}" title="{encode(name)}">'
			f'{encode(name)}</span>'
			for name, count in names
		),
		f'<span class="report-coverage-scale-limit" style="left: {limit:.2f}%"></span>',
		"</div>",
		'<div class="report-coverage-scale-limits">',
		f'<span class="report-coverage-scale-first">{levels[0][0]}</span>',
		*labels,
		f'<span class="report-coverage-scale-limit" style="left: clamp(2.5em, {limit:.2f}%, 100% - 2.5em)">'
		f'Limit {node["limit"]:.0f} %</span>',
		"</div>"
	]
	translator.body.append(translator.starttag(
		node, "div", "", CLASS="report-coverage-scale", role="img", **{"aria-label": node.astext()}
	))
	translator.body.append(f"{''.join(parts)}</div>\n")

	raise nodes.SkipNode


@export
def depart_CoverageScale(translator: HTML5Translator, node: CoverageScale) -> None:
	"""
	Close a scale of coverage levels in HTML, which writes nothing: :func:`visit_CoverageScale` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The scale.
	"""


translateCoverageScale: tuple[visitFunc, departFunc] = (visit_CoverageScale, depart_CoverageScale)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.CoverageScale` in HTML."""


@export
def visit_CopyButton(translator: HTML5Translator, node: CopyButton) -> None:
	"""
	Write a copy button in HTML, completely: a ``<button>`` with the text to copy as attribute ``data-copy``.

	The button's label is its accessible name and its tooltip; its icons are :data:`COPY_ICONS`. The script
	:file:`pyTooling.js` copies the text on a click. In a link, there is no button, e.g. in the table of contents, which
	repeats a heading with a button.

	:param translator: The HTML translator writing the page.
	:param node:       The copy button.
	:raises SkipNode:  Always, as the button is written completely, or not at all.
	"""
	parent = node.parent
	while parent is not None:
		if isinstance(parent, nodes.reference):
			raise nodes.SkipNode

		parent = parent.parent

	translator.body.append(translator.starttag(
		node, "button", "", type="button", CLASS="pytooling-copy", title=node["label"],
		**{"aria-label": node["label"], "data-copy": node["copy"]}
	))
	translator.body.append(f"{COPY_ICONS}</button>")

	raise nodes.SkipNode


@export
def depart_DocCoverageListing(translator: HTML5Translator, node: DocCoverageListing) -> None:
	"""
	Close a Python module's documentation coverage in HTML, which writes nothing: :func:`visit_DocCoverageListing` wrote
	it all.

	:param translator: The HTML translator writing the page.
	:param node:       The listing.
	"""


translateDocCoverageListing: tuple[visitFunc, departFunc] = (visit_DocCoverageListing, depart_DocCoverageListing)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.DocCoverageListing` in HTML."""


@export
def depart_CopyButton(translator: HTML5Translator, node: CopyButton) -> None:
	"""
	Close a copy button in HTML, which writes nothing: :func:`visit_CopyButton` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The copy button.
	"""


translateCopyButton: tuple[visitFunc, departFunc] = (visit_CopyButton, depart_CopyButton)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.CopyButton` in HTML."""


@export
def visit_Emoji(translator: HTML5Translator, node: Emoji) -> None:
	"""
	Open an emoji in HTML: a ``<span>`` with the emoji's shortcode as tooltip.

	:param translator: The HTML translator writing the page.
	:param node:       The emoji.
	"""
	translator.body.append(translator.starttag(node, "span", "", CLASS="github-emoji", title=f":{node['shortcode']}:"))


@export
def depart_Emoji(translator: HTML5Translator, node: Emoji) -> None:
	"""
	Close an emoji in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The emoji.
	"""
	translator.body.append("</span>")


translateEmoji: tuple[visitFunc, departFunc] = (visit_Emoji, depart_Emoji)
"""Visit and depart function writing an :class:`~pyTooling.Sphinx.Node.Emoji` in HTML."""


@export
def visit_TaskListCheckbox(translator: HTML5Translator, node: TaskListCheckbox) -> None:
	"""
	Write a task list item's checkbox in HTML, completely: a disabled ``<input>`` of type ``checkbox``, checked if the
	task is done.

	:param translator: The HTML translator writing the page.
	:param node:       The checkbox.
	:raises SkipNode:  Always, so the node's text isn't written.
	"""
	checked = ' checked=""' if node["checked"] else ""
	label = "Completed task" if node["checked"] else "Incomplete task"
	translator.body.append(
		f'<input class="github-task-list-checkbox" type="checkbox" disabled=""{checked} aria-label="{label}" />'
	)

	raise nodes.SkipNode


@export
def depart_TaskListCheckbox(translator: HTML5Translator, node: TaskListCheckbox) -> None:
	"""
	Close a task list item's checkbox in HTML, which writes nothing: :func:`visit_TaskListCheckbox` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The checkbox.
	"""


translateTaskListCheckbox: tuple[visitFunc, departFunc] = (visit_TaskListCheckbox, depart_TaskListCheckbox)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.TaskListCheckbox` in HTML."""


@export
def visit_LineBreak(translator: HTML5Translator, node: LineBreak) -> None:
	"""
	Write a line break in HTML, completely: ``<br />``.

	:param translator: The HTML translator writing the page.
	:param node:       The line break.
	:raises SkipNode:  Always, so the node's text isn't written.
	"""
	translator.body.append("<br />\n")

	raise nodes.SkipNode


@export
def depart_LineBreak(translator: HTML5Translator, node: LineBreak) -> None:
	"""
	Close a line break in HTML, which writes nothing: :func:`visit_LineBreak` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The line break.
	"""


translateLineBreak: tuple[visitFunc, departFunc] = (visit_LineBreak, depart_LineBreak)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.LineBreak` in HTML."""


@export
def visit_ReportIndentation(translator: HTML5Translator, node: ReportIndentation) -> None:
	"""
	Open an indented name of a report table in HTML: a ``<span>`` setting the CSS custom property
	``--pyTooling-report-level`` to the number of indentation steps.

	:param translator: The HTML translator writing the page.
	:param node:       The indented name.
	"""
	translator.body.append(translator.starttag(
		node, "span", "", CLASS="report-indentation", style=f"--pyTooling-report-level: {node['level']}"
	))


@export
def depart_ReportIndentation(translator: HTML5Translator, node: ReportIndentation) -> None:
	"""
	Close an indented name of a report table in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The indented name.
	"""
	translator.body.append("</span>")


translateReportIndentation: tuple[visitFunc, departFunc] = (visit_ReportIndentation, depart_ReportIndentation)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.ReportIndentation` in HTML."""


@export
def visit_FoldedDependencies(translator: HTML5Translator, node: FoldedDependencies) -> None:
	"""
	Open a duplicate's folded dependencies in HTML: a ``<details>`` element, closed until its summary is clicked.

	:param translator: The HTML translator writing the page.
	:param node:       The folded dependencies.
	"""
	translator.body.append(translator.starttag(node, "details", ""))


@export
def depart_FoldedDependencies(translator: HTML5Translator, node: FoldedDependencies) -> None:
	"""
	Close a duplicate's folded dependencies in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The folded dependencies.
	"""
	translator.body.append("</details>\n")


translateFoldedDependencies: tuple[visitFunc, departFunc] = (visit_FoldedDependencies, depart_FoldedDependencies)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.FoldedDependencies` in HTML."""


@export
def visit_FoldedSummary(translator: HTML5Translator, node: FoldedSummary) -> None:
	"""
	Open the summary of a duplicate's folded dependencies in HTML: the ``<summary>`` of its ``<details>`` element.

	:param translator: The HTML translator writing the page.
	:param node:       The summary.
	"""
	translator.body.append(translator.starttag(node, "summary", ""))


@export
def depart_FoldedSummary(translator: HTML5Translator, node: FoldedSummary) -> None:
	"""
	Close the summary of a duplicate's folded dependencies in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The summary.
	"""
	translator.body.append("</summary>\n")


translateFoldedSummary: tuple[visitFunc, departFunc] = (
	visit_FoldedSummary, depart_FoldedSummary
)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.FoldedSummary` in HTML."""


@export
def createFileName(title: str) -> str:
	"""
	Create the name of a file from a title.

	The title is e.g. the alternative text of a drawing.

	:param title: The title.
	:returns:     The title without characters, which an operating system doesn't allow in the name of a file, and with at
	              most 100 characters; or ``Drawing``, if nothing is left.
	"""
	name = re_sub(r'[\\/:*?"<>|\x00-\x1f\s]+', " ", title)[:100].strip(" .")

	return "Drawing" if name == "" else name


@export
def visit_Drawing(translator: HTML5Translator, node: Drawing) -> None:
	"""
	Write a finished drawing in HTML, completely: a ``<div>`` element holding the inline SVG image, or an ``<img>``
	element showing the PNG image.

	The element has the CSS class ``pytooling-drawing``. A drawing wider than the page's content scrolls horizontally
	instead of overflowing it. If the reader can save the drawing, attribute ``data-save`` is the name of the file without
	its suffix (see :func:`createFileName`), and the script :file:`SaveDrawing.js` adds the button.

	Each resolved :class:`~pyTooling.Sphinx.Node.DrawingLink` is a link: in the SVG image an ``<a>`` element with a
	transparent rectangle above the drawing, for a PNG image an ``<area>`` element of an image map. It opens in the same
	browser tab, also a link to another site: no icon tells the reader, that it would open a new one.

	:param translator: The HTML translator writing the page.
	:param node:       The drawing.
	:raises SkipNode:  Always, so the node's children aren't visited.
	"""
	# pyTooling.Sphinx.Drawing imports this module
	from pyTooling.Sphinx         import SAVE_BUTTONS_CONFIG
	from pyTooling.Sphinx.Drawing import writeRasterImage

	attributes = {"style": "overflow-x: auto;"}
	if node.get("save", True) and translator.config[SAVE_BUTTONS_CONFIG]:
		attributes["data-save"] = createFileName(node["alt"])

	translator.body.append(translator.starttag(node, "div", "", CLASS="pytooling-drawing", **attributes))
	links = []
	for link in node.findall(DrawingLink):
		if (reference := link.next_node(nodes.reference)) is not None:
			attributes = {"href": reference["refuri"] if "refuri" in reference else f"#{reference['refid']}"}
			if not link.get("focusable", True):
				attributes["tabindex"] = "-1"

			links.append((link, attributes))

	if (source := writeRasterImage(translator.builder, node)) is None:
		svg = node["svg"]
		if len(links) > 0:
			origin = node["origin"]
			svg =    f'{svg.rstrip().removesuffix("</svg>")}<g class="pytooling-drawing-links">\n'
			for link, attributes in links:
				area = link["area"]
				svg += (
					f"{translator.starttag(link, 'a', '', CLASS='pytooling-drawing-link', **attributes)}"
					f"<title>{translator.encode(link['tooltip'])}</title>"
					f'<rect x="{area.MinX + origin.XOffset:g}" '
					f'y="{area.MinY + origin.YOffset:g}" width="{area.Width:g}" height="{area.Height:g}" /></a>\n'
				)

			svg += "</g>\n</svg>\n"

		translator.body.append(svg)
	else:
		mapName = f"drawing-links-{len(translator.body)}"
		useMap =  f' usemap="#{mapName}"' if len(links) > 0 else ""
		style =   f"width: {node['size'].Width:g}pt; max-width: none;"
		translator.body.append(
			f"<img src=\"{source}\" alt=\"{translator.attval(node['alt'])}\" style=\"{style}\"{useMap} />"
		)
		if len(links) > 0:
			translator.body.append(f'<map name="{mapName}">\n')
			for link, attributes in links:
				area =    link["area"]
				edges =   (area.MinX, area.MinY, area.MaxX, area.MaxY)
				coords =  ",".join(str(round(edge * PIXELS_PER_POINT)) for edge in edges)
				tooltip = link["tooltip"]
				translator.body.append(
					translator.emptytag(link, "area", shape="rect", coords=coords, title=tooltip, alt=tooltip, **attributes)
				)

			translator.body.append("</map>")

	translator.body.append("</div>\n")

	raise nodes.SkipNode


@export
def depart_Drawing(translator: HTML5Translator, node: Drawing) -> None:
	"""
	Close a finished drawing in HTML, which writes nothing: :func:`visit_Drawing` wrote it all.

	:param translator: The HTML translator writing the page.
	:param node:       The drawing.
	"""


translateDrawing: tuple[visitFunc, departFunc] = (visit_Drawing, depart_Drawing)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.Drawing` in HTML."""


@export
def visit_ZoomContainer(translator: HTML5Translator, node: ZoomContainer) -> None:
	"""
	Open a zoom box in HTML: the box, its view and the content, each a ``<div>``. The script :file:`ZoomBox.js` adds the
	buttons and the overview.

	:param translator: The HTML translator writing the page.
	:param node:       The content of the box.
	"""
	attributes = {"data-movement": node["movement"]}
	if not node["overview"]:
		attributes["data-overview"] = "hidden"

	if node.get("automatic", False):
		attributes["data-automatic"] = ""

	style = "; ".join(f"--pyTooling-zoom-{name}: {node[name]}" for name in ("height", "width") if node[name] is not None)
	if style != "":
		attributes["style"] = style

	translator.body.append(translator.starttag(node, "div", CLASS="pytooling-zoom", **attributes))
	translator.body.append('<div class="pytooling-zoom-view">\n<div class="pytooling-zoom-content">\n')


@export
def depart_ZoomContainer(translator: HTML5Translator, node: ZoomContainer) -> None:
	"""
	Close a zoom box in HTML.

	:param translator: The HTML translator writing the page.
	:param node:       The content of the box.
	"""
	translator.body.append("</div>\n</div>\n</div>\n")


translateZoomContainer: tuple[visitFunc, departFunc] = (visit_ZoomContainer, depart_ZoomContainer)
"""Visit and depart function writing a :class:`~pyTooling.Sphinx.Node.ZoomContainer` in HTML."""
