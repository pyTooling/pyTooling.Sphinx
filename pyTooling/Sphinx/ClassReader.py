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
Reads a class from its source into the model of :mod:`pyTooling.Sphinx.ClassModel`.

**The source is parsed, not imported.** So the annotations are read as they are *written* (``Nullable[str]``, not the
``Optional[str]`` an import would resolve it to), the members are in the order of the file, and a metaclass such as
:class:`~pyTooling.MetaClasses.ExtendedType` can't hide a member behind a descriptor it installed.

.. code-block:: python

   host = ClassReader("pyTooling.URI.Host").Read()
   print([member.Name for member in host.Properties])  # ['Hostname', 'UnicodeHostname', 'Port']

:class:`ClassGraphReader` reads several classes, and connects their fields and properties with the classes they refer
to:

.. code-block:: python

   classes = ClassGraphReader().Read(("pyTooling.Table.RowGroup", "pyTooling.Table.Row"))
   rows =    classes[0].Properties[0]
   print(rows.Name, rows.References[0] is classes[1])  # Rows True

.. seealso::

   :class:`~pyTooling.Sphinx.ClassModel.ClassInterface`
      |rarr| The model of a class.
"""
from __future__                  import annotations

import builtins
from ast                         import AST, AnnAssign, Assign, AsyncFunctionDef, Attribute, Call, ClassDef, \
                                        Constant, FunctionDef, Import, ImportFrom, Module, Name, Subscript, Tuple, \
                                        iter_child_nodes, parse, unparse, walk
from fnmatch                     import fnmatchcase
from importlib.util              import find_spec, resolve_name
from pathlib                     import Path
from re                          import sub as re_sub
from sys                         import stdlib_module_names
from tokenize                    import open as openSource
from typing                      import Any, ClassVar, Generator, Iterable, Optional as Nullable, Sequence, Union

from pyTooling.Common            import getFullyQualifiedName
from pyTooling.Decorators        import export, readonly
from pyTooling.MetaClasses       import ExtendedType
from pyTooling.Sphinx.ClassModel import ClassInterface, ClassKind, FieldMember, MemberSelection, MethodKind, \
                                        MethodMember, PropertyMember, ReferenceMixin, Variable


__all__ = ["Function"]

Function = Union[FunctionDef, AsyncFunctionDef]
"""Definition of a function or a method."""


@export
class ParsedSources(metaclass=ExtendedType, slots=True):
	"""Python source files, of which each is read and parsed once."""

	_modules: dict[Path, tuple[str, Module]]                    #: The text and the parsed module of each file.
	_imports: dict[Path, dict[str, tuple[str, Nullable[str]]]]  #: Per file, what an imported name refers to.

	def __init__(self) -> None:
		"""Initializes an empty collection of source files."""
		self._modules = {}
		self._imports = {}

	@readonly
	def Files(self) -> tuple[Path, ...]:
		"""
		Read-only property to return the files read so far (:attr:`_modules`).

		:returns: A tuple containing the files, in the order they were read.
		"""
		return tuple(self._modules)

	def Read(self, sourceFile: Path) -> tuple[str, Module]:
		"""
		Read and parse a file, if it wasn't read before.

		:param sourceFile:   The file.
		:returns:            A 2-tuple consisting of:

		                     * The text of the file.
		                     * The parsed module.
		:raises ValueError:  If parameter 'sourceFile' is None.
		:raises TypeError:   If parameter 'sourceFile' is not of type :class:`~pathlib.Path`.
		:raises OSError:     If the file can't be read.
		:raises SyntaxError: If the file can't be parsed.
		"""
		if sourceFile is None:
			raise ValueError("Parameter 'sourceFile' is None.")
		elif not isinstance(sourceFile, Path):
			ex = TypeError("Parameter 'sourceFile' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sourceFile)}'.")
			raise ex

		if sourceFile not in self._modules:
			# the encoding is UTF-8, unless a byte order mark or a comment states another one
			with openSource(sourceFile) as file:
				text = file.read()

			self._modules[sourceFile] = (text, parse(text))

		return self._modules[sourceFile]

	def _FindImport(self, sourceFile: Path, package: str, name: str) -> Nullable[str]:
		"""
		Return what an imported name of a module refers to.

		:param sourceFile:   The file of the module.
		:param package:      Name of the package, a relative import refers to.
		:param name:         The name in the module.
		:returns:            The dotted name of the imported module, or of the class with its module; ``None``, if the name
		                     isn't imported.
		:raises ImportError: If a relative import leads out of the package.
		:raises OSError:     If the file can't be read.
		:raises SyntaxError: If the file can't be parsed.
		"""
		if sourceFile not in self._imports:
			_, module =                 self.Read(sourceFile)
			self._imports[sourceFile] = imports = {}
			for statement in walk(module):
				if isinstance(statement, ImportFrom):
					origin = f"{'.' * statement.level}{statement.module or ''}"
					for alias in statement.names:
						imports.setdefault(alias.asname or alias.name, (origin, alias.name))
				elif isinstance(statement, Import):
					for alias in statement.names:
						firstName = alias.name.partition(".")[0]
						imports.setdefault(alias.asname or firstName, (firstName if alias.asname is None else alias.name, None))

		if (imported := self._imports[sourceFile].get(name, None)) is None:
			return None

		origin, member = imported
		return origin if member is None else f"{resolve_name(origin, package)}.{member}"


@export
class ClassReader(metaclass=ExtendedType, slots=True):
	"""
	Finds the source of a class, and reads its members.

	A field is an annotated name in the body of the class without a value; in a ``dataclass``, also one with a value. Any
	other name with a value is a class variable. A field without annotation, which is only assigned in a method, isn't
	found.
	"""

	_PROPERTY_DECORATORS: ClassVar[tuple[str, ...]] = (
		"property", "readonly", "cached_property"
	)  #: Decorators marking a function as a property's getter.
	_ABSTRACT_DECORATORS: ClassVar[tuple[str, ...]] = (
		"abstractmethod", "mustoverride", "notimplemented"
	)  #: Decorators marking a method, which a derived class has to override.
	_ENUMERATION_BASES:   ClassVar[tuple[str, ...]] = (
		"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "StringEnum"
	)  #: Base classes of an enumeration.
	_STANDARD_MODULES:    ClassVar[frozenset[str]] =  stdlib_module_names | {
		"typing_extensions"
	}  #: Modules of Python's standard library, and the one with names of its later versions.
	_SELF_TYPES:          ClassVar[tuple[str, ...]] = (
		"typing.Self", "typing_extensions.Self"
	)  #: Names of the type, which is the class itself.
	_OPAQUE_TYPES:        ClassVar[tuple[str, ...]] = (
		"Callable", "Literal"
	)  #: Types, whose brackets name no type of a stored object.
	_UNLINKED_MODULES:    ClassVar[tuple[str, ...]] = (
		"typing", "typing_extensions"
	)  #: Modules, whose names describe a type rather than being one, like ``Optional``.

	_dottedName: str            #: Name of the class with its module.
	_moduleName: str            #: Name of the module.
	_sources:    ParsedSources  #: The files read so far.
	_sourceFile: Path           #: File of the class.
	_source:     str            #: Content of the file.
	_definition: ClassDef       #: Definition of the class.

	def __init__(self, dottedName: str, sources: Nullable[ParsedSources] = None) -> None:
		"""
		Initializes a reader by finding a class.

		:param dottedName:   Name of the class with its module.
		:param sources:      Optional, the files read before, to which each file read by this reader is added. Default:
		                     ``None``, no files.
		:raises ValueError:  If parameter 'dottedName' is None.
		:raises TypeError:   If parameter 'dottedName' is not of type :class:`str`.
		:raises TypeError:   If parameter 'sources' is not of type :class:`ParsedSources`.
		:raises ValueError:  If no module or class of this name is found.
		:raises OSError:     If the module's file can't be read.
		:raises SyntaxError: If the module's file can't be parsed.
		"""
		if dottedName is None:
			raise ValueError("Parameter 'dottedName' is None.")
		elif not isinstance(dottedName, str):
			ex = TypeError("Parameter 'dottedName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dottedName)}'.")
			raise ex

		if sources is not None and not isinstance(sources, ParsedSources):
			ex = TypeError("Parameter 'sources' is not of type 'ParsedSources'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(sources)}'.")
			raise ex

		self._sourceFile, classPath = self.SplitDottedName(dottedName)
		self._dottedName = dottedName
		self._moduleName = dottedName.removesuffix(f".{'.'.join(classPath)}")
		self._sources =    ParsedSources() if sources is None else sources
		self._source, tree = self._sources.Read(self._sourceFile)
		self._definition = self.FindClass(tree, classPath)

	@readonly
	def DottedName(self) -> str:
		"""
		Read-only property to access the name of the class with its module (:attr:`_dottedName`).

		:returns: The name.
		"""
		return self._dottedName

	@readonly
	def SourceFile(self) -> Path:
		"""
		Read-only property to access the file of the class (:attr:`_sourceFile`).

		:returns: The file.
		"""
		return self._sourceFile

	def Read(self) -> ClassInterface:
		"""
		Read the class with each of its members.

		:returns: The model of the class.
		"""
		definition = self._definition
		source =     self._source
		functions =  [
			(statement, [self.DecoratorName(decorator) for decorator in statement.decorator_list])
			for statement in definition.body if isinstance(statement, (FunctionDef, AsyncFunctionDef))
		]
		classDecorators = [self.DecoratorName(decorator) for decorator in definition.decorator_list]
		isAbstract =      "abstractclass" in classDecorators or any(
			name in self._ABSTRACT_DECORATORS for _, decorators in functions for name in decorators
		)
		classInterface = ClassInterface(
			definition.name,
			self._FindKind(classDecorators),
			(self.RenderExpression(base, source) for base in definition.bases),
			isAbstract,
			self._dottedName
		)

		for statement in definition.body:
			if (variable := self._ReadVariable(statement, "dataclass" in classDecorators)) is not None:
				classInterface.AddMember(variable)

		changeable = {function.name for function, decorators in functions if "setter" in decorators}
		for function, decorators in functions:
			returnType = None if function.returns is None else self.RenderExpression(function.returns, source)
			if any(name in self._PROPERTY_DECORATORS for name in decorators):
				classInterface.AddMember(PropertyMember(function.name, returnType, function.name not in changeable))
			elif "setter" not in decorators and "deleter" not in decorators:
				kind =       next((kind for kind in MethodKind if kind.value in decorators), MethodKind.Instance)
				parameters = self.ReadParameters(function, source)
				classInterface.AddMember(MethodMember(
					function.name,
					parameters if kind is MethodKind.Static else parameters[1:],
					returnType,
					kind,
					any(name in self._ABSTRACT_DECORATORS for name in decorators)
				))

		return classInterface

	def FindAncestors(self) -> tuple[tuple[ClassReader, ...], tuple[str, ...]]:
		"""
		Find the base classes, and the base classes of these, through the imports of their modules.

		The built-in classes and the ones of Python's standard library are left out.

		:returns: A 2-tuple consisting of:

		          * A tuple containing a reader per class, in the order Python looks for a member.
		          * A tuple containing the names of the base classes, which weren't found.
		"""
		ancestors: list[ClassReader] = []
		missing:   list[str] =         []

		def collect(reader: ClassReader, derived: tuple[str, ...]) -> None:
			"""
			Nested function for recursion.

			:param reader:  The class, whose base classes are found.
			:param derived: Names of the classes derived from the base classes.
			"""
			derived = (*derived, reader._dottedName)
			for expression in reader._definition.bases:
				name = reader.RenderExpression(
					expression.value if isinstance(expression, Subscript) else expression, reader._source
				)
				try:
					base = reader._FindBase(name)
				except (ImportError, OSError, SyntaxError, ValueError):
					missing.append(name)
					continue

				if base is None:
					continue
				elif base._dottedName in derived:
					missing.append(name)
					continue

				ancestors.append(base)
				collect(base, derived)

		collect(self, ())
		# a class reached by several ways is behind each class derived from it
		ordered = {ancestor._dottedName: ancestor for ancestor in reversed(ancestors)}

		return tuple(reversed(ordered.values())), tuple(dict.fromkeys(missing))

	def _FindBase(self, name: str) -> Nullable[ClassReader]:
		"""
		Find a base class.

		:param name:         Name of the base class, as it's written in the source.
		:returns:            The reader of the base class, or ``None``, if it's a built-in class or one of Python's standard
		                     library.
		:raises ValueError:  If the class isn't found.
		:raises ImportError: If a relative import leads out of the package.
		:raises OSError:     If a module's file can't be read.
		:raises SyntaxError: If a module's file can't be parsed.
		"""
		# a class can have the name of its imported base class
		dottedName, definition = self._FindDefinition(f"{self._moduleName}.{name}", self._definition)
		if definition is None:
			return None
		elif not isinstance(definition, ClassDef):
			raise ValueError(f"'{name}' is no class.")

		return ClassReader(dottedName, self._sources)

	def FindTypes(self, typeName: str) -> tuple[tuple[ClassReader, ...], tuple[str, ...]]:
		"""
		Find the classes a type refers to, through the imports of the modules, and through aliases.

		These are the class itself, the classes in brackets like in ``dict[str, Row]``, and the alternatives of a union. A
		quoted type is read, too, and ``Self`` is this class. The built-in classes and the ones of Python's standard library
		are left out. A ``Callable``, a ``Literal`` and a type variable refer to no class.

		:param typeName:     The type, as it's written in the source of this class.
		:returns:            A 2-tuple consisting of:

		                     * A tuple containing a reader per class, in the order they are named.
		                     * A tuple containing the names, which weren't found.
		:raises ValueError:  If parameter 'typeName' is None.
		:raises TypeError:   If parameter 'typeName' is not of type :class:`str`.
		:raises SyntaxError: If parameter 'typeName' is no expression.
		"""
		if typeName is None:
			raise ValueError("Parameter 'typeName' is None.")
		elif not isinstance(typeName, str):
			ex = TypeError("Parameter 'typeName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(typeName)}'.")
			raise ex

		definition = self._definition
		variables =  {parameter.name for parameter in getattr(definition, "type_params", ())}
		nested =     {statement.name for statement in definition.body if isinstance(statement, ClassDef)}
		classes:     dict[str, ClassReader] = {}
		missing:     list[str] =              []
		aliases:     set[str] =               set()

		def collect(expression: AST, moduleName: str) -> None:
			"""
			Nested function for recursion.

			:param expression: The type.
			:param moduleName: Name of the module, in which the type is written.
			"""
			for name in self._IterateNames(expression):
				firstName = name.partition(".")[0]
				if firstName in variables:
					continue

				try:
					dottedName, found = self._FindDefinition(
						f"{self._dottedName if firstName in nested else moduleName}.{name}"
					)
					if isinstance(found, ClassDef):
						classes[dottedName] = ClassReader(dottedName, self._sources)
				except (ImportError, OSError, SyntaxError, ValueError):
					missing.append(name)
					continue

				if found is None:
					if dottedName in self._SELF_TYPES:
						classes[self._dottedName] = self
				elif not isinstance(found, ClassDef) and dottedName not in aliases:
					aliases.add(dottedName)
					collect(found, dottedName.rpartition(".")[0])

		collect(parse(typeName, mode="eval").body, self._moduleName)

		return tuple(classes.values()), tuple(dict.fromkeys(missing))

	def FindTypeNames(self, typeName: str) -> dict[str, tuple[str, ...]]:
		"""
		Find the names, by which a documentation can describe the types and classes named in a type.

		Each name is followed through the imports of the modules to its definition, and through an alias. Left out are the
		built-in types, the names of module :mod:`typing`, type variables of the class, and the values of a ``Literal``.

		:param typeName:    The type or base class, as it's written in the source of this class. The name of this class is
		                    the one of a base class of the same name.
		:returns:           A dictionary. Its keys are names in the type. Its values are tuples containing the name with the
		                    module defining it, the class behind an alias, and the name as this class' module imports it, if
		                    they differ.
		:raises ValueError: If parameter 'typeName' is None.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		"""
		if typeName is None:
			raise ValueError("Parameter 'typeName' is None.")
		elif not isinstance(typeName, str):
			ex = TypeError("Parameter 'typeName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(typeName)}'.")
			raise ex

		try:
			expression = parse(typeName, mode="eval").body
		except SyntaxError:
			return {}

		names = {}
		for name in self._IterateNames(expression, ("Literal", )):
			if name not in names and len(dottedNames := self._FindDottedNames(name)) > 0:
				names[name] = dottedNames

		return names

	def _FindDottedNames(self, name: str) -> tuple[str, ...]:
		"""
		Find the names, by which a documentation can describe a type or class.

		:param name: The name, as it's written in the source of this class.
		:returns:    A tuple containing the name with the module defining it, the class behind an alias, and the name as
		             this class' module imports it, if they differ. It's empty for a built-in type, a name of module
		             :mod:`typing`, a type variable of the class, and a name, which isn't found.
		"""
		definition = self._definition
		firstName =  name.partition(".")[0]
		if any(parameter.name == firstName for parameter in getattr(definition, "type_params", ())):
			return ()
		elif any(isinstance(statement, ClassDef) and statement.name == firstName for statement in definition.body):
			return (f"{self._dottedName}.{name}", )

		dottedNames = []
		try:
			dottedName, found = self._FindDefinition(f"{self._moduleName}.{name}", definition)
			if found is not None or not hasattr(builtins, dottedName.rpartition(".")[2]):
				dottedNames.append(dottedName)

			if isinstance(found, (Name, Attribute)):
				# an alias like '_Path = Path'
				dottedName, _ = self._FindDefinition(f"{dottedName.rpartition('.')[0]}.{unparse(found)}")
				dottedNames.append(dottedName)
		except (ImportError, OSError, SyntaxError, ValueError):
			# a package, which isn't installed, can be described in another documentation
			pass

		isPackage = self._sourceFile.name == "__init__.py"
		package =   self._moduleName if isPackage else self._moduleName.rpartition(".")[0]
		try:
			if (origin := self._sources._FindImport(self._sourceFile, package, firstName)) is not None:
				dottedNames.append(f"{origin}{name.removeprefix(firstName)}")
		except ImportError:
			# a relative import, which leads out of the package
			pass

		return tuple(
			dottedName for dottedName in dict.fromkeys(dottedNames)
			if dottedName.partition(".")[0] not in self._UNLINKED_MODULES
		)

	@classmethod
	def _IterateNames(
		cls,
		expression: AST,
		opaque:     tuple[str, ...] = _OPAQUE_TYPES
	) -> Generator[str, None, None]:
		"""
		Iterate the names, a type consists of.

		:param expression: The type.
		:param opaque:     Optional, names of types left out with what's in their brackets. Default:
		                   :attr:`_OPAQUE_TYPES`.
		:returns:          A generator to iterate the names, which can be dotted names.
		"""
		if isinstance(expression, (Name, Attribute)):
			yield unparse(expression)
		elif isinstance(expression, Constant):
			if isinstance(expression.value, str):
				try:
					quoted = parse(expression.value.strip(), mode="eval").body
				except SyntaxError:
					yield expression.value
				else:
					yield from cls._IterateNames(quoted, opaque)
		elif isinstance(expression, Subscript):
			name = cls.DecoratorName(expression)
			if name not in opaque:
				yield from cls._IterateNames(expression.value, opaque)
				isAnnotated = name == "Annotated" and isinstance(expression.slice, Tuple)
				yield from cls._IterateNames(expression.slice.elts[0] if isAnnotated else expression.slice, opaque)
		elif not isinstance(expression, Call):
			for child in iter_child_nodes(expression):
				yield from cls._IterateNames(child, opaque)

	def _FindDefinition(self, dottedName: str, ignored: Nullable[ClassDef] = None) -> tuple[str, Nullable[AST]]:
		"""
		Find what a name in a module refers to, by following the imports to the module defining it.

		:param dottedName:   The name behind the name of the module.
		:param ignored:      Optional, a class, which the name doesn't refer to. Default: ``None``, no class.
		:returns:            A 2-tuple consisting of:

		                     * The name behind the name of the module defining it.
		                     * The definition of the class, or the outermost one of a nested class, or the value assigned to
		                       the name; ``None`` for a built-in name, and for one of Python's standard library or of a
		                       compiled module.
		:raises ValueError:  If the name isn't found.
		:raises ImportError: If a relative import leads out of the package.
		:raises OSError:     If a module's file can't be read.
		:raises SyntaxError: If a module's file can't be parsed.
		"""
		name =    dottedName
		visited = set()
		while dottedName not in visited:
			visited.add(dottedName)
			if dottedName.partition(".")[0] in self._STANDARD_MODULES:
				return dottedName, None

			sourceFile, classPath = self.SplitDottedName(dottedName)
			_, tree =               self._sources.Read(sourceFile)
			moduleName =            dottedName.removesuffix(f".{'.'.join(classPath)}")
			for statement in tree.body:
				if isinstance(statement, ClassDef):
					if statement.name == classPath[0] and statement is not ignored:
						return dottedName, statement
				elif len(classPath) == 1 and (value := self._AssignedValue(statement, classPath[0])) is not None:
					return dottedName, value

			isPackage = sourceFile.name == "__init__.py"
			package =   moduleName if isPackage else moduleName.rpartition(".")[0]
			if (origin := self._sources._FindImport(sourceFile, package, classPath[0])) is not None:
				dottedName = ".".join((origin, *classPath[1:]))
			elif hasattr(builtins, classPath[0]) or (isPackage and self._IsModule(f"{package}.{classPath[0]}")):
				return dottedName, None

		raise ValueError(f"'{name}' isn't found.")

	@staticmethod
	def _IsModule(name: str) -> bool:
		"""
		Return whether a name is a module of a package. If it has no source file, it's a compiled one.

		:param name: Name of the module with its package.
		:returns:    ``True``, if there is such a module.
		"""
		try:
			return find_spec(name) is not None
		except (ImportError, ValueError):
			return False

	@staticmethod
	def _AssignedValue(statement: AST, name: str) -> Nullable[AST]:
		"""
		Return the value a statement assigns to a name, which can be an alias of a type.

		:param statement: A statement of a module.
		:param name:      The name.
		:returns:         The value, or ``None``, if the statement doesn't assign a value to this name.
		"""
		if isinstance(statement, Assign):
			names = [target.id for target in statement.targets if isinstance(target, Name)]
		else:
			# an annotated name, or a 'type' statement of Python 3.12 or later
			names = [getattr(getattr(statement, "target", None) or getattr(statement, "name", None), "id", None)]

		return getattr(statement, "value", None) if name in names else None

	def _FindKind(self, decorators: Sequence[str]) -> ClassKind:
		"""
		Return what the class is. A warning is critical, if one of its ancestors is.

		:param decorators: Names of the decorators.
		:returns:          The kind of the class.
		"""
		kind = self._KindOf(self._definition, decorators)
		if kind is ClassKind.Warning:
			ancestors, _ = self.FindAncestors()
			if any(ancestor._definition.name.endswith("CriticalWarning") for ancestor in ancestors):
				return ClassKind.CriticalWarning

		return kind

	@classmethod
	def _KindOf(cls, definition: ClassDef, decorators: Sequence[str]) -> ClassKind:
		"""
		Return what a class is, by its decorators, its keywords, its name and the names of its base classes.

		:param definition: The class.
		:param decorators: Names of the decorators.
		:returns:          The kind of the class.
		"""
		bases =   [cls.DecoratorName(base) for base in definition.bases]
		isMixin = any(
			keyword.arg == "mixin" and isinstance(keyword.value, Constant) and keyword.value.value is True
			for keyword in definition.keywords
		)
		if "dataclass" in decorators:
			return ClassKind.DataClass
		elif isMixin or definition.name.endswith("Mixin"):
			return ClassKind.Mixin
		elif any(base in cls._ENUMERATION_BASES for base in bases):
			return ClassKind.Enumeration
		elif not any(base.endswith(("Error", "Exception", "Warning")) for base in bases):
			return ClassKind.Class

		names = (definition.name, *bases)
		if any(name.endswith("CriticalWarning") for name in names):
			return ClassKind.CriticalWarning
		elif any(name.endswith("Warning") for name in names):
			return ClassKind.Warning

		return ClassKind.Exception

	def _ReadVariable(self, statement: AST, isDataClass: bool) -> Nullable[Variable]:
		"""
		Read a field or class variable. The type of a class variable is written without ``ClassVar[...]``.

		:param statement:   A statement in the body of the class.
		:param isDataClass: ``True``, if an annotated name with a value is a field, too.
		:returns:           The field or class variable, or ``None``, if the statement declares none.
		"""
		if isinstance(statement, Assign):
			if len(statement.targets) == 1 and isinstance(target := statement.targets[0], Name):
				return Variable(target.id, None, self.RenderExpression(statement.value, self._source))

			return None
		elif not isinstance(statement, AnnAssign) or not isinstance(statement.target, Name):
			return None

		annotation = statement.annotation
		value =      None if statement.value is None else self.RenderExpression(statement.value, self._source)
		if self.DecoratorName(annotation.value if isinstance(annotation, Subscript) else annotation) == "ClassVar":
			typeName = self.RenderExpression(annotation.slice, self._source) if isinstance(annotation, Subscript) else None
			return Variable(statement.target.id, typeName, value)

		memberType = FieldMember if value is None or isDataClass else Variable
		return memberType(statement.target.id, self.RenderExpression(annotation, self._source), value)

	@staticmethod
	def SplitDottedName(dottedName: str) -> tuple[Path, list[str]]:
		"""
		Split a dotted name into the file its module lives in and the path of class names within it.

		The longest prefix that names a module wins, so a class nested in a class is reachable and a module named like a
		class is not mistaken for one.

		:param dottedName:  Dotted name of the class.
		:returns:           A 2-tuple consisting of:

		                    * The module's source file.
		                    * The class names leading to the class.
		:raises ValueError: If no prefix of the name is an importable module with a source file.
		"""
		parts = dottedName.split(".")
		for position in range(len(parts) - 1, 0, -1):
			moduleName = ".".join(parts[:position])
			try:
				spec = find_spec(moduleName)
			except (ImportError, ValueError):
				continue

			if spec is not None and spec.origin is not None and spec.origin.endswith(".py"):
				return Path(spec.origin), parts[position:]

		raise ValueError(f"No module of '{dottedName}' could be found.")

	@staticmethod
	def FindClass(tree: Module, classPath: list[str]) -> ClassDef:
		"""
		Find a class definition in a parsed module, descending into nested classes.

		:param tree:        The parsed module.
		:param classPath:   The class names leading to the class, outermost first.
		:returns:           The class definition.
		:raises ValueError: If a name of the path is not a class of its parent.
		"""
		body: Sequence[AST] = tree.body
		definition: Nullable[ClassDef] = None

		for name in classPath:
			for statement in body:
				if isinstance(statement, ClassDef) and statement.name == name:
					definition = statement
					body =       statement.body
					break
			else:
				raise ValueError(f"'{name}' is no class of the module or of the class containing it.")

		if definition is None:
			raise ValueError("No class was named.")

		return definition

	@classmethod
	def ReadParameters(cls, function: Function, source: str) -> list[Variable]:
		"""
		Read a function's parameters with their annotations and default values.

		:param function: The function or method to read the parameters of.
		:param source:   The source text the function was parsed from.
		:returns:        The parameters, and the separators ``/`` and ``*``.
		"""
		arguments =  function.args
		positional = [*arguments.posonlyargs, *arguments.args]
		# a default belongs to the *last* parameters, so the list is padded at the front
		defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)

		def read(argument: Any, default: Nullable[AST] = None, prefix: str = "") -> Variable:
			"""
			Nested function reading one parameter.

			:param argument: The parameter.
			:param default:  Optional, the parameter's default value. Default: ``None``, no default value.
			:param prefix:   Optional, ``*`` or ``**`` in front of the name. Default: ``""``.
			:returns:        The parameter as it is declared.
			"""
			return Variable(
				f"{prefix}{argument.arg}",
				None if argument.annotation is None else cls.RenderExpression(argument.annotation, source),
				None if default is None else cls.RenderExpression(default, source)
			)

		parameters = []
		for position, (argument, default) in enumerate(zip(positional, defaults)):
			parameters.append(read(argument, default))
			if len(arguments.posonlyargs) > 0 and position == len(arguments.posonlyargs) - 1:
				parameters.append(Variable("/"))

		if arguments.vararg is not None:
			parameters.append(read(arguments.vararg, prefix="*"))
		elif len(arguments.kwonlyargs) > 0:
			parameters.append(Variable("*"))

		for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults):
			parameters.append(read(argument, default))

		if arguments.kwarg is not None:
			parameters.append(read(arguments.kwarg, prefix="**"))

		return parameters

	@staticmethod
	def DecoratorName(decorator: AST) -> str:
		"""
		Return the name a decorator expression ends in.

		``@readonly`` is a :class:`~ast.Name`, ``@functools.cached_property`` an :class:`~ast.Attribute` and
		``@Duration.setter`` an attribute of a name - all three are answered by their last component. A decorator with
		arguments, and a base class with type parameters, are answered by the name in front of them.

		:param decorator: The decorator expression.
		:returns:         The name the expression ends in, or an empty string for anything else.
		"""
		if isinstance(decorator, (Call, Subscript)):
			decorator = decorator.func if isinstance(decorator, Call) else decorator.value

		return getattr(decorator, "id", None) or getattr(decorator, "attr", None) or ""

	@staticmethod
	def RenderExpression(node: AST, source: str) -> str:
		"""
		Render an expression the way it is **written**, not the way :func:`ast.unparse` would spell it.

		:func:`ast.unparse` normalizes as it goes: ``1.5e-3`` comes back as ``0.0015`` and a double-quoted string comes
		back single-quoted. Reading the source segment instead keeps the literal a reader would find in the file, which
		is the point of rendering from the source at all. An expression spanning several lines is folded onto one.

		:param node:   The expression to render.
		:param source: The source text the expression was parsed from.
		:returns:      The expression as it is written, or :func:`ast.unparse`'s spelling for a node without a position.
		"""
		if getattr(node, "end_lineno", None) is None:
			return unparse(node)

		# faster than ast.get_source_segment, which splits the source character by character; columns are counted in bytes
		lines =     source.split("\n")[node.lineno - 1:node.end_lineno]
		lines[-1] = lines[-1].encode("utf-8")[:node.end_col_offset].decode("utf-8")
		lines[0] =  lines[0].encode("utf-8")[node.col_offset:].decode("utf-8")

		return re_sub(r"\s*\n\s*", " ", "\n".join(lines)).strip()


@export
class ClassGraphReader(metaclass=ExtendedType, slots=True):
	"""
	Reads classes, and connects their fields and properties with the classes they refer to.

	A class is read once, also if it's named, referred to and a base class of another one.
	"""

	_selection: Nullable[MemberSelection]  #: The members, whose types are read, or ``None`` for each member.
	_inherited: bool                       #: ``True``, if the base classes are read, too.
	_typeNames: bool                       #: ``True``, if the types' names in a documentation are found, too.
	_sources:   ParsedSources              #: The files read so far.
	_classes:   dict[str, ClassInterface]  #: The classes read so far by their names with their modules.
	_problems:  list[str]                  #: A message per base class or type, which isn't found.

	def __init__(
		self,
		selection: Nullable[MemberSelection] = None,
		inherited: bool = False,
		typeNames: bool = False
	) -> None:
		"""
		Initializes a reader.

		:param selection:   Optional, the fields and properties, whose types are read. Default: ``None``, each of them.
		:param inherited:   Optional, ``True``, if the base classes are read, too, so the members inherited from them are
		                    known. Default: ``False``.
		:param typeNames:   Optional, ``True``, if the names, by which a documentation can describe the types of the
		                    selected members and the base classes, are found, too. Default: ``False``.
		:raises TypeError:  If parameter 'selection' is not of type :class:`~pyTooling.Sphinx.ClassModel.MemberSelection`.
		:raises ValueError: If parameter 'inherited' is None.
		:raises TypeError:  If parameter 'inherited' is not of type :class:`bool`.
		:raises ValueError: If parameter 'typeNames' is None.
		:raises TypeError:  If parameter 'typeNames' is not of type :class:`bool`.
		"""
		if selection is not None and not isinstance(selection, MemberSelection):
			ex = TypeError("Parameter 'selection' is not of type 'MemberSelection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(selection)}'.")
			raise ex

		for name, flag in (
			("inherited", inherited),
			("typeNames", typeNames)
		):
			if flag is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(flag, bool):
				ex = TypeError(f"Parameter '{name}' is not of type 'bool'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(flag)}'.")
				raise ex

		self._selection = selection
		self._inherited = inherited
		self._typeNames = typeNames
		self._sources =   ParsedSources()
		self._classes =   {}
		self._problems =  []

	@readonly
	def SourceFiles(self) -> tuple[Path, ...]:
		"""
		Read-only property to access the files read so far (:attr:`_sources`).

		:returns: A tuple containing the files of the classes, and the ones of modules, which import a class.
		"""
		return self._sources.Files

	@readonly
	def Problems(self) -> tuple[str, ...]:
		"""
		Read-only property to return what's missing in the classes read so far (:attr:`_problems`).

		:returns: A tuple containing a message per base class, which isn't found, and per type, which isn't found and can
		          lack an edge.
		"""
		return tuple(dict.fromkeys(self._problems))

	def Read(
		self,
		dottedNames: Iterable[str],
		depth:       int = 0,
		exclude:     Nullable[Iterable[str]] = None
	) -> tuple[ClassInterface, ...]:
		"""
		Read classes, and the classes they refer to.

		A field or property refers to a returned class, if its type names this class.

		:param dottedNames:  The names of the classes with their modules.
		:param depth:        Optional, the number of references followed from a named class to further classes. Default:
		                     ``0``, only the named classes are read.
		:param exclude:      Optional, the classes not read as further ones: their names, or their names with their modules,
		                     with the wildcards ``*`` and ``?``. A named class is read in any case. Default: ``None``, no
		                     classes.
		:returns:            A tuple containing the named classes, followed by the further ones, the closest ones first.
		:raises ValueError:  If parameter 'dottedNames' is None.
		:raises TypeError:   If parameter 'dottedNames' is a :class:`str`, not an iterable of names.
		:raises TypeError:   If parameter 'dottedNames' is not iterable.
		:raises ValueError:  If parameter 'depth' is None.
		:raises TypeError:   If parameter 'depth' is not of type :class:`int`.
		:raises ValueError:  If parameter 'depth' is negative.
		:raises TypeError:   If parameter 'exclude' is a :class:`str`, not an iterable of names.
		:raises TypeError:   If parameter 'exclude' is not iterable.
		:raises ValueError:  If no module or class of a name is found.
		:raises OSError:     If a module's file can't be read.
		:raises SyntaxError: If a module's file can't be parsed.
		"""
		if dottedNames is None:
			raise ValueError("Parameter 'dottedNames' is None.")
		elif isinstance(dottedNames, str):
			ex = TypeError("Parameter 'dottedNames' is a string, not an iterable of names.")
			ex.add_note(f"Got value '{dottedNames}'.")
			raise ex
		elif not isinstance(dottedNames, Iterable):
			ex = TypeError("Parameter 'dottedNames' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dottedNames)}'.")
			raise ex

		if depth is None:
			raise ValueError("Parameter 'depth' is None.")
		elif not isinstance(depth, int):
			ex = TypeError("Parameter 'depth' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(depth)}'.")
			raise ex
		elif depth < 0:
			ex = ValueError("Parameter 'depth' is negative.")
			ex.add_note(f"Got value '{depth}'.")
			raise ex

		if exclude is not None:
			if isinstance(exclude, str):
				ex = TypeError("Parameter 'exclude' is a string, not an iterable of names.")
				ex.add_note(f"Got value '{exclude}'.")
				raise ex
			elif not isinstance(exclude, Iterable):
				ex = TypeError("Parameter 'exclude' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(exclude)}'.")
				raise ex

		patterns = () if exclude is None else tuple(exclude)

		def isExcluded(dottedName: str) -> bool:
			"""
			Nested function returning whether a class isn't read as a further one.

			:param dottedName: The name of the class, with or without its module.
			:returns:          ``True``, if a pattern matches the name.
			"""
			names = (dottedName, dottedName.rpartition(".")[2])
			return any(fnmatchcase(name, pattern) for name in names for pattern in patterns)

		readers = {name: ClassReader(name, self._sources) for name in dottedNames}
		level =   list(readers.values())
		references: dict[ReferenceMixin, dict[str, ClassReader]] = {}
		problems:   dict[str, tuple[str, bool]] =                  {}
		for distance in range(depth + 1):
			reached: dict[str, ClassReader] = {}
			for reader in level:
				className = reader._definition.name
				for member, (types, missing) in self._FindReferences(reader).items():
					references[member] = types
					reached.update(
						(name, referred) for name, referred in types.items() if name not in readers and not isExcluded(name)
					)
					for name in missing:
						text = f"Type '{name}' of member '{member.Name}' of class '{className}' isn't found. It has no edge."
						problems.setdefault(text, (name.rpartition(".")[2], distance < depth and not isExcluded(name)))

			if distance < depth:
				readers.update(reached)
				level = list(reached.values())

		for member, types in references.items():
			for name in types:
				if name in readers:
					member.AddReference(self._classes[name])

		# only a type, which can be one of the classes, or which leads to a further one, lacks an edge
		classNames = {self._classes[name].Name for name in readers}
		self._problems.extend(
			problem for problem, (name, isFollowed) in problems.items() if isFollowed or name in classNames
		)

		return tuple(self._classes[name] for name in readers)

	def _FindReferences(
		self,
		reader: ClassReader
	) -> dict[ReferenceMixin, tuple[dict[str, ClassReader], tuple[str, ...]]]:
		"""
		Read a class, and find the classes its selected members refer to.

		:param reader: The reader of the class.
		:returns:      A dictionary of the fields and properties. Its values are 2-tuples consisting of:

		               * A dictionary of the classes: their names with their modules, and their readers.
		               * A tuple containing the names of the types, which weren't found.
		"""
		classInterface = self._ReadClass(reader)
		members =        [(member, reader) for member in (*classInterface.Fields, *classInterface.Properties)]
		if self._inherited:
			ancestors, missing = reader.FindAncestors()
			known =              classInterface.Ancestors
			for ancestor in ancestors:
				if (ancestorInterface := self._ReadClass(ancestor)) not in known:
					classInterface.AddAncestor(ancestorInterface)

			className = classInterface.Name
			self._problems.extend(
				f"Base class '{name}' of class '{className}' isn't found. Its members are missing." for name in missing
			)
			for ancestor, inherited in zip(ancestors, classInterface.InheritedMembers().values()):
				members.extend((member, ancestor) for member in inherited if isinstance(member, ReferenceMixin))

		references = {}
		for member, source in members:
			if member.TypeName is None or (self._selection is not None and not self._selection.Selects(member)):
				continue

			types, missing =     source.FindTypes(member.TypeName)
			references[member] = ({referred.DottedName: referred for referred in types}, missing)

		return references

	def _ReadClass(self, reader: ClassReader) -> ClassInterface:
		"""
		Read a class, if it wasn't read before.

		:param reader: The reader of the class.
		:returns:      The model of the class.
		"""
		name = reader.DottedName
		if name not in self._classes:
			self._classes[name] = classInterface = reader.Read()
			if self._typeNames:
				self._AddTypeNames(reader, classInterface)

		return self._classes[name]

	def _AddTypeNames(self, reader: ClassReader, classInterface: ClassInterface) -> None:
		"""
		Add the names, by which a documentation can describe the types of the selected members and the base classes.

		:param reader:         The reader of the class.
		:param classInterface: The model of the class.
		"""
		typeNames = dict.fromkeys(classInterface.Bases)
		for member in (
			*classInterface.Fields, *classInterface.Variables, *classInterface.Properties, *classInterface.Methods
		):
			if self._selection is not None and not self._selection.Selects(member):
				continue

			elements = (member, *member.Parameters) if isinstance(member, MethodMember) else (member, )
			typeNames.update((element.TypeName, None) for element in elements if element.TypeName is not None)

		for typeName in typeNames:
			for name, dottedNames in reader.FindTypeNames(typeName).items():
				classInterface.AddTypeName(name, dottedNames)
