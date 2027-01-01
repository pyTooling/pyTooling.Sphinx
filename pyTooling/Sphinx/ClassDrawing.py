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
from re                                         import compile as re_compile
from textwrap                                   import shorten
from typing                                     import ClassVar, Generator, Iterable, Mapping, Optional as Nullable, \
                                                       Pattern

from pyTooling.Cartesian2D                      import BoundingBox2D, Element2D
from pyTooling.Cartesian2D.Components.Structure import Cell, Compartment, Row, TextCell
from pyTooling.Cartesian2D.Components.Style     import StructureStyle, TextStyle
from pyTooling.Cartesian2D.Drawing              import Fill, Font, FontStyle, RGBAColor, Text, TextAlignment
from pyTooling.Cartesian2D.Groups               import Group2D
from pyTooling.Common                           import getFullyQualifiedName
from pyTooling.Decorators                       import InheritDocString, export, readonly
from pyTooling.Graph                            import Graph
from pyTooling.Sphinx.ClassModel                import BaseMember, ClassInterface, ClassKind, FieldMember, \
                                                       MemberSelection, MethodKind, MethodMember, PropertyMember, \
                                                       ReferenceMixin, Variable
from pyTooling.Sphinx.SchemaDrawing             import SCHEMA_FONT
from pyTooling.Sphinx.StructureGraph            import ReferenceBox, ReferenceRow, createStructureGraph


_Links = tuple[tuple[int, int, tuple[str, ...]], ...]
"""
The links of a text: a tuple containing a 3-tuple per link, consisting of:

* The position of the link's first character.
* The position behind its last character.
* A tuple containing the names, by which a documentation can describe the target, the most likely one first.
"""


@export
class LinkedTextCell(TextCell):
	"""A cell showing a text, of which parts are links. In the drawing, the cell is the value of its text."""

	_links: _Links  #: The links of the text.

	def __init__(self, text: str, links: Nullable[_Links] = None) -> None:
		"""
		Initializes a cell from a text and its links.

		:param text:        The text.
		:param links:       Optional, the :data:`links <_Links>` of the text. Default: ``None``, no links.
		:raises ValueError: If parameter 'text' is None.
		:raises TypeError:  If parameter 'text' is not of type :class:`str`.
		:raises ValueError: If parameter 'text' is empty.
		"""
		super().__init__(text)

		self._links = () if links is None else links

	@readonly
	def Links(self) -> _Links:
		"""
		Read-only property to access the links of the text (:attr:`_links`).

		:returns: The :data:`links <_Links>`, from left to right.
		"""
		return self._links

	@InheritDocString(Cell)
	def _CreateElement(
		self,
		style:    StructureStyle,
		rowStyle: Nullable[TextStyle]
	) -> tuple[Element2D[float], BoundingBox2D[float]]:
		element, box =  super()._CreateElement(style, rowStyle)
		element.Value = self

		return element, box


@export
class ClassBox(ReferenceBox[ClassInterface]):
	"""
	The box of a class: a header with its name and kind, its base classes, and a compartment per kind of member.

	The columns are a member's name, its type or signature, and how it can be used, e.g. ``read-only``. The parameters of
	a method with a long signature are nested rows. The row of a field or property refers to the classes of its type. If
	the box shows a field and its property, e.g. ``_rows`` and ``Rows``, only the field refers to a class both name.

	:meth:`IterateLinks` returns the areas of a drawn box, which can be links to the description of the class, a member, a
	base class or a type.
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
	_NAME:          ClassVar[Pattern[str]] = re_compile(
		r"Literal\[[^\]]*\]|[^\W\d]\w*(?:\.[^\W\d]\w*)*"
	)  #: A name in a type, or a ``Literal`` with its values, which are no names.

	_selection:       MemberSelection                        #: Which members are drawn.
	_width:           int                                    #: Largest number of characters of a signature in one row.
	_fieldReferences: dict[str, tuple[ClassInterface, ...]]  #: Classes the drawn fields refer to, by normalized names.
	_inherited:       dict[Compartment, ClassInterface]      #: The ancestor per compartment of inherited members.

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

		self._inherited = {}
		isEnumeration =   classInterface.Kind is ClassKind.Enumeration
		for headline, rows in (
			(None,                                             self._CreateBases(classInterface)),
			("fields",                                         self._CreateVariables(
				(field for field in classInterface.Fields if selects(field)), classInterface
			)),
			("values" if isEnumeration else "class variables", self._CreateVariables(
				(variable for variable in classInterface.Variables if selects(variable)), classInterface
			)),
			("properties",                                     [
				self._CreateMember(member, classInterface) for member in classInterface.Properties if selects(member)
			]),
			("methods",                                        [
				self._CreateMember(method, classInterface) for method in classInterface.Methods if selects(method)
			])
		):
			if len(rows) > 0:
				Compartment(headline, rows=rows, parent=self)

		for ancestor, members in inherited.items():
			rows = [self._CreateMember(member, ancestor) for member in members if selects(member)]
			if len(rows) > 0:
				self._inherited[Compartment(f"inherited from {ancestor.Name}", rows=rows, parent=self)] = ancestor

	@readonly
	def Selection(self) -> MemberSelection:
		"""
		Read-only property to access, which members are drawn (:attr:`_selection`).

		:returns: The selection.
		"""
		return self._selection

	def IterateLinks(self, group: Group2D[float]) -> Generator[tuple[BoundingBox2D[float], tuple[str, ...]], None, None]:
		"""
		Iterate the areas of the drawn box, which can be links: from top to bottom, and from left to right.

		The header is the area of the class, and a headline the one of the ancestor it names. The column with the names is
		divided into the areas of the members. In the types and base classes, each name is an area of its own. The areas
		don't overlap.

		:param group: The group of the drawn box.
		:returns:     A generator to iterate the links. The link of the class is the first one. Each is a 2-tuple consisting
		              of:

		              * The area in the coordinates of the canvas or group, which holds the group.
		              * A tuple containing the names, by which a documentation can describe the target, the most likely one
		                first.
		"""
		style =   self.Style
		width =   self.Size.Width
		spacing = (style.RowHeight - style.Font.Size) / 2  # above and below the text of a row
		offset =  group.Offset

		def createArea(left: float, right: float, top: float, bottom: float) -> BoundingBox2D[float]:
			"""
			Nested function creating an area.

			:param left:   Left side in the box.
			:param right:  Right side in the box.
			:param top:    Upper side in the box.
			:param bottom: Lower side in the box.
			:returns:      The area outside of the box' group.
			"""
			return BoundingBox2D(
				offset.XOffset + left, offset.YOffset + top, offset.XOffset + right, offset.YOffset + bottom
			)

		if (dottedName := self._type.DottedName) is not None:
			yield createArea(0, width, 0, 2 * self.RowPosition(None)), (dottedName, )

		texts =  [child for child in group.Children if isinstance(child, Text)]
		boxes =  {text.Value: text.BoundingBox for text in texts}
		second = [row.Cells[1] for row in self.IterateRows() if len(row.Cells) > 1 and row.Cells[1] is not None]
		# the second column starts at the same position in each row
		nameEnd = width if len(second) == 0 else boxes[second[0]].MinX - style.ColumnGap / 2

		headlines = iter([text for text in texts if text.Value is None])
		for compartment in self.Compartments:
			if (ancestor := self._inherited.get(compartment, None)) is not None and ancestor.DottedName is not None:
				box = next(text for text in headlines if text.Content == compartment.Headline).BoundingBox
				yield createArea(box.MinX, box.MaxX, box.MinY - spacing, box.MaxY + spacing), (ancestor.DottedName, )

			for row in compartment.IterateRows():
				for index, cell in enumerate(row.Cells):
					if not isinstance(cell, LinkedTextCell):
						continue

					box =            boxes[cell]
					top =            box.MinY - spacing
					bottom =         box.MaxY + spacing
					characterWidth = (box.MaxX - box.MinX) / len(cell.Text)
					for start, end, dottedNames in cell.Links:
						if index == 0:
							yield createArea(0, nameEnd, top, bottom), dottedNames
						else:
							yield createArea(
								box.MinX + start * characterWidth, box.MinX + end * characterWidth, top, bottom
							), dottedNames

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
		targets:  Nullable[tuple[str, ...]] = None,
		links:    Nullable[_Links] = None,
		types:    Nullable[Iterable[ClassInterface]] = None,
		rows:     Nullable[Iterable[Row]] = None
	) -> Row:
		"""
		Create the row of a member, which has an ID and is one of the :attr:`References`, if it refers to classes.

		:param name:     Text of the first column.
		:param typeName: Text of the second column, or ``None`` for an empty cell.
		:param usage:    Optional, text of the third column. Default: ``""``, an empty cell.
		:param targets:  Optional, names, by which a documentation can describe the member. Default: ``None``, no names.
		:param links:    Optional, the :data:`links <_Links>` of the second column. Default: ``None``, no links.
		:param types:    Optional, the classes the row refers to. Default: ``None``, no classes.
		:param rows:     Optional, the nested rows. Default: ``None``, no rows.
		:returns:        The row.
		"""
		cells = (
			LinkedTextCell(name, None if targets is None or len(targets) == 0 else ((0, len(name), targets), )),
			None if typeName is None else LinkedTextCell(typeName, links),
			None if usage == "" else TextCell(usage, self._MUTED, alignment=TextAlignment.Right)
		)
		if types is None or len(references := tuple(types)) == 0:
			return Row(cells, rows=rows)

		row = ReferenceRow(cells, references, rowID=len(self._references), rows=rows)
		self._references.append(row)

		return row

	def _FindTargets(self, member: BaseMember, owner: ClassInterface) -> tuple[str, ...]:
		"""
		Find the names, by which a documentation can describe a member.

		:param member: The field, class variable, property or method.
		:param owner:  The class having the member: the drawn class or an ancestor.
		:returns:      A tuple containing the name in the owner, and the one in the drawn class, where a documentation can
		               describe inherited members, too.
		"""
		return tuple(
			f"{classInterface.DottedName}.{member.Name}"
			for classInterface in dict.fromkeys((owner, self._type)) if classInterface.DottedName is not None
		)

	def _FindLinks(self, typeName: str, owner: ClassInterface, position: int = 0) -> _Links:
		"""
		Find the names of a type, which a documentation can describe.

		:param typeName: The type.
		:param owner:    The class, in whose source the type is written.
		:param position: Optional, position of the type in the text. Default: ``0``.
		:returns:        The :data:`links <_Links>`.
		"""
		typeNames = owner.TypeNames
		if owner.DottedName is not None:
			typeNames[owner.Name] = (owner.DottedName, )

		return self._MatchNames(typeName, typeNames, position)

	@classmethod
	def _MatchNames(cls, text: str, typeNames: Mapping[str, tuple[str, ...]], position: int = 0) -> _Links:
		"""
		Find known names in a text.

		:param text:      The text.
		:param typeNames: The names, by which a documentation can describe a type, by the type's name in the source.
		:param position:  Optional, position added to the ones of the names. Default: ``0``.
		:returns:         The :data:`links <_Links>`.
		"""
		return tuple(
			(position + match.start(), position + match.end(), typeNames[match[0]])
			for match in cls._NAME.finditer(text) if match[0] in typeNames
		)

	def _CreateMember(self, member: BaseMember, owner: ClassInterface) -> Row:
		"""
		Create the row of a member of any kind.

		:param member: The field, class variable, property or method.
		:param owner:  The class having the member: the drawn class or an ancestor.
		:returns:      The row.
		"""
		if isinstance(member, MethodMember):
			return self._CreateMethod(member, owner)
		elif isinstance(member, PropertyMember):
			usage = "read-only" if member.IsReadOnly else "read/write"
			known = self._fieldReferences.get(self._NormalizeName(member.Name), ())
			types = (referred for referred in member.References if referred not in known)
			links = () if member.TypeName is None else self._FindLinks(member.TypeName, owner)
			return self._CreateRow(
				member.Name, member.TypeName, usage, targets=self._FindTargets(member, owner), links=links, types=types
			)

		return self._CreateVariables((member, ), owner)[0]

	def _CreateBases(self, classInterface: ClassInterface) -> list[Row]:
		"""
		Create a row per base class.

		:param classInterface: The drawn class.
		:returns:              The rows.
		"""
		return [
			Row((
				TextCell("extends", self._RELATION) if index == 0 else None,
				LinkedTextCell(base, self._MatchNames(base, classInterface.TypeNames))
			))
			for index, base in enumerate(classInterface.Bases)
		]

	def _CreateVariables(
		self,
		variables:     Iterable[Variable],
		owner:         ClassInterface,
		areParameters: bool = False
	) -> list[Row]:
		"""
		Create a row per variable.

		:param variables:     The fields or class variables, or the parameters of a method.
		:param owner:         The class having them: the drawn class or an ancestor.
		:param areParameters: Optional, ``True``, if they are parameters, whose names aren't links. Default: ``False``.
		:returns:             The rows. A long value is shortened.
		"""
		rows = []
		for variable in variables:
			text =  variable.TypeName
			links = () if text is None else self._FindLinks(text, owner)
			if (value := variable.Value) is not None:
				value = shorten(value, self._MAXIMUM_VALUE, placeholder=" …") if len(value) > self._MAXIMUM_VALUE else value
				text =  f"= {value}" if text is None else f"{text} = {value}"

			types =   variable.References if isinstance(variable, ReferenceMixin) else None
			targets = () if areParameters else self._FindTargets(variable, owner)
			rows.append(self._CreateRow(variable.Name, text, targets=targets, links=links, types=types))

		return rows

	def _CreateMethod(self, method: MethodMember, owner: ClassInterface) -> Row:
		"""
		Create the row of a method, and nested rows for the parameters of a long signature.

		:param method: The method.
		:param owner:  The class having the method: the drawn class or an ancestor.
		:returns:      The row.
		"""
		usages = []
		if method.IsAbstract:
			usages.append("abstract")

		if method.Kind is not MethodKind.Instance:
			usages.append(method.Kind.value)

		result =    "" if method.TypeName is None else f" → {method.TypeName}"
		signature = f"({', '.join(str(parameter) for parameter in method.Parameters)}){result}"
		rows:  list[Row] =                              []
		links: list[tuple[int, int, tuple[str, ...]]] = []
		if len(signature) <= self._width:
			position = 1
			for parameter in method.Parameters:
				if parameter.TypeName is not None:
					links.extend(self._FindLinks(parameter.TypeName, owner, position + len(f"{parameter.Name}: ")))

				position += len(f"{parameter}, ")
		else:
			signature = f"(…){result}"
			rows =      self._CreateVariables(method.Parameters, owner, True)

		if method.TypeName is not None:
			links.extend(self._FindLinks(method.TypeName, owner, len(signature) - len(method.TypeName)))

		return self._CreateRow(
			method.Name, signature, " ".join(usages), targets=self._FindTargets(method, owner), links=tuple(links), rows=rows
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
