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
"""
A Sphinx directive rendering a project's badges.

A landing page shows where a project lives, how it is licensed, whether it builds and where it is published, as a
few rows of `shields.io <https://shields.io/>`__ badges. The directive states the project's coordinates as options
and the badges as its content:

.. code-block:: ReST

   .. shields::
      :github:                pyTooling/pyTooling
      :pypi:                  pyTooling
      :codacy:                08ef744c0b70490289712b02a7a4cebe
      :source-license:        github:LICENSE.md
      :documentation-license: CC-BY-4.0 github:doc/License.rst
      :github-action:         Pipeline.yml@main
      :documentation:         github-pages

      github, src-license, ghp-doc, doc-license
      pypi-tag, pypi-status, pypi-python
      github-action, lib-status, codacy-quality, codacy-coverage, codecov-coverage

**The content is the layout**: badges appear in the order written, and a new line starts a new row. A badge needs
only the options its URLs are made of - :data:`SHIELDS` names them per badge - so a project states what its badges
use and nothing else.

.. rubric:: Links

``:source-license:`` and ``:documentation-license:`` link to where the license is written:

* ``github:<path>`` is a file in the repository ``:github:`` names, on its default branch.
* ``http://…`` or ``https://…`` is used as written.

.. rubric:: Licenses

PyPI reports a package's license, and GitHub a repository's, so ``:source-license:`` needs only the link - the badge
asks PyPI when ``:pypi:`` is stated, and GitHub otherwise. An SPDX expression before the link replaces what they
report. Nothing reports a documentation's license, so ``:documentation-license:`` states it
first. Both are parsed with :meth:`~pyTooling.Licensing.LicenseExpression.Parse`, so a license outside the SPDX list
is written as ``LicenseRef-<name>``.

.. rubric:: Image formats

``:format:`` chooses the image format, read as a :class:`ShieldFormat`. By default, ``auto``, both variants are
emitted, each wrapped in an :rst:dir:`only` node: HTML embeds the SVG from ``img.shields.io``, LaTeX the PNG from
``raster.shields.io``, because a PDF cannot embed an SVG. Any other value emits one variant for every builder:
``raster`` or ``vector`` is the format of that category the badge's :class:`BadgeSource` picks, ``png`` or ``svg``
exactly that file format. LaTeX includes a vector format only through a converter extension
(:data:`SVG_CONVERTERS`, :data:`SVG_LIBRARY_CONVERTERS`); if none can convert, :func:`checkVectorBadges` warns.

.. seealso::

   :ref:`DIR/Shields`
      |rarr| The directive's options and badges, with a rendered example.
   :mod:`pyTooling.Sphinx`
      |rarr| The extension this belongs to, and what else it brings.
"""
from shutil                   import which
from typing                   import Any, ClassVar, Iterable, Mapping, Optional as Nullable, Self
from urllib.parse             import quote

from docutils                 import nodes
from sphinx.addnodes          import only
from sphinx.application       import Sphinx
from sphinx.util.logging      import getLogger

from pyTooling.Common         import StringEnum, getFullyQualifiedName
from pyTooling.Decorators     import export, readonly
from pyTooling.Licensing      import BaseLicense, LicenseExpression, LicenseExpressionError
from pyTooling.MetaClasses    import ExtendedType
from pyTooling.Sphinx         import BaseDirective, SphinxExtensionError, strip
from pyTooling.Sphinx.Drawing import DrawingFormat


__all__ = ["SHIELDS_SERVICE_SVG", "SHIELDS_SERVICE_PNG", "BADGE_HEIGHT", "SVG_CONVERTERS", "SVG_LIBRARY_CONVERTERS",
           "SHIELDS_IO", "SHIELDS", "ShieldFormat"]

SHIELDS_SERVICE_SVG = "https://img.shields.io"
"""Host serving a badge as SVG, which is what an HTML build embeds."""

SHIELDS_SERVICE_PNG = "https://raster.shields.io"
"""Host serving the same badge rasterized, which is what a LaTeX build needs - a PDF cannot embed the SVG."""

BADGE_HEIGHT = 22
"""Height every badge is scaled to, in pixels."""

SVG_CONVERTERS = {
	"sphinx.ext.imgconverter":         "image_converter",
	"sphinxcontrib.rsvgconverter":     "rsvg_converter_bin",
	"sphinxcontrib.inkscapeconverter": "inkscape_converter_bin",
}
"""
Sphinx extensions converting an SVG image for LaTeX, which can't include one, each with the configuration value naming
the program it runs; see :func:`checkVectorBadges`.
"""

SVG_LIBRARY_CONVERTERS = ("sphinxcontrib.cairosvgconverter", )
"""Sphinx extensions converting an SVG image for LaTeX with a Python library, without a program to find."""


@export
class ImageCategory(StringEnum):
	"""How an image format stores the picture."""

	Raster = "raster"  #: As pixels.
	Vector = "vector"  #: As shapes, which scale without loss.


@export
class ImageFormat(StringEnum):
	"""
	A file format a badge source serves a badge in, with its category.

	The category is a property of the file format, not of the source serving it: PNG is a raster format wherever it
	comes from. A new format is one more member, written as its value and its category.
	"""

	_category: ImageCategory  #: The format's category.

	def __new__(cls, value: str, category: ImageCategory) -> Self:
		"""
		Create a member from its value and its category.

		:param value:    The format's name, as option ``:format:`` writes it.
		:param category: The format's category.
		:returns:        The member, which compares equal to its value.
		"""
		member =           str.__new__(cls, value)
		member._value_ =   value
		member._category = category

		return member

	PNG = "png", ImageCategory.Raster  #: Portable Network Graphics.
	SVG = "svg", ImageCategory.Vector  #: Scalable Vector Graphics.

	@readonly
	def Category(self) -> ImageCategory:
		"""
		Read-only property to access the format's category (:attr:`_category`).

		:returns: Whether the format is a raster or a vector format.
		"""
		return self._category


ShieldFormat = DrawingFormat
"""
The image format of the badges, as the directive's option ``:format:`` states it: the name of
:class:`~pyTooling.Sphinx.Drawing.DrawingFormat` before pyTooling.Sphinx 1.4.

``auto`` is the vector format for HTML, and the raster format for LaTeX. ``raster`` and ``vector`` name an
:class:`ImageCategory`: each badge's source picks its format of that category. ``png`` and ``svg`` name an
:class:`ImageFormat` exactly.
"""


@export
class BadgeSource(metaclass=ExtendedType, slots=True):
	"""
	A service drawing badges, and the file formats it serves them in.

	The source declares each format with the URL prefix serving it, and which of its formats the categories raster and
	vector pick. A :class:`Shield` names its source, and states its image as the part of the URL after the prefix.
	"""

	_name:  str                                #: The service's name, as a message names it.
	_hosts: dict[ImageFormat, str]             #: URL prefix serving each format, without a trailing slash.
	_picks: dict[ImageCategory, ImageFormat]   #: The format each category picks.

	def __init__(self, name: str, hosts: Mapping[ImageFormat, str], picks: Mapping[ImageCategory, ImageFormat]) -> None:
		"""
		Describe a badge source.

		A category without a format picked is allowed: option ``:format:`` naming that category is then reported for
		the source's badges.

		:param name:        The service's name, as a message names it.
		:param hosts:       URL prefix serving each format, without a trailing slash.
		:param picks:       The format each category picks, one of those in ``hosts``.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not a string.
		:raises ValueError: If parameter 'hosts' is None.
		:raises TypeError:  If parameter 'hosts' is not a mapping.
		:raises ValueError: If parameter 'hosts' is empty.
		:raises TypeError:  If a key of parameter 'hosts' is not of type :class:`ImageFormat`.
		:raises TypeError:  If a value of parameter 'hosts' is not a string.
		:raises ValueError: If parameter 'picks' is None.
		:raises TypeError:  If parameter 'picks' is not a mapping.
		:raises TypeError:  If a key of parameter 'picks' is not of type :class:`ImageCategory`.
		:raises TypeError:  If a value of parameter 'picks' is not of type :class:`ImageFormat`.
		:raises ValueError: If a value of parameter 'picks' is not in parameter 'hosts'.
		:raises ValueError: If a value of parameter 'picks' is not of the category it is picked for.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		if hosts is None:
			raise ValueError("Parameter 'hosts' is None.")
		elif not isinstance(hosts, Mapping):
			ex = TypeError("Parameter 'hosts' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(hosts)}'.")
			raise ex
		elif len(hosts) == 0:
			raise ValueError("Parameter 'hosts' is empty.")

		for imageFormat, host in hosts.items():
			if not isinstance(imageFormat, ImageFormat):
				ex = TypeError("Key of parameter 'hosts' is not of type 'ImageFormat'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(imageFormat)}'.")
				raise ex
			elif not isinstance(host, str):
				ex = TypeError(f"Value of parameter 'hosts' for '{imageFormat}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(host)}'.")
				raise ex

		if picks is None:
			raise ValueError("Parameter 'picks' is None.")
		elif not isinstance(picks, Mapping):
			ex = TypeError("Parameter 'picks' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(picks)}'.")
			raise ex

		for category, imageFormat in picks.items():
			if not isinstance(category, ImageCategory):
				ex = TypeError("Key of parameter 'picks' is not of type 'ImageCategory'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(category)}'.")
				raise ex
			elif not isinstance(imageFormat, ImageFormat):
				ex = TypeError(f"Value of parameter 'picks' for '{category}' is not of type 'ImageFormat'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(imageFormat)}'.")
				raise ex
			elif imageFormat not in hosts:
				ex = ValueError(f"Value of parameter 'picks' for '{category}' is not in parameter 'hosts'.")
				ex.add_note(f"Got value '{imageFormat}'.")
				raise ex
			elif imageFormat.Category is not category:
				ex = ValueError(f"Value of parameter 'picks' for '{category}' is not a {category} format.")
				ex.add_note(f"Got value '{imageFormat}', a {imageFormat.Category} format.")
				raise ex

		self._name =  name
		self._hosts = dict(hosts)
		self._picks = dict(picks)

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the service's name (:attr:`_name`).

		:returns: The name, as a message names it.
		"""
		return self._name

	@readonly
	def Hosts(self) -> dict[ImageFormat, str]:
		"""
		Read-only property to access the URL prefix serving each format (:attr:`_hosts`).

		:returns: The formats the source serves, each with its URL prefix.
		"""
		return self._hosts

	@readonly
	def Picks(self) -> dict[ImageCategory, ImageFormat]:
		"""
		Read-only property to access the format each category picks (:attr:`_picks`).

		:returns: The categories the source has a format of, each with that format.
		"""
		return self._picks


SHIELDS_IO = BadgeSource(
	"shields.io",
	{ImageFormat.SVG: SHIELDS_SERVICE_SVG, ImageFormat.PNG: SHIELDS_SERVICE_PNG},
	{ImageCategory.Vector: ImageFormat.SVG, ImageCategory.Raster: ImageFormat.PNG}
)
"""`shields.io <https://shields.io/>`__, the source of every badge in :data:`SHIELDS`: SVG and PNG, from two hosts."""


@export
class Shield(metaclass=ExtendedType, slots=True):
	"""
	One badge: where its image comes from, what it links to, what a screen reader is told, and which of the
	directive's options it is made of.

	The image is stated as the part of the URL **after** the URL prefix, because the prefix is the only difference
	between the formats its :class:`BadgeSource` serves it in, e.g. the SVG an HTML build embeds and the PNG a LaTeX
	build needs. Image and target are formatted from the settings the directive derives from its options, so a
	placeholder such as ``{GitHubOrganization}`` is filled per page.
	"""

	_alternativeText: str              #: What the image says when it can't be shown.
	_path:            str              #: Path and query after the source's URL prefix, with placeholders to format.
	_target:          Nullable[str]    #: What the badge links to; ``None`` for a badge that links nowhere.
	_options:         tuple[str, ...]  #: Names of the directive's options the badge is made of.
	_source:          BadgeSource      #: The service drawing the badge.

	def __init__(
		self,
		alternativeText: str,
		path: str,
		target: Nullable[str] = None,
		options: Nullable[Iterable[str]] = None,
		source: BadgeSource = SHIELDS_IO
	) -> None:
		"""
		Describe a badge.

		:param alternativeText: What the image says when it can't be shown.
		:param path:            Path and query after the source's URL prefix, with placeholders to format.
		:param target:          Optional, what the badge links to.
		:param options:         Optional, names of the directive's options the badge is made of.
		:param source:          Optional, the service drawing the badge. Default: :data:`SHIELDS_IO`.
		:raises ValueError:     If parameter 'alternativeText' is None.
		:raises TypeError:      If parameter 'alternativeText' is not a string.
		:raises ValueError:     If parameter 'path' is None.
		:raises TypeError:      If parameter 'path' is not a string.
		:raises TypeError:      If parameter 'target' is not a string.
		:raises ValueError:     If parameter 'source' is None.
		:raises TypeError:      If parameter 'source' is not of type :class:`BadgeSource`.
		"""
		if alternativeText is None:
			raise ValueError("Parameter 'alternativeText' is None.")
		elif not isinstance(alternativeText, str):
			ex = TypeError("Parameter 'alternativeText' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(alternativeText)}'.")
			raise ex

		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, str):
			ex = TypeError("Parameter 'path' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if target is not None and not isinstance(target, str):
			ex = TypeError("Parameter 'target' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(target)}'.")
			raise ex

		if source is None:
			raise ValueError("Parameter 'source' is None.")
		elif not isinstance(source, BadgeSource):
			ex = TypeError("Parameter 'source' is not of type 'BadgeSource'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(source)}'.")
			raise ex

		self._alternativeText = alternativeText
		self._path =            path
		self._target =          target
		self._options =         () if options is None else tuple(options)
		self._source =          source

	@readonly
	def AlternativeText(self) -> str:
		"""
		Read-only property to access what the image says when it can't be shown.

		:returns: The badge's alternative text.
		"""
		return self._alternativeText

	@readonly
	def Options(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the directive's options the badge is made of.

		:returns: The option names, without colons.
		"""
		return self._options

	@readonly
	def Source(self) -> BadgeSource:
		"""
		Read-only property to access the service drawing the badge (:attr:`_source`).

		:returns: The badge's source.
		"""
		return self._source

	def ImageURL(
		self,
		settings: dict[str, str],
		latex: bool = False,
		*,
		imageFormat: Nullable[ImageFormat] = None
	) -> str:
		"""
		Format the badge's image URL.

		Without parameter ``imageFormat``, the format is the one the badge's source picks for the builder: raster for
		LaTeX, vector otherwise. Parameter ``latex`` is kept for compatibility with version 1.0.

		:param settings:    The settings derived from the directive's options, which the path's placeholders name.
		:param latex:       Optional, whether the URL is for a LaTeX build, which needs a raster format. Default:
		                    ``False``.
		:param imageFormat: Optional, the file format of the image, one the badge's source serves; it wins over
		                    parameter ``latex``.
		:returns:           The complete URL of the badge image.
		:raises TypeError:  If parameter 'latex' is not of type :class:`bool`.
		:raises ValueError: If the badge's source has no format of the category parameter 'latex' asks for.
		:raises TypeError:  If parameter 'imageFormat' is not of type :class:`ImageFormat`.
		:raises ValueError: If the badge's source doesn't serve parameter 'imageFormat'.
		"""
		if not isinstance(latex, bool):
			ex = TypeError("Parameter 'latex' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(latex)}'.")
			raise ex

		if imageFormat is None:
			category = ImageCategory.Raster if latex else ImageCategory.Vector
			if category not in self._source.Picks:
				ex = ValueError(f"Parameter 'latex' asks for a {category} format, which {self._source.Name} doesn't have.")
				ex.add_note(f"Served: {', '.join(self._source.Hosts)}.")
				raise ex

			imageFormat = self._source.Picks[category]
		elif not isinstance(imageFormat, ImageFormat):
			ex = TypeError("Parameter 'imageFormat' is not of type 'ImageFormat'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(imageFormat)}'.")
			raise ex
		elif imageFormat not in self._source.Hosts:
			ex = ValueError(f"Parameter 'imageFormat' is '{imageFormat}', which {self._source.Name} doesn't serve.")
			ex.add_note(f"Served: {', '.join(self._source.Hosts)}.")
			raise ex

		return f"{self._source.Hosts[imageFormat]}/{self._path.format_map(settings)}"

	def TargetURL(self, settings: dict[str, str]) -> Nullable[str]:
		"""
		Format what the badge links to.

		:param settings: The settings derived from the directive's options, which the target's placeholders name.
		:returns:        The complete target URL, or ``None`` when the badge links nowhere.
		"""
		if self._target is None:
			return None

		return self._target.format_map(settings)


SHIELDS: dict[str, Shield] = {
	"github": Shield(
		"Sourcecode on GitHub",
		"badge/{GitHubOrganizationBadge}-{GitHubRepositoryBadge}-63bf7f?longCache=true&style=flat-square&longCache=true"
		"&logo=GitHub",
		"https://GitHub.com/{GitHubOrganization}/{GitHubRepository}",
		("github",)
	),
	"src-license": Shield(
		"Code license",
		"{SourceLicenseImage}?longCache=true&style=flat-square&label=code",
		"{SourceLicenseURL}",
		("source-license",)
	),
	"doc-license": Shield(
		"Documentation License",
		"badge/doc-{DocumentationLicenseBadge}-green?longCache=true&style=flat-square{DocumentationLicenseLogo}",
		"{DocumentationLicenseURL}",
		("documentation-license",)
	),
	"ghp-doc": Shield(
		"Documentation - Read Now!",
		"website?longCache=true&style=flat-square&label={DocumentationLabel}{DocumentationLogo}"
		"&up_color=blueviolet&up_message=Read%20now%20%E2%9E%9A&url={DocumentationQuery}",
		"{DocumentationURL}",
		("documentation",)
	),
	"tag": Shield(
		"GitHub tag (latest SemVer incl. pre-release)",
		"github/v/tag/{GitHubOrganization}/{GitHubRepository}?longCache=true&style=flat-square&logo=GitHub"
		"&include_prereleases",
		"https://GitHub.com/{GitHubOrganization}/{GitHubRepository}/tags",
		("github",)
	),
	"date": Shield(
		"GitHub release date",
		"github/release-date/{GitHubOrganization}/{GitHubRepository}?longCache=true&style=flat-square&logo=GitHub",
		"https://GitHub.com/{GitHubOrganization}/{GitHubRepository}/releases",
		("github",)
	),
	"github-action": Shield(
		"GitHub Workflow - Build and Test Status",
		"github/actions/workflow/status/{GitHubOrganization}/{GitHubRepository}/{Workflow}?{WorkflowBranch}"
		"longCache=true&style=flat-square&label=Build%20and%20Test&logo=GitHub%20Actions&logoColor=FFFFFF",
		"https://GitHub.com/{GitHubOrganization}/{GitHubRepository}/actions/workflows/{Workflow}",
		("github", "github-action")
	),
	"codacy-quality": Shield(
		"Codacy - Quality",
		"codacy/grade/{Codacy}?longCache=true&style=flat-square&logo=codacy",
		"https://app.codacy.com/gh/{GitHubOrganization}/{GitHubRepository}/dashboard",
		("github", "codacy")
	),
	"codacy-coverage": Shield(
		"Codacy - Line Coverage",
		"codacy/coverage/{Codacy}?longCache=true&style=flat-square&logo=codacy",
		"https://app.codacy.com/gh/{GitHubOrganization}/{GitHubRepository}/dashboard",
		("github", "codacy")
	),
	"codecov-coverage": Shield(
		"Codecov - Branch Coverage",
		"codecov/c/github/{GitHubOrganization}/{GitHubRepository}?longCache=true&style=flat-square&logo=Codecov",
		"https://codecov.io/gh/{GitHubOrganization}/{GitHubRepository}",
		("github",)
	),
	"lib-status": Shield(
		"Libraries.io status for latest release",
		"librariesio/release/pypi/{PyPI}?longCache=true&style=flat-square&logo=Libraries.io&logoColor=fff",
		"https://libraries.io/pypi/{PyPI}",
		("pypi",)
	),
	"lib-rank": Shield(
		"Libraries.io SourceRank",
		"librariesio/sourcerank/pypi/{PyPI}?longCache=true&style=flat-square&logo=Libraries.io&logoColor=fff",
		"https://libraries.io/pypi/{PyPI}/sourcerank",
		("pypi",)
	),
	"lib-dep": Shield(
		"Dependent repos (via libraries.io)",
		"librariesio/dependent-repos/pypi/{PyPI}?longCache=true&style=flat-square&logo=Libraries.io&logoColor=fff",
		"https://GitHub.com/{GitHubOrganization}/{GitHubRepository}/network/dependents",
		("github", "pypi")
	),
	"pypi-tag": Shield(
		"PyPI - Tag",
		"pypi/v/{PyPI}?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072",
		"https://pypi.org/project/{PyPI}/",
		("pypi",)
	),
	"pypi-status": Shield(
		"PyPI - Status",
		"pypi/status/{PyPI}?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072",
		options=("pypi",)
	),
	"pypi-python": Shield(
		"PyPI - Python Version",
		"pypi/pyversions/{PyPI}?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072",
		options=("pypi",)
	),
	"gitter": Shield(
		"Chat on gitter",
		"badge/chat-on%20gitter-4db797?longCache=true&style=flat-square&logo=gitter&logoColor=e8ecef",
		"https://gitter.im/{Gitter}",
		("gitter",)
	),
}
"""Every badge the directive knows, keyed by the identifier its content names."""


@export
class Shields(BaseDirective):
	"""
	The ``shields`` directive: a project's badges, in rows.

	The options state the project's coordinates, the content names the badges - one line per row, identifiers
	separated by commas - and :data:`SHIELDS` is what the identifiers name. ``:format:`` chooses the image format, a
	:class:`ShieldFormat`. ``:class:`` puts additional CSS classes on the rows.
	"""

	directiveName: str = "shields"  #: Name the directive is invoked by.

	has_content =               True   #: A boolean; ``True`` if content is allowed.
	required_arguments =        0      #: Number of required directive arguments.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		"github":                strip,
		"pypi":                  strip,
		"codacy":                strip,
		"gitter":                strip,
		"source-license":        strip,
		"documentation-license": strip,
		"github-action":         strip,
		"documentation":         strip,
		"format":                ShieldFormat.Parse,
		"class":                 strip,
	}

	_LATEX_BREAK: ClassVar[str] = r"\hfil\penalty0\hfilneg{}"  #: Allows a line break; the broken line is left-aligned.

	def run(self) -> list[nodes.Node]:
		"""
		Render the badges named in the content, in the image format ``:format:`` chooses.

		:returns: Two ``only`` nodes for format ``auto``, one for HTML and one for LaTeX, one block of badges for every
		          builder for any other format, or the message of whatever the options or the content got wrong.
		"""
		shieldFormat = self.options.get("format", ShieldFormat.DEFAULT)
		try:
			rows = self._ParseRows(self.content)
			self._CheckOptions(rows, self.options)
			settings = self._Settings(self.options)
			if shieldFormat is ShieldFormat.Auto:
				vectorFormats = self._ImageFormats(rows, ShieldFormat.Vector)
				rasterFormats = self._ImageFormats(rows, ShieldFormat.Raster)
			else:
				imageFormats = self._ImageFormats(rows, shieldFormat)
		except SphinxExtensionError as ex:
			return [self.state.document.reporter.error(f"{self.directiveName}: {ex}", line=self.lineno)]

		classes = ["shields"] + self.options.get("class", "").split()

		if shieldFormat is not ShieldFormat.Auto:
			return [self._Badges(rows, settings, classes, imageFormats)]

		return [
			self._Only("html", rows, settings, classes, vectorFormats),
			self._Only("latex", rows, settings, classes, rasterFormats)
		]

	@staticmethod
	def _ParseRows(content: Iterable[str]) -> list[list[str]]:
		"""
		Read the content: one row per line, identifiers separated by commas.

		:param content:               The directive's content, line by line.
		:returns:                     The identifiers, grouped into the rows they were written in.
		:raises SphinxExtensionError: If the content is empty, or names a badge :data:`SHIELDS` doesn't know.
		"""
		rows = []
		for line in content:
			identifiers = [identifier.strip() for identifier in line.split(",") if identifier.strip() != ""]
			if len(identifiers) > 0:
				rows.append(identifiers)

		if len(rows) == 0:
			raise SphinxExtensionError("The directive's content names no badge.")

		for row in rows:
			for identifier in row:
				if identifier not in SHIELDS:
					known = ", ".join(sorted(SHIELDS))
					raise SphinxExtensionError(f"'{identifier}' is not a known badge. Known are: {known}.")

		return rows

	@staticmethod
	def _CheckOptions(rows: list[list[str]], options: dict[str, str]) -> None:
		"""
		Check that every badge named has the options it is made of.

		:param rows:                  The identifiers, grouped into rows.
		:param options:               The directive's options.
		:raises SphinxExtensionError: If a badge needs an option the directive doesn't state.
		"""
		for row in rows:
			for identifier in row:
				for option in SHIELDS[identifier].Options:
					if option not in options:
						raise SphinxExtensionError(f"Badge '{identifier}' needs option ':{option}:'.")

	@staticmethod
	def _ImageFormats(rows: list[list[str]], shieldFormat: ShieldFormat) -> dict[str, ImageFormat]:
		"""
		Choose each badge's file format: the one its source picks for a category, or the one named.

		:param rows:                  The identifiers, grouped into rows.
		:param shieldFormat:          The format asked for, any but ``auto``.
		:returns:                     The file format of each badge, keyed by its identifier.
		:raises SphinxExtensionError: If a badge's source has no format of the category asked for.
		:raises SphinxExtensionError: If a badge's source doesn't serve the file format asked for.
		"""
		imageFormats = {}
		for row in rows:
			for identifier in row:
				source = SHIELDS[identifier].Source
				if shieldFormat is ShieldFormat.Raster or shieldFormat is ShieldFormat.Vector:
					category = ImageCategory(shieldFormat)
					if category not in source.Picks:
						served = ", ".join(f"{item} ({item.Category})" for item in source.Hosts)
						raise SphinxExtensionError(
							f"Badge '{identifier}' has no {category} format: {source.Name} serves {served}."
						)

					imageFormats[identifier] = source.Picks[category]
				else:
					imageFormat = ImageFormat(shieldFormat)
					if imageFormat not in source.Hosts:
						served = ", ".join(f"{item} ({item.Category})" for item in source.Hosts)
						raise SphinxExtensionError(
							f"Badge '{identifier}' isn't served as '{imageFormat}': {source.Name} serves {served}."
						)

					imageFormats[identifier] = imageFormat

		return imageFormats

	@classmethod
	def _Settings(cls, options: dict[str, str]) -> dict[str, str]:
		"""
		Derive the values the badge URLs are formatted from.

		An option that isn't stated derives nothing; :meth:`_CheckOptions` ensures that no badge needing it is drawn.

		:param options:               The directive's options.
		:returns:                     The values, keyed by the placeholders :data:`SHIELDS` names.
		:raises SphinxExtensionError: If an option's value is malformed, or refers to ``:github:`` without it.
		"""
		settings: dict[str, str] = {}

		if (gitHub := options.get("github", None)) is not None:
			if gitHub.count("/") != 1:
				raise SphinxExtensionError(f"Option ':github:' is '{gitHub}', not '<organization>/<repository>'.")

			organization, repository = gitHub.split("/")
			settings["GitHubOrganization"] =      organization
			settings["GitHubRepository"] =        repository
			settings["GitHubOrganizationBadge"] = cls._EscapeBadgeText(organization)
			settings["GitHubRepositoryBadge"] =   cls._EscapeBadgeText(repository)

		if (pypi := options.get("pypi", None)) is not None:
			settings["PyPI"] = pypi

		if (codacy := options.get("codacy", None)) is not None:
			settings["Codacy"] = codacy

		if (gitter := options.get("gitter", None)) is not None:
			settings["Gitter"] = gitter

		if (sourceLicense := options.get("source-license", None)) is not None:
			expression, link = cls._SplitLicense("source-license", sourceLicense)
			settings["SourceLicenseURL"] = cls._ResolveLink("source-license", link, settings)
			if expression is not None:
				settings["SourceLicenseImage"] = f"badge/code-{cls._EscapeBadgeText(str(expression))}-blue"
			elif "PyPI" in settings:
				settings["SourceLicenseImage"] = f"pypi/l/{settings['PyPI']}"
			else:
				settings["SourceLicenseImage"] = f"github/license/{cls._GitHubSlug('source-license', settings)}"

		if (documentationLicense := options.get("documentation-license", None)) is not None:
			expression, link = cls._SplitLicense("documentation-license", documentationLicense)
			if expression is None:
				raise SphinxExtensionError(
					"Option ':documentation-license:' states no license. Nothing reports a documentation's license, so "
					"it is written before the link: '<SPDX expression> <link>'."
				)

			settings["DocumentationLicenseURL"] = cls._ResolveLink("documentation-license", link, settings)
			settings["DocumentationLicenseBadge"] = cls._EscapeBadgeText(str(expression))
			identifiers = [term.Identifier for term in expression.IterateExpression() if isinstance(term, BaseLicense)]
			if all(identifier.startswith("CC") for identifier in identifiers):
				settings["DocumentationLicenseLogo"] = "&logo=CreativeCommons&logoColor=fff"
			else:
				settings["DocumentationLicenseLogo"] = ""

		if (gitHubAction := options.get("github-action", None)) is not None:
			workflow, _, branch = gitHubAction.partition("@")
			settings["Workflow"] = workflow
			settings["WorkflowBranch"] = "" if branch == "" else f"branch={quote(branch, safe='')}&"

		if (documentation := options.get("documentation", None)) is not None:
			if documentation == "github-pages":
				organization, repository = cls._GitHubSlug("documentation", settings).split("/")
				url = f"https://{organization}.github.io/{repository}/"
				logo = "&logo=GitHub&logoColor=fff"
			elif documentation.startswith(("http://", "https://")):
				url = documentation
				logo = "&logo=ReadTheDocs&logoColor=fff" if ".readthedocs." in documentation else ""
			else:
				raise SphinxExtensionError(
					f"Option ':documentation:' is '{documentation}', neither 'github-pages' nor an 'http(s)://' URL."
				)

			settings["DocumentationURL"] = url
			settings["DocumentationLabel"] = quote(url.split("://", 1)[1].rstrip("/"), safe="")
			settings["DocumentationQuery"] = quote(url, safe="")
			settings["DocumentationLogo"] = logo

		return settings

	@staticmethod
	def _SplitLicense(option: str, value: str) -> tuple[Nullable[LicenseExpression], str]:
		"""
		Split a license option into the license and the link, which is its last word.

		:param option:                The option's name, for the message.
		:param value:                 The option's value, ``[<SPDX expression> ]<link>``.
		:returns:                     The parsed license expression, or ``None`` if none is stated, and the link.
		:raises SphinxExtensionError: If the license isn't an SPDX license expression.
		"""
		words = value.rsplit(maxsplit=1)
		if len(words) == 1:
			return None, words[0]

		text, link = words
		try:
			expression = LicenseExpression.Parse(text)
		except LicenseExpressionError as cause:
			ex = SphinxExtensionError(f"Option ':{option}:' states '{text}', which isn't an SPDX license expression.")
			ex.add_note(str(cause))
			raise ex from cause

		return expression, link

	@classmethod
	def _ResolveLink(cls, option: str, link: str, settings: dict[str, str]) -> str:
		"""
		Resolve a link written as ``github:<path>`` or as a URL.

		:param option:                The option's name, for the message.
		:param link:                  The link as written.
		:param settings:              The settings derived so far, which hold the repository ``:github:`` names.
		:returns:                     The link's URL.
		:raises SphinxExtensionError: If the link is neither form, or is ``github:`` without ``:github:``.
		"""
		if link.startswith("github:"):
			return f"https://GitHub.com/{cls._GitHubSlug(option, settings)}/blob/HEAD/{link.removeprefix('github:')}"
		elif link.startswith(("http://", "https://")):
			return link

		raise SphinxExtensionError(f"Option ':{option}:' links to '{link}', neither 'github:<path>' nor a URL.")

	@staticmethod
	def _GitHubSlug(option: str, settings: dict[str, str]) -> str:
		"""
		Return the repository ``:github:`` names, for an option referring to it.

		:param option:                The option's name, for the message.
		:param settings:              The settings derived so far.
		:returns:                     ``<organization>/<repository>``.
		:raises SphinxExtensionError: If ``:github:`` isn't stated.
		"""
		if "GitHubOrganization" not in settings:
			raise SphinxExtensionError(f"Option ':{option}:' refers to the repository, which needs option ':github:'.")

		return f"{settings['GitHubOrganization']}/{settings['GitHubRepository']}"

	@staticmethod
	def _EscapeBadgeText(text: str) -> str:
		"""
		Escape text for a static badge's path, where ``-`` and ``_`` separate the badge's fields.

		:param text: The text to escape.
		:returns:    The text with ``-`` and ``_`` doubled and everything else a URL path can't hold percent-encoded.
		"""
		return quote(text.replace("-", "--").replace("_", "__"), safe="")

	def _Only(
		self,
		expression: str,
		rows: list[list[str]],
		settings: dict[str, str],
		classes: list[str],
		imageFormats: dict[str, ImageFormat]
	) -> only:
		"""
		Build one builder-specific variant of the badges.

		:param expression:   The ``only`` expression selecting the builder, ``html`` or ``latex``.
		:param rows:         The identifiers, grouped into rows.
		:param settings:     The settings derived from the directive's options, filling the URLs.
		:param classes:      CSS classes to put on the block.
		:param imageFormats: The file format of each badge, keyed by its identifier.
		:returns:            An ``only`` node holding the block of badges.
		"""
		node = only("", expr=expression)
		node += self._Badges(rows, settings, classes, imageFormats)

		return node

	def _Badges(
		self,
		rows: list[list[str]],
		settings: dict[str, str],
		classes: list[str],
		imageFormats: dict[str, ImageFormat]
	) -> nodes.line_block:
		"""
		Build the block of badges, a line per row. LaTeX may break a row between two badges.

		The block carries the directive's location, which :func:`checkVectorBadges` reports.

		:param rows:         The identifiers, grouped into rows.
		:param settings:     The settings derived from the directive's options, filling the URLs.
		:param classes:      CSS classes to put on the block.
		:param imageFormats: The file format of each badge, keyed by its identifier.
		:returns:            A line block holding a line per row.
		"""
		block = nodes.line_block(classes=classes)
		self.set_source_info(block)

		for row in rows:
			block += (line := nodes.line())
			for index, identifier in enumerate(row):
				if index > 0:
					line += nodes.raw("", self._LATEX_BREAK, format="latex")

				line += self._Badge(SHIELDS[identifier], settings, imageFormats[identifier])

		return block

	@staticmethod
	def _Badge(shield: Shield, settings: dict[str, str], imageFormat: ImageFormat) -> nodes.Node:
		"""
		Build one badge: an image, wrapped in a reference when it links somewhere.

		The image carries its file format as attribute ``badge-format``, which :func:`checkVectorBadges` reads.

		:param shield:      The badge to build.
		:param settings:    The settings derived from the directive's options, filling the URLs.
		:param imageFormat: The file format of the image.
		:returns:           The image, or the reference holding it.
		"""
		image = nodes.image(
			"",
			uri=shield.ImageURL(settings, imageFormat=imageFormat),
			alt=shield.AlternativeText,
			height=str(BADGE_HEIGHT)
		)
		image["badge-format"] = imageFormat

		if (target := shield.TargetURL(settings)) is None:
			return image

		reference = nodes.reference("", refuri=target)
		reference += image

		return reference


@export
def checkVectorBadges(sphinx: Sphinx, document: nodes.document, docName: str) -> None:
	"""
	Call-back for Sphinx' ``doctree-resolved`` event, warning about vector badges in LaTeX without a converter program.

	LaTeX can't include an SVG image; an extension in :data:`SVG_CONVERTERS` converts it, by running a program the
	extension's configuration value names. Every loaded converter extension tries in turn, so the badges are converted,
	if one of their programs is found on ``PATH``. Otherwise, the warning names each program with its configuration
	value, at the location of each ``shields`` directive with such badges. It has type ``pyTooling`` and subtype
	``shields``, and doesn't stop the build.

	A converter extension in :data:`SVG_LIBRARY_CONVERTERS` needs no program and counts as found, as does one whose
	configuration value isn't registered, which can't be checked.

	:param sphinx:   The Sphinx application.
	:param document: The resolved document.
	:param docName:  The document's name.
	"""
	if sphinx.builder.format != "latex" or any(extension in sphinx.extensions for extension in SVG_LIBRARY_CONVERTERS):
		return

	missing = []
	for extension, configName in SVG_CONVERTERS.items():
		if extension not in sphinx.extensions:
			continue

		program = getattr(sphinx.config, configName, None)
		if program is None or which(program) is not None:
			return

		missing.append(f"'{program}' (configuration value '{configName}')")

	for block in document.findall(nodes.line_block):
		if "shields" not in block["classes"]:
			continue

		vectorFormats = sorted({
			image["badge-format"] for image in block.findall(nodes.image)
			if "badge-format" in image and image["badge-format"].Category is ImageCategory.Vector
		})
		if len(vectorFormats) == 0:
			continue
		elif len(missing) == 0:
			message = f"no converter extension is loaded: {', '.join((*SVG_CONVERTERS, *SVG_LIBRARY_CONVERTERS))}"
		else:
			message = f"no converter program is found on PATH: {', '.join(missing)}"

		getLogger(__name__).warning(
			f"{Shields.directiveName}: LaTeX needs a converter for badges in format {', '.join(vectorFormats)}, but "
			f"{message}.",
			location=block,
			type="pyTooling",
			subtype="shields"
		)
