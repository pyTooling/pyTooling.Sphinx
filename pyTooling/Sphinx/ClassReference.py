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
A page per Python module of a package, describing its public variables, functions, exceptions and classes.

A package declared in ``pyTooling_ClassReference_Packages`` gets a document per module, named by the module's full name:
``<pages>/<package>.<module>``. The public members of a module are the names listed in its ``__api__``, or in its
``__all__``, if there is no ``__api__``. They are described by the directives of :mod:`sphinx.ext.autodoc`.

A module is imported, when Sphinx reads its page. The pages are :class:`~pyTooling.Sphinx.Pages.SourcePages`: a module's
file is the source of its page.

.. seealso::

   :ref:`PAGES/Python`
      |rarr| The configuration, with examples.
   :mod:`pyTooling.Sphinx.ReferenceModel`
      |rarr| The packages, their modules and the options.
   :mod:`pyTooling.Sphinx.Pages`
      |rarr| Generated pages: document names, registration and reading.
"""
from __future__                      import annotations

from importlib                       import import_module
from inspect                         import getdoc, isclass, isfunction, unwrap
from pathlib                         import Path
from pprint                          import pformat
from re                              import compile as re_compile
from types                           import ModuleType
from typing                          import Any, ClassVar, Iterable, Iterator, Optional as Nullable, ParamSpec, \
                                            TypeVar, TypeVarTuple

from docutils.nodes                  import Element, field_list
from jinja2                          import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, \
                                            StrictUndefined, Template, TemplateError
from jinja2.meta                     import find_referenced_templates
from sphinx.addnodes                 import desc_signature
from sphinx.application              import Sphinx
from sphinx.config                   import Config
from sphinx.environment              import BuildEnvironment
from sphinx.errors                   import PycodeError
from sphinx.pycode                   import ModuleAnalyzer
from sphinx.util.logging             import getLogger

from pyTooling.Common                import getResourceFile, getTypeName
from pyTooling.Decorators            import export, readonly
from pyTooling.MetaClasses           import ExtendedType
from pyTooling.Warning               import CriticalWarning, Warning as ToolingWarning

from pyTooling.Sphinx                import Resources as SphinxResources
from pyTooling.Sphinx.Pages          import SourcePages
from pyTooling.Sphinx.ReferenceModel import PACKAGES_CONFIG, TEMPLATE_CONFIG, ClassOptions, ClassReferenceError, \
                                            ReferenceModule, ReferencePackage


__all__ = ["DEFAULT_TEMPLATE", "TEMPLATE_PREFIX", "MEMORY_ADDRESS", "RAISES_FIELD"]

DEFAULT_TEMPLATE = "ClassReference.rst.jinja"
"""File name of the template shipped with this package."""

TEMPLATE_PREFIX = "pyTooling.Sphinx"
"""Directory name, by which a project's template extends the one of this package."""

MEMORY_ADDRESS = re_compile(r" at 0x[0-9A-Fa-f]+(?=>)")
"""The memory address in the representation of an object, which differs in every build."""

RAISES_FIELD = re_compile(r"(?P<field>\s*:(?:raises?|except(?:ion)?)\s+)(?P<name>\w+):")
"""The begin of a field naming an exception without its module, like ``:raises ValueError:``."""


@export
class PublicMembers(metaclass=ExtendedType, slots=True):
	"""
	The public members of an imported module, by kind and in the order of ``__api__`` or ``__all__``.
	"""

	_constants:        dict[str, Any]   #: Variables named in upper case, except type variables.
	_variables:        dict[str, Any]   #: Other variables, type variables and type aliases.
	_functions:        dict[str, Any]   #: Functions.
	_exceptions:       dict[str, type]  #: Exceptions, which aren't warnings.
	_criticalWarnings: dict[str, type]  #: Classes derived from pyTooling's ``CriticalWarning``.
	_warnings:         dict[str, type]  #: Classes derived from Python's or pyTooling's ``Warning``.
	_classes:          dict[str, type]  #: Classes.
	_missing:          list[str]        #: Names listed as public, which the module doesn't have.

	def __init__(self, module: ModuleType) -> None:
		"""
		Sort the public members of a module by their kind.

		:param module: The imported module.
		"""
		super().__init__()

		self._constants =        constants = {}
		self._variables =        variables = {}
		self._functions =        functions = {}
		self._exceptions =       exceptions = {}
		self._criticalWarnings = criticalWarnings = {}
		self._warnings =         warnings = {}
		self._classes =          classes = {}
		self._missing =          missing = []

		for name in getattr(module, "__api__", getattr(module, "__all__", ())):
			try:
				member = getattr(module, name)
			except AttributeError:
				missing.append(name)
				continue

			if isfunction(member):
				functions[name] = member
			elif not isclass(member):
				if name.isupper() and not isinstance(member, (TypeVar, ParamSpec, TypeVarTuple)):
					constants[name] = member
				else:
					variables[name] = member
			elif issubclass(member, CriticalWarning):
				criticalWarnings[name] = member
			elif issubclass(member, (ToolingWarning, Warning)):
				warnings[name] = member
			elif issubclass(member, BaseException):
				exceptions[name] = member
			else:
				classes[name] = member

	def IterateBases(self) -> Iterator[type]:
		"""
		Iterate the classes, the exceptions, the warnings and their base-classes.

		:returns: A generator of classes. A base-class of several classes is returned several times.
		"""
		for cls in (
			*self._classes.values(), *self._exceptions.values(), *self._criticalWarnings.values(), *self._warnings.values()
		):
			yield from cls.__mro__


@export
class MemberEntry(metaclass=ExtendedType, slots=True):
	"""
	A variable or function, as a template reads it.
	"""

	_name:    str            #: Name of the member in its module.
	_summary: str            #: First paragraph of the doc-string.
	_value:   Nullable[str]  #: The value of a variable, or ``None``, if it isn't shown.

	def __init__(self, name: str, summary: str, value: Nullable[str] = None) -> None:
		"""
		Initializes the entry of a variable or function.

		:param name:    Name of the member in its module.
		:param summary: First paragraph of the doc-string.
		:param value:   Optional, the value of a variable. Default: ``None``, the value isn't shown.
		"""
		super().__init__()

		self._name =    name
		self._summary = summary
		self._value =   value

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the member's name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def Summary(self) -> str:
		"""
		Read-only property to access the first paragraph of the member's doc-string (:attr:`_summary`).

		:returns: The paragraph as one line.
		"""
		return self._summary

	@readonly
	def Value(self) -> Nullable[str]:
		"""
		Read-only property to access a variable's value (:attr:`_value`).

		:returns: The value, or ``None``, if it isn't shown.
		"""
		return self._value


@export
class ClassEntry(MemberEntry):
	"""
	A class or exception, as a template reads it.
	"""

	_options:    tuple[str, ...]  #: Options of the directive ``autoclass`` or ``autoexception``.
	_hasDiagram: bool             #: ``True``, if an inheritance diagram is drawn.

	def __init__(self, name: str, summary: str, options: Iterable[str], hasDiagram: bool) -> None:
		"""
		Initializes the entry of a class or exception.

		:param name:       Name of the class in its module.
		:param summary:    First paragraph of the doc-string.
		:param options:    Options of the directive ``autoclass`` or ``autoexception``, one per line.
		:param hasDiagram: ``True``, if an inheritance diagram is drawn.
		"""
		super().__init__(name, summary)

		self._options =    tuple(options)
		self._hasDiagram = hasDiagram

	@readonly
	def Options(self) -> tuple[str, ...]:
		"""
		Read-only property to access the options of the directive describing the class (:attr:`_options`).

		:returns: A tuple containing the options, one per line.
		"""
		return self._options

	@readonly
	def HasDiagram(self) -> bool:
		"""
		Read-only property to access, if an inheritance diagram is drawn (:attr:`_hasDiagram`).

		:returns: ``True``, if it's drawn.
		"""
		return self._hasDiagram


@export
class ClassReferencePages(SourcePages[ReferenceModule]):
	"""
	The pages of one package: a page per module.
	"""

	_DOMAIN:        ClassVar[str] =                            "py"  #: The pages' objects belong to the Python domain.
	_pages:         ClassVar[dict[str, ClassReferencePages]] = {}    #: The pages of every package, by the package's name.
	_packages:      ClassVar[list[ReferencePackage]] =         []    #: The packages declared in :file:`conf.py`.
	_template:      ClassVar[Template]                               #: The template writing each page.
	_templateFiles: ClassVar[tuple[Path, ...]] =               ()    #: The template's file, and the ones it uses.

	@classmethod
	def CheckConfiguration(cls, sphinxApplication: Sphinx, sphinxConfiguration: Config) -> None:
		"""
		Call-back for Sphinx' ``config-inited`` event: check and read ``pyTooling_ClassReference_Packages``.

		:param sphinxApplication:    Sphinx application instance.
		:param sphinxConfiguration:  Sphinx configuration instance.
		:raises ClassReferenceError: If the configuration of a package is wrong.
		:raises ClassReferenceError: If the extension ``sphinx.ext.autodoc`` isn't loaded.
		"""
		root = Path(sphinxApplication.confdir)
		cls._packages = packages = [
			ReferencePackage.Parse(f"conf.py: {PACKAGES_CONFIG}:[{name}]", name, values, root)
			for name, values in sphinxConfiguration[PACKAGES_CONFIG].items()
		]
		if len(packages) == 0:
			return

		if "sphinx.ext.autodoc" not in sphinxApplication.extensions:
			ex = ClassReferenceError(f"conf.py: {PACKAGES_CONFIG}: Extension 'sphinx.ext.autodoc' is not loaded.")
			ex.add_note("Add 'sphinx.ext.autodoc' to 'extensions'.")
			raise ex

		# the events exist only, if 'sphinx.ext.autodoc' is loaded
		sphinxApplication.connect("autodoc-skip-member", cls.SkipMember)
		sphinxApplication.connect("autodoc-process-docstring", cls.QualifyExceptions)
		# after autodoc and other extensions added the fields of the type hints
		sphinxApplication.connect("object-description-transform", cls.RemoveFields, priority=900)

		cls.LoadTemplate(root, sphinxConfiguration[TEMPLATE_CONFIG])

	@classmethod
	def LoadTemplate(cls, root: Path, templateFile: Nullable[str]) -> None:
		"""
		Load the template, which writes the pages.

		A project's template extends the one of this package by the name
		``pyTooling.Sphinx/ClassReference.rst.jinja``.

		:param root:                 The directory, ``templateFile`` is relative to: the one of :file:`conf.py`.
		:param templateFile:         The project's template, or ``None`` for the one of this package.
		:raises ClassReferenceError: If the template doesn't exist.
		:raises ClassReferenceError: If the template, or one it uses, has a syntax error.
		"""
		defaultTemplate = getResourceFile(SphinxResources, DEFAULT_TEMPLATE)
		packageLoader =   PrefixLoader({TEMPLATE_PREFIX: FileSystemLoader(defaultTemplate.parent)})
		if templateFile is None:
			loader = packageLoader
			name =   f"{TEMPLATE_PREFIX}/{DEFAULT_TEMPLATE}"
		else:
			path = root / templateFile
			if not path.is_file():
				raise ClassReferenceError(
					f"conf.py: {TEMPLATE_CONFIG}: Template '{templateFile}' doesn't exist."
				) from FileNotFoundError(path)

			loader = ChoiceLoader([FileSystemLoader(path.parent), packageLoader])
			name =   path.name

		environment = Environment(loader=loader, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
		files =       {}
		names =       [name]
		try:
			while len(names) > 0:
				if (usedName := names.pop()) not in files:
					source, fileName, _ = loader.get_source(environment, usedName)
					files[usedName] =     Path(fileName)
					for reference in find_referenced_templates(environment.parse(source, usedName)):
						if reference is not None:
							names.append(reference)

			cls._template = environment.get_template(name)
		except TemplateError as cause:
			ex = ClassReferenceError(f"conf.py: {TEMPLATE_CONFIG}: Template '{name}' can't be loaded.")
			ex.add_note(f"{getTypeName(cause)}: {cause}")
			raise ex from cause

		cls._templateFiles = tuple(files.values())

	@classmethod
	def CreatePages(cls, sphinxApplication: Sphinx) -> None:
		"""
		Call-back for Sphinx' ``builder-inited`` event: search the modules and register their pages.

		:param sphinxApplication: Sphinx application instance.
		"""
		cls._pages = {}
		# a namespace package has no file: its page is read again, if the configuration changed
		configurationFile = Path(sphinxApplication.confdir) / "conf.py"
		for package in cls._packages:
			pages = cls(package._name, package._pages, configurationFile, [("mod", package.ReadModules())])
			pages.Register(sphinxApplication.env)
			cls._pages[package._name] = pages

	@classmethod
	def IsPage(cls, docName: str) -> bool:
		"""
		Check if a document is a page of a class reference.

		:param docName: Name of the document.
		:returns:       ``True``, if the document describes a module.
		"""
		return isinstance(cls._pagesOfDocument.get(docName, None), ClassReferencePages)

	@classmethod
	def SkipMember(
		cls, sphinxApplication: Sphinx, what: str, name: str, member: Any, skip: bool, options: Any
	) -> Nullable[bool]:
		"""
		Call-back for Sphinx' ``autodoc-skip-member`` event: skip a member defined in a module named by option ``skip``.

		:param sphinxApplication: Sphinx application instance.
		:param what:              Kind of the object the member belongs to.
		:param name:              Name of the member.
		:param member:            The member.
		:param skip:              Whether autodoc skips the member already.
		:param options:           The options of the autodoc directive.
		:returns:                 ``True`` to skip the member, ``None`` to leave the decision to autodoc.
		"""
		docName = sphinxApplication.env.current_document.docname
		if not isinstance(pages := cls._pagesOfDocument.get(docName, None), ClassReferencePages):
			return None

		# an unhashable class has no method, but Python 3.12 finds the doc-string of 'object.__hash__'
		if name == "__hash__" and member is None:
			return True

		moduleOptions =  pages._documents[docName][1]._options
		skippedModules = (moduleOptions._exceptions if what == "exception" else moduleOptions._classes)._skip
		if len(skippedModules) == 0:
			return None

		if (moduleName := getattr(member, "__module__", None)) is None:
			# a method of a class written in C has no module, but names its class
			owner = getattr(member, "__objclass__", None)
			if owner is None and isclass(bound := getattr(member, "__self__", None)):
				owner = next((base for base in bound.__mro__ if name in base.__dict__), None)

			moduleName = getattr(owner, "__module__", None)

		return True if moduleName in skippedModules else None

	@classmethod
	def QualifyExceptions(
		cls, sphinxApplication: Sphinx, what: str, name: str, member: Any, options: Any, lines: list[str]
	) -> None:
		"""
		Call-back for Sphinx' ``autodoc-process-docstring`` event: write the full names of the exceptions in the
		``:raises:`` fields of a method inherited from another package.

		A doc-string names an exception as the module of the method knows it. In this package, Sphinx doesn't find that
		name, and the exception isn't a link. The page shows the name without its module, as before.

		:param sphinxApplication: Sphinx application instance.
		:param what:              Kind of the described object.
		:param name:              Full name of the described object.
		:param member:            The described object.
		:param options:           The options of the autodoc directive.
		:param lines:             The lines of the doc-string, which are changed in place.
		"""
		docName = sphinxApplication.env.current_document.docname
		if not isinstance(pages := cls._pagesOfDocument.get(docName, None), ClassReferencePages):
			return

		# a meta-class can set '__module__' of a method it creates, but not its namespace
		function =  unwrap(member.fget if isinstance(member, property) else getattr(member, "__func__", member))
		namespace = getattr(function, "__globals__", None)
		if namespace is None or f"{namespace.get('__name__', '')}.".startswith(f"{pages._pagesID}."):
			return

		for index, line in enumerate(lines):
			if (match := RAISES_FIELD.match(line)) is None:
				continue

			exception = namespace.get(match["name"], None)
			if isclass(exception) and issubclass(exception, BaseException) and exception.__module__ != "builtins":
				lines[index] = f"{match['field']}~{exception.__module__}.{exception.__qualname__}:{line[match.end():]}"

	@classmethod
	def RemoveFields(cls, sphinxApplication: Sphinx, domain: str, objectType: str, content: Element) -> None:
		"""
		Call-back for Sphinx' ``object-description-transform`` event: remove the fields, which describe nothing.

		These are the return type ``None``, and the parameters of a class without a description, if the method
		``__init__`` is described in the class. They are created from the type hints, either by autodoc or by
		``sphinx_autodoc_typehints``.

		:param sphinxApplication: Sphinx application instance.
		:param domain:            Name of the object's domain.
		:param objectType:        Kind of the described object.
		:param content:           The description, whose fields are removed in place.
		"""
		if domain != "py" or not cls.IsPage(sphinxApplication.env.current_document.docname):
			return

		hasInitializer = False
		if objectType in ("class", "exception"):
			initializer =    f"{content.parent[0].get('fullname', '')}.__init__"
			hasInitializer = any(
				signature.get("fullname", None) == initializer for signature in content.findall(desc_signature)
			)

		# copied lists, because nodes are removed in the loops
		for fields in [node for node in content if isinstance(node, field_list)]:
			undescribed = set()
			if hasInitializer:
				for field in fields:
					kind, _, name = field[0].astext().partition(" ")
					if kind == "param" and field[1].astext() == "":
						undescribed.add(name)

			for field in list(fields):
				kind, _, name = field[0].astext().partition(" ")
				if (kind == "rtype" and field[1].astext() == "None") or (kind in ("param", "type") and name in undescribed):
					fields.remove(field)

			if len(fields) == 0:
				content.remove(fields)

	def _Name(self, entity: ReferenceModule) -> str:
		"""
		Return a module's name.

		:param entity: The module.
		:returns:      The last part of its full name; the full name of the topmost package.
		"""
		return entity._name if entity._parent is None else entity._name.rpartition(".")[2]

	def _FileName(self, name: str, path: tuple[str, ...]) -> str:
		"""
		Return the last part of a module's document name: its full name.

		:param name: The last part of the module's full name.
		:param path: Names from the topmost package down to the module.
		:returns:    The module's full name.
		"""
		return ".".join(path)

	def _ChildrenDirectory(self, docName: str, directory: str) -> str:
		"""
		Return the document name, which the documents of a package's modules are named below: the one of all modules.

		:param docName:   The package's document name.
		:param directory: The document name, which the package's document is named below.
		:returns:         The document name for the package's modules.
		"""
		return directory

	def _Source(self, entity: ReferenceModule) -> Path:
		"""
		Return a module's file, or :file:`conf.py` for a module without file.

		:param entity: The module.
		:returns:      The page's source file.
		"""
		return self._source if entity._file is None else entity._file

	def _Children(self, roleName: str, entity: ReferenceModule) -> Iterable[tuple[str, ReferenceModule]]:
		"""
		Return a package's modules.

		:param roleName: The role referring to the object: ``mod``.
		:param entity:   The module.
		:returns:        The modules as ``(role name, object)`` pairs.
		"""
		return [("mod", module) for module in entity._modules]

	def _Text(self, env: BuildEnvironment, docName: str, roleName: str, entity: ReferenceModule) -> str:
		"""
		Write a module's page by the template.

		A module, which can't be imported, has no members.

		:param env:                  The build environment, whose current document is the page.
		:param docName:              Name of the page's document.
		:param roleName:             The role referring to the object: ``mod``.
		:param entity:               The module.
		:returns:                    The page as reStructuredText.
		:raises ClassReferenceError: If the template has an error, e.g. an unknown variable.
		"""
		for file in self._templateFiles:
			env.note_dependency(file)

		options = entity._options
		members = self._Import(env, docName, entity)
		entries = {
			name: [] for name in (
				"constants", "variables", "functions", "exceptions", "criticalWarnings", "warnings", "classes"
			)
		}
		if members is not None:
			docStrings = self._ReadDocStrings(entity._name)
			for kind, variables in (
				("constants", members._constants),
				("variables", members._variables)
			):
				entries[kind] = [
					self._Variable(name, value, docStrings.get(name, None), options._variableValue)
					for name, value in variables.items()
				]

			entries["functions"] = [
				MemberEntry(name, self._Summary(getdoc(value))) for name, value in members._functions.items()
			]
			for kind, classes, classOptions in (
				("exceptions",       members._exceptions,       options._exceptions),
				("criticalWarnings", members._criticalWarnings, options._exceptions),
				("warnings",         members._warnings,         options._exceptions),
				("classes",          members._classes,          options._classes)
			):
				entries[kind] = [self._Class(name, cls, classOptions) for name, cls in classes.items()]

		try:
			return self._template.render(
				name=entity._name,
				title=entity._name if options._title is None else options._title,
				isImported=members is not None,
				modules=[self._docNames[id(module)] for module in entity._modules],
				**entries
			)
		except TemplateError as cause:
			ex = ClassReferenceError(f"Page of module '{entity._name}' can't be written by template '{self._template.name}'.")
			ex.add_note(f"{getTypeName(cause)}: {cause}")
			raise ex from cause

	def _Import(self, env: BuildEnvironment, docName: str, entity: ReferenceModule) -> Nullable[PublicMembers]:
		"""
		Import a module, and note the files its page depends on.

		A module, which can't be imported, was imported from another directory, or lists a missing name is logged as a
		warning.

		:param env:     The build environment, whose current document is the page.
		:param docName: Name of the page's document.
		:param entity:  The module.
		:returns:       The module's public members, or ``None``, if it can't be imported.
		"""
		logger = getLogger(__name__)
		try:
			module = import_module(entity._name)
		except Exception as ex:  # whatever a module raises: the other pages are built
			logger.warning(
				f"Module '{entity._name}' can't be imported. {getTypeName(ex)}: {ex}",
				location=docName, type="pyTooling", subtype="class_reference"
			)
			return None

		importedFile = getattr(module, "__file__", None)
		if entity._file is not None and importedFile is not None and Path(importedFile).resolve() != entity._file:
			logger.warning(
				f"Module '{entity._name}' was imported from '{importedFile}', not from '{entity._file}'.",
				location=docName, type="pyTooling", subtype="class_reference"
			)

		members = PublicMembers(module)
		for name in members._missing:
			logger.warning(
				f"Module '{entity._name}' lists '{name}' as public, but doesn't have it.",
				location=docName, type="pyTooling", subtype="class_reference"
			)

		# inherited members are described on this page, too
		files = {
			module._name: file
			for pages in self._pages.values() for _, module in pages._documents.values() if (file := module._file) is not None
		}
		for moduleName in {base.__module__ for base in members.IterateBases()}:
			if moduleName in files:
				env.note_dependency(files[moduleName])

		return members

	@staticmethod
	def _ReadDocStrings(moduleName: str) -> dict[str, str]:
		"""
		Read the doc-strings of a module's variables from its source, as Python doesn't keep them.

		Sphinx keeps the result, and autodoc uses it, too.

		:param moduleName: Full name of the module.
		:returns:          A dictionary of doc-strings by the variable's name. It's empty for a module without source.
		"""
		try:
			docStrings = ModuleAnalyzer.for_module(moduleName).find_attr_docs()
		except PycodeError:
			return {}

		return {name: "\n".join(lines) for (className, name), lines in docStrings.items() if className == ""}

	@staticmethod
	def _Summary(docString: Nullable[str]) -> str:
		"""
		Return the first paragraph of a doc-string.

		:param docString: The doc-string, or ``None``.
		:returns:         The paragraph as one line.
		"""
		if docString is None:
			return "Undocumented."

		return " ".join(line.strip() for line in docString.strip().partition("\n\n")[0].splitlines())

	@classmethod
	def _Variable(cls, name: str, value: Any, docString: Nullable[str], isValueShown: bool) -> MemberEntry:
		"""
		Create the entry of a variable.

		The value is written without memory addresses, and a dictionary in its own order, so each build writes the same
		text.

		:param name:         The variable's name.
		:param value:        The variable's value.
		:param docString:    The variable's doc-string, or ``None``.
		:param isValueShown: ``True``, if the value is shown.
		:returns:            The entry.
		"""
		summary = cls._Summary(docString)
		# autodoc describes a type alias by a text of its own
		if not isValueShown or callable(value):
			return MemberEntry(name, summary)

		return MemberEntry(name, summary, MEMORY_ADDRESS.sub("", pformat(value, sort_dicts=False)))

	@classmethod
	def _Class(cls, name: str, describedClass: type, options: ClassOptions) -> ClassEntry:
		"""
		Create the entry of a class or an exception.

		:param name:           The class' name in the module.
		:param describedClass: The class.
		:param options:        The options of the classes or exceptions.
		:returns:              The entry.
		"""
		summary = cls._Summary(getdoc(describedClass))
		if describedClass.__name__ != name:
			# autodoc describes a second name of a class as 'alias of ...', without members
			return ClassEntry(name, summary, (), False)

		return ClassEntry(name, summary, options.DirectiveOptions(), options._inheritance)
