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
The model of a class: its base classes, fields, class variables, properties and methods.

:mod:`pyTooling.Sphinx.ClassReader` reads it from the source of a Python class, and :mod:`pyTooling.Sphinx.ClassDrawing`
draws it as a box. A type, a default value and a base class are texts, as they are written in the source. The model
doesn't depend on Python, so it can be filled from a record or structure of another language, too.

.. code-block:: python

   host = ClassInterface("Host", ClassKind.Class, ("RootMixin", ))
   host.AddMember(FieldMember("_port", "Nullable[int]"))
   host.AddMember(PropertyMember("Port", "Nullable[int]"))
   host.AddMember(MethodMember("Copy", returnType="Host"))

A field and a property know the classes their type refers to (:class:`ReferenceMixin`), from which a diagram of several
classes gets its edges:

.. code-block:: python

   url =   ClassInterface("URL")
   field = FieldMember("_host", "Nullable[Host]")
   field.AddReference(host)
   url.AddMember(field)

Names, by which a documentation describes the class and the classes named in its types, turn the drawing's texts into
links:

.. code-block:: python

   url = ClassInterface("URL", dottedName="pyTooling.URI.URL")
   url.AddTypeName("Host", ("pyTooling.URI.Host", ))

.. seealso::

   :mod:`pyTooling.Sphinx.ClassReader`
      |rarr| Reads a class from its source.
   :mod:`pyTooling.Sphinx.ClassDrawing`
      |rarr| The drawing of such a class.
"""
from __future__            import annotations

from enum                  import Flag
from fnmatch               import fnmatchcase
from typing                import Iterable, Optional as Nullable, Self, Union

from pyTooling.Common      import StringEnum, getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType


@export
class ClassKind(StringEnum):
	"""What a class is. A member's value is the name in the header of a box."""

	Class =           "class"             #: Any other class.
	DataClass =       "dataclass"         #: A class storing data.
	Mixin =           "mixin"             #: A class, which adds a feature to other classes.
	Enumeration =     "enumeration"       #: A class listing its values.
	Exception =       "exception"         #: An exception, which is raised for an error.
	Warning =         "warning"           #: A warning, which can be ignored.
	CriticalWarning = "critical warning"  #: A warning, which must be handled.


@export
class MethodKind(StringEnum):
	"""What a method is bound to. A member's value is the name of the decorator."""

	Instance = "instance"      #: An object: the first parameter is ``self``.
	Class =    "classmethod"   #: The class: the first parameter is ``cls``.
	Static =   "staticmethod"  #: Nothing.


@export
class Visibility(Flag):
	"""
	For whom a member is meant, by the underscores of its name.

	The members of the enumeration are combined to state, which members of a class are selected.
	"""

	Nothing = 0       #: No member.
	Public =  1 << 0  #: ``Name``: for everyone.
	Friend =  1 << 1  #: ``_name``: for the package.
	Private = 1 << 2  #: ``__name``: for the class itself.
	Dunder =  1 << 3  #: ``__name__``: for Python, e.g. an operator.
	Init =    1 << 4  #: ``__init__``: the initializer.

	Everything = Public | Friend | Private | Dunder | Init  #: Each member.

	@classmethod
	def Of(cls, name: str) -> Self:
		"""
		Return the visibility of a member.

		:param name: Name of the member.
		:returns:    The visibility, exactly one member of the enumeration.
		"""
		if name == "__init__":
			return cls.Init
		elif name.startswith("__"):
			return cls.Dunder if name.endswith("__") and len(name) > 4 else cls.Private

		return cls.Friend if name.startswith("_") else cls.Public

	@classmethod
	def Parse(cls, value: str) -> Self:
		"""
		Read names separated by commas, in any case. ``none`` and ``all`` are no member and each member.

		:param value:       The names.
		:returns:           The visibilities.
		:raises ValueError: If the value has no name, or an unknown one.
		"""
		known = {member.name.lower(): member for member in cls} | {"none": cls.Nothing, "all": cls.Everything}
		names = [name.strip().lower() for name in value.split(",") if name.strip() != ""]
		if len(names) == 0:
			raise ValueError(f"No name given. Known names: {', '.join(known)}.")

		visibility = cls.Nothing
		for name in names:
			if name not in known:
				raise ValueError(f"Unknown name '{name}'. Known names: {', '.join(known)}.")

			visibility |= known[name]

		return visibility


_Visibility = Visibility
"""Alias of the class, as a member has a property of the same name."""


@export
class BaseMember(metaclass=ExtendedType, slots=True):
	"""Base-class of everything having a name and optionally a type in the interface of a class."""

	_name:     str            #: Name of the member.
	_typeName: Nullable[str]  #: The member's type, or ``None``, if the source states none.

	def __init__(self, name: str, typeName: Nullable[str] = None) -> None:
		"""
		Initializes a named member.

		:param name:        Name of the member.
		:param typeName:    Optional, the member's type. Default: ``None``, no type.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

		if typeName is not None and not isinstance(typeName, str):
			ex = TypeError("Parameter 'typeName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(typeName)}'.")
			raise ex

		self._name =     name
		self._typeName = typeName

	@readonly
	def Name(self) -> str:
		"""
		Read-only property to access the member's name (:attr:`_name`).

		:returns: The name.
		"""
		return self._name

	@readonly
	def TypeName(self) -> Nullable[str]:
		"""
		Read-only property to access the member's type (:attr:`_typeName`).

		:returns: The type as written in the source, or ``None``, if the source states none.
		"""
		return self._typeName

	@readonly
	def Visibility(self) -> _Visibility:
		"""
		Read-only property to return for whom the member is meant.

		:returns: The visibility by the underscores of the name.
		"""
		return Visibility.Of(self._name)


@export
class Variable(BaseMember):
	"""
	A class variable, or a parameter of a method.

	The separators ``/`` and ``*`` in a list of parameters are parameters without a type and a value.
	"""

	_value: Nullable[str]  #: The variable's value or the parameter's default value, or ``None``.

	def __init__(self, name: str, typeName: Nullable[str] = None, value: Nullable[str] = None) -> None:
		"""
		Initializes a variable or parameter.

		:param name:        Name of the variable, with ``*`` or ``**`` for a parameter taking any further arguments.
		:param typeName:    Optional, the variable's type. Default: ``None``, no type.
		:param value:       Optional, the variable's value. Default: ``None``, no value.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		:raises TypeError:  If parameter 'value' is not of type :class:`str`.
		"""
		super().__init__(name, typeName)

		if value is not None and not isinstance(value, str):
			ex = TypeError("Parameter 'value' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex

		self._value = value

	@readonly
	def Value(self) -> Nullable[str]:
		"""
		Read-only property to access the value (:attr:`_value`).

		:returns: The value as written in the source, or ``None``, if there is none.
		"""
		return self._value

	def __str__(self) -> str:
		"""
		Return the variable as in a list of parameters.

		:returns: The name, followed by the type and the value, if there are some.
		"""
		if self._typeName is None:
			return self._name if self._value is None else f"{self._name}={self._value}"

		return f"{self._name}: {self._typeName}{'' if self._value is None else f' = {self._value}'}"


@export
class ReferenceMixin(metaclass=ExtendedType, mixin=True):
	"""
	Mixin-class for members, whose type can refer to classes.

	The type is a class itself, or it contains objects of classes, like a list. A diagram has an
	edge from the member to each of these classes, if it shows them.
	"""

	_references: list[ClassInterface]  #: The classes the member's type refers to.

	def __init__(self) -> None:
		"""Initializes a member referring to no class."""
		self._references = []

	@readonly
	def References(self) -> tuple[ClassInterface, ...]:
		"""
		Read-only property to return the classes the member's type refers to (:attr:`_references`).

		:returns: A tuple containing the classes, in the order they were added.
		"""
		return tuple(self._references)

	def AddReference(self, referredClass: ClassInterface) -> None:
		"""
		Add a class the member's type refers to. A class added again is ignored.

		:param referredClass: The class, which can be the class of the member, too.
		:raises ValueError:   If parameter 'referredClass' is None.
		:raises TypeError:    If parameter 'referredClass' is not of type :class:`ClassInterface`.
		"""
		if referredClass is None:
			raise ValueError("Parameter 'referredClass' is None.")
		elif not isinstance(referredClass, ClassInterface):
			ex = TypeError("Parameter 'referredClass' is not of type 'ClassInterface'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(referredClass)}'.")
			raise ex

		if referredClass not in self._references:
			self._references.append(referredClass)


@export
class FieldMember(Variable, ReferenceMixin):
	"""A field, which each object of the class has."""

	def __init__(self, name: str, typeName: Nullable[str] = None, value: Nullable[str] = None) -> None:
		"""
		Initializes a field.

		:param name:        Name of the field.
		:param typeName:    Optional, the field's type. Default: ``None``, no type.
		:param value:       Optional, the field's default value. Default: ``None``, no value.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		:raises TypeError:  If parameter 'value' is not of type :class:`str`.
		"""
		super().__init__(name, typeName, value)
		ReferenceMixin.__init__(self)


@export
class PropertyMember(BaseMember, ReferenceMixin):
	"""A property of a class."""

	_isReadOnly: bool  #: ``True``, if the property has no setter.

	def __init__(self, name: str, typeName: Nullable[str] = None, isReadOnly: bool = True) -> None:
		"""
		Initializes a property.

		:param name:        Name of the property.
		:param typeName:    Optional, the property's type. Default: ``None``, no type.
		:param isReadOnly:  Optional, ``False``, if the property has a setter. Default: ``True``.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises TypeError:  If parameter 'typeName' is not of type :class:`str`.
		:raises ValueError: If parameter 'isReadOnly' is None.
		:raises TypeError:  If parameter 'isReadOnly' is not of type :class:`bool`.
		"""
		super().__init__(name, typeName)
		ReferenceMixin.__init__(self)

		if isReadOnly is None:
			raise ValueError("Parameter 'isReadOnly' is None.")
		elif not isinstance(isReadOnly, bool):
			ex = TypeError("Parameter 'isReadOnly' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isReadOnly)}'.")
			raise ex

		self._isReadOnly = isReadOnly

	@readonly
	def IsReadOnly(self) -> bool:
		"""
		Read-only property to access whether the property can only be read (:attr:`_isReadOnly`).

		:returns: ``False``, if the property has a setter.
		"""
		return self._isReadOnly


@export
class MethodMember(BaseMember):
	"""A method of a class. Its type is the type of its result."""

	_parameters: list[Variable]  #: The parameters without ``self`` or ``cls``.
	_kind:       MethodKind      #: What the method is bound to.
	_isAbstract: bool            #: ``True``, if a derived class has to override the method.

	def __init__(
		self,
		name:       str,
		parameters: Nullable[Iterable[Variable]] = None,
		returnType: Nullable[str] = None,
		kind:       MethodKind = MethodKind.Instance,
		isAbstract: bool = False
	) -> None:
		"""
		Initializes a method.

		:param name:        Name of the method.
		:param parameters:  Optional, the parameters without ``self`` or ``cls``. Default: ``None``, no parameters.
		:param returnType:  Optional, type of the result. Default: ``None``, no type.
		:param kind:        Optional, what the method is bound to. Default: ``MethodKind.Instance``.
		:param isAbstract:  Optional, ``True``, if a derived class has to override the method. Default: ``False``.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises TypeError:  If parameter 'parameters' is not iterable.
		:raises TypeError:  If an element of parameter 'parameters' is not of type :class:`Variable`.
		:raises TypeError:  If parameter 'returnType' is not of type :class:`str`.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`MethodKind`.
		:raises ValueError: If parameter 'isAbstract' is None.
		:raises TypeError:  If parameter 'isAbstract' is not of type :class:`bool`.
		"""
		super().__init__(name)

		self._parameters = parameterList = []
		if parameters is not None:
			if not isinstance(parameters, Iterable):
				ex = TypeError("Parameter 'parameters' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(parameters)}'.")
				raise ex

			for parameter in parameters:
				if not isinstance(parameter, Variable):
					ex = TypeError("An element of parameter 'parameters' is not of type 'Variable'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(parameter)}'.")
					raise ex

				parameterList.append(parameter)

		if returnType is not None and not isinstance(returnType, str):
			ex = TypeError("Parameter 'returnType' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(returnType)}'.")
			raise ex

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, MethodKind):
			ex = TypeError("Parameter 'kind' is not of type 'MethodKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		if isAbstract is None:
			raise ValueError("Parameter 'isAbstract' is None.")
		elif not isinstance(isAbstract, bool):
			ex = TypeError("Parameter 'isAbstract' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isAbstract)}'.")
			raise ex

		self._typeName =   returnType
		self._kind =       kind
		self._isAbstract = isAbstract

	@readonly
	def Parameters(self) -> tuple[Variable, ...]:
		"""
		Read-only property to return the method's parameters (:attr:`_parameters`).

		:returns: A tuple containing the parameters without ``self`` or ``cls``, in the order of the source.
		"""
		return tuple(self._parameters)

	@readonly
	def Kind(self) -> MethodKind:
		"""
		Read-only property to access what the method is bound to (:attr:`_kind`).

		:returns: The method's kind.
		"""
		return self._kind

	@readonly
	def IsAbstract(self) -> bool:
		"""
		Read-only property to access whether a derived class has to override the method (:attr:`_isAbstract`).

		:returns: ``True``, if the method is abstract.
		"""
		return self._isAbstract


@export
class MemberSelection(metaclass=ExtendedType, slots=True):
	"""
	Which members of a class are shown: by their visibility per kind of member, and by their names.

	By default, these are the public class variables and properties, and the public methods, the initializer and the
	methods for Python. Fields aren't shown, as users access the data by properties.
	"""

	_fields:      Visibility             #: The fields shown.
	_variables:   Visibility             #: The class variables shown.
	_properties:  Visibility             #: The properties shown.
	_methods:     Visibility             #: The methods shown.
	_methodKinds: frozenset[MethodKind]  #: What a shown method is bound to.
	_include:     tuple[str, ...]        #: Patterns of names shown in any case.
	_exclude:     tuple[str, ...]        #: Patterns of names never shown.

	def __init__(
		self,
		*,
		fields:      Visibility = Visibility.Nothing,
		variables:   Visibility = Visibility.Public,
		properties:  Visibility = Visibility.Public,
		methods:     Visibility = Visibility.Public | Visibility.Init | Visibility.Dunder,
		methodKinds: Nullable[Iterable[MethodKind]] = None,
		include:     Nullable[Iterable[str]] = None,
		exclude:     Nullable[Iterable[str]] = None
	) -> None:
		"""
		Initializes a selection of members.

		:param fields:      Optional, the fields shown. Default: ``Visibility.Nothing``.
		:param variables:   Optional, the class variables shown. Default: ``Visibility.Public``.
		:param properties:  Optional, the properties shown. Default: ``Visibility.Public``.
		:param methods:     Optional, the methods shown. Default: public ones, the initializer and methods for Python.
		:param methodKinds: Optional, what a shown method is bound to. Default: ``None``, each kind of method.
		:param include:     Optional, names shown in any case, with the wildcards ``*`` and ``?``. Default: ``None``, no
		                    names.
		:param exclude:     Optional, names never shown, with the same wildcards. Default: ``None``, no names.
		:raises ValueError: If parameter 'fields' is None.
		:raises TypeError:  If parameter 'fields' is not of type :class:`Visibility`.
		:raises ValueError: If parameter 'variables' is None.
		:raises TypeError:  If parameter 'variables' is not of type :class:`Visibility`.
		:raises ValueError: If parameter 'properties' is None.
		:raises TypeError:  If parameter 'properties' is not of type :class:`Visibility`.
		:raises ValueError: If parameter 'methods' is None.
		:raises TypeError:  If parameter 'methods' is not of type :class:`Visibility`.
		:raises TypeError:  If parameter 'methodKinds' is not iterable.
		:raises TypeError:  If an element of parameter 'methodKinds' is not of type :class:`MethodKind`.
		:raises TypeError:  If parameter 'include' is a :class:`str`, not an iterable of names.
		:raises TypeError:  If parameter 'exclude' is a :class:`str`, not an iterable of names.
		"""
		for name, value in (
			("fields",     fields),
			("variables",  variables),
			("properties", properties),
			("methods",    methods)
		):
			if value is None:
				raise ValueError(f"Parameter '{name}' is None.")
			elif not isinstance(value, Visibility):
				ex = TypeError(f"Parameter '{name}' is not of type 'Visibility'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if methodKinds is None:
			kinds = frozenset(MethodKind)
		elif not isinstance(methodKinds, Iterable):
			ex = TypeError("Parameter 'methodKinds' is not iterable.")
			ex.add_note(f"Got type '{getFullyQualifiedName(methodKinds)}'.")
			raise ex
		else:
			kinds = frozenset(methodKinds)
			for kind in kinds:
				if not isinstance(kind, MethodKind):
					ex = TypeError("An element of parameter 'methodKinds' is not of type 'MethodKind'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
					raise ex

		for name, patterns in (
			("include", include),
			("exclude", exclude)
		):
			if isinstance(patterns, str):
				ex = TypeError(f"Parameter '{name}' is a string, not an iterable of names.")
				ex.add_note(f"Got value '{patterns}'.")
				raise ex

		self._fields =      fields
		self._variables =   variables
		self._properties =  properties
		self._methods =     methods
		self._methodKinds = kinds
		self._include =     () if include is None else tuple(include)
		self._exclude =     () if exclude is None else tuple(exclude)

	def Selects(self, member: BaseMember) -> bool:
		"""
		Return whether a member is shown.

		:param member: The field, class variable, property or method.
		:returns:      ``True``, if the member is shown.
		"""
		name = member.Name
		if any(fnmatchcase(name, pattern) for pattern in self._exclude):
			return False
		elif any(fnmatchcase(name, pattern) for pattern in self._include):
			return True
		elif isinstance(member, FieldMember):
			selected = self._fields
		elif isinstance(member, Variable):
			selected = self._variables
		elif isinstance(member, PropertyMember):
			selected = self._properties
		elif isinstance(member, MethodMember) and member.Kind in self._methodKinds:
			selected = self._methods
		else:
			return False

		return member.Visibility in selected


@export
class ClassInterface(BaseMember):
	"""The interface of a class with each of its members."""

	_kind:       ClassKind                  #: What the class is.
	_isAbstract: bool                       #: ``True``, if the class can't be instantiated.
	_bases:      list[str]                  #: Names of the base classes.
	_fields:     list[FieldMember]          #: Fields, in the order they were added.
	_variables:  list[Variable]             #: Class variables, likewise.
	_properties: list[PropertyMember]       #: Properties, likewise.
	_methods:    list[MethodMember]         #: Methods, likewise.
	_ancestors:  list[ClassInterface]       #: Classes, whose members are inherited, in Python's order of lookup.
	_dottedName: Nullable[str]              #: Name, by which a documentation describes the class, or ``None``.
	_typeNames:  dict[str, tuple[str, ...]] #: Such names of the types and base classes, by their names in the source.

	def __init__(
		self,
		name:       str,
		kind:       ClassKind = ClassKind.Class,
		bases:      Nullable[Iterable[str]] = None,
		isAbstract: bool = False,
		dottedName: Nullable[str] = None
	) -> None:
		"""
		Initializes the interface of a class without members.

		A documentation describes a class e.g. by its name with the module.

		:param name:        Name of the class.
		:param kind:        Optional, what the class is. Default: ``ClassKind.Class``.
		:param bases:       Optional, names of the base classes. Default: ``None``, no base class.
		:param isAbstract:  Optional, ``True``, if the class can't be instantiated. Default: ``False``.
		:param dottedName:  Optional, name, by which a documentation describes the class. Default: ``None``, no such
		                    name.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises ValueError: If parameter 'kind' is None.
		:raises TypeError:  If parameter 'kind' is not of type :class:`ClassKind`.
		:raises TypeError:  If parameter 'bases' is a :class:`str`, not an iterable of names.
		:raises TypeError:  If parameter 'bases' is not iterable.
		:raises TypeError:  If an element of parameter 'bases' is not of type :class:`str`.
		:raises ValueError: If parameter 'isAbstract' is None.
		:raises TypeError:  If parameter 'isAbstract' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'dottedName' is not of type :class:`str`.
		"""
		super().__init__(name)

		if kind is None:
			raise ValueError("Parameter 'kind' is None.")
		elif not isinstance(kind, ClassKind):
			ex = TypeError("Parameter 'kind' is not of type 'ClassKind'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(kind)}'.")
			raise ex

		self._bases = baseList = []
		if bases is not None:
			if isinstance(bases, str):
				ex = TypeError("Parameter 'bases' is a string, not an iterable of names.")
				ex.add_note(f"Got value '{bases}'.")
				raise ex
			elif not isinstance(bases, Iterable):
				ex = TypeError("Parameter 'bases' is not iterable.")
				ex.add_note(f"Got type '{getFullyQualifiedName(bases)}'.")
				raise ex

			for base in bases:
				if not isinstance(base, str):
					ex = TypeError("An element of parameter 'bases' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(base)}'.")
					raise ex

				baseList.append(base)

		if isAbstract is None:
			raise ValueError("Parameter 'isAbstract' is None.")
		elif not isinstance(isAbstract, bool):
			ex = TypeError("Parameter 'isAbstract' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(isAbstract)}'.")
			raise ex

		if dottedName is not None and not isinstance(dottedName, str):
			ex = TypeError("Parameter 'dottedName' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(dottedName)}'.")
			raise ex

		self._kind =       kind
		self._isAbstract = isAbstract
		self._dottedName = dottedName
		self._typeNames =  {}
		self._fields =     []
		self._variables =  []
		self._properties = []
		self._methods =    []
		self._ancestors =  []

	@readonly
	def Kind(self) -> ClassKind:
		"""
		Read-only property to access what the class is (:attr:`_kind`).

		:returns: The kind of the class.
		"""
		return self._kind

	@readonly
	def IsAbstract(self) -> bool:
		"""
		Read-only property to access whether the class can't be instantiated (:attr:`_isAbstract`).

		:returns: ``True``, if the class is abstract.
		"""
		return self._isAbstract

	@readonly
	def Bases(self) -> tuple[str, ...]:
		"""
		Read-only property to return the base classes (:attr:`_bases`).

		:returns: A tuple containing the names of the base classes, in the order of the source.
		"""
		return tuple(self._bases)

	@readonly
	def Fields(self) -> tuple[FieldMember, ...]:
		"""
		Read-only property to return the fields (:attr:`_fields`).

		:returns: A tuple containing the fields, in the order they were added.
		"""
		return tuple(self._fields)

	@readonly
	def Variables(self) -> tuple[Variable, ...]:
		"""
		Read-only property to return the class variables (:attr:`_variables`).

		:returns: A tuple containing the class variables, in the order they were added.
		"""
		return tuple(self._variables)

	@readonly
	def Properties(self) -> tuple[PropertyMember, ...]:
		"""
		Read-only property to return the properties (:attr:`_properties`).

		:returns: A tuple containing the properties, in the order they were added.
		"""
		return tuple(self._properties)

	@readonly
	def Methods(self) -> tuple[MethodMember, ...]:
		"""
		Read-only property to return the methods (:attr:`_methods`).

		:returns: A tuple containing the methods, in the order they were added.
		"""
		return tuple(self._methods)

	@readonly
	def Ancestors(self) -> tuple[ClassInterface, ...]:
		"""
		Read-only property to return the classes, whose members are inherited (:attr:`_ancestors`).

		:returns: A tuple containing the classes, in the order they were added.
		"""
		return tuple(self._ancestors)

	@readonly
	def DottedName(self) -> Nullable[str]:
		"""
		Read-only property to access the name, by which a documentation describes the class (:attr:`_dottedName`).

		It's e.g. the name with its module.

		:returns: The name, or ``None``, if it isn't known.
		"""
		return self._dottedName

	@readonly
	def TypeNames(self) -> dict[str, tuple[str, ...]]:
		"""
		Read-only property to return the names, by which a documentation describes the types and base classes
		(:attr:`_typeNames`).

		:returns: A new dictionary. Its keys are names as written in the source, its values are tuples containing the names
		          in a documentation.
		"""
		return dict(self._typeNames)

	def AddMember(self, member: Union[FieldMember, Variable, PropertyMember, MethodMember]) -> None:
		"""
		Add a field, a class variable, a property or a method.

		:param member:      The member.
		:raises ValueError: If parameter 'member' is None.
		:raises TypeError:  If parameter 'member' is not of type :class:`FieldMember`, :class:`Variable`,
		                    :class:`PropertyMember` or :class:`MethodMember`.
		"""
		if member is None:
			raise ValueError("Parameter 'member' is None.")
		elif isinstance(member, FieldMember):
			self._fields.append(member)
		elif isinstance(member, Variable):
			self._variables.append(member)
		elif isinstance(member, PropertyMember):
			self._properties.append(member)
		elif isinstance(member, MethodMember):
			self._methods.append(member)
		else:
			ex = TypeError("Parameter 'member' is not of type 'FieldMember', 'Variable', 'PropertyMember' or 'MethodMember'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(member)}'.")
			raise ex

	def AddAncestor(self, ancestor: ClassInterface) -> None:
		"""
		Add a class, whose members are inherited: a base class, or a base class of it.

		The classes are added in the order, in which Python looks for a member.

		:param ancestor:    The class.
		:raises ValueError: If parameter 'ancestor' is None.
		:raises TypeError:  If parameter 'ancestor' is not of type :class:`ClassInterface`.
		"""
		if ancestor is None:
			raise ValueError("Parameter 'ancestor' is None.")
		elif not isinstance(ancestor, ClassInterface):
			ex = TypeError("Parameter 'ancestor' is not of type 'ClassInterface'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(ancestor)}'.")
			raise ex

		self._ancestors.append(ancestor)

	def AddTypeName(self, name: str, dottedNames: Iterable[str]) -> None:
		"""
		Add the names, by which a documentation describes a type or base class.

		A type can be described by the name of the module defining it, or of a module importing it. The name of the class
		itself stands for a base class of the same name: a type of this name is the class.

		:param name:        The name, as it's written in the types of the members or in the list of base classes.
		:param dottedNames: The names in a documentation, the most likely one first.
		:raises ValueError: If parameter 'name' is None.
		:raises TypeError:  If parameter 'name' is not of type :class:`str`.
		:raises ValueError: If parameter 'name' is empty.
		:raises ValueError: If parameter 'dottedNames' is None.
		:raises TypeError:  If parameter 'dottedNames' is a :class:`str`, not an iterable of names.
		:raises TypeError:  If parameter 'dottedNames' is not iterable.
		:raises TypeError:  If an element of parameter 'dottedNames' is not of type :class:`str`.
		"""
		if name is None:
			raise ValueError("Parameter 'name' is None.")
		elif not isinstance(name, str):
			ex = TypeError("Parameter 'name' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(name)}'.")
			raise ex
		elif name == "":
			raise ValueError("Parameter 'name' is empty.")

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

		nameList = []
		for dottedName in dottedNames:
			if not isinstance(dottedName, str):
				ex = TypeError("An element of parameter 'dottedNames' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(dottedName)}'.")
				raise ex

			nameList.append(dottedName)

		self._typeNames[name] = tuple(nameList)

	def InheritedMembers(self) -> dict[ClassInterface, list[BaseMember]]:
		"""
		Return the members inherited from each ancestor.

		Left out are members, which are overridden, and private ones, as Python binds their names to the class.

		:returns: A dictionary of the ancestors. Its values are lists of fields, class variables, properties and methods.
		"""
		known =     {
			member.Name for member in (*self._fields, *self._variables, *self._properties, *self._methods)
		}
		inherited = {}
		for ancestor in self._ancestors:
			members = [
				member
				for member in (*ancestor._fields, *ancestor._variables, *ancestor._properties, *ancestor._methods)
				if member.Name not in known and member.Visibility is not Visibility.Private
			]
			known.update(member.Name for member in members)
			inherited[ancestor] = members

		return inherited
