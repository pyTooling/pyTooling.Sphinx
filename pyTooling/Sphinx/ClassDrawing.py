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
The drawing of a class: a box as in UML, with the class' name, its base classes, and a compartment per kind of member.

.. code-block:: python

   box =    ClassBox(ClassInterface("Host", bases=("RootMixin", )))
   canvas = Canvas2D(YAxisDirection.Down)
   canvas.AddChild(box.Draw())

.. seealso::

   :mod:`pyTooling.Sphinx.ClassModel`
      |rarr| The model of a class.
   :class:`~pyTooling.Cartesian2D.Components.Structure.StructureBox`
      |rarr| The box, from which the box of a class is derived.
"""
from textwrap                                   import shorten
from typing                                     import ClassVar, Iterable, Optional as Nullable

from pyTooling.Cartesian2D.Components.Structure import Compartment, Row, StructureBox, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle
from pyTooling.Cartesian2D.Drawing              import Fill, Font, FontStyle, RGBAColor, TextAlignment
from pyTooling.Common                           import getFullyQualifiedName
from pyTooling.Decorators                       import export, readonly
from pyTooling.Sphinx.ClassModel                import BaseMember, ClassInterface, ClassKind, MemberSelection, \
                                                       MethodKind, MethodMember, PropertyMember, Variable
from pyTooling.Sphinx.SchemaDrawing             import SCHEMA_FONT


@export
class ClassBox(StructureBox):
	"""
	The box of a class: a header with its name and kind, its base classes, and a compartment per kind of member.

	The columns are a member's name, its type or signature, and how it can be used, e.g. ``read-only``. The parameters of
	a method with a long signature are nested rows.
	"""

	_MUTED:         ClassVar[TextStyle] = TextStyle(fill=Fill(RGBAColor(118, 118, 118)))  #: Texts of less importance.
	_RELATION:      ClassVar[TextStyle] = TextStyle(
		Font(SCHEMA_FONT.Family, SCHEMA_FONT.Size, fontStyle=FontStyle.Italic), Fill(RGBAColor(118, 118, 118))
	)  #: The word in front of the base classes.
	_HEADER_FILLS:  ClassVar[dict[ClassKind, Fill]] = {
		ClassKind.Class:           Fill(RGBAColor(0, 114, 178, 0.25)),
		ClassKind.DataClass:       Fill(RGBAColor(0, 158, 115, 0.25)),
		ClassKind.Mixin:           Fill(RGBAColor(204, 121, 167, 0.35)),
		ClassKind.Enumeration:     Fill(RGBAColor(86, 180, 233, 0.35)),
		ClassKind.Exception:       Fill(RGBAColor(213, 94, 0, 0.35)),
		ClassKind.Warning:         Fill(RGBAColor(240, 228, 66, 0.35)),
		ClassKind.CriticalWarning: Fill(RGBAColor(230, 159, 0, 0.35))
	}  #: Color of a box' header, by the kind of the class.
	_MAXIMUM_VALUE: ClassVar[int] = 40  #: Largest number of characters of a value.

	_class:     ClassInterface   #: The drawn class.
	_selection: MemberSelection  #: Which members are drawn.
	_width:     int              #: Largest number of characters of a signature in one row.

	def __init__(
		self,
		classInterface: ClassInterface,
		selection:      Nullable[MemberSelection] = None,
		width:          int = 60
	) -> None:
		"""
		Initializes the box of a class by arranging its members in rows.

		:param classInterface: The class.
		:param selection:      Optional, which members are drawn. Default: ``None``, those of ``MemberSelection()``.
		:param width:          Optional, largest number of characters of a signature in one row. The parameters of a longer
		                       one have a row each. Default: ``60``.
		:raises ValueError:    If parameter 'classInterface' is None.
		:raises TypeError:     If parameter 'classInterface' is not of type
		                       :class:`~pyTooling.Sphinx.ClassModel.ClassInterface`.
		:raises TypeError:     If parameter 'selection' is not of type
		                       :class:`~pyTooling.Sphinx.ClassModel.MemberSelection`.
		:raises ValueError:    If parameter 'width' is None.
		:raises TypeError:     If parameter 'width' is not of type :class:`int`.
		:raises ValueError:    If parameter 'width' isn't positive.
		"""
		if classInterface is None:
			raise ValueError("Parameter 'classInterface' is None.")
		elif not isinstance(classInterface, ClassInterface):
			ex = TypeError("Parameter 'classInterface' is not of type 'ClassInterface'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(classInterface)}'.")
			raise ex

		if selection is not None and not isinstance(selection, MemberSelection):
			ex = TypeError("Parameter 'selection' is not of type 'MemberSelection'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(selection)}'.")
			raise ex

		if width is None:
			raise ValueError("Parameter 'width' is None.")
		elif not isinstance(width, int):
			ex = TypeError("Parameter 'width' is not of type 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(width)}'.")
			raise ex
		elif width <= 0:
			ex = ValueError("Parameter 'width' isn't positive.")
			ex.add_note(f"Got value '{width}'.")
			raise ex

		isAbstract = classInterface.IsAbstract
		super().__init__(
			classInterface.Name,
			f"«{'abstract ' if isAbstract else ''}{classInterface.Kind.value}»",
			style=StructureStyle(
				SCHEMA_FONT,
				nameFont=Font(
					SCHEMA_FONT.Family, SCHEMA_FONT.Size, bold=True,
					fontStyle=FontStyle.Italic if isAbstract else FontStyle.Upright
				),
				headerFill=self._HEADER_FILLS[classInterface.Kind]
			)
		)

		self._class =     classInterface
		self._selection = selection = MemberSelection() if selection is None else selection
		self._width =     width

		selects =       selection.Selects
		isEnumeration = classInterface.Kind is ClassKind.Enumeration
		for headline, rows in (
			(None,                                             self._CreateBases(classInterface.Bases)),
			("fields",                                         self._CreateVariables(
				field for field in classInterface.Fields if selects(field)
			)),
			("values" if isEnumeration else "class variables", self._CreateVariables(
				variable for variable in classInterface.Variables if selects(variable)
			)),
			("properties",                                     [
				self._CreateMember(member) for member in classInterface.Properties if selects(member)
			]),
			("methods",                                        [
				self._CreateMember(method) for method in classInterface.Methods if selects(method)
			]),
			*(
				(f"inherited from {ancestor.Name}", [self._CreateMember(member) for member in members if selects(member)])
				for ancestor, members in classInterface.InheritedMembers().items()
			)
		):
			if len(rows) > 0:
				Compartment(headline, rows=rows, parent=self)

	@readonly
	def Class(self) -> ClassInterface:
		"""
		Read-only property to access the drawn class (:attr:`_class`).

		:returns: The class.
		"""
		return self._class

	@readonly
	def Selection(self) -> MemberSelection:
		"""
		Read-only property to access, which members are drawn (:attr:`_selection`).

		:returns: The selection.
		"""
		return self._selection

	def _CreateRow(
		self,
		name:     str,
		typeName: Nullable[str],
		usage:    str = "",
		*,
		rows:     Nullable[Iterable[Row]] = None
	) -> Row:
		"""
		Create the row of a member.

		:param name:     Text of the first column.
		:param typeName: Text of the second column, or ``None`` for an empty cell.
		:param usage:    Optional, text of the third column. Default: ``""``, an empty cell.
		:param rows:     Optional, the nested rows. Default: ``None``, no rows.
		:returns:        The row.
		"""
		return Row(
			(
				TextCell(name),
				None if typeName is None else TextCell(typeName),
				None if usage == "" else TextCell(usage, self._MUTED, alignment=TextAlignment.Right)
			),
			rows=rows
		)

	def _CreateMember(self, member: BaseMember) -> Row:
		"""
		Create the row of a member of any kind.

		:param member: The field, class variable, property or method.
		:returns:      The row.
		"""
		if isinstance(member, MethodMember):
			return self._CreateMethod(member)
		elif isinstance(member, PropertyMember):
			return self._CreateRow(member.Name, member.TypeName, "read-only" if member.IsReadOnly else "read/write")

		return self._CreateVariables((member, ))[0]

	def _CreateBases(self, bases: Iterable[str]) -> list[Row]:
		"""
		Create a row per base class.

		:param bases: Names of the base classes.
		:returns:     The rows.
		"""
		return [
			Row((TextCell("extends", self._RELATION) if index == 0 else None, TextCell(base)))
			for index, base in enumerate(bases)
		]

	def _CreateVariables(self, variables: Iterable[Variable]) -> list[Row]:
		"""
		Create a row per variable.

		:param variables: The fields or class variables, or the parameters of a method.
		:returns:         The rows. A long value is shortened.
		"""
		rows = []
		for variable in variables:
			text = variable.TypeName
			if (value := variable.Value) is not None:
				value = shorten(value, self._MAXIMUM_VALUE, placeholder=" …") if len(value) > self._MAXIMUM_VALUE else value
				text =  f"= {value}" if text is None else f"{text} = {value}"

			rows.append(self._CreateRow(variable.Name, text))

		return rows

	def _CreateMethod(self, method: MethodMember) -> Row:
		"""
		Create the row of a method, and nested rows for the parameters of a long signature.

		:param method: The method.
		:returns:      The row.
		"""
		usages = []
		if method.IsAbstract:
			usages.append("abstract")

		if method.Kind is not MethodKind.Instance:
			usages.append(method.Kind.value)

		result =    "" if method.TypeName is None else f" → {method.TypeName}"
		signature = f"({', '.join(str(parameter) for parameter in method.Parameters)}){result}"
		if len(signature) <= self._width:
			return self._CreateRow(method.Name, signature, " ".join(usages))

		return self._CreateRow(
			method.Name, f"(…){result}", " ".join(usages), rows=self._CreateVariables(method.Parameters)
		)
