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
The drawing of classes: a box per class as in UML, and an edge from a field or property to the class it refers to.

A :class:`ClassBox` shows the class' name, its base classes, and a compartment per kind of member.
:func:`createClassGraph` creates the graph of such boxes, and
:class:`~pyTooling.Sphinx.StructureGraph.StructureGraphBuilder` draws it.

.. code-block:: python

   host =  ClassInterface("Host", bases=("RootMixin", ))
   url =   ClassInterface("URL")
   field = FieldMember("_host", "Nullable[Host]")
   field.AddReference(host)
   url.AddMember(field)

   graph =  createClassGraph((url, host), MemberSelection(fields=Visibility.Friend))
   canvas = StructureGraphBuilder().Draw(graph)

.. seealso::

   :mod:`pyTooling.Sphinx.ClassModel`
      |rarr| The model of a class.
   :mod:`pyTooling.Sphinx.StructureGraph`
      |rarr| The graph and the drawing, which class and schema diagrams have in common.
"""
from textwrap                                   import shorten
from typing                                     import ClassVar, Iterable, Optional as Nullable

from pyTooling.Cartesian2D.Components.Structure import Compartment, Row, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle
from pyTooling.Cartesian2D.Drawing              import Fill, Font, FontStyle, RGBAColor, TextAlignment
from pyTooling.Common                           import getFullyQualifiedName
from pyTooling.Decorators                       import export, readonly
from pyTooling.Graph                            import Graph
from pyTooling.Sphinx.ClassModel                import BaseMember, ClassInterface, ClassKind, FieldMember, \
                                                       MemberSelection, MethodKind, MethodMember, PropertyMember, \
                                                       ReferenceMixin, Variable
from pyTooling.Sphinx.SchemaDrawing             import SCHEMA_FONT
from pyTooling.Sphinx.StructureGraph            import ReferenceBox, ReferenceRow, createStructureGraph


@export
class ClassBox(ReferenceBox[ClassInterface]):
	"""
	The box of a class: a header with its name and kind, its base classes, and a compartment per kind of member.

	The columns are a member's name, its type or signature, and how it can be used, e.g. ``read-only``. The parameters of
	a method with a long signature are nested rows. The row of a field or property refers to the classes of its type. If
	the box shows a field and its property, e.g. ``_rows`` and ``Rows``, only the field refers to a class both name.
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

	_selection:       MemberSelection                         #: Which members are drawn.
	_width:           int                                     #: Largest number of characters of a signature in one row.
	_fieldReferences: dict[str, tuple[ClassInterface, ...]]  #: Classes the drawn fields refer to, by normalized names.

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
			classInterface,
			classInterface.Name,
			f"«{'abstract ' if isAbstract else ''}{classInterface.Kind.value}»",
			style=StructureStyle(
				SCHEMA_FONT,
				nameFont=Font(
					SCHEMA_FONT.Family, SCHEMA_FONT.Size, bold=True,
					fontStyle=FontStyle.Italic if isAbstract else FontStyle.Upright
				),
				headerFill=self._HEADER_FILLS[classInterface.Kind],
				outline=None
			)
		)

		self._selection = selection = MemberSelection() if selection is None else selection
		self._width =     width

		selects =   selection.Selects
		inherited = classInterface.InheritedMembers()

		self._fieldReferences = {
			self._NormalizeName(field.Name): field.References
			for members in (*inherited.values(), classInterface.Fields)
			for field in members if isinstance(field, FieldMember) and selects(field)
		}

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
				for ancestor, members in inherited.items()
			)
		):
			if len(rows) > 0:
				Compartment(headline, rows=rows, parent=self)

	@readonly
	def Selection(self) -> MemberSelection:
		"""
		Read-only property to access, which members are drawn (:attr:`_selection`).

		:returns: The selection.
		"""
		return self._selection

	@staticmethod
	def _NormalizeName(name: str) -> str:
		"""
		Return the part of a name, which a field and its property have in common.

		:param name: Name of a field or property.
		:returns:    The name in lower case without underscores.
		"""
		return name.replace("_", "").lower()

	def _CreateRow(
		self,
		name:     str,
		typeName: Nullable[str],
		usage:    str = "",
		*,
		types:    Nullable[Iterable[ClassInterface]] = None,
		rows:     Nullable[Iterable[Row]] = None
	) -> Row:
		"""
		Create the row of a member, which has an ID and is one of the :attr:`References`, if it refers to classes.

		:param name:     Text of the first column.
		:param typeName: Text of the second column, or ``None`` for an empty cell.
		:param usage:    Optional, text of the third column. Default: ``""``, an empty cell.
		:param types:    Optional, the classes the row refers to. Default: ``None``, no classes.
		:param rows:     Optional, the nested rows. Default: ``None``, no rows.
		:returns:        The row.
		"""
		cells = (
			TextCell(name),
			None if typeName is None else TextCell(typeName),
			None if usage == "" else TextCell(usage, self._MUTED, alignment=TextAlignment.Right)
		)
		if types is None or len(references := tuple(types)) == 0:
			return Row(cells, rows=rows)

		row = ReferenceRow(cells, references, rowID=len(self._references), rows=rows)
		self._references.append(row)

		return row

	def _CreateMember(self, member: BaseMember) -> Row:
		"""
		Create the row of a member of any kind.

		:param member: The field, class variable, property or method.
		:returns:      The row.
		"""
		if isinstance(member, MethodMember):
			return self._CreateMethod(member)
		elif isinstance(member, PropertyMember):
			usage = "read-only" if member.IsReadOnly else "read/write"
			known = self._fieldReferences.get(self._NormalizeName(member.Name), ())
			types = (referred for referred in member.References if referred not in known)
			return self._CreateRow(member.Name, member.TypeName, usage, types=types)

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

			types = variable.References if isinstance(variable, ReferenceMixin) else None
			rows.append(self._CreateRow(variable.Name, text, types=types))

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


@export
def createClassGraph(
	classes:   Iterable[ClassInterface],
	selection: Nullable[MemberSelection] = None,
	width:     int = 60
) -> Graph:
	"""
	Create the graph of classes: a vertex per class, and an edge from a field or property to each class it refers to.

	A vertex' ID is the class, and its value the :class:`ClassBox`. An edge's value is the ID of the row it starts at. A
	member, which isn't drawn, has no edge, neither has a reference of a class to itself.

	:param classes:     The classes. A class given again has one vertex.
	:param selection:   Optional, which members are drawn. Default: ``None``, those of ``MemberSelection()``.
	:param width:       Optional, largest number of characters of a signature in one row. Default: ``60``.
	:returns:           The graph.
	:raises ValueError: If parameter 'classes' is None.
	:raises TypeError:  If parameter 'classes' is not iterable.
	:raises ValueError: If an element of parameter 'classes' is None.
	:raises TypeError:  If an element of parameter 'classes' is not of type
	                    :class:`~pyTooling.Sphinx.ClassModel.ClassInterface`.
	:raises TypeError:  If parameter 'selection' is not of type :class:`~pyTooling.Sphinx.ClassModel.MemberSelection`.
	:raises ValueError: If parameter 'width' is None.
	:raises TypeError:  If parameter 'width' is not of type :class:`int`.
	:raises ValueError: If parameter 'width' isn't positive.
	"""
	if classes is None:
		raise ValueError("Parameter 'classes' is None.")
	elif not isinstance(classes, Iterable):
		ex = TypeError("Parameter 'classes' is not iterable.")
		ex.add_note(f"Got type '{getFullyQualifiedName(classes)}'.")
		raise ex

	return createStructureGraph({
		classInterface: ClassBox(classInterface, selection, width) for classInterface in classes
	})
