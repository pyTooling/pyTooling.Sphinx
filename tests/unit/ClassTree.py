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
Unit tests for :mod:`pyTooling.Sphinx.ClassTree`: the path to a class and its derived classes, the option converter,
resolving dotted names, and the directive in a built page.
"""
from typing                     import Generic, TypeVar

from pyTooling.Sphinx           import SphinxExtensionError
from pyTooling.Sphinx.ClassTree import ClassTree, dottedNames
from pyTooling.Testing          import Testcase, testsuite, testcase

from tests.unit.Extension       import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


T = TypeVar("T")
"""A type variable for :class:`GenericChild`."""

MODULE = __name__
"""The module the test classes are defined in."""


class Root:
	"""Root of the test hierarchy."""


class Mixin:
	"""A second base-class of :class:`GrandChild`."""


class Child(Root):
	"""Derived from :class:`Root`."""

	class Nested:
		"""A class nested in a class."""


class GrandChild(Child, Mixin):
	"""Derived from :class:`Child` and :class:`Mixin`."""


class GreatGrandChild(GrandChild):
	"""Derived from :class:`GrandChild`."""


class GenericChild(Root, Generic[T]):
	"""Derived from :class:`Root` and :class:`~typing.Generic`."""


def role(cls: type) -> str:
	"""
	Return the role a class tree links a class with.

	:param cls: The class.
	:returns:   Role ``:class:`` with the class' dotted name.
	"""
	return f":class:`~{cls.__module__}.{cls.__qualname__}`"


@testsuite("Class tree lines")
class Lines(Testcase):
	"""The content a class tree writes for the ``tree`` directive."""

	@testcase("Path to the root")
	def Path(self) -> None:
		"""Without a stop, the path starts at the root; the derived classes follow below the class."""
		lines = ClassTree._Lines(GrandChild, None, [], None, {MODULE}, set(), False)

		self.assertListEqual(
			[f"- {role(Root)}", f"  - {role(Child)}", f"    - {role(GrandChild)}", f"      - {role(GreatGrandChild)}"],
			lines
		)

	@testcase("No path")
	def NoAncestors(self) -> None:
		"""The class itself as stop draws no path."""
		lines = ClassTree._Lines(GrandChild, GrandChild, [], None, {MODULE}, set(), False)

		self.assertListEqual([f"- {role(GrandChild)}", f"  - {role(GreatGrandChild)}"], lines)

	@testcase("Path from an ancestor")
	def Stop(self) -> None:
		"""The path starts at the stop."""
		lines = ClassTree._Lines(GrandChild, Child, [], 0, {MODULE}, set(), False)

		self.assertListEqual([f"- {role(Child)}", f"  - {role(GrandChild)}"], lines)

	@testcase("Stop not on the path")
	def Stop_NotOnPath(self) -> None:
		"""A stop, which isn't on the path of primary base-classes, is an error - also a second base-class."""
		with self.assertRaises(SphinxExtensionError) as context:
			ClassTree._Lines(GrandChild, Mixin, [], None, {MODULE}, set(), False)

		self.assertEqual(
			f"'{MODULE}.Mixin' is not on the path of primary base-classes of '{MODULE}.GrandChild'.", str(context.exception)
		)

	@testcase("Derived classes")
	def Descendants(self) -> None:
		"""The derived classes in the order defined; Generic isn't a base-class shown."""
		lines = ClassTree._Lines(Root, None, [], None, {MODULE}, set(), False)

		self.assertListEqual(
			[
				f"- {role(Root)}",
				f"  - {role(Child)}",
				f"    - {role(GrandChild)}",
				f"      - {role(GreatGrandChild)}",
				f"  - {role(GenericChild)}"
			],
			lines
		)

	@testcase("Depth")
	def Depth(self) -> None:
		"""A depth limits the levels of derived classes."""
		lines = ClassTree._Lines(Root, None, [], 1, {MODULE}, set(), False)

		self.assertListEqual([f"- {role(Root)}", f"  - {role(Child)}", f"  - {role(GenericChild)}"], lines)

	@testcase("Excluded classes")
	def Exclude(self) -> None:
		"""An excluded class is left out with the classes derived from it."""
		lines = ClassTree._Lines(Root, None, [], None, {MODULE}, {Child}, False)

		self.assertListEqual([f"- {role(Root)}", f"  - {role(GenericChild)}"], lines)

	@testcase("Scope")
	def Modules(self) -> None:
		"""Derived classes of other modules aren't drawn."""
		lines = ClassTree._Lines(Root, None, [], None, {"other"}, set(), False)

		self.assertListEqual([f"- {role(Root)}"], lines)

	@testcase("Mixins")
	def Mixins(self) -> None:
		"""The base-classes after the primary one become the description."""
		lines = ClassTree._Lines(GrandChild, GrandChild, [], 0, {MODULE}, set(), True)

		self.assertListEqual([f"- {role(GrandChild)} | + {role(Mixin)}"], lines)

	@testcase("Meta-class")
	def MetaClass(self) -> None:
		"""A meta-class is drawn with the meta-classes derived from it."""
		class Meta(type):
			"""A meta-class."""

		class DerivedMeta(Meta):
			"""A derived meta-class."""

		lines = ClassTree._Lines(Meta, Meta, [], None, {MODULE}, set(), False)

		self.assertListEqual([f"- {role(Meta)}", f"  - {role(DerivedMeta)}"], lines)

	@testcase("Further roots")
	def Roots(self) -> None:
		"""A further root is a tree of its own, with its derived classes."""
		lines = ClassTree._Lines(Child, Child, [(Mixin, None)], 1, {MODULE}, set(), False)

		self.assertListEqual([f"- {role(Child)}", f"  - {role(GrandChild)}", f"- {role(Mixin)}"], lines)

	@testcase("Depth of a further root")
	def Roots_Depth(self) -> None:
		"""A further root's own depth replaces the one of the tree."""
		lines = ClassTree._Lines(GrandChild, GrandChild, [(Root, 0), (Child, 1)], None, {MODULE}, set(), False)

		self.assertListEqual(
			[
				f"- {role(GrandChild)}",
				f"  - {role(GreatGrandChild)}",
				f"- {role(Root)}",
				f"- {role(Child)}",
				f"  - {role(GrandChild)}"
			],
			lines
		)


@testsuite("Class tree names")
class Names(Testcase):
	"""The option converter and resolving dotted names."""

	@testcase("Built-in class")
	def Name_Builtin(self) -> None:
		"""A built-in class is linked by its name, as Python's inventory has it."""
		self.assertEqual("BaseException", ClassTree._Name(BaseException))
		self.assertEqual(f"{MODULE}.Child.Nested", ClassTree._Name(Child.Nested))

	@testcase("Dotted names")
	def DottedNames(self) -> None:
		"""Names are separated by commas or whitespace, e.g. one per line."""
		self.assertListEqual(["a.b", "c.d", "e.f"], dottedNames("a.b, c.d\n  e.f"))
		self.assertListEqual([], dottedNames(None))

	@testcase("A class")
	def Import(self) -> None:
		self.assertIs(Child, ClassTree._Import(f"{MODULE}.Child"))

	@testcase("A nested class")
	def Import_Nested(self) -> None:
		self.assertIs(Child.Nested, ClassTree._Import(f"{MODULE}.Child.Nested"))

	@testcase("Not a class")
	def Import_NotAClass(self) -> None:
		with self.assertRaises(SphinxExtensionError) as context:
			ClassTree._Import(f"{MODULE}.MODULE")

		self.assertEqual(f"'{MODULE}.MODULE' is not a class.", str(context.exception))

	@testcase("A further root")
	def ImportRoot(self) -> None:
		"""A further root is a dotted name, optionally with a depth after a colon."""
		self.assertTupleEqual((Child, None), ClassTree._ImportRoot(f"{MODULE}.Child"))
		self.assertTupleEqual((Child, 2), ClassTree._ImportRoot(f"{MODULE}.Child:2"))

	@testcase("A further root with a wrong depth")
	def ImportRoot_Depth(self) -> None:
		with self.assertRaises(SphinxExtensionError) as context:
			ClassTree._ImportRoot(f"{MODULE}.Child:-1")

		self.assertEqual(
			f"Root '{MODULE}.Child:-1' has a depth, which isn't a non-negative number.", str(context.exception)
		)

	@testcase("No module")
	def Import_NoModule(self) -> None:
		with self.assertRaises(SphinxExtensionError) as context:
			ClassTree._Import("notAModule.Class")

		self.assertEqual("'notAModule.Class' names no module, which can be imported.", str(context.exception))


@testsuite("Class trees in a document")
class ClassTreeRendering(Project):
	"""What the 'class-tree' directive puts into a built page."""

	@testcase("HTML")
	def HTML(self) -> None:
		"""The path from the stop, the class and the class derived from it in another module, as a tree."""
		self._build(
			"Index\n#####\n\n"
			".. class-tree:: pyTooling.Sphinx.Tree.Tree\n"
			"   :ancestors: pyTooling.Sphinx.BaseDirective\n"
			"   :modules:   pyTooling.Sphinx.Tree pyTooling.Sphinx.ClassTree\n"
		)

		self.assertEqual([], self._warningLines())
		html = self._html("index")
		self.assertIn("pytooling-tree", html)
		for name in ("BaseDirective", "Tree", "ClassTree"):
			self.assertIn(f">{name}<", html)

	@testcase("Unknown class")
	def UnknownClass(self) -> None:
		"""A name, which isn't a class, is reported as an error at the directive."""
		self._build("Index\n#####\n\n.. class-tree:: notAModule.Class\n")

		self.assertEqual(
			["src/index.rst:4: ERROR: class-tree: 'notAModule.Class' names no module, which can be imported. [docutils]"],
			self._warningLines()
		)
