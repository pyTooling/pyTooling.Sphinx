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
A Sphinx directive drawing a part of a class hierarchy as a tree: the path from a root class down to a class, and the
classes derived from it.

A hand-written tree of classes goes stale with every new class. The ``class-tree`` directive reads the hierarchy from
the classes themselves and draws it as the :mod:`tree <pyTooling.Sphinx.Tree>` directive does, so the ``tree``
options apply too:

.. code-block:: ReST

   .. class-tree:: pyTooling.Cartesian2D.Segment2D
      :ancestors:   pyTooling.Cartesian2D.Base2D
      :descendants: 2
      :mixins:

**The path** follows each class' primary base-class - its first base-class other than :class:`object` and
:class:`~typing.Generic` - up to the root, or up to the class named by ``:ancestors:``. **The derived classes** are
those, whose primary base-class is the class above them, in the order they are defined. They are searched in the
modules named by ``:modules:``, which the directive imports - by default the module of the class and of each further
root -, so the tree doesn't depend on what else is imported.

A class appears once, below its primary base-class. Its other base-classes, mixin-classes for example, are named in the
description column, if ``:mixins:`` is given.

.. seealso::

   :ref:`DIR/ClassTree`
      |rarr| The directive's options, with rendered examples.
   :ref:`DIR/Tree`
      |rarr| The directive drawing the tree, whose options apply too.
"""
from importlib             import import_module
from types                 import ModuleType
from typing                import Any, Generic, Iterable, Optional as Nullable

from docutils              import nodes
from docutils.parsers.rst  import directives
from docutils.statemachine import StringList

from pyTooling.Decorators  import export
from pyTooling.Sphinx      import SphinxExtensionError, strip
from pyTooling.Sphinx.Tree import Tree


__all__ = ["IGNORED_BASES", "NO_ANCESTORS"]

IGNORED_BASES = (object, Generic)
"""Base-classes a class tree doesn't show: :class:`object` and :class:`~typing.Generic`."""

NO_ANCESTORS = "none"
"""The value of option ``:ancestors:``, which draws the class without the path to it."""


@export
def dottedNames(option: Nullable[str]) -> list[str]:
	"""
	Option converter reading dotted names of modules or classes.

	The names are separated by commas or whitespace, so they may be written one per line.

	:param option: The option's value as it was written; ``None`` if the option has no value.
	:returns:      The names in the order written.
	"""
	if option is None:
		return []

	return option.replace(",", " ").split()


@export
class ClassTree(Tree):
	"""
	The ``class-tree`` directive: the path from a root class down to a class, and the classes derived from it.

	:meth:`_Import` resolves the dotted names, :meth:`_Lines` writes the hierarchy as the content of a ``tree``, and
	:meth:`Tree.run <pyTooling.Sphinx.Tree.Tree.run>` draws it.
	"""

	directiveName: str = "class-tree"  #: Name the directive is invoked by.

	has_content =               False  #: A boolean; ``True`` if content is allowed.
	required_arguments =        1      #: Number of required directive arguments: the dotted name of the class.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	#: Mapping of option names to validator functions: the ``tree`` directive's and the class tree's own.
	option_spec: dict[str, Any] = Tree.option_spec.copy()  # type: ignore[misc]
	option_spec.update({
		"ancestors":   strip,
		"descendants": directives.nonnegative_int,
		"modules":     dottedNames,
		"exclude":     dottedNames,
		"roots":       dottedNames,
		"mixins":      directives.flag,
	})

	def run(self) -> list[nodes.Node]:
		"""
		Read the hierarchy from the classes and draw it as a tree.

		The modules of the drawn classes are dependencies of the document, so a changed class rebuilds it.

		:returns: The tree with its legend, as the ``tree`` directive draws it, or the message of whatever a name got wrong.
		"""
		try:
			cls =      self._Import(self.arguments[0])
			roots =    [self._ImportRoot(entry) for entry in self.options.get("roots", [])]
			excluded = {self._Import(name) for name in self.options.get("exclude", [])}
			ancestor = self.options.get("ancestors", "")
			if ancestor == "":
				stop = None
			elif ancestor == NO_ANCESTORS:
				stop = cls
			else:
				stop = self._Import(ancestor)

			moduleNames = self.options.get("modules", [cls.__module__, *(root.__module__ for root, _ in roots)])
			modules =     [self._ImportModule(name) for name in moduleNames]
			lines =       self._Lines(
				cls, stop, roots, self.options.get("descendants", None), {module.__name__ for module in modules}, excluded,
				"mixins" in self.options
			)
		except SphinxExtensionError as ex:
			return [self.state.document.reporter.error(f"{self.directiveName}: {ex}", line=self.lineno)]

		for module in modules:
			if (file := getattr(module, "__file__", None)) is not None:
				self.env.note_dependency(file)

		self.content =        StringList(lines, self.state.document.current_source)
		self.content_offset = self.lineno - 1

		return super().run()

	@staticmethod
	def _Import(dottedName: str) -> type:
		"""
		Import the module of a dotted name and return the class it names.

		The longest prefix of the name, which is a module, is imported; the rest are attributes - a class, or a class
		nested in a class. So ``pyTooling.Tree.Node`` imports ``pyTooling.Tree``.

		:param dottedName:            The dotted name of the class.
		:returns:                     The class.
		:raises SphinxExtensionError: If no prefix of the name is a module.
		:raises SphinxExtensionError: If a module fails to import.
		:raises SphinxExtensionError: If the name doesn't name a class.
		"""
		parts = dottedName.split(".")
		for split in range(len(parts) - 1, 0, -1):
			moduleName = ".".join(parts[:split])
			try:
				item = import_module(moduleName)
			except ModuleNotFoundError as ex:
				if ex.name is not None and moduleName.startswith(ex.name):
					continue

				raise SphinxExtensionError(f"Module '{moduleName}' fails to import: {ex}") from ex
			except ImportError as ex:
				raise SphinxExtensionError(f"Module '{moduleName}' fails to import: {ex}") from ex

			for attribute in parts[split:]:
				if (item := getattr(item, attribute, None)) is None:
					break

			if isinstance(item, type):
				return item

			raise SphinxExtensionError(f"'{dottedName}' is not a class.")

		raise SphinxExtensionError(f"'{dottedName}' names no module, which can be imported.")

	@classmethod
	def _ImportRoot(cls, entry: str) -> tuple[type, Nullable[int]]:
		"""
		Import a further root, written as its dotted name, optionally followed by ``:`` and how many levels of derived
		classes are drawn below it.

		``pyTooling.Cartesian2D.Line2D:0`` is a root without derived classes.

		:param entry:                 The root as written.
		:returns:                     The class and its depth; ``None``, if the entry has none.
		:raises SphinxExtensionError: If the depth isn't a non-negative number.
		:raises SphinxExtensionError: If the name doesn't name a class.
		"""
		dottedName, separator, depth = entry.partition(":")
		if separator == "":
			return cls._Import(dottedName), None
		elif not depth.isdigit():
			raise SphinxExtensionError(f"Root '{entry}' has a depth, which isn't a non-negative number.")

		return cls._Import(dottedName), int(depth)

	@staticmethod
	def _ImportModule(moduleName: str) -> ModuleType:
		"""
		Import a module, whose classes the tree shows as derived classes.

		:param moduleName:            The dotted name of the module.
		:returns:                     The module.
		:raises SphinxExtensionError: If the module fails to import.
		"""
		try:
			return import_module(moduleName)
		except ImportError as ex:
			raise SphinxExtensionError(f"Module '{moduleName}' fails to import: {ex}") from ex

	@staticmethod
	def _BaseClasses(item: type) -> list[type]:
		"""
		Return a class' base-classes, which a tree shows: all but :data:`IGNORED_BASES`, in the order declared.

		The first is the class' primary base-class, the others are named in the description column.

		:param item: The class.
		:returns:    The base-classes; empty for a root class.
		"""
		return [base for base in item.__bases__ if base not in IGNORED_BASES]

	@staticmethod
	def _Name(item: type) -> str:
		"""
		Return the dotted name a class is linked with: module and qualified name, a built-in class by its name only.

		:param item: The class.
		:returns:    The dotted name.
		"""
		if item.__module__ == "builtins":
			return item.__qualname__

		return f"{item.__module__}.{item.__qualname__}"

	@classmethod
	def _Lines(
		cls,
		target: type,
		stop: Nullable[type],
		roots: Iterable[tuple[type, Nullable[int]]],
		depth: Nullable[int],
		moduleNames: set[str],
		excluded: set[type],
		mixins: bool
	) -> list[str]:
		"""
		Write the hierarchy as the content of a ``tree``: an entry per class, linked with role ``:class:``.

		The first tree is the path to the class and the classes derived from it; each further root is a tree of its own,
		with its derived classes.

		:param target:                The class the tree is about.
		:param stop:                  The class the path starts at; ``None`` starts at the root, the class itself draws
		                              no path.
		:param roots:                 Further classes drawn as roots of their own, each with its depth; ``None`` takes
		                              ``depth``.
		:param depth:                 How many levels of derived classes are drawn; ``None`` draws all.
		:param moduleNames:           The modules, whose classes are drawn as derived classes.
		:param excluded:              Classes left out as derived classes, with the classes derived from them.
		:param mixins:                Whether the base-classes after the primary one are named in the description.
		:returns:                     The lines of the content.
		:raises SphinxExtensionError: If ``stop`` isn't on the path of primary base-classes of the class.
		"""
		def entry(item: type, level: int) -> str:
			"""
			Nested function writing a class' entry: its role, indented by its level, and the other base-classes.

			:param item:  The class.
			:param level: Its level in the tree.
			:returns:     The entry's line.
			"""
			line = f"{'  ' * level}- :class:`~{cls._Name(item)}`"
			if mixins and len(others := cls._BaseClasses(item)[1:]) > 0:
				names = ", ".join(f":class:`~{cls._Name(other)}`" for other in others)
				line =  f"{line} | + {names}"

			return line

		def descendants(item: type, level: int, remaining: Nullable[int]) -> None:
			"""
			Nested function for recursion: append the entries of the classes derived from a class.

			:param item:      The class.
			:param level:     The level of its derived classes.
			:param remaining: How many levels are left to draw; ``None`` draws all.
			"""
			if remaining == 0:
				return

			for subclass in type.__subclasses__(item):
				bases = cls._BaseClasses(subclass)
				if subclass.__module__ not in moduleNames or subclass in excluded or len(bases) == 0 or bases[0] is not item:
					continue

				lines.append(entry(subclass, level))
				descendants(subclass, level + 1, None if remaining is None else remaining - 1)

		path = [target]
		while path[0] is not stop:
			if len(bases := cls._BaseClasses(path[0])) == 0:
				if stop is not None:
					raise SphinxExtensionError(
						f"'{cls._Name(stop)}' is not on the path of primary base-classes of '{cls._Name(target)}'."
					)
				break

			path.insert(0, bases[0])

		lines: list[str] = []
		for level, item in enumerate(path):
			lines.append(entry(item, level))

		descendants(target, len(path), depth)

		for root, rootDepth in roots:
			lines.append(entry(root, 0))
			descendants(root, 1, depth if rootDepth is None else rootDepth)

		return lines
