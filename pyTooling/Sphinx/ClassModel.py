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
The model of a class' public interface: its base classes, class variables, properties and methods.

The directive :rst:dir:`condensed-class` reads it from the source of a class, and :mod:`pyTooling.Sphinx.ClassDrawing`
draws it as a box. A type, a default value and a base class are texts, as they are written in the source.

.. code-block:: python

   host = ClassInterface("Host", ClassKind.Class, ("RootMixin", ))
   host.AddMember(PropertyMember("Port", "Nullable[int]"))
   host.AddMember(MethodMember("Copy", returnType="Host"))

.. seealso::

   :mod:`pyTooling.Sphinx.ClassDrawing`
      |rarr| The drawing of such a class.
"""
from __future__            import annotations

from typing                import Iterable, Optional as Nullable, Union

from pyTooling.Common      import StringEnum, getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType


@export
class ClassKind(StringEnum):
	"""What a class is. A member's value is the name in the header of a box."""

	Class =       "class"        #: Any other class.
	Mixin =       "mixin"        #: A class, which adds a feature to other classes.
	Enumeration = "enumeration"  #: A class listing its values.
	Exception =   "exception"    #: An exception or a warning.


@export
class MethodKind(StringEnum):
	"""What a method is bound to. A member's value is the name of the decorator."""

	Instance = "instance"      #: An object: the first parameter is ``self``.
	Class =    "classmethod"   #: The class: the first parameter is ``cls``.
	Static =   "staticmethod"  #: Nothing.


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
class PropertyMember(BaseMember):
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
class ClassInterface(BaseMember):
	"""The public interface of a class."""

	_kind:       ClassKind             #: What the class is.
	_isAbstract: bool                  #: ``True``, if the class can't be instantiated.
	_bases:      list[str]             #: Names of the base classes.
	_variables:  list[Variable]        #: Class variables, in the order they were added.
	_properties: list[PropertyMember]  #: Properties, likewise.
	_methods:    list[MethodMember]    #: Methods, likewise.

	def __init__(
		self,
		name:       str,
		kind:       ClassKind = ClassKind.Class,
		bases:      Nullable[Iterable[str]] = None,
		isAbstract: bool = False
	) -> None:
		"""
		Initializes the interface of a class without members.

		:param name:        Name of the class.
		:param kind:        Optional, what the class is. Default: ``ClassKind.Class``.
		:param bases:       Optional, names of the base classes. Default: ``None``, no base class.
		:param isAbstract:  Optional, ``True``, if the class can't be instantiated. Default: ``False``.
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

		self._kind =       kind
		self._isAbstract = isAbstract
		self._variables =  []
		self._properties = []
		self._methods =    []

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

	def AddMember(self, member: Union[Variable, PropertyMember, MethodMember]) -> None:
		"""
		Add a class variable, a property or a method.

		:param member:      The member.
		:raises ValueError: If parameter 'member' is None.
		:raises TypeError:  If parameter 'member' is not of type :class:`Variable`, :class:`PropertyMember` or
		                    :class:`MethodMember`.
		"""
		if member is None:
			raise ValueError("Parameter 'member' is None.")
		elif isinstance(member, Variable):
			self._variables.append(member)
		elif isinstance(member, PropertyMember):
			self._properties.append(member)
		elif isinstance(member, MethodMember):
			self._methods.append(member)
		else:
			ex = TypeError("Parameter 'member' is not of type 'Variable', 'PropertyMember' or 'MethodMember'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(member)}'.")
			raise ex
