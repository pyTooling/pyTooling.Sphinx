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
Unit tests for :mod:`pyTooling.Sphinx.Shields`: the directive's options and content, the badge table, and the image
formats.
"""
from sys                                      import platform
from typing                                   import Any, Iterable, Optional as Nullable
from unittest.mock                            import patch

from docutils                                 import nodes
from sphinx.addnodes                          import only
from sphinx.transforms.post_transforms.images import ImageDownloader

from pyTooling.Sphinx                         import SphinxExtensionError
from pyTooling.Sphinx.Shields                 import SHIELDS, SHIELDS_IO, BadgeSource, ImageCategory, ImageFormat, \
                                                     Shield, ShieldFormat, Shields
from pyTooling.Testing                        import Testcase, testsuite, testcase

from tests.unit.Extension                     import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


IMAGEMAGICK = "magick" if platform == "win32" else "convert"
"""The program 'sphinx.ext.imgconverter' runs by default."""

VECTOR_ONLY = BadgeSource(
	"vector.example",
	{ImageFormat.SVG: "https://vector.example"},
	{ImageCategory.Vector: ImageFormat.SVG}
)
"""A test double of a badge source serving SVG only, so it has neither PNG nor a raster format."""


@testsuite("Shields options")
class ShieldOptions(Testcase):
	"""What the directive's options state, and what the badge URLs are formatted from."""

	@testcase("GitHub slug")
	def GitHub(self) -> None:
		"""
		The ':github:' slug is split into organization and repository.

		Derives the settings from 'pyTooling/pyVHDLModel' and checks both parts.
		"""
		settings = Shields._Settings({"github": "pyTooling/pyVHDLModel"})

		self.assertEqual("pyTooling", settings["GitHubOrganization"])
		self.assertEqual("pyVHDLModel", settings["GitHubRepository"])

	@testcase("GitHub slug with dashes and underscores")
	def GitHub_Escaped(self) -> None:
		"""
		The 'github' badge writes organization and repository as a static badge's label and message.

		Formats the badge of 'edaa-org/my_repo' and checks that '-' and '_' are doubled, as shields.io reads a single
		one as a separator or a space.
		"""
		settings = Shields._Settings({"github": "edaa-org/my_repo"})

		self.assertEqual("edaa-org", settings["GitHubOrganization"])
		self.assertIn("/badge/edaa--org-my__repo-63bf7f?", SHIELDS["github"].ImageURL(settings, False))
		self.assertEqual("https://GitHub.com/edaa-org/my_repo", SHIELDS["github"].TargetURL(settings))

	@testcase("Malformed GitHub slug")
	def GitHub_Malformed(self) -> None:
		"""
		A slug without exactly one slash is rejected.

		Derives the settings from a slug without a slash and from one with two, and checks the SphinxExtensionError.
		"""
		for slug in ("pyTooling", "pyTooling/pyTooling/doc"):
			with self.subTest(slug=slug), self.assertRaises(SphinxExtensionError):
				Shields._Settings({"github": slug})

	@testcase("Unstated options")
	def Unstated(self) -> None:
		"""
		An option that isn't stated derives no setting.

		Derives the settings from ':pypi:' alone and checks only 'PyPI' is set.
		"""
		self.assertEqual({"PyPI": "pyTooling"}, Shields._Settings({"pypi": "pyTooling"}))

	@testcase("GitHub link")
	def Link_GitHub(self) -> None:
		"""
		A 'github:' link is a file on the repository's default branch.

		Derives the source license's URL from 'github:LICENSE.md' and checks it points to 'blob/HEAD'.
		"""
		settings = Shields._Settings({"github": "pyTooling/pyTooling", "source-license": "github:LICENSE.md"})

		self.assertEqual("https://GitHub.com/pyTooling/pyTooling/blob/HEAD/LICENSE.md", settings["SourceLicenseURL"])

	@testcase("URL link")
	def Link_URL(self) -> None:
		"""
		A URL is used as written.

		Derives the source license's URL from a license and a URL and checks the URL.
		"""
		settings = Shields._Settings({"source-license": "MIT https://example.org/license"})

		self.assertEqual("https://example.org/license", settings["SourceLicenseURL"])

	@testcase("GitHub link without repository")
	def Link_GitHubWithoutRepository(self) -> None:
		"""
		A 'github:' link needs the ':github:' option.

		Derives the settings from a 'github:' link without ':github:' and checks the error names the option.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			Shields._Settings({"source-license": "github:LICENSE.md"})

		self.assertIn(":github:", str(context.exception))

	@testcase("Invalid link")
	def Link_Invalid(self) -> None:
		"""
		A link is 'github:' or a URL.

		Derives the settings from a bare file name and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			Shields._Settings({"github": "pyTooling/pyTooling", "source-license": "LICENSE.md"})

	@testcase("Source license from GitHub")
	def SourceLicense_GitHub(self) -> None:
		"""
		Without a stated license and a package, the source license badge asks GitHub.

		Derives the settings from ':github:' and a 'github:' link and checks the GitHub license image.
		"""
		settings = Shields._Settings({"github": "pyTooling/pyTooling", "source-license": "github:LICENSE.md"})

		self.assertEqual("github/license/pyTooling/pyTooling", settings["SourceLicenseImage"])

	@testcase("Source license from PyPI")
	def SourceLicense_PyPI(self) -> None:
		"""
		With a package, the source license badge asks PyPI.

		Derives the settings with ':pypi:' added and checks the PyPI license image.
		"""
		settings = Shields._Settings({
			"github": "pyTooling/pyTooling",
			"pypi": "pyTooling",
			"source-license": "github:LICENSE.md"
		})

		self.assertEqual("pypi/l/pyTooling", settings["SourceLicenseImage"])

	@testcase("Stated source license")
	def SourceLicense_Stated(self) -> None:
		"""
		A stated source license replaces the one GitHub reports.

		Derives the settings from 'Apache-2.0' and a URL and checks the static badge with doubled dashes.
		"""
		settings = Shields._Settings({"source-license": "Apache-2.0 https://example.org/license"})

		self.assertEqual("badge/code-Apache--2.0-blue", settings["SourceLicenseImage"])

	@testcase("Documentation license")
	def DocumentationLicense(self) -> None:
		"""
		The documentation license is stated, with a logo and a link.

		Derives the settings from 'CC-BY-4.0' and a 'github:' link and checks the badge text with doubled dashes, the
		Creative Commons logo and the URL.
		"""
		settings = Shields._Settings({
			"github": "pyTooling/pyTooling",
			"documentation-license": "CC-BY-4.0 github:doc/Doc-License.rst"
		})

		self.assertEqual("CC--BY--4.0", settings["DocumentationLicenseBadge"])
		self.assertEqual("&logo=CreativeCommons&logoColor=fff", settings["DocumentationLicenseLogo"])
		self.assertEqual(
			"https://GitHub.com/pyTooling/pyTooling/blob/HEAD/doc/Doc-License.rst",
			settings["DocumentationLicenseURL"]
		)

	@testcase("Documentation license missing")
	def DocumentationLicense_Missing(self) -> None:
		"""
		A documentation license option without a license is rejected.

		Derives the settings from a link alone and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			Shields._Settings({"github": "pyTooling/pyTooling", "documentation-license": "github:doc/Doc-License.rst"})

	@testcase("Invalid license")
	def License_Invalid(self) -> None:
		"""
		A license is an SPDX expression; a misspelt identifier is rejected.

		Derives the settings from 'CC-BY-5.0' and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			Shields._Settings({"documentation-license": "CC-BY-5.0 https://example.org/license"})

	@testcase("License reference")
	def License_Reference(self) -> None:
		"""
		A license outside the SPDX list is a 'LicenseRef-' reference.

		Derives the settings from 'LicenseRef-Company' and checks the badge text and that there is no logo.
		"""
		settings = Shields._Settings({"documentation-license": "LicenseRef-Company https://example.org/license"})

		self.assertEqual("LicenseRef--Company", settings["DocumentationLicenseBadge"])
		self.assertEqual("", settings["DocumentationLicenseLogo"])

	@testcase("Normalized license expression")
	def License_Normalized(self) -> None:
		"""
		A license expression is written normalized, its operators in upper case.

		Derives the settings from 'MIT or Apache-2.0' and checks 'MIT OR Apache-2.0', URL-encoded.
		"""
		settings = Shields._Settings({"documentation-license": "MIT or Apache-2.0 https://example.org/license"})

		self.assertEqual("MIT%20OR%20Apache--2.0", settings["DocumentationLicenseBadge"])

	@testcase("Creative Commons logo")
	def License_CreativeCommonsLogo(self) -> None:
		"""
		The Creative Commons logo needs every license of the expression to be a Creative Commons license.

		Derives the logo from three expressions: two Creative Commons licenses get it, a mix in either order doesn't.
		"""
		for expression, logo in (
			("CC-BY-4.0 OR CC-BY-SA-4.0", "&logo=CreativeCommons&logoColor=fff"),
			("CC-BY-4.0 OR MIT", ""),
			("MIT OR CC-BY-4.0", ""),
		):
			with self.subTest(expression=expression):
				settings = Shields._Settings({"documentation-license": f"{expression} https://example.org/license"})

				self.assertEqual(logo, settings["DocumentationLicenseLogo"])

	@testcase("Workflow and branch")
	def Workflow(self) -> None:
		"""
		The workflow's branch is optional.

		Derives the settings from 'Pipeline.yml' without and with '@main', and checks the workflow and the branch query.
		"""
		self.assertEqual("", Shields._Settings({"github-action": "Pipeline.yml"})["WorkflowBranch"])

		settings = Shields._Settings({"github-action": "Pipeline.yml@main"})

		self.assertEqual("Pipeline.yml", settings["Workflow"])
		self.assertEqual("branch=main&", settings["WorkflowBranch"])

	@testcase("Documentation on GitHub Pages")
	def Documentation_GitHubPages(self) -> None:
		"""
		'github-pages' derives the documentation's URL from the repository.

		Derives the settings and checks the URL, the label and the URL-encoded query.
		"""
		settings = Shields._Settings({"github": "pyTooling/pyTooling", "documentation": "github-pages"})

		self.assertEqual("https://pyTooling.github.io/pyTooling/", settings["DocumentationURL"])
		self.assertEqual("pyTooling.github.io%2FpyTooling", settings["DocumentationLabel"])
		self.assertEqual("https%3A%2F%2FpyTooling.github.io%2FpyTooling%2F", settings["DocumentationQuery"])

	@testcase("Documentation at a URL")
	def Documentation_URL(self) -> None:
		"""
		Any other host is given as a URL.

		Derives the settings from a ReadTheDocs URL and checks the URL and the ReadTheDocs logo.
		"""
		settings = Shields._Settings({"documentation": "https://pytooling.readthedocs.io/en/latest/"})

		self.assertEqual("https://pytooling.readthedocs.io/en/latest/", settings["DocumentationURL"])
		self.assertEqual("&logo=ReadTheDocs&logoColor=fff", settings["DocumentationLogo"])

	@testcase("Invalid documentation option")
	def Documentation_Invalid(self) -> None:
		"""
		The documentation is 'github-pages' or a URL.

		Derives the settings from a host name without a scheme and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			Shields._Settings({"documentation": "pytooling.readthedocs.io"})


@testsuite("Shields content")
class ShieldContent(Testcase):
	"""The directive's content: rows of badge identifiers, each needing its options."""

	@testcase("Rows of badges")
	def Rows(self) -> None:
		"""
		Every line of the content is a row of badge identifiers.

		Parses three lines with an empty one, spaces and a trailing comma, and checks the two rows.
		"""
		rows = Shields._ParseRows(["github, src-license", "", "pypi-tag,pypi-status , "])

		self.assertEqual([["github", "src-license"], ["pypi-tag", "pypi-status"]], rows)

	@testcase("Empty content")
	def Rows_Empty(self) -> None:
		"""
		Content without a badge is rejected.

		Parses an empty and a blank line and checks the SphinxExtensionError.
		"""
		with self.assertRaises(SphinxExtensionError):
			Shields._ParseRows(["", "  "])

	@testcase("Unknown badge")
	def Rows_Unknown(self) -> None:
		"""
		An unknown badge identifier is rejected, naming the known ones.

		Parses 'gha-test' and checks the error names 'github-action'.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			Shields._ParseRows(["gha-test"])

		self.assertIn("github-action", str(context.exception))

	@testcase("Missing option")
	def Options_Missing(self) -> None:
		"""
		A badge whose option isn't stated is rejected, naming the option.

		Checks 'pypi-tag' with only ':github:' and checks the error names ':pypi:'.
		"""
		with self.assertRaises(SphinxExtensionError) as context:
			Shields._CheckOptions([["pypi-tag"]], {"github": "pyTooling/pyTooling"})

		self.assertIn(":pypi:", str(context.exception))

	@testcase("Options present")
	def Options(self) -> None:
		"""
		A badge with its options passes.

		Checks 'pypi-tag' and 'github' with ':github:' and ':pypi:' stated.
		"""
		Shields._CheckOptions([["pypi-tag", "github"]], {"github": "pyTooling/pyTooling", "pypi": "pyTooling"})


@testsuite("Badge table")
class ShieldTable(Testcase):
	"""The badge table, and the two URLs each of its entries formats."""

	_OPTIONS = {
		"github":                "pyTooling/pyTooling",
		"pypi":                  "pyTooling",
		"codacy":                "0123456789abcdef",
		"gitter":                "hdl/community",
		"source-license":        "github:LICENSE.md",
		"documentation-license": "CC-BY-4.0 github:doc/Doc-License.rst",
		"github-action":         "Pipeline.yml@main",
		"documentation":         "github-pages",
	}

	@testcase("Badge URLs")
	def URLs(self) -> None:
		"""
		Every badge formats its image and target URL from its options.

		Derives the settings from each badge's options, plus ':github:' for 'github:' links, and formats both URLs.
		"""
		for identifier, shield in SHIELDS.items():
			with self.subTest(shield=identifier):
				options = {option: self._OPTIONS[option] for option in shield.Options}
				if "github" not in options:
					options["github"] = self._OPTIONS["github"]     # 'github:' links name the repository
				settings = Shields._Settings(options)

				self.assertTrue(shield.ImageURL(settings, False).startswith("https://img.shields.io/"))
				shield.TargetURL(settings)

	@testcase("Raster badge for LaTeX")
	def URLs_LaTeX(self) -> None:
		"""
		The PNG, which LaTeX gets as a PDF can't embed an SVG, is the rasterized badge.

		Formats the image URL of 'pypi-tag' for HTML and for LaTeX and checks they differ only in the host.
		"""
		shield = SHIELDS["pypi-tag"]
		settings = Shields._Settings(self._OPTIONS)

		self.assertEqual(
			shield.ImageURL(settings, False).replace("img.shields.io", "raster.shields.io"),
			shield.ImageURL(settings, True)
		)

	@testcase("Badge without target")
	def Target_None(self) -> None:
		"""
		A badge stating a fact has no target URL.

		Formats the target of 'pypi-status' and checks None.
		"""
		self.assertIsNone(SHIELDS["pypi-status"].TargetURL(Shields._Settings(self._OPTIONS)))

	@testcase("Badge identifiers")
	def Identifiers(self) -> None:
		"""
		Every badge identifier is written as a document writes it: lower case, with dashes.

		Checks each identifier is lower case and has no underscore.
		"""
		for identifier in SHIELDS:
			with self.subTest(shield=identifier):
				self.assertEqual(identifier.lower(), identifier)
				self.assertNotIn("_", identifier)

	@testcase("Alternative texts")
	def AlternativeText(self) -> None:
		"""
		Every badge has an alternative text.

		Checks the alternative text of each badge isn't empty.
		"""
		for identifier, shield in SHIELDS.items():
			with self.subTest(shield=identifier):
				self.assertNotEqual("", shield.AlternativeText)

	@testcase("Options of badges")
	def Options(self) -> None:
		"""
		Every option a badge needs is an option of the directive.

		Checks each option of each badge is in 'option_spec'.
		"""
		for identifier, shield in SHIELDS.items():
			for option in shield.Options:
				with self.subTest(shield=identifier, option=option):
					self.assertIn(option, Shields.option_spec)

	@testcase("Shield options")
	def Shield_Options(self) -> None:
		"""
		A shield without options needs none.

		Creates shields without options, with None and with a list, and checks the options as a tuple.
		"""
		self.assertEqual((), Shield("text", "path").Options)
		self.assertEqual((), Shield("text", "path", options=None).Options)
		self.assertEqual(("pypi",), Shield("text", "path", options=["pypi"]).Options)

	@testcase("Shield parameter checks")
	def Shield_Parameters(self) -> None:
		"""
		A shield checks its alternative text, path and target.

		Creates shields with None and an integer for each parameter and checks the ValueError or TypeError.
		"""
		with self.subTest("alternativeText"), self.assertRaises(ValueError):
			Shield(None, "path")

		with self.subTest("alternativeText"), self.assertRaises(TypeError):
			Shield(1, "path")

		with self.subTest("path"), self.assertRaises(ValueError):
			Shield("text", None)

		with self.subTest("path"), self.assertRaises(TypeError):
			Shield("text", 1)

		with self.subTest("target"), self.assertRaises(TypeError):
			Shield("text", "path", 1)


@testsuite("Shields formats")
class ShieldFormats(Testcase):
	"""The option ':format:', the file formats a badge source serves, and the format each badge gets."""

	@testcase("Parse the option")
	def ShieldFormat_Parse(self) -> None:
		"""
		The option reads its five values; without a value, it is 'auto'.

		Parses each value, None and the empty string, and checks the member.
		"""
		for value, member in (
			("auto",   ShieldFormat.Auto),
			("raster", ShieldFormat.Raster),
			("vector", ShieldFormat.Vector),
			("png",    ShieldFormat.PNG),
			("svg",    ShieldFormat.SVG),
		):
			with self.subTest(value=value):
				self.assertIs(member, ShieldFormat.Parse(value))

		self.assertIs(ShieldFormat.Auto, ShieldFormat.Parse(None))
		self.assertIs(ShieldFormat.Auto, ShieldFormat.Parse(""))

	@testcase("Invalid option value")
	def ShieldFormat_Invalid(self) -> None:
		"""
		A value that isn't a format is rejected, listing the values.

		Parses 'gif' and checks the ValueError and its note.
		"""
		with self.assertRaises(ValueError) as context:
			ShieldFormat.Parse("gif")

		self.assertEqual("'gif' is not a valid DrawingFormat.", str(context.exception))
		self.assertEqual(["Allowed values: auto, raster, vector, png, svg."], context.exception.__notes__)

	@testcase("Option values name categories and file formats")
	def ShieldFormat_Values(self) -> None:
		"""
		Every value but 'auto' is the value of an image category or of a file format.

		Checks each member's value is in exactly one of 'ImageCategory' and 'ImageFormat'.
		"""
		categories =   [category.value for category in ImageCategory]
		imageFormats = [imageFormat.value for imageFormat in ImageFormat]
		for member in ShieldFormat:
			if member is ShieldFormat.Auto:
				continue

			with self.subTest(member=member):
				self.assertNotEqual(member.value in categories, member.value in imageFormats)

	@testcase("Category of a file format")
	def ImageFormat_Category(self) -> None:
		"""
		PNG is a raster format, SVG a vector format.

		Checks the category of both file formats, and that parsing finds the member by its value alone.
		"""
		self.assertIs(ImageCategory.Raster, ImageFormat.PNG.Category)
		self.assertIs(ImageCategory.Vector, ImageFormat.SVG.Category)
		self.assertIs(ImageFormat.SVG, ImageFormat.Parse("svg"))
		self.assertEqual("png", ImageFormat.PNG)

	@testcase("shields.io")
	def BadgeSource_ShieldsIO(self) -> None:
		"""
		shields.io serves SVG and PNG from two hosts; vector picks SVG, raster PNG.

		Checks the name, the hosts and the picks of 'SHIELDS_IO', and that every badge is drawn by it.
		"""
		self.assertEqual("shields.io", SHIELDS_IO.Name)
		self.assertEqual(
			{ImageFormat.SVG: "https://img.shields.io", ImageFormat.PNG: "https://raster.shields.io"},
			SHIELDS_IO.Hosts
		)
		self.assertEqual({ImageCategory.Vector: ImageFormat.SVG, ImageCategory.Raster: ImageFormat.PNG}, SHIELDS_IO.Picks)

		for identifier, shield in SHIELDS.items():
			with self.subTest(shield=identifier):
				self.assertIs(SHIELDS_IO, shield.Source)

	@testcase("Badge source parameter checks")
	def BadgeSource_Parameters(self) -> None:
		"""
		A badge source checks its name, hosts and picks; a pick is a format it serves, of the category it is picked for.

		Creates badge sources with a wrong value for each parameter and checks the ValueError or TypeError.
		"""
		hosts = {ImageFormat.SVG: "https://vector.example"}
		picks = {ImageCategory.Vector: ImageFormat.SVG}

		with self.subTest("name"), self.assertRaises(ValueError):
			BadgeSource(None, hosts, picks)

		with self.subTest("name"), self.assertRaises(TypeError):
			BadgeSource(1, hosts, picks)

		with self.subTest("hosts"), self.assertRaises(ValueError):
			BadgeSource("example", None, picks)

		with self.subTest("hosts"), self.assertRaises(TypeError):
			BadgeSource("example", [ImageFormat.SVG], picks)

		with self.subTest("hosts"), self.assertRaises(ValueError):
			BadgeSource("example", {}, {})

		with self.subTest("hosts"), self.assertRaises(TypeError):
			BadgeSource("example", {"svg": "https://vector.example"}, {})

		with self.subTest("hosts"), self.assertRaises(TypeError):
			BadgeSource("example", {ImageFormat.SVG: 1}, {})

		with self.subTest("picks"), self.assertRaises(ValueError):
			BadgeSource("example", hosts, None)

		with self.subTest("picks"), self.assertRaises(TypeError):
			BadgeSource("example", hosts, [ImageFormat.SVG])

		with self.subTest("picks"), self.assertRaises(TypeError):
			BadgeSource("example", hosts, {"vector": ImageFormat.SVG})

		with self.subTest("picks"), self.assertRaises(TypeError):
			BadgeSource("example", hosts, {ImageCategory.Vector: "svg"})

		with self.subTest("picks"), self.assertRaises(ValueError) as context:
			BadgeSource("example", hosts, {ImageCategory.Raster: ImageFormat.PNG})

		self.assertEqual("Value of parameter 'picks' for 'raster' is not in parameter 'hosts'.", str(context.exception))

		with self.subTest("picks"), self.assertRaises(ValueError) as context:
			BadgeSource("example", hosts, {ImageCategory.Raster: ImageFormat.SVG})

		self.assertEqual("Value of parameter 'picks' for 'raster' is not a raster format.", str(context.exception))

	@testcase("Image URL per format")
	def ImageURL(self) -> None:
		"""
		The image URL is the source's prefix of the format, followed by the badge's path.

		Formats a badge as SVG and as PNG, and checks the two hosts.
		"""
		shield = Shield("text", "badge/{PyPI}")

		self.assertEqual(
			"https://img.shields.io/badge/pyTooling",
			shield.ImageURL({"PyPI": "pyTooling"}, imageFormat=ImageFormat.SVG)
		)
		self.assertEqual(
			"https://raster.shields.io/badge/pyTooling",
			shield.ImageURL({"PyPI": "pyTooling"}, imageFormat=ImageFormat.PNG)
		)

	@testcase("Image URL per builder")
	def ImageURL_LaTeX(self) -> None:
		"""
		Without a format, the image URL is the source's vector format, or its raster format for LaTeX, as in version 1.0.

		Formats a badge without parameters, with 'latex' False and True, and with 'latex' True and an explicit format, and
		checks the hosts.
		"""
		shield = Shield("text", "badge/{PyPI}")

		self.assertEqual("https://img.shields.io/badge/pyTooling", shield.ImageURL({"PyPI": "pyTooling"}))
		self.assertEqual("https://img.shields.io/badge/pyTooling", shield.ImageURL({"PyPI": "pyTooling"}, False))
		self.assertEqual("https://raster.shields.io/badge/pyTooling", shield.ImageURL({"PyPI": "pyTooling"}, True))
		self.assertEqual(
			"https://img.shields.io/badge/pyTooling",
			shield.ImageURL({"PyPI": "pyTooling"}, True, imageFormat=ImageFormat.SVG)
		)

	@testcase("Image URL in a format not served")
	def ImageURL_Unserved(self) -> None:
		"""
		A format the badge's source doesn't serve is rejected, naming the formats it serves; parameters are checked.

		Formats a badge of the test double as PNG and for LaTeX, and with a string for each parameter, and checks the
		errors.
		"""
		shield = Shield("text", "badge", source=VECTOR_ONLY)

		with self.assertRaises(ValueError) as context:
			shield.ImageURL({}, imageFormat=ImageFormat.PNG)

		self.assertEqual("Parameter 'imageFormat' is 'png', which vector.example doesn't serve.", str(context.exception))
		self.assertEqual(["Served: svg."], context.exception.__notes__)

		with self.assertRaises(ValueError) as context:
			shield.ImageURL({}, True)

		self.assertEqual(
			"Parameter 'latex' asks for a raster format, which vector.example doesn't have.",
			str(context.exception)
		)
		self.assertEqual(["Served: svg."], context.exception.__notes__)

		with self.subTest("latex"), self.assertRaises(TypeError):
			shield.ImageURL({}, "latex")

		with self.subTest("imageFormat"), self.assertRaises(TypeError):
			shield.ImageURL({}, imageFormat="svg")

	@testcase("Shield source")
	def Shield_Source(self) -> None:
		"""
		A shield's source is shields.io, unless one is given; it is checked.

		Creates shields without and with a source, and with None and a string, and checks the source or the error.
		"""
		self.assertIs(SHIELDS_IO, Shield("text", "path").Source)
		self.assertIs(VECTOR_ONLY, Shield("text", "path", source=VECTOR_ONLY).Source)

		with self.subTest("None"), self.assertRaises(ValueError):
			Shield("text", "path", source=None)

		with self.subTest("str"), self.assertRaises(TypeError):
			Shield("text", "path", source="shields.io")

	@testcase("Format of each badge")
	def ImageFormats(self) -> None:
		"""
		A category picks the source's format of it, a file format is taken as named.

		Chooses the formats of two shields.io badges for each value but 'auto' and checks each badge's format.
		"""
		for shieldFormat, imageFormat in (
			(ShieldFormat.Raster, ImageFormat.PNG),
			(ShieldFormat.Vector, ImageFormat.SVG),
			(ShieldFormat.PNG,    ImageFormat.PNG),
			(ShieldFormat.SVG,    ImageFormat.SVG),
		):
			with self.subTest(shieldFormat=shieldFormat):
				self.assertEqual(
					{"github": imageFormat, "pypi-tag": imageFormat},
					Shields._ImageFormats([["github"], ["pypi-tag"]], shieldFormat)
				)

	@testcase("File format not served")
	def ImageFormats_Unserved(self) -> None:
		"""
		A file format the badge's source doesn't serve is reported, naming the badge and what the source serves.

		Chooses PNG for a badge of the test double and checks the SphinxExtensionError's message.
		"""
		with patch.dict(SHIELDS, {"vector-only": Shield("Vector only", "badge", source=VECTOR_ONLY)}):
			with self.assertRaises(SphinxExtensionError) as context:
				Shields._ImageFormats([["github", "vector-only"]], ShieldFormat.PNG)

		self.assertEqual(
			"Badge 'vector-only' isn't served as 'png': vector.example serves svg (vector).",
			str(context.exception)
		)

	@testcase("Category without a format")
	def ImageFormats_NoCategory(self) -> None:
		"""
		A category the badge's source has no format of is reported, naming the badge and what the source serves.

		Chooses the raster format for a badge of the test double and checks the SphinxExtensionError's message.
		"""
		with patch.dict(SHIELDS, {"vector-only": Shield("Vector only", "badge", source=VECTOR_ONLY)}):
			with self.assertRaises(SphinxExtensionError) as context:
				Shields._ImageFormats([["vector-only"]], ShieldFormat.Raster)

		self.assertEqual(
			"Badge 'vector-only' has no raster format: vector.example serves svg (vector).",
			str(context.exception)
		)


@testsuite("Shields in a document")
class ShieldDocument(Project):
	"""What the directive puts into a built page, per value of ':format:' and per builder."""

	_WITHOUT_CONVERTER = "def setup(app):\n\tapp.extensions.pop('sphinx.ext.imgconverter')\n"  #: Unloads the converter.
	_RSVG = (
		"def setup(app):\n"
		"\tapp.add_config_value('rsvg_converter_bin', 'rsvg-convert', 'env')\n"
		"\tapp.extensions['sphinxcontrib.rsvgconverter'] = app.extensions['sphinx.ext.imgconverter']\n"
	)  #: Registers 'sphinxcontrib.rsvgconverter' with its configuration value, as the package isn't a requirement.
	_UNCHECKED = (
		"def setup(app):\n"
		"\tapp.extensions['sphinxcontrib.inkscapeconverter'] = app.extensions['sphinx.ext.imgconverter']\n"
	)  #: Registers 'sphinxcontrib.inkscapeconverter' without its configuration value.
	_CAIROSVG = (
		"def setup(app):\n"
		"\tapp.extensions['sphinxcontrib.cairosvgconverter'] = app.extensions['sphinx.ext.imgconverter']\n"
	)  #: Registers 'sphinxcontrib.cairosvgconverter', which runs no program.

	@staticmethod
	def _document(shieldFormat: str = "", badges: str = "pypi-tag") -> str:
		"""
		Return a document with a 'shields' directive in its line 4.

		:param shieldFormat: Optional, the value of ':format:'; without a value, the option isn't written.
		:param badges:       Optional, the directive's content.
		:returns:            The document.
		"""
		option = "" if shieldFormat == "" else f"   :format: {shieldFormat}\n"

		return f"Index\n#####\n\n.. shields::\n   :pypi: pyTooling\n{option}\n   {badges}\n"

	def _latex(self, document: str, conf: str = "", found: Nullable[Iterable[str]] = None, **config: Any) -> None:
		"""
		Build a document with LaTeX, without downloading the badges, and with the programs on ``PATH`` given.

		:param document: The document.
		:param conf:     Optional, Python code appended to :file:`conf.py`.
		:param found:    Optional, the programs found on ``PATH``; without, none is.
		:param config:   Configuration values overriding the defaults.
		"""
		programs = set() if found is None else set(found)
		with (
			patch.object(ImageDownloader, "handle", lambda transform, node: None),
			patch("pyTooling.Sphinx.Shields.which", lambda program: f"/usr/bin/{program}" if program in programs else None)
		):
			self._build(document, "latex", conf=conf, **config)

	@testcase("Format auto")
	def Auto(self) -> None:
		"""
		Without the option, the badges are emitted twice: the SVG for HTML, the PNG for LaTeX.

		Builds the page in HTML and checks the two 'only' nodes with their URLs, and the HTML.
		"""
		app = self._build(self._document())

		self.assertEqual([], self._warningLines())
		doctree =   app.env.get_doctree("index")
		onlyNodes = list(doctree.findall(only))
		self.assertEqual(["html", "latex"], [node["expr"] for node in onlyNodes])
		self.assertEqual(
			["https://img.shields.io/pypi/v/", "https://raster.shields.io/pypi/v/"],
			[image["uri"].split("pyTooling?")[0] for node in onlyNodes for image in node.findall(nodes.image)]
		)
		html = self._html("index")
		self.assertIn('src="https://img.shields.io/pypi/v/pyTooling?', html)
		self.assertNotIn("raster.shields.io", html)

	@testcase("Format for every builder")
	def Formats(self) -> None:
		"""
		Any value but 'auto' emits the badges once, without an 'only' node, in the format it names.

		Builds the page in HTML for each value and checks the doctree and the image's URL in the HTML.
		"""
		for shieldFormat, host in (
			("raster", "raster.shields.io"),
			("vector", "img.shields.io"),
			("png",    "raster.shields.io"),
			("svg",    "img.shields.io"),
		):
			with self.subTest(shieldFormat=shieldFormat):
				app = self._build(self._document(shieldFormat))

				self.assertEqual([], self._warningLines())
				doctree = app.env.get_doctree("index")
				self.assertEqual([], list(doctree.findall(only)))
				self.assertEqual(1, len(list(doctree.findall(nodes.line_block))))
				self.assertIn(f'src="https://{host}/pypi/v/pyTooling?', self._html("index"))

	@testcase("Line break")
	def LineBreak(self) -> None:
		"""
		LaTeX may break a row between two badges.

		Builds a row of three badges and a row of one with LaTeX, HTML and text, and counts the breaks.
		"""
		document = self._document("raster", "pypi-tag, pypi-status, pypi-python\n   pypi-tag")
		self._latex(document)

		self.assertEqual([], self._warningLines())
		latex = next((self._path / "build" / "latex").glob("*.tex")).read_text(encoding="utf-8")
		self.assertEqual(2, latex.count(r"\hfil\penalty0\hfilneg{}"))

		self._build(document)
		self.assertNotIn("hfil", self._html("index"))

		self._build(document, "text")
		self.assertNotIn("hfil", (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8"))

	@testcase("Other builders")
	def TextBuilder(self) -> None:
		"""
		A builder other than HTML and LaTeX gets the badges only with a format other than 'auto'.

		Builds the page with the text builder with 'auto' and with 'png', and checks for the image's alternative text.
		"""
		self._build(self._document(), "text")

		self.assertNotIn("[image: PyPI - Tag]", (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8"))

		self._build(self._document("png"), "text")

		self.assertIn("[image: PyPI - Tag]", (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8"))

	@testcase("Invalid format")
	def Invalid(self) -> None:
		"""
		A value that isn't a format is an error on the page, naming the values.

		Builds the page with 'gif' and checks the error.
		"""
		self._build(self._document("gif"))

		warnings = "\n".join(self._warningLines())
		self.assertIn("src/index.rst:4: ERROR: Error in \"shields\" directive:", warnings)
		self.assertIn("'gif' is not a valid DrawingFormat.", warnings)
		self.assertNotIn("shields.io", self._html("index"))

	@testcase("File format not served")
	def Unserved(self) -> None:
		"""
		A format the badge's source doesn't serve is an error on the page, and no badge is drawn.

		Builds a page naming a badge of the test double with 'png' and checks the error.
		"""
		with patch.dict(SHIELDS, {"vector-only": Shield("Vector only", "badge", source=VECTOR_ONLY)}):
			self._build(self._document("png", "pypi-tag, vector-only"))

		self.assertEqual(
			[
				"src/index.rst:4: ERROR: shields: Badge 'vector-only' isn't served as 'png': vector.example serves svg "
				"(vector). [docutils]"
			],
			self._warningLines()
		)
		self.assertNotIn("shields.io", self._html("index"))

	@testcase("Vector format in LaTeX with the converter program")
	def LaTeX_Program(self) -> None:
		"""
		LaTeX includes an SVG badge through 'sphinx.ext.imgconverter', which pyTooling.Sphinx loads, if its program is
		found: no warning.

		Builds the page with 'svg' and 'vector' in LaTeX with ImageMagick found, and checks there is no warning.
		"""
		for shieldFormat in ("svg", "vector"):
			with self.subTest(shieldFormat=shieldFormat):
				self._latex(self._document(shieldFormat), found=[IMAGEMAGICK])

				self.assertEqual([], self._warningLines())

	@testcase("Vector format in LaTeX without the converter program")
	def LaTeX_NoProgram(self) -> None:
		"""
		Without the converter program, an SVG badge in LaTeX is warned about at the directive, naming the program and its
		configuration value.

		Builds the page with 'svg' and 'vector' in LaTeX without ImageMagick and checks the warning.
		"""
		for shieldFormat in ("svg", "vector"):
			with self.subTest(shieldFormat=shieldFormat):
				self._latex(self._document(shieldFormat))

				self.assertEqual(
					[
						"src/index.rst:4: WARNING: shields: LaTeX needs a converter for badges in format svg, but no converter "
						f"program is found on PATH: '{IMAGEMAGICK}' (configuration value 'image_converter'). [pyTooling.shields]"
					],
					self._warningLines()
				)

	@testcase("Configured converter program")
	def LaTeX_ConfiguredProgram(self) -> None:
		"""
		The program checked is the one configuration value 'image_converter' names.

		Builds the page with 'svg' in LaTeX with 'image_converter' set, once with that program found and once without,
		and checks the warning names it.
		"""
		self._latex(self._document("svg"), found=["my-convert"], image_converter="my-convert")

		self.assertEqual([], self._warningLines())

		self._latex(self._document("svg"), found=[IMAGEMAGICK], image_converter="my-convert")

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: shields: LaTeX needs a converter for badges in format svg, but no converter "
				"program is found on PATH: 'my-convert' (configuration value 'image_converter'). [pyTooling.shields]"
			],
			self._warningLines()
		)

	@testcase("Converter program of 'sphinxcontrib.rsvgconverter'")
	def LaTeX_RSVG(self) -> None:
		"""
		With 'sphinxcontrib.rsvgconverter' loaded, its program converts too: one program found is enough, and the
		warning names both.

		Builds the page with 'svg' in LaTeX with the extension registered, with 'rsvg-convert' found and with no program
		found, and checks the warnings.
		"""
		self._latex(self._document("svg"), self._RSVG, found=["rsvg-convert"])

		self.assertEqual([], self._warningLines())

		self._latex(self._document("svg"), self._RSVG)

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: shields: LaTeX needs a converter for badges in format svg, but no converter "
				f"program is found on PATH: '{IMAGEMAGICK}' (configuration value 'image_converter'), 'rsvg-convert' "
				"(configuration value 'rsvg_converter_bin'). [pyTooling.shields]"
			],
			self._warningLines()
		)

	@testcase("Converter extension without its configuration value")
	def LaTeX_Unchecked(self) -> None:
		"""
		A converter extension whose configuration value isn't registered can't be checked and counts as found.

		Builds the page with 'svg' in LaTeX with 'sphinxcontrib.inkscapeconverter' registered without its configuration
		value and no program found, and checks there is no warning.
		"""
		self._latex(self._document("svg"), self._UNCHECKED)

		self.assertEqual([], self._warningLines())

	@testcase("Converter extension without a program")
	def LaTeX_Library(self) -> None:
		"""
		'sphinxcontrib.cairosvgconverter' converts with a Python library, so it needs no program: no warning.

		Builds the page with 'svg' in LaTeX with the extension registered and no program found, and checks there is no
		warning.
		"""
		self._latex(self._document("svg"), self._CAIROSVG)

		self.assertEqual([], self._warningLines())

	@testcase("Vector format in LaTeX without a converter extension")
	def LaTeX_NoConverter(self) -> None:
		"""
		Without a converter extension, an SVG badge in LaTeX is warned about at the directive, naming the extensions.

		Builds the page with 'svg' in LaTeX without 'sphinx.ext.imgconverter' and checks the warning.
		"""
		self._latex(self._document("svg"), self._WITHOUT_CONVERTER)

		self.assertEqual(
			[
				"src/index.rst:4: WARNING: shields: LaTeX needs a converter for badges in format svg, but no converter "
				"extension is loaded: sphinx.ext.imgconverter, sphinxcontrib.rsvgconverter, "
				"sphinxcontrib.inkscapeconverter, sphinxcontrib.cairosvgconverter. [pyTooling.shields]"
			],
			self._warningLines()
		)

	@testcase("Raster format in LaTeX without the converter program")
	def LaTeX_NoProgram_Raster(self) -> None:
		"""
		A raster badge needs no converter, in LaTeX, and no build but LaTeX needs one: no warning.

		Builds the page without a converter program with 'auto' and 'png' in LaTeX, and with 'svg' in HTML, and checks
		there is no warning.
		"""
		for shieldFormat in ("", "png"):
			with self.subTest(shieldFormat=shieldFormat):
				self._latex(self._document(shieldFormat))

				self.assertEqual([], self._warningLines())

		with self.subTest(shieldFormat="svg", builder="html"):
			with patch("pyTooling.Sphinx.Shields.which", lambda program: None):
				self._build(self._document("svg"))

			self.assertEqual([], self._warningLines())
