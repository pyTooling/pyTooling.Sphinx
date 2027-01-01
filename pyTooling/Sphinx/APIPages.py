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

A package declared in ``pyTooling_APIPages_Packages`` gets a document per module, named by the module's full name:
``<pages>/<package>.<module>``. The public members of a module are the names listed in its ``__api__``, or in its
``__all__``, if there is no ``__api__``. They are described by the directives of :mod:`sphinx.ext.autodoc`.

A module is imported, when Sphinx reads its page. The pages are :class:`~pyTooling.Sphinx.Pages.SourcePages`: a module's
file is the source of its page.

.. seealso::

   :ref:`PAGES/Python`
      |rarr| The configuration, with examples.
   :mod:`pyTooling.Sphinx.APIModel`
      |rarr| The packages, their modules and the options.
   :mod:`pyTooling.Sphinx.Pages`
      |rarr| Generated pages: document names, registration and reading.
"""
from __future__                import annotations

from importlib                 import import_module
from inspect                   import getdoc, isclass, isfunction
from pathlib                   import Path
from pprint                    import pformat
from re                        import compile as re_compile
from textwrap                  import indent
from types                     import ModuleType
from typing                    import Any, ClassVar, Iterable, Iterator, Optional as Nullable

from sphinx.application        import Sphinx
from sphinx.config             import Config
from sphinx.environment        import BuildEnvironment
from sphinx.util.docutils      import is_directive_registered
from sphinx.util.logging       import getLogger

from pyTooling.Common          import getTypeName
from pyTooling.Decorators      import export
from pyTooling.MetaClasses     import ExtendedType

from pyTooling.Sphinx.APIModel import PACKAGES_CONFIG, APIModule, APIPackage, APIPagesError, ClassOptions, ModuleOptions
from pyTooling.Sphinx.Pages    import SourcePages


__all__ = ["MEMORY_ADDRESS"]

MEMORY_ADDRESS = re_compile(r" at 0x[0-9A-Fa-f]+(?=>)")
"""The memory address in the representation of an object, which differs in every build."""


@export
class PublicMembers(metaclass=ExtendedType, slots=True):
	"""
	The public members of an imported module, by kind and in the order of ``__api__`` or ``__all__``.
	"""

	_variables:  dict[str, Any]   #: Variables and type aliases.
	_functions:  dict[str, Any]   #: Functions.
	_exceptions: dict[str, type]  #: Exceptions.
	_classes:    dict[str, type]  #: Classes.
	_missing:    list[str]        #: Names listed as public, which the module doesn't have.

	def __init__(self, module: ModuleType) -> None:
		"""
		Sort the public members of a module by their kind.

		:param module: The imported module.
		"""
		super().__init__()

		self._variables =  variables = {}
		self._functions =  functions = {}
		self._exceptions = exceptions = {}
		self._classes =    classes = {}
		self._missing =    missing = []

		for name in getattr(module, "__api__", getattr(module, "__all__", ())):
			try:
				member = getattr(module, name)
			except AttributeError:
				missing.append(name)
				continue

			if isfunction(member):
				functions[name] = member
			elif not isclass(member):
				variables[name] = member
			elif issubclass(member, Exception):
				exceptions[name] = member
			else:
				classes[name] = member

	def IterateBases(self) -> Iterator[type]:
		"""
		Iterate the classes, the exceptions and their base-classes.

		:returns: A generator of classes. A base-class of several classes is returned several times.
		"""
		for cls in (*self._classes.values(), *self._exceptions.values()):
			yield from cls.__mro__


@export
class APIPages(SourcePages[APIModule]):
	"""
	The pages of one package: a page per module.
	"""

	_DOMAIN:   ClassVar[str] =                 "py"  #: The pages' objects belong to the Python domain.
	_pages:    ClassVar[dict[str, APIPages]] = {}    #: The pages of every package, by the package's name.
	_packages: ClassVar[list[APIPackage]] =    []    #: The packages declared in :file:`conf.py`.

	@classmethod
	def CheckConfiguration(cls, sphinxApplication: Sphinx, sphinxConfiguration: Config) -> None:
		"""
		Call-back for Sphinx' ``config-inited`` event: check and read ``pyTooling_APIPages_Packages``.

		:param sphinxApplication:   Sphinx application instance.
		:param sphinxConfiguration: Sphinx configuration instance.
		:raises APIPagesError:      If the configuration of a package is wrong.
		:raises APIPagesError:      If the extension ``sphinx.ext.autodoc`` isn't loaded.
		"""
		root = Path(sphinxApplication.confdir)
		cls._packages = packages = [
			APIPackage.Parse(f"conf.py: {PACKAGES_CONFIG}:[{name}]", name, values, root)
			for name, values in sphinxConfiguration[PACKAGES_CONFIG].items()
		]
		if len(packages) == 0:
			return

		if "sphinx.ext.autodoc" not in sphinxApplication.extensions:
			ex = APIPagesError(f"conf.py: {PACKAGES_CONFIG}: Extension 'sphinx.ext.autodoc' is not loaded.")
			ex.add_note("Add 'sphinx.ext.autodoc' to 'extensions'.")
			raise ex

		# the event exists only, if 'sphinx.ext.autodoc' is loaded
		sphinxApplication.connect("autodoc-skip-member", cls.SkipMember)

	@classmethod
	def CreatePages(cls, sphinxApplication: Sphinx) -> None:
		"""
		Call-back for Sphinx' ``builder-inited`` event: search the modules and register their pages.

		:param sphinxApplication: Sphinx application instance.
		:raises APIPagesError:    If a page needs an inheritance diagram, but no extension provides the directive. |br|
		                          Add ``sphinx.ext.inheritance_diagram`` to ``extensions``, or set option ``inheritance`` to
		                          ``False``.
		"""
		cls._pages = {}
		# a namespace package has no file: its page is read again, if the configuration changed
		configurationFile = Path(sphinxApplication.confdir) / "conf.py"
		for package in cls._packages:
			pages = cls(package._name, package._pages, configurationFile, [("mod", package.ReadModules())])
			pages.Register(sphinxApplication.env)
			cls._pages[package._name] = pages

			if any(
				options._inheritance for _, module in pages._documents.values()
				for options in (module._options._classes, module._options._exceptions)
			) and not is_directive_registered("inheritance-diagram"):
				ex = APIPagesError(
					f"conf.py: {PACKAGES_CONFIG}:[{package._name}]: Directive 'inheritance-diagram' is not registered."
				)
				ex.add_note("Add 'sphinx.ext.inheritance_diagram' to 'extensions', or set 'inheritance' to 'False'.")
				raise ex

	@classmethod
	def SkipMember(
		cls, sphinxApplication: Sphinx, what: str, name: str, member: Any, skip: bool, options: Any
	) -> Nullable[bool]:
		"""
		Call-back for Sphinx' ``autodoc-skip-member`` event: skip a member defined in a module named by option ``skip``.

		:param sphinxApplication: Sphinx application instance.
		:param what:              Kind of the object the member belongs to, e.g. ``class``.
		:param name:              Name of the member.
		:param member:            The member.
		:param skip:              Whether autodoc skips the member already.
		:param options:           The options of the autodoc directive.
		:returns:                 ``True`` to skip the member, ``None`` to leave the decision to autodoc.
		"""
		docName = sphinxApplication.env.current_document.docname
		if not isinstance(pages := cls._pagesOfDocument.get(docName, None), APIPages):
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

	def _Name(self, entity: APIModule) -> str:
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

	def _Source(self, entity: APIModule) -> Path:
		"""
		Return a module's file, or :file:`conf.py` for a module without file.

		:param entity: The module.
		:returns:      The page's source file.
		"""
		return self._source if entity._file is None else entity._file

	def _Children(self, roleName: str, entity: APIModule) -> Iterable[tuple[str, APIModule]]:
		"""
		Return a package's modules.

		:param roleName: The role referring to the object: ``mod``.
		:param entity:   The module.
		:returns:        The modules as ``(role name, object)`` pairs.
		"""
		return [("mod", module) for module in entity._modules]

	def _Text(self, env: BuildEnvironment, docName: str, roleName: str, entity: APIModule) -> str:
		"""
		Write a module's page: its doc-string, its modules, a list of its public members, and their descriptions.

		A module, which can't be imported, gets a page with its name and its modules.

		:param env:      The build environment, whose current document is the page.
		:param docName:  Name of the page's document.
		:param roleName: The role referring to the object: ``mod``.
		:param entity:   The module.
		:returns:        The page as reStructuredText.
		"""
		options = entity._options
		title =   entity._name if options._title is None else options._title
		members = self._Import(env, docName, entity)

		lines = ["=" * len(title), title, "=" * len(title), ""]
		if members is not None:
			lines += [f".. automodule:: {entity._name}", ""]

		if len(entity._modules) > 0:
			lines += ["**Submodules**", "", ".. toctree::", "   :maxdepth: 1", ""]
			lines += [f"   /{self._docNames[id(module)]}" for module in entity._modules]
			lines.append("")

		if members is None:
			return "\n".join(lines)

		lines += [f".. currentmodule:: {entity._name}", ""]
		kinds = (
			("Variables",  "data", members._variables),
			("Functions",  "func", members._functions),
			("Exceptions", "exc",  members._exceptions),
			("Classes",    "class", members._classes)
		)

		for heading, role, objects in kinds:
			if len(objects) > 0:
				lines += [f"**{heading}**", ""]
				if role == "data":
					lines += [f"- :py:data:`{name}`" for name in objects]
				else:
					lines += [f"- :py:{role}:`{name}`:\n  {self._Summary(value)}\n" for name, value in objects.items()]
				lines.append("")

		for heading, _, objects in kinds:
			if len(objects) > 0:
				lines += ["-" * 21, "", f"**{heading}**", ""]
				for name, value in objects.items():
					if heading == "Variables":
						lines += self._Variable(name, value, options)
					elif heading == "Functions":
						lines += [f".. autofunction:: {name}", ""]
					elif heading == "Exceptions":
						lines += self._Class("autoexception", name, value, options._exceptions)
					else:
						lines += self._Class("autoclass", name, value, options._classes)

		return "\n".join(lines)

	def _Import(self, env: BuildEnvironment, docName: str, entity: APIModule) -> Nullable[PublicMembers]:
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
				location=docName, type="pyTooling", subtype="api_pages"
			)
			return None

		importedFile = getattr(module, "__file__", None)
		if entity._file is not None and importedFile is not None and Path(importedFile).resolve() != entity._file:
			logger.warning(
				f"Module '{entity._name}' was imported from '{importedFile}', not from '{entity._file}'.",
				location=docName, type="pyTooling", subtype="api_pages"
			)

		members = PublicMembers(module)
		for name in members._missing:
			logger.warning(
				f"Module '{entity._name}' lists '{name}' as public, but doesn't have it.",
				location=docName, type="pyTooling", subtype="api_pages"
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
	def _Summary(member: Any) -> str:
		"""
		Return the first paragraph of a doc-string.

		:param member: The documented object.
		:returns:      The paragraph as one line.
		"""
		if (documentation := getdoc(member)) is None:
			return "Undocumented."

		return " ".join(line.strip() for line in documentation.strip().partition("\n\n")[0].splitlines())

	@staticmethod
	def _Variable(name: str, value: Any, options: ModuleOptions) -> list[str]:
		"""
		Describe a variable.

		The value is written without memory addresses, and a dictionary in its own order, so each build writes the same
		text.

		:param name:    The variable's name.
		:param value:   The variable's value.
		:param options: The options of the module.
		:returns:       Lines of reStructuredText.
		"""
		lines = [f".. autodata:: {name}", "   :annotation:", ""]
		# autodoc describes a type alias by a text of its own
		if options._variableValue and not callable(value):
			text = MEMORY_ADDRESS.sub("", pformat(value, sort_dicts=False))
			lines += ["   .. code-block:: text", "", indent(text, "      "), ""]

		return lines

	@staticmethod
	def _Class(directive: str, name: str, cls: type, options: ClassOptions) -> list[str]:
		"""
		Describe a class or an exception.

		:param directive: The directive: ``autoclass`` or ``autoexception``.
		:param name:      The class' name in the module.
		:param cls:       The class.
		:param options:   The options of the classes or exceptions.
		:returns:         Lines of reStructuredText.
		"""
		lines = [f".. {directive}:: {name}"]
		if cls.__name__ != name:
			# autodoc describes a second name of a class as 'alias of ...', without members
			return [*lines, ""]

		lines += [f"   {option}" for option in options.DirectiveOptions()]
		lines.append("")
		if options._inheritance:
			lines += ["   .. rubric:: Inheritance", f"   .. inheritance-diagram:: {name}", "      :parts: 1"]
			if name.startswith("_"):
				lines.append("      :private-bases:")
			lines.append("")

		return lines
