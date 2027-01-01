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
# Copyright 2026-2027 Patrick Lehmann - Boetzingen, Germany                                                            #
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
The hierarchy of Python classes: classes, their base-classes, and the classes derived from them.

:class:`HierarchyReader` reads it from imported classes into :class:`HierarchyClass` objects, which
:mod:`pyTooling.Sphinx.InheritanceDrawing` draws.

.. code-block:: python

   reader =  HierarchyReader()
   classes = reader.Read(reader.Find("pyTooling.Table.Row"))
   print([hierarchyClass.Name for hierarchyClass in classes])  # [..., 'Row']

**The classes are imported.** So a base-class is found, however it's named in the source, also in a compiled module or
in Python's standard library, and the classes derived from a class are known.

.. seealso::

   :mod:`pyTooling.Sphinx.ClassModel`
      |rarr| The model of a class with its members, which is read from the source.
   :mod:`pyTooling.Sphinx.ClassTree`
      |rarr| The directive drawing a hierarchy as a tree.
"""
from __future__                  import annotations

from builtins                    import Warning as PythonWarning
from enum                        import Enum, IntEnum
from importlib                   import import_module
from inspect                     import isabstract
from pathlib                     import Path
from re                          import sub as re_sub
from sys                         import modules, stdlib_module_names
from types                       import ModuleType
from typing                      import Generator, Iterable, Mapping, Optional as Nullable

from pyTooling.Common            import StringEnum, getFullyQualifiedName
from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType
from pyTooling.Sphinx            import SphinxExtensionError
from pyTooling.Sphinx.ClassModel import ClassInterface, ClassKind
from pyTooling.Sphinx.ClassTree  import IGNORED_BASES, ClassTree


@export
class ClassOrigin(IntEnum):
	"""How far away from the classes a hierarchy was asked for a class is defined, the closest origin first."""

	OwnPackage =      0  #: The package of a class asked for: same top-level name, imported from the same directory.
	PackageGroup =    1  #: Another package with the same top-level name as a class asked for.
	ForeignPackage =  2  #: Any other package, which isn't part of Python's standard library.
	StandardLibrary = 3  #: Python's standard library with its built-in classes.


@export
class OwnClasses(StringEnum):
	"""
	Up to which :class:`ClassOrigin` a class is drawn like one of the own package, as option ``:own-classes:`` states it.
	"""

	Package =      "package"        #: The own package only.
	PackageGroup = "package-group"  #: All packages with the same top-level name, too.
	Packages =     "packages"       #: All packages except Python's standard library.
	All =          "all"            #: Each class.

	DEFAULT =      Package          #: An option without a value distinguishes each origin.

	def Includes(self, origin: ClassOrigin) -> bool:
		"""
		Return whether a class of an origin is an own class.

		:param origin:      The origin of the class.
		:returns:           ``True``, if the class is drawn like one of the own package.
		:raises ValueError: If parameter 'origin' is None.
		:raises TypeError:  If parameter 'origin' is not of type :class:`ClassOrigin`.
		"""
		if origin is None:
			raise ValueError("Parameter 'origin' is None.")
		elif not isinstance(origin, ClassOrigin):
			ex = TypeError("Parameter 'origin' is not of type 'ClassOrigin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(origin)}'.")
			raise ex

		# both enumerations have the same order
		return origin <= tuple(OwnClasses).index(self)


@export
class HierarchyClass(ClassInterface):
	"""
	A class in a hierarchy: a class without its members, which knows its base-classes.

	The base-classes are the ones the hierarchy shows. If one isn't shown, its base-classes take its place.
	"""

	_dottedName:  str                   #: Name of the class with its module.
	_baseClasses: list[HierarchyClass]  #: The base-classes, in the order of the source.
	_summary:     str                   #: First sentence or line of the doc-string, or an empty string.
	_isNamed:     bool                  #: ``True``, if the hierarchy was asked for this class.
	_origin:      ClassOrigin           #: How far away the class is defined.

	def __init__(
		self,
		dottedName:  str,
		kind:        ClassKind = ClassKind.Class,
		baseClasses: Nullable[Iterable[HierarchyClass]] = None,
		isAbstract:  bool = False,
		summary:     str = "",
		isNamed:     bool = False,
		origin:      ClassOrigin = ClassOrigin.OwnPackage
	) -> None:
		"""
		Initializes a class of a hierarchy.

		:param dottedName:  Name of the class with its module.
		:param kind:        Optional, what the class is. Default: ``ClassKind.Class``.
		:param baseClasses: Optional, the base-classes, in the order of the source. Default: ``None``, no base-class.
		:param isAbstract:  Optional, ``True``, if the class can't be instantiated. Default: ``False``.
		:param summary:     Optional, a line describing the class. Default: ``""``, no description.
		:param isNamed:     Optional, ``True``, if the hierarchy was asked for this class. Default: ``False``.
		:param origin:      Optional, how far away the class is defined. Default: ``ClassOrigin.OwnPackage``.
		:raises ValueError: If parameter 'dottedName' is None.
		:raises TypeError:  If parameter 'dottedName' is not of type :class:`str`.
		:raises ValueError: If parameter 'dottedName' is empty or ends with a dot.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`~pyTooling.Sphinx.ClassModel.ClassKind`.
		:raises TypeError:  If parameter 'baseClasses' is not iterable.
		:raises TypeError:  If an element of parameter 'baseClasses' is not of type :class:`HierarchyClass`.
		:raises ValueError: If parameter 'isAbstract' is None.
		:raises TypeError:  If parameter 'isAbstract' is not of type :class:`bool`.
		:raises ValueError: If parameter 'summary' is None.
		:raises TypeError:  If parameter 'summary' is not of type :class:`str`.
		:raises ValueError: If parameter 'isNamed' is None.
		:raises TypeError:  If parameter 'isNamed' is not of type :class:`bool`.
		:raises ValueError: If parameter 'origin' is None.
		:raises TypeError:  If parameter 'origin' is not of type :class:`ClassOrigin`.
		"""
		if dottedName is None:
			raise ValueError("Parameter 'dottedName' is None.")
		elif not isinstance(dottedName, str):
			ex = TypeError("Parameter 'dottedName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dottedName)}'.")
			raise ex
		elif (name := dottedName.rpartition(".")[2]) == "":
			ex = ValueError("Parameter 'dottedName' is empty or ends with a dot.")
			ex.add_note(f"Got value '{dottedName}'.")
			raise ex

		baseClassList: list[HierarchyClass] = []
		if baseClasses is not None:
			if not isinstance(baseClasses, Iterable):
				ex = TypeError("Parameter 'baseClasses' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(baseClasses)}'.")
				raise ex

			for baseClass in baseClasses:
				if not isinstance(baseClass, HierarchyClass):
					ex = TypeError("An element of parameter 'baseClasses' is not of type 'HierarchyClass'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(baseClass)}'.")
					raise ex

				baseClassList.append(baseClass)

		super().__init__(name, kind, [baseClass.Name for baseClass in baseClassList], isAbstract)

		if summary is None:
			raise ValueError("Parameter 'summary' is None.")
		elif not isinstance(summary, str):
			ex = TypeError("Parameter 'summary' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(summary)}'.")
			raise ex

		if isNamed is None:
			raise ValueError("Parameter 'isNamed' is None.")
		elif not isinstance(isNamed, bool):
			ex = TypeError("Parameter 'isNamed' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isNamed)}'.")
			raise ex

		if origin is None:
			raise ValueError("Parameter 'origin' is None.")
		elif not isinstance(origin, ClassOrigin):
			ex = TypeError("Parameter 'origin' is not of type 'ClassOrigin'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(origin)}'.")
			raise ex

		self._dottedName =  dottedName
		self._baseClasses = baseClassList
		self._summary =     summary
		self._isNamed =     isNamed
		self._origin =      origin

	@readonly
	def DottedName(self) -> str:
		"""
		Read-only property to access the name of the class with its module (:attr:`_dottedName`).

		:returns: The name.
		"""
		return self._dottedName

	@readonly
	def BaseClasses(self) -> tuple[HierarchyClass, ...]:
		"""
		Read-only property to return the base-classes (:attr:`_baseClasses`).

		:returns: A tuple containing the base-classes, in the order of the source.
		"""
		return tuple(self._baseClasses)

	@readonly
	def Summary(self) -> str:
		"""
		Read-only property to access the line describing the class (:attr:`_summary`).

		:returns: The line, or an empty string.
		"""
		return self._summary

	@readonly
	def IsNamed(self) -> bool:
		"""
		Read-only property to access whether the hierarchy was asked for this class (:attr:`_isNamed`).

		:returns: ``False``, if the class is shown, because it's a base-class or derived class of another one.
		"""
		return self._isNamed

	@readonly
	def Origin(self) -> ClassOrigin:
		"""
		Read-only property to access how far away the class is defined (:attr:`_origin`).

		:returns: The origin. A class the hierarchy was asked for is of the own package.
		"""
		return self._origin


@export
class HierarchyReader(metaclass=ExtendedType, slots=True):
	"""
	Reads classes with their base-classes, up to the roots of the hierarchy.

	:class:`object` and :class:`~typing.Generic` aren't base-classes a hierarchy shows. By default, private base-classes
	are left out, too, whose names start with an underscore. A class derived from one is connected with the base-classes
	of the private one.

	A class is built-in, if it belongs to module :mod:`builtins`, e.g. :exc:`Exception` and :class:`dict`.
	"""

	_builtins:     bool                         #: ``True``, if built-in classes are read.
	_privateBases: bool                         #: ``True``, if private base-classes are read.
	_topClasses:   frozenset[str]               #: Names of the classes, whose base-classes aren't read.
	_aliases:      dict[str, str]               #: Names to show for the dotted names of classes.
	_classes:      dict[type, HierarchyClass]   #: The classes read so far.
	_named:        dict[type, None]             #: The classes the hierarchy was asked for.

	def __init__(
		self,
		builtins:     bool = True,
		privateBases: bool = False,
		topClasses:   Nullable[Iterable[str]] = None,
		aliases:      Nullable[Mapping[str, str]] = None
	) -> None:
		"""
		Initializes a reader.

		:param builtins:     Optional, ``True``, if built-in classes are read, except :class:`object`. Default: ``True``.
		:param privateBases: Optional, ``True``, if private base-classes are read. Default: ``False``.
		:param topClasses:   Optional, names of classes with their modules, whose base-classes aren't read. Default:
		                     ``None``, every hierarchy is read up to its roots.
		:param aliases:      Optional, the names with a module replacing the ones of classes, e.g. if a class is documented
		                     in the package importing it. Default: ``None``, no aliases.
		:raises ValueError:  If parameter 'builtins' is None.
		:raises TypeError:   If parameter 'builtins' is not of type :class:`bool`.
		:raises ValueError:  If parameter 'privateBases' is None.
		:raises TypeError:   If parameter 'privateBases' is not of type :class:`bool`.
		:raises TypeError:   If parameter 'topClasses' is a :class:`str`, not an iterable of names.
		:raises TypeError:   If parameter 'topClasses' is not iterable.
		:raises TypeError:   If parameter 'aliases' is not a mapping.
		"""
		for name, value in (
			("builtins",     builtins),
			("privateBases", privateBases)
		):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(value, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if topClasses is not None:
			if isinstance(topClasses, str):
				ex = TypeError("Parameter 'topClasses' is a string, not an iterable of names.")
				ex.add_note(f"Got value '{topClasses}'.")
				raise ex
			elif not isinstance(topClasses, Iterable):
				ex = TypeError("Parameter 'topClasses' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(topClasses)}'.")
				raise ex

		if aliases is not None and not isinstance(aliases, Mapping):
			ex = TypeError("Parameter 'aliases' is not a mapping.")
			ex.add_note(f"Got type '{getFullyQualifiedName(aliases)}'.")
			raise ex

		self._builtins =     builtins
		self._privateBases = privateBases
		self._topClasses =   frozenset() if topClasses is None else frozenset(topClasses)
		self._aliases =      {} if aliases is None else dict(aliases)
		self._classes =      {}
		self._named =        {}

	@readonly
	def SourceFiles(self) -> tuple[Path, ...]:
		"""
		Read-only property to return the source files of the classes read so far (:attr:`_classes`).

		:returns: A tuple containing the files. A class of a compiled module has none.
		"""
		files = (getattr(modules.get(cls.__module__, None), "__file__", None) for cls in self._classes)
		return tuple(dict.fromkeys(Path(file) for file in files if file is not None))

	@readonly
	def MissingTopClasses(self) -> tuple[str, ...]:
		"""
		Read-only property to return the names of top classes, which aren't in the hierarchy (:attr:`_topClasses`).

		:returns: A tuple containing the names in alphabetical order.
		"""
		return tuple(sorted(self._topClasses - {hierarchyClass._dottedName for hierarchyClass in self._classes.values()}))

	def Find(self, name: str, currentModule: Nullable[str] = None) -> tuple[type, ...]:
		"""
		Import a class, or a module with its classes.

		:param name:                  Name of the class with its module, or name of the module.
		:param currentModule:         Optional, name of a module, in which the name is looked for at first. Default:
		                              ``None``, the name isn't relative to a module.
		:returns:                     A tuple containing the class, or the classes defined in the module in the order of the
		                              source. Private classes of the module are left out, unless private base-classes are
		                              read.
		:raises ValueError:           If parameter 'name' is None.
		:raises TypeError:            If parameter 'name' is not of type :class:`str`.
		:raises TypeError:            If parameter 'currentModule' is not of type :class:`str`.
		:raises SphinxExtensionError: If the name is neither a class nor a module.
		:raises SphinxExtensionError: If a module fails to import.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex

		if currentModule is not None and not isinstance(currentModule, str):
			ex = TypeError("Parameter 'currentModule' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(currentModule)}'.")
			raise ex

		for dottedName in (name, ) if currentModule is None else (f"{currentModule}.{name}", name):
			try:
				return (ClassTree._Import(dottedName), )
			except SphinxExtensionError as ex:
				if isinstance(ex.__cause__, ImportError):
					raise

			if (module := modules.get(dottedName, None)) is None:
				try:
					module = import_module(dottedName)
				except ModuleNotFoundError:
					continue

			return self._ClassesOf(module)

		raise SphinxExtensionError(f"'{name}' is neither a class nor a module.")

	def _ClassesOf(self, module: ModuleType) -> tuple[type, ...]:
		"""
		Return the classes defined in a module.

		:param module: The module.
		:returns:      A tuple containing the classes without the ones the module imports.
		"""
		return tuple(dict.fromkeys(
			item for item in vars(module).values()
			if isinstance(item, type) and item.__module__ == module.__name__
			and (self._privateBases or not item.__name__.startswith("_"))
		))

	def Read(self, classes: Iterable[type], derived: bool = False) -> tuple[HierarchyClass, ...]:
		"""
		Read classes with their base-classes.

		:param classes:     The classes.
		:param derived:     Optional, ``True``, if the classes derived from these are read, too. These are the ones, whose
		                    modules are imported already. Default: ``False``.
		:returns:           A tuple containing each class once, behind its base-classes.
		:raises ValueError: If parameter 'classes' is None.
		:raises TypeError:  If parameter 'classes' is not iterable.
		:raises TypeError:  If an element of parameter 'classes' is not a class.
		"""
		if classes is None:
			raise ValueError("Parameter 'classes' is None.")
		elif not isinstance(classes, Iterable):
			ex = TypeError("Parameter 'classes' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(classes)}'.")
			raise ex

		self._classes = {}
		self._named =   named = {}
		for cls in classes:
			if not isinstance(cls, type):
				ex = TypeError("An element of parameter 'classes' is not a class.")
				ex.add_note(f"Got type '{getFullyQualifiedName(cls)}'.")
				raise ex

			named[cls] = None

		packages = {self._PackageOf(cls) for cls in named}
		for cls in named:
			self._ReadClass(cls, packages)

		if derived:
			for cls in named:
				for derivedClass in dict.fromkeys(self._IterateDerivedClasses(cls)):
					self._ReadClass(derivedClass, packages)

		return tuple(self._classes.values())

	def _ReadClass(self, cls: type, packages: set[tuple[str, Nullable[Path]]]) -> HierarchyClass:
		"""
		Read a class and its base-classes, if it wasn't read before.

		:param cls:      The class.
		:param packages: The packages of the classes the hierarchy was asked for (:meth:`_PackageOf`).
		:returns:        The class of the hierarchy.
		"""
		if cls in self._classes:
			return self._classes[cls]

		dottedName = ClassTree._Name(cls)
		dottedName = self._aliases.get(dottedName, dottedName)
		isTopClass = dottedName in self._topClasses
		bases =      () if isTopClass else dict.fromkeys(self._IterateBases(cls))

		hierarchyClass = HierarchyClass(
			dottedName,
			self._KindOf(cls),
			[self._ReadClass(base, packages) for base in bases],
			isabstract(cls) or getattr(cls, "__isAbstract__", False) is True,
			self._SummaryOf(cls),
			cls in self._named,
			ClassOrigin.OwnPackage if cls in self._named else self._OriginOf(cls, packages)
		)
		self._classes[cls] = hierarchyClass

		return hierarchyClass

	@staticmethod
	def _PackageOf(item: type) -> tuple[str, Nullable[Path]]:
		"""
		Return the package of a class.

		:param item: The class.
		:returns:    A 2-tuple consisting of:

		             * The top-level name of the package.
		             * The directory the package is imported from, or ``None``, if the module of the class has no file.
		"""
		moduleName = item.__module__
		module =     modules.get(moduleName, None)
		name =       moduleName.partition(".")[0]
		if (file := getattr(module, "__file__", None)) is None:
			return name, None

		# a package is a directory with a file '__init__', any other module is a file
		path = Path(file)
		if hasattr(module, "__path__"):
			path = path.parent

		for _ in moduleName.split("."):
			path = path.parent

		return name, path.resolve()

	@classmethod
	def _OriginOf(cls, item: type, packages: set[tuple[str, Nullable[Path]]]) -> ClassOrigin:
		"""
		Return how far away a class is defined.

		:param item:     The class.
		:param packages: The packages of the classes the hierarchy was asked for (:meth:`_PackageOf`).
		:returns:        The origin of the class.
		"""
		package = cls._PackageOf(item)
		if package in packages:
			return ClassOrigin.OwnPackage
		elif any(package[0] == name for name, _ in packages):
			return ClassOrigin.PackageGroup
		elif package[0] in stdlib_module_names:
			return ClassOrigin.StandardLibrary

		return ClassOrigin.ForeignPackage

	def _IterateBases(self, cls: type) -> Generator[type, None, None]:
		"""
		Iterate the base-classes a hierarchy shows. The base-classes of a hidden one take its place.

		:param cls: The class.
		:returns:   A generator to iterate the base-classes, of which one can appear several times.
		"""
		for base in cls.__bases__:
			if base in self._named:
				yield base
			elif base in IGNORED_BASES or (base.__module__ == "builtins" and not self._builtins):
				continue
			elif base.__name__.startswith("_") and not self._privateBases:
				yield from self._IterateBases(base)
			else:
				yield base

	def _IterateDerivedClasses(self, cls: type) -> Generator[type, None, None]:
		"""
		Iterate the classes derived from a class, and the ones derived from these.

		:param cls: The class.
		:returns:   A generator to iterate the classes, of which one can appear several times.
		"""
		# called at 'type', as a metaclass has a method of this name for its instances
		for derivedClass in type.__subclasses__(cls):
			if self._privateBases or not derivedClass.__name__.startswith("_"):
				yield derivedClass

			yield from self._IterateDerivedClasses(derivedClass)

	@staticmethod
	def _KindOf(item: type) -> ClassKind:
		"""
		Return what a class is.

		:param item: The class.
		:returns:    The kind of the class.
		"""
		names = [base.__name__ for base in item.__mro__]
		if issubclass(item, BaseException):
			if any(name.endswith("CriticalWarning") for name in names):
				return ClassKind.CriticalWarning
			elif issubclass(item, PythonWarning) or any(name.endswith("Warning") for name in names):
				return ClassKind.Warning

			return ClassKind.Exception
		elif getattr(item, "__isMixin__", False) is True or item.__name__.endswith("Mixin"):
			return ClassKind.Mixin
		elif issubclass(item, Enum):
			return ClassKind.Enumeration
		elif "__dataclass_fields__" in vars(item):
			return ClassKind.DataClass

		return ClassKind.Class

	@staticmethod
	def _SummaryOf(item: type) -> str:
		"""
		Return the first paragraph of a class' doc-string as a line of plain text.

		:param item: The class.
		:returns:    The text without the markup of roles and literals, or an empty string.
		"""
		documentation = item.__doc__
		if not isinstance(documentation, str):
			return ""

		paragraph = " ".join(documentation.strip().partition("\n\n")[0].split())
		paragraph = re_sub(r":[\w:+.-]+:`(?:[^`<]*<)?[~!]?([^`>]+)>?`", r"\1", paragraph)

		return paragraph.replace("``", "")
