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
"""
The packages declared in ``pyTooling_ClassReference_Packages``, their modules, and the options of each module's page.

An option is set for a package, and overridden for the modules matching a pattern. The modules are found in the
package's directory, without importing them.

.. seealso::

   :mod:`pyTooling.Sphinx.ClassReference`
      |rarr| The pages of the modules.
"""
from __future__             import annotations

from fnmatch                import fnmatchcase
from pathlib                import Path
from pkgutil                import iter_modules
from typing                 import Any, ClassVar, Iterable, Mapping, Optional as Nullable

from sphinx.util.logging    import getLogger

from pyTooling.Common       import getFullyQualifiedName
from pyTooling.Decorators   import export, readonly
from pyTooling.MetaClasses  import ExtendedType

from pyTooling.Sphinx       import SphinxExtensionError
from pyTooling.Sphinx.Pages import GeneratedPages


__all__ = ["CONFIG_PREFIX", "PACKAGES_CONFIG", "TEMPLATE_CONFIG"]

CONFIG_PREFIX = "pyTooling_ClassReference"
"""Prefix of the configuration values of the class reference."""

PACKAGES_CONFIG = f"{CONFIG_PREFIX}_Packages"
"""Name of the configuration value declaring the packages with a class reference."""

TEMPLATE_CONFIG = f"{CONFIG_PREFIX}_Template"
"""Name of the configuration value naming a project's own template."""


@export
class ClassReferenceError(SphinxExtensionError):
	"""
	Raised, if the configuration of the class reference is wrong.
	"""


@export
class BaseOptions(metaclass=ExtendedType, slots=True):
	"""
	Base-class of the options read from a dictionary in :file:`conf.py`.
	"""

	@classmethod
	def _CheckKeys(cls, configurationName: str, values: Any, knownKeys: Iterable[str]) -> None:
		"""
		Check a dictionary's type and keys.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param values:               The dictionary.
		:param knownKeys:            The allowed keys.
		:raises ClassReferenceError: If ``values`` isn't a dictionary.
		:raises ClassReferenceError: If a key is unknown.
		"""
		if not isinstance(values, Mapping):
			ex = ClassReferenceError(f"{configurationName}: Is not a dictionary.")
			ex.add_note(f"Got type '{getFullyQualifiedName(values)}'.")
			raise ex

		knownKeys = tuple(knownKeys)
		for key in values:
			if key not in knownKeys:
				ex = ClassReferenceError(f"{configurationName}.{key}: Unknown option.")
				ex.add_note(f"Known options: {', '.join(knownKeys)}.")
				raise ex

	@classmethod
	def _GetBoolean(cls, configurationName: str, values: Mapping[str, Any], key: str, default: bool) -> bool:
		"""
		Return a boolean option.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param values:               The dictionary.
		:param key:                  The option's key.
		:param default:              The value of an option, which isn't given.
		:returns:                    The option's value.
		:raises ClassReferenceError: If the value isn't a boolean.
		"""
		if not isinstance(value := values.get(key, default), bool):
			ex = ClassReferenceError(f"{configurationName}.{key}: Is not a boolean.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		return value

	@classmethod
	def _GetNames(
		cls, configurationName: str, values: Mapping[str, Any], key: str, default: tuple[str, ...]
	) -> tuple[str, ...]:
		"""
		Return an option holding a list of names.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param values:               The dictionary.
		:param key:                  The option's key.
		:param default:              The value of an option, which isn't given.
		:returns:                    The names.
		:raises ClassReferenceError: If the value isn't a list or tuple of strings.
		"""
		value = values.get(key, default)
		if not isinstance(value, (list, tuple)) or not all(isinstance(name, str) for name in value):
			ex = ClassReferenceError(f"{configurationName}.{key}: Is not a list of strings.")
			ex.add_note(f"Got value '{value}'.")
			raise ex

		return tuple(value)


@export
class ClassOptions(BaseOptions):
	"""
	How the classes - or the exceptions - of a module are described.
	"""

	_KEYS: ClassVar[tuple[str, ...]] = (
		"members", "undocumented", "private", "special", "inherited", "exclude", "skip", "inheritance"
	)  #: Keys of the options in :file:`conf.py`.

	_members:      bool             #: Describe the members of a class, too.
	_undocumented: bool             #: Describe members without doc-string, too.
	_private:      bool             #: Describe private members, too.
	_special:      bool             #: Describe special members, too, e.g. ``__len__``.
	_inherited:    bool             #: Describe inherited members, too.
	_exclude:      tuple[str, ...]  #: Names of members, which aren't described.
	_skip:         tuple[str, ...]  #: Names of modules, whose members aren't described, if they are inherited.
	_inheritance:  bool             #: Draw an inheritance diagram.

	def __init__(
		self,
		members:      bool,
		undocumented: bool,
		private:      bool,
		special:      bool,
		inherited:    bool,
		exclude:      Iterable[str],
		skip:         Iterable[str],
		inheritance:  bool
	) -> None:
		"""
		Initializes the options of classes.

		:param members:      Describe the members of a class, too.
		:param undocumented: Describe members without doc-string, too.
		:param private:      Describe private members, too.
		:param special:      Describe special members, too.
		:param inherited:    Describe inherited members, too.
		:param exclude:      Names of members, which aren't described.
		:param skip:         Names of modules, whose members aren't described, if they are inherited.
		:param inheritance:  Draw an inheritance diagram.
		"""
		super().__init__()

		self._members =      members
		self._undocumented = undocumented
		self._private =      private
		self._special =      special
		self._inherited =    inherited
		self._exclude =      tuple(exclude)
		self._skip =         tuple(skip)
		self._inheritance =  inheritance

	@classmethod
	def Parse(cls, configurationName: str, values: Mapping[str, Any], defaults: ClassOptions) -> ClassOptions:
		"""
		Read the options from a dictionary in :file:`conf.py`.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param values:               The dictionary.
		:param defaults:             The options, a missing key is taken from.
		:returns:                    The options.
		:raises ClassReferenceError: If ``values`` isn't a dictionary, has an unknown key or a value of a wrong type.
		"""
		cls._CheckKeys(configurationName, values, cls._KEYS)

		return cls(
			cls._GetBoolean(configurationName, values, "members",      defaults._members),
			cls._GetBoolean(configurationName, values, "undocumented", defaults._undocumented),
			cls._GetBoolean(configurationName, values, "private",      defaults._private),
			cls._GetBoolean(configurationName, values, "special",      defaults._special),
			cls._GetBoolean(configurationName, values, "inherited",    defaults._inherited),
			cls._GetNames(configurationName,   values, "exclude",      defaults._exclude),
			cls._GetNames(configurationName,   values, "skip",         defaults._skip),
			cls._GetBoolean(configurationName, values, "inheritance",  defaults._inheritance)
		)

	def DirectiveOptions(self) -> list[str]:
		"""
		Return the options as options of the directives ``autoclass`` and ``autoexception``.

		:returns: One line per option.
		"""
		if not self._members:
			return []

		options = [":members:"]
		for isEnabled, option in (
			(self._undocumented, ":undoc-members:"),
			(self._private,      ":private-members:"),
			(self._special,      ":special-members:"),
			(self._inherited,    ":inherited-members:")
		):
			if isEnabled:
				options.append(option)

		if len(self._exclude) > 0:
			options.append(f":exclude-members: {', '.join(self._exclude)}")

		return options


@export
class ModuleOptions(BaseOptions):
	"""
	How a module's page is written.
	"""

	_KEYS: ClassVar[tuple[str, ...]] = ("title", "variables", "classes", "exceptions")  #: Keys of the options.

	_title:         Nullable[str]  #: Title of the page, or ``None`` for the module's name.
	_variableValue: bool           #: Show the value of a variable.
	_classes:       ClassOptions   #: How the classes are described.
	_exceptions:    ClassOptions   #: How the exceptions are described.

	def __init__(
		self, title: Nullable[str], variableValue: bool, classes: ClassOptions, exceptions: ClassOptions
	) -> None:
		"""
		Initializes the options of a module.

		:param title:         Title of the page, or ``None`` for the module's name.
		:param variableValue: Show the value of a variable.
		:param classes:       How the classes are described.
		:param exceptions:    How the exceptions are described.
		"""
		super().__init__()

		self._title =         title
		self._variableValue = variableValue
		self._classes =       classes
		self._exceptions =    exceptions

	@classmethod
	def Default(cls) -> ModuleOptions:
		"""
		Return the options of a module, if :file:`conf.py` sets none.

		As in autodoc, only the public members are described.

		:returns: The options.
		"""
		exclude = ("__weakref__", "__init_subclass__", "__class_getitem__")

		return cls(
			None,
			True,
			ClassOptions(True, False, False, False, False, exclude, (), False),
			ClassOptions(True, False, False, False, False, exclude, (), False)
		)

	@classmethod
	def Parse(cls, configurationName: str, values: Mapping[str, Any], defaults: ModuleOptions) -> ModuleOptions:
		"""
		Read the options from a dictionary in :file:`conf.py`.

		The title isn't inherited from ``defaults``.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param values:               The dictionary.
		:param defaults:             The options, a missing key is taken from.
		:returns:                    The options.
		:raises ClassReferenceError: If ``values`` isn't a dictionary, has an unknown key or a value of a wrong type.
		"""
		cls._CheckKeys(configurationName, values, cls._KEYS)

		if (title := values.get("title", None)) is not None and not isinstance(title, str):
			ex = ClassReferenceError(f"{configurationName}.title: Is not a string.")
			ex.add_note(f"Got type '{getFullyQualifiedName(title)}'.")
			raise ex

		variables = values.get("variables", {})
		cls._CheckKeys(f"{configurationName}.variables", variables, ("value", ))

		return cls(
			title,
			cls._GetBoolean(f"{configurationName}.variables", variables, "value", defaults._variableValue),
			ClassOptions.Parse(f"{configurationName}.classes", values.get("classes", {}), defaults._classes),
			ClassOptions.Parse(f"{configurationName}.exceptions", values.get("exceptions", {}), defaults._exceptions)
		)


@export
class ReferencePackage(BaseOptions):
	"""
	A package declared in ``pyTooling_ClassReference_Packages``.
	"""

	_KEYS: ClassVar[tuple[str, ...]] = ("directory", "pages", "exclude", "modules", *ModuleOptions._KEYS)  #: Keys.

	_name:      str                        #: Name of the package.
	_directory: Path                       #: The package's directory.
	_pages:     str                        #: Document name the pages are generated below.
	_exclude:   tuple[str, ...]            #: Patterns of module names without page.
	_modules:   dict[str, dict[str, Any]]  #: Options differing from the package's, by a pattern of module names.
	_options:   ModuleOptions              #: The options of the package's page, and of its modules without the title.

	def __init__(
		self,
		name:      str,
		directory: Path,
		pages:     str,
		options:   ModuleOptions,
		*,
		exclude:   Nullable[Iterable[str]] = None,
		modules:   Nullable[Mapping[str, dict[str, Any]]] = None
	) -> None:
		"""
		Initializes a package.

		:param name:      Name of the package.
		:param directory: The package's directory.
		:param pages:     Document name the pages are generated below.
		:param options:   The options of every module. Its title is the title of the package's page.
		:param exclude:   Optional, patterns of module names without page. Default: ``None``, each module has a page.
		:param modules:   Optional, options differing from ``options``, by a pattern of module names. Default: none.
		"""
		super().__init__()

		self._name =      name
		self._directory = directory
		self._pages =     pages
		self._exclude =   () if exclude is None else tuple(exclude)
		self._modules =   {} if modules is None else dict(modules)
		self._options =   options

	@classmethod
	def Parse(cls, configurationName: str, name: str, values: Mapping[str, Any], root: Path) -> ReferencePackage:
		"""
		Read a package from a dictionary in :file:`conf.py`.

		:param configurationName:    Name of the dictionary, as an error message names it.
		:param name:                 Name of the package.
		:param values:               The dictionary.
		:param root:                 The directory, a relative ``directory`` is relative to: the one of :file:`conf.py`.
		:returns:                    The package.
		:raises ClassReferenceError: If ``values`` isn't a dictionary, has an unknown key or a value of a wrong type.
		:raises ClassReferenceError: If ``directory`` is missing, or isn't an existing directory.
		:raises ClassReferenceError: If the options of a pattern in ``modules`` are wrong.
		"""
		cls._CheckKeys(configurationName, values, cls._KEYS)

		try:
			directory = (root / values["directory"]).resolve()
		except KeyError as cause:
			raise ClassReferenceError(f"{configurationName}.directory: Configuration is missing.") from cause

		if not directory.is_dir():
			raise ClassReferenceError(
				f"{configurationName}.directory: Directory '{values['directory']}' doesn't exist."
			) from NotADirectoryError(directory)

		pages = GeneratedPages.CheckPagesConfiguration(configurationName, values.get("pages", name))
		options = ModuleOptions.Parse(
			configurationName, {key: value for key, value in values.items() if key in ModuleOptions._KEYS},
			ModuleOptions.Default()
		)

		modules = values.get("modules", {})
		cls._CheckKeys(f"{configurationName}.modules", modules, modules)
		for pattern, moduleValues in modules.items():
			ModuleOptions.Parse(f"{configurationName}.modules[{pattern}]", moduleValues, options)

		return cls(
			name, directory, pages, options,
			exclude=cls._GetNames(configurationName, values, "exclude", ()), modules=modules
		)

	def OptionsOf(self, moduleName: str) -> ModuleOptions:
		"""
		Return the options of a module: the package's, then the ones of each matching pattern, in their order.

		:param moduleName: Full name of the module.
		:returns:          The options.
		"""
		if moduleName == self._name:
			options = self._options
		else:
			options = ModuleOptions(None, self._options._variableValue, self._options._classes, self._options._exceptions)

		for pattern, values in self._modules.items():
			if fnmatchcase(moduleName, pattern):
				title =   options._title
				options = ModuleOptions.Parse(f"{PACKAGES_CONFIG}:[{self._name}].modules[{pattern}]", values, options)
				if options._title is None:
					options._title = title

		return options

	def ReadModules(self) -> ReferenceModule:
		"""
		Search the package's directory for modules, without importing them.

		A pattern in ``exclude`` or ``modules``, which matches no module, is logged as a warning.

		:returns: The package's module, holding its modules and subpackages.
		"""
		unused = {*self._exclude, *self._modules}

		def matches(patterns: Iterable[str], moduleName: str) -> bool:
			"""
			Nested function checking a module's name against patterns, and noting the matching ones as used.

			:param patterns:   The patterns.
			:param moduleName: Full name of the module.
			:returns:          ``True``, if a pattern matches.
			"""
			matching = [pattern for pattern in patterns if fnmatchcase(moduleName, pattern)]
			unused.difference_update(matching)
			return len(matching) > 0

		def readPackage(package: ReferenceModule, directory: Path) -> None:
			"""
			Nested function for recursion.

			:param package:   The package, the found modules are added to.
			:param directory: The package's directory.
			"""
			for _, name, isPackage in iter_modules([str(directory)]):
				moduleName = f"{package._name}.{name}"
				if matches(self._exclude, moduleName):
					continue

				matches(self._modules, moduleName)
				file =   directory / name / "__init__.py" if isPackage else directory / f"{name}.py"
				module = ReferenceModule(
					moduleName, file if file.exists() else None, self.OptionsOf(moduleName), parent=package
				)
				if isPackage:
					readPackage(module, directory / name)

		matches(self._modules, self._name)
		file = self._directory / "__init__.py"
		root = ReferenceModule(self._name, file if file.exists() else None, self.OptionsOf(self._name))
		readPackage(root, self._directory)

		for pattern in (*self._exclude, *self._modules):
			if pattern in unused:
				getLogger(__name__).warning(
					f"conf.py: {PACKAGES_CONFIG}:[{self._name}]: Pattern '{pattern}' matches no module.",
					type="pyTooling", subtype="class_reference"
				)

		return root


@export
class ReferenceModule(metaclass=ExtendedType, slots=True):
	"""
	A module or package with a page.
	"""

	_name:    str                  #: Full name of the module.
	_file:    Nullable[Path]       #: The module's source file, or ``None`` for a namespace package or a binary module.
	_options: ModuleOptions        #: How the module's page is written.
	_modules: list[ReferenceModule]      #: The modules and subpackages of a package, in the order of their names.
	_parent:  Nullable[ReferenceModule]  #: The package holding the module, or ``None`` for the topmost one.

	def __init__(
		self, name: str, file: Nullable[Path], options: ModuleOptions, *, parent: Nullable[ReferenceModule] = None
	) -> None:
		"""
		Initializes a module, and adds it to its package.

		:param name:    Full name of the module.
		:param file:    The module's source file, or ``None``, if it has none.
		:param options: How the module's page is written.
		:param parent:  Optional, the package holding the module. Default: ``None``.
		"""
		super().__init__()

		self._name =    name
		self._file =    file
		self._options = options
		self._modules = []
		self._parent =  parent

		if parent is not None:
			parent._modules.append(self)

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the module's full name (:attr:`_name`).

		:returns: The full name of the module.
		"""
		return self._name
