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
The ReST roles shared by pyTooling's documentation and its sibling projects.

Every project used to declare these in its own :file:`doc/prolog.inc`, as ReST source re-parsed into every document
of every project - and eighteen hand-copied files had already drifted apart. Registering them from an extension
makes one declaration serve all of them, and puts the styling in a stylesheet instead of a ``raw:: html`` block.

.. seealso::

   :mod:`pyTooling.Sphinx`
      |rarr| The extension registering these, and what else it brings.
"""
from re                          import compile as re_compile
from typing                      import Any, Optional as Nullable
from urllib.parse                import quote

from docutils                    import nodes
from docutils.parsers.rst.roles  import code_role
from docutils.parsers.rst.states import Inliner
from docutils.utils              import unescape
from sphinx.util.nodes           import split_explicit_title

from pyTooling.Decorators        import export

from pyTooling.Sphinx.Node       import CopyButton


__all__ = ["STYLE_ROLES", "PYTHON_CODE_ROLE", "COPY_ROLE", "BREAK_ROLES", "DOI_ROLE", "DOI_RESOLVER"]

STYLE_ROLES = {
	"bolditalic": ("bolditalic", ),
	"underline":  ("underline", ),
	"strike":     ("strike", ),
	"xlarge":     ("xlarge", ),
	"red":        ("colorred", ),
	"green":      ("colorgreen", ),
	"blue":       ("colorblue", ),
	"purple":     ("colorpurple", ),
	"deletion":   ("colorred", "strike"),
	"addition":   ("colorgreen", ),
}
"""The style roles, mapping a role's name to the CSS classes it applies."""

PYTHON_CODE_ROLE = "pycode"
"""Name of the role rendering inline Python code."""

COPY_ROLE = "copy"
"""Name of the role rendering a snippet with a button, which copies it into the clipboard."""

BREAK_ROLES = {
	"br": {"html": "<br />",  "latex": r"\\"},
	"hr": {"html": "<hr />",  "latex": r"\par\noindent\rule{\textwidth}{0.4pt}\par"},
}
"""
The break roles, mapping a role's name to what each output format writes for it.

A :class:`~docutils.nodes.raw` node carries the format it is meant for and a writer ignores every other one, so
emitting all of them lets each builder pick its own. That is what makes ``|br|`` work outside HTML.
"""

DOI_ROLE = "doi"
"""Name of the role linking a Digital Object Identifier."""

DOI_RESOLVER = "https://doi.org/"
"""URL of the DOI resolver, which the identifier is appended to."""

_DOI_PATTERN = re_compile(r"10\.\d{4,}(?:\.\d+)*/\S+")
"""
A DOI's form: ``10.``, the registrant code (four or more digits, optionally with ``.``-separated subdivisions), ``/``
and a suffix.
"""


@export
def styleRole(
	name: str,
	rawText: str,
	text: str,
	lineNumber: int,
	inliner: Inliner,
	options: Nullable[dict[str, Any]] = None,
	content: Nullable[list[str]] = None
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
	"""
	Render inline text with the CSS classes registered for the role's name.

	This is what ``.. role:: red`` with ``:class: colorred`` does in a prolog, without the prolog: the role's name is
	looked up in :data:`STYLE_ROLES` and the classes it maps to are put on an :class:`~docutils.nodes.inline` node.

	:param name:       Name the role was invoked by, which is what selects the classes.
	:param rawText:    The role's text including its markup.
	:param text:       The role's text with the markup removed.
	:param lineNumber: Line the role was used on.
	:param inliner:    The inliner that called this role.
	:param options:    Options given to the role; unused, because the classes come from the role's name.
	:param content:    Content given to the role; unused.
	:returns:          Tuple of the produced nodes and the system messages, as a docutils role returns.
	"""
	classes = STYLE_ROLES.get(name, (name, ))

	return [nodes.inline(rawText, unescape(text), classes=list(classes))], []


@export
def pythonCodeRole(
	name: str,
	rawText: str,
	text: str,
	lineNumber: int,
	inliner: Inliner,
	options: Nullable[dict[str, Any]] = None,
	content: Nullable[list[str]] = None
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
	r"""
	Render inline Python code, syntax-highlighted.

	The docutils ``code`` role does the work; this fixes its language to Python and adds the ``highlight`` class, so
	a page writes ``:pycode:`isinstance(x, int)``` instead of repeating the options at every use.

	:param name:       Name the role was invoked by; unused, because the language is fixed.
	:param rawText:    The role's text including its markup.
	:param text:       The role's text with the markup removed.
	:param lineNumber: Line the role was used on.
	:param inliner:    The inliner that called this role.
	:param options:    Options given to the role; replaced by the fixed ones.
	:param content:    Content given to the role, handed to the ``code`` role unchanged.
	:returns:          Tuple of the produced nodes and the system messages, as a docutils role returns.
	"""
	options = {"language": "python", "classes": ["highlight"]}

	return code_role(name, rawText, text, lineNumber, inliner, options, [] if content is None else content)


@export
def copyRole(
	name: str,
	rawText: str,
	text: str,
	lineNumber: int,
	inliner: Inliner,
	options: Nullable[dict[str, Any]] = None,
	content: Nullable[list[str]] = None
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
	r"""
	Render a snippet as inline literal with a button, which copies it into the clipboard.

	Backslashes stay in the snippet, like in an inline literal, e.g. the ones of a path. Only HTML has the button.

	:param name:       Name the role was invoked by; unused.
	:param rawText:    The role's text including its markup.
	:param text:       The role's text with the markup removed: the snippet.
	:param lineNumber: Line the role was used on; unused.
	:param inliner:    The inliner that called this role; unused.
	:param options:    Optional, options given to the role; unused. Default: ``None``.
	:param content:    Optional, content given to the role; unused. Default: ``None``.
	:returns:          A 2-tuple consisting of:

	                   * A list of the literal and its button.
	                   * An empty list, as the role has no messages.
	"""
	snippet = unescape(text, restore_backslashes=True)

	return [nodes.literal(rawText, snippet), CopyButton("", copy=snippet, label="Copy to clipboard")], []


@export
def breakRole(
	name: str,
	rawText: str,
	text: str,
	lineNumber: int,
	inliner: Inliner,
	options: Nullable[dict[str, Any]] = None,
	content: Nullable[list[str]] = None
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
	"""
	Emit a line or a horizontal break in every output format that has one.

	A :class:`~docutils.nodes.raw` node names the format it is for, and a writer skips the ones that aren't its own -
	so one node per format is emitted and each builder takes what it understands. Written as a ``raw:: html`` block,
	which is what these were before, a break reached HTML and nothing else.

	:param name:       Name the role was invoked by, which selects what is written.
	:param rawText:    The role's text including its markup.
	:param text:       The role's text with the markup removed; unused, a break has no content.
	:param lineNumber: Line the role was used on.
	:param inliner:    The inliner that called this role.
	:param options:    Options given to the role; unused.
	:param content:    Content given to the role; unused.
	:returns:          Tuple of the produced nodes and the system messages, as a docutils role returns.
	"""
	return [nodes.raw("", written, format=outputFormat) for outputFormat, written in BREAK_ROLES[name].items()], []


@export
def doiRole(
	name: str,
	rawText: str,
	text: str,
	lineNumber: int,
	inliner: Inliner,
	options: Nullable[dict[str, Any]] = None,
	content: Nullable[list[str]] = None
) -> tuple[list[nodes.Node], list[nodes.system_message]]:
	"""
	Link a Digital Object Identifier (DOI) to its resolver.

	``:doi:`10.1109/32.221135``` links ``https://doi.org/10.1109/32.221135``. The link text is ``doi:`` and the
	identifier, as DOIs are cited; an explicit title replaces it:
	``:doi:`Gansner et al. <10.1109/32.221135>```. The identifier is checked for a DOI's form - ``10.``, the registrant
	code, ``/`` and a suffix -, not for its existence: a DOI is resolved by :data:`DOI_RESOLVER` when the link is
	followed, and Sphinx' ``linkcheck`` builder checks it. An identifier of another form is reported as a warning and
	written as text.

	:param name:       Name the role was invoked by; unused.
	:param rawText:    The role's text including its markup.
	:param text:       The role's text with the markup removed: the DOI, or a title and the DOI in angle brackets.
	:param lineNumber: Line the role was used on.
	:param inliner:    The inliner that called this role.
	:param options:    Optional, options given to the role; unused. Default: ``None``.
	:param content:    Optional, content given to the role; unused. Default: ``None``.
	:returns:          Tuple of the produced nodes and the system messages, as a docutils role returns.
	"""
	hasTitle, title, doi = split_explicit_title(unescape(text))
	doi = doi.strip()
	if _DOI_PATTERN.fullmatch(doi) is None:
		message = inliner.reporter.warning(
			f"'{doi}' is not a DOI: expected '10.<registrant>/<suffix>', e.g. '10.1109/32.221135'.",
			line=lineNumber
		)
		return [nodes.Text(text)], [message]

	reference = nodes.reference(
		rawText,
		title if hasTitle else f"doi:{doi}",
		refuri=DOI_RESOLVER + quote(doi, safe="/:;()[]._-"),
		classes=["doi"]
	)
	return [reference], []
