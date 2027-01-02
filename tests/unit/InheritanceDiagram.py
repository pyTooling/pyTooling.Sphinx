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
Unit tests for :mod:`pyTooling.Sphinx.InheritanceDiagram`: reading a hierarchy, its drawing, and the directive.
"""
from abc                                 import ABC, abstractmethod
from collections                         import OrderedDict
from dataclasses                         import dataclass
from enum                                import Enum
from pathlib                             import Path
from re                                  import findall, search
from sys                                 import modules
from typing                              import Any, Generic, TypeVar
from unittest.mock                       import patch

from sphinx.ext.inheritance_diagram      import InheritanceGraph

from pyTooling.Cartesian2D.Drawing       import LineStyle
from pyTooling.Graph                     import Vertex
from pyTooling.Graph.Layout              import LayoutDirection
from pyTooling.MetaClasses               import ExtendedType
from pyTooling.Testing                   import Testcase, testsuite, testcase
from pyTooling.Warning                   import CriticalWarning, Warning

from pyTooling.Sphinx                    import SphinxExtensionError
from pyTooling.Sphinx.ClassHierarchy     import ClassOrigin, HierarchyClass, HierarchyReader, OwnClasses
from pyTooling.Sphinx.ClassModel         import ClassKind
from pyTooling.Sphinx.InheritanceDrawing import HierarchyBox, HierarchyGraphBuilder, createHierarchyGraph

from tests.unit.Extension                import Project


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


T = TypeVar("T")
"""A type variable for :class:`Child`."""

MODULE = __name__
"""The module the test classes are defined in."""


class Root(ABC):
	"""
	The :class:`~abc.ABC` of a ``test``
	hierarchy.

	Second paragraph.
	"""

	@abstractmethod
	def Method(self) -> None:
		"""A method."""


class _Private(Root):
	"""A private base-class."""


class NamedMixin(metaclass=ExtendedType, mixin=True):
	"""A mixin-class."""


class Child(_Private, Generic[T]):
	"""Derived from a private class."""

	class Root:
		"""A nested class with the name of another class."""


class Exceptional(ValueError, LookupError):
	"""An exception."""


class Color(Enum):
	"""An enumeration."""

	Red = 0


@dataclass
class Data:
	"""A dataclass."""


class Meta(type):
	"""A metaclass."""


class NestedChild(Child.Root):
	"""Derived from a nested class."""


class DerivedColorMeta(Meta):
	pass


def names(classes: tuple[HierarchyClass, ...]) -> dict[str, tuple[str, ...]]:
	"""
	Return the names of a hierarchy's classes.

	:param classes: The classes.
	:returns:       The names of the base-classes, by the name of the class.
	"""
	return {hierarchyClass.Name: hierarchyClass.Bases for hierarchyClass in classes}


@testsuite("Reading a hierarchy")
class Reader(Testcase):
	"""The classes and base-classes read by a HierarchyReader."""

	@testcase("Base-classes")
	def Bases(self) -> None:
		"""
		Base-classes are in front of the derived ones; private ones are replaced by their base-classes, or shown.

		Reads a class with a private and a generic base-class, with and without the private one.
		"""
		reader =  HierarchyReader()
		classes = reader.Read((Child, ))
		self.assertListEqual(["ABC", "Root", "Child"], list(names(classes)))
		self.assertDictEqual({"ABC": (), "Root": ("ABC", ), "Child": ("Root", )}, names(classes))
		self.assertTupleEqual((classes[1], ), classes[2].BaseClasses)
		self.assertListEqual([False, False, True], [hierarchyClass.IsNamed for hierarchyClass in classes])
		self.assertListEqual(
			[ClassOrigin.StandardLibrary, ClassOrigin.OwnPackage, ClassOrigin.OwnPackage],
			[hierarchyClass.Origin for hierarchyClass in classes]
		)
		self.assertEqual(f"{MODULE}.Child", classes[2].DottedName)
		self.assertIn(Path(__file__), reader.SourceFiles)

		classes = HierarchyReader(privateBases=True).Read((Child, ))
		self.assertDictEqual(
			{"ABC": (), "Root": ("ABC", ), "_Private": ("Root", ), "Child": ("_Private", )}, names(classes)
		)

		classes = HierarchyReader().Read((_Private, Child))
		self.assertTupleEqual(("_Private", ), names(classes)["Child"])

	@testcase("Built-in classes")
	def Builtins(self) -> None:
		"""Built-in classes are read, except 'object'. They can be left out, unlike classes of other modules."""
		self.assertDictEqual(
			{
				"BaseException": (),
				"Exception":     ("BaseException", ),
				"ValueError":    ("Exception", ),
				"LookupError":   ("Exception", ),
				"Exceptional":   ("ValueError", "LookupError")
			},
			names(HierarchyReader().Read((Exceptional, )))
		)
		self.assertDictEqual({"Exceptional": ()}, names(HierarchyReader(builtins=False).Read((Exceptional, ))))
		self.assertDictEqual(
			{"Enum": (), "Color": ("Enum", )}, names(HierarchyReader(builtins=False).Read((Color, )))
		)

	@testcase("Origins")
	def Origins(self) -> None:
		"""
		The origin of a class is known from the top-level name of its package, and the directory it's imported from.

		Reads an exception of package 'pyTooling.Sphinx', which pretends to be imported from another directory. Its
		base-classes are in 'pyTooling.Common', Sphinx and Python.
		"""
		origins = {
			"SphinxExtensionError": ClassOrigin.OwnPackage,
			"DocumentationError":   ClassOrigin.PackageGroup,
			"ToolingException":     ClassOrigin.PackageGroup,
			"ExtensionError":       ClassOrigin.ForeignPackage,
			"SphinxError":          ClassOrigin.ForeignPackage,
			"Exception":            ClassOrigin.StandardLibrary,
			"BaseException":        ClassOrigin.StandardLibrary
		}
		for file, group in (
			("/other/pyTooling/Sphinx/__init__.py",                               ClassOrigin.PackageGroup),
			(modules["pyTooling.Common"].__file__.replace("Common", "Sphinx"),    ClassOrigin.OwnPackage)
		):
			with self.subTest(file=file), patch.object(modules["pyTooling.Sphinx"], "__file__", file):
				classes = HierarchyReader().Read((SphinxExtensionError, ))

				self.assertDictEqual(
					{name: group if origin is ClassOrigin.PackageGroup else origin for name, origin in origins.items()},
					{hierarchyClass.Name: hierarchyClass.Origin for hierarchyClass in classes}
				)

	@testcase("Origin of a class asked for")
	def Origins_Named(self) -> None:
		"""A class asked for is of the own package, also one of Python. So are the modules of its package."""
		classes = HierarchyReader().Read((OrderedDict, HierarchyClass))

		self.assertDictEqual(
			{
				"dict":           ClassOrigin.StandardLibrary,
				"OrderedDict":    ClassOrigin.OwnPackage,
				"BaseMember":     ClassOrigin.OwnPackage,
				"ClassInterface": ClassOrigin.OwnPackage,
				"HierarchyClass": ClassOrigin.OwnPackage
			},
			{hierarchyClass.Name: hierarchyClass.Origin for hierarchyClass in classes}
		)

	@testcase("Own classes")
	def Own(self) -> None:
		"""Each value includes the origins of the values before."""
		for ownClasses, count in (
			(OwnClasses.Package,      1),
			(OwnClasses.PackageGroup, 2),
			(OwnClasses.Packages,     3),
			(OwnClasses.All,          4)
		):
			with self.subTest(ownClasses=ownClasses):
				self.assertListEqual(
					list(ClassOrigin)[:count], [origin for origin in ClassOrigin if ownClasses.Includes(origin)]
				)

	@testcase("Top classes and aliases")
	def TopClasses(self) -> None:
		"""A hierarchy ends at a top class. An alias replaces a name, also the one of a top class."""
		reader = HierarchyReader(topClasses=(f"{MODULE}.Root", "example.Missing"))
		self.assertDictEqual({"Root": (), "Child": ("Root", )}, names(reader.Read((Child, ))))
		self.assertTupleEqual(("example.Missing", ), reader.MissingTopClasses)

		reader = HierarchyReader(topClasses=("example.Origin", ), aliases={f"{MODULE}.Root": "example.Origin"})
		self.assertDictEqual({"Origin": (), "Child": ("Origin", )}, names(reader.Read((Child, ))))
		self.assertTupleEqual((), reader.MissingTopClasses)

	@testcase("Derived classes")
	def Derived(self) -> None:
		"""Derived classes are read on demand, also the ones of a private class and of a metaclass."""
		self.assertDictEqual(
			{"ABC": (), "Root": ("ABC", ), "Child": ("Root", )}, names(HierarchyReader().Read((Root, ), derived=True))
		)
		self.assertDictEqual(
			{"type": (), "Meta": ("type", ), "DerivedColorMeta": ("Meta", )},
			names(HierarchyReader().Read((Meta, ), derived=True))
		)

	@testcase("Kinds")
	def Kinds(self) -> None:
		"""The kind of a class is known from the class itself."""
		class Ignorable(Warning):
			"""A warning."""

		class Serious(CriticalWarning):
			"""A critical warning."""

		for cls, kind, isAbstract in (
			(Root,               ClassKind.Class,           True),
			(Meta,               ClassKind.Class,           False),
			(NamedMixin,         ClassKind.Mixin,           False),
			(Exceptional,        ClassKind.Exception,       False),
			(Color,              ClassKind.Enumeration,     False),
			(Data,               ClassKind.DataClass,       False),
			(DeprecationWarning, ClassKind.Warning,         False),
			(Ignorable,          ClassKind.Warning,         False),
			(Serious,            ClassKind.CriticalWarning, False)
		):
			with self.subTest(cls=cls):
				hierarchyClass = HierarchyReader().Read((cls, ))[-1]
				self.assertIs(kind, hierarchyClass.Kind)
				self.assertIs(isAbstract, hierarchyClass.IsAbstract)

	@testcase("Summary")
	def Summary(self) -> None:
		"""The summary is the first paragraph of the doc-string without markup."""
		for cls, summary in (
			(Root,             "The abc.ABC of a test hierarchy."),
			(DerivedColorMeta, "")
		):
			with self.subTest(cls=cls):
				self.assertEqual(summary, HierarchyReader().Read((cls, ))[-1].Summary)

	@testcase("Same hierarchy as Sphinx")
	def Sphinx(self) -> None:
		"""
		The classes and base-classes are the ones 'sphinx.ext.inheritance_diagram' finds.

		Compares the hierarchies of modules, whose classes have no private or generic base-classes.
		"""
		for name in ("pyTooling.Exceptions", "pyTooling.Sphinx.ClassModel", "pyTooling.Cartesian2D.Drawing", "argparse"):
			with self.subTest(module=name):
				reader =   HierarchyReader(builtins=False, privateBases=True)
				actual =   {
					hierarchyClass.DottedName: {base.DottedName for base in hierarchyClass.BaseClasses}
					for hierarchyClass in reader.Read(reader.Find(name))
				}
				expected = {
					fullName: set(bases) - {"typing.Generic"}
					for _, fullName, bases, _ in InheritanceGraph([name], "", private_bases=True).class_info
					if fullName != "typing.Generic"
				}

				self.assertGreater(len(expected), 5)
				self.assertDictEqual(expected, actual)

	@testcase("Finding classes")
	def Find(self) -> None:
		"""A name is a class or a module, and is looked for in the current module at first."""
		reader = HierarchyReader()
		self.assertTupleEqual((Child, ), reader.Find(f"{MODULE}.Child"))
		self.assertTupleEqual((Child, ), reader.Find("Child", MODULE))
		self.assertTupleEqual((Child.Root, ), reader.Find("Child.Root", MODULE))
		self.assertTupleEqual((HierarchyClass, ), reader.Find("pyTooling.Sphinx.ClassHierarchy.HierarchyClass", MODULE))
		moduleClasses = (ClassOrigin, OwnClasses, HierarchyClass, HierarchyReader)
		self.assertTupleEqual(moduleClasses, reader.Find("pyTooling.Sphinx.ClassHierarchy"))
		self.assertTupleEqual(moduleClasses, reader.Find("ClassHierarchy", "pyTooling.Sphinx"))
		self.assertNotIn(_Private, reader.Find(MODULE))
		self.assertIn(_Private, HierarchyReader(privateBases=True).Find(MODULE))

	@testcase("Unknown name")
	def Find_Unknown(self) -> None:
		"""A name, which is neither a class nor a module, is an error."""
		for name in ("Unknown", f"{MODULE}.Unknown", f"{MODULE}.T", "unknown.Class"):
			with self.subTest(name=name), self.assertRaises(SphinxExtensionError) as context:
				HierarchyReader().Find(name, MODULE)

			self.assertEqual(f"'{name}' is neither a class nor a module.", str(context.exception))

	@testcase("Parameters")
	def Parameters(self) -> None:
		"""A wrong parameter is rejected by its name."""
		for function, exceptionType, message, note in (
			(
				lambda: HierarchyReader(builtins=None), ValueError,
				"Parameter 'builtins' is None.", None
			),
			(
				lambda: HierarchyReader(privateBases=1), TypeError,
				"Parameter 'privateBases' is not of type 'bool'.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader(topClasses="a"), TypeError,
				"Parameter 'topClasses' is a string, not an iterable of names.", "Got value 'a'."
			),
			(
				lambda: HierarchyReader(topClasses=1), TypeError,
				"Parameter 'topClasses' is not iterable.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader(aliases=1), TypeError,
				"Parameter 'aliases' is not a mapping.", "Got type 'int'."
			),
			(
				lambda: OwnClasses.All.Includes(None), ValueError,
				"Parameter 'origin' is None.", None
			),
			(
				lambda: OwnClasses.All.Includes(1), TypeError,
				"Parameter 'origin' is not of type 'ClassOrigin'.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader().Find(None), ValueError,
				"Parameter 'name' is None.", None
			),
			(
				lambda: HierarchyReader().Find(1), TypeError,
				"Parameter 'name' is not of type 'str'.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader().Find("a", 1), TypeError,
				"Parameter 'currentModule' is not of type 'str'.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader().Read(None), ValueError,
				"Parameter 'classes' is None.", None
			),
			(
				lambda: HierarchyReader().Read(1), TypeError,
				"Parameter 'classes' is not iterable.", "Got type 'int'."
			),
			(
				lambda: HierarchyReader().Read(("a", )), TypeError,
				"An element of parameter 'classes' is not a class.", "Got type 'str'."
			),
			(
				lambda: HierarchyClass(None), ValueError,
				"Parameter 'dottedName' is None.", None
			),
			(
				lambda: HierarchyClass(1), TypeError,
				"Parameter 'dottedName' is not of type 'str'.", "Got type 'int'."
			),
			(
				lambda: HierarchyClass("a."), ValueError,
				"Parameter 'dottedName' is empty or ends with a dot.", "Got value 'a.'."
			),
			(
				lambda: HierarchyClass("a", baseClasses=1), TypeError,
				"Parameter 'baseClasses' is not iterable.", "Got type 'int'."
			),
			(
				lambda: HierarchyClass("a", baseClasses="b"), TypeError,
				"An element of parameter 'baseClasses' is not of type 'HierarchyClass'.", "Got type 'str'."
			),
			(
				lambda: HierarchyClass("a", summary=None), ValueError,
				"Parameter 'summary' is None.", None
			),
			(
				lambda: HierarchyClass("a", summary=1), TypeError,
				"Parameter 'summary' is not of type 'str'.", "Got type 'int'."
			),
			(
				lambda: HierarchyClass("a", isNamed=None), ValueError,
				"Parameter 'isNamed' is None.", None
			),
			(
				lambda: HierarchyClass("a", isNamed=1), TypeError,
				"Parameter 'isNamed' is not of type 'bool'.", "Got type 'int'."
			),
			(
				lambda: HierarchyClass("a", origin=None), ValueError,
				"Parameter 'origin' is None.", None
			),
			(
				lambda: HierarchyClass("a", origin=1), TypeError,
				"Parameter 'origin' is not of type 'ClassOrigin'.", "Got type 'int'."
			)
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					function()

				self.assertEqual(message, str(context.exception))
				self.assertListEqual([] if note is None else [note], getattr(context.exception, "__notes__", []))


@testsuite("Drawing a hierarchy")
class Drawing(Testcase):
	"""The boxes, the graph and the canvas of a hierarchy."""

	_base:  HierarchyClass  #: An abstract class of another package.
	_mixin: HierarchyClass  #: A mixin.
	_node:  HierarchyClass  #: A class derived from both.

	def setUp(self) -> None:
		"""Create the classes."""
		self._base =  HierarchyClass("library.core.Base", isAbstract=True, origin=ClassOrigin.StandardLibrary)
		self._mixin = HierarchyClass("example.Mixins.NamedMixin", ClassKind.Mixin)
		self._node =  HierarchyClass("example.Node", baseClasses=(self._base, self._mixin), isNamed=True)

	@testcase("Box")
	def Box(self) -> None:
		"""A box shows the name, the kind unless the name says it, and the selected parts of the module."""
		for hierarchyClass, parts, kind, description in (
			(self._base,  0,  "«abstract»", "library.core"),
			(self._base,  1,  "«abstract»", None),
			(self._base,  2,  "«abstract»", "core"),
			(self._base,  9,  "«abstract»", "library.core"),
			(self._base,  -1, "«abstract»", "core"),
			(self._base,  -9, "«abstract»", None),
			(self._mixin, 1,  None,         None),
			(self._node,  1,  None,         None),
			(HierarchyClass("a.AMixin", ClassKind.Mixin, isAbstract=True), 1, "«abstract»",         None),
			(HierarchyClass("a.Named", ClassKind.Mixin, isAbstract=True),  1, "«abstract mixin»",   None),
			(HierarchyClass("a.BrokenError", ClassKind.Exception),         1, None,                 None),
			(HierarchyClass("a.Broken", ClassKind.Exception),              1, "«exception»",        None),
			(HierarchyClass("a.LateWarning", ClassKind.CriticalWarning),   1, "«critical warning»", None),
			(HierarchyClass("a.Data", ClassKind.DataClass),                1, "«dataclass»",        None)
		):
			with self.subTest(hierarchyClass=hierarchyClass.Name, parts=parts):
				box = HierarchyBox(hierarchyClass, parts)

				self.assertTupleEqual((hierarchyClass.Name, kind, description), (box.Name, box.Kind, box.Description))
				self.assertIs(hierarchyClass, box.Type)
				self.assertEqual(hierarchyClass is self._base, box.Style.HeaderFill is None)

	@testcase("Styles of the origins")
	def Origins(self) -> None:
		"""
		Each origin has a style: normal, lighter, lighter and dashed, dashed without color. Own classes are normal.

		Draws a class of each origin with each value of the own classes, and checks the colors and the outlines.
		"""
		base =    HierarchyClass("a.Base")
		classes = [
			HierarchyClass(f"a.{origin.name}Mixin", ClassKind.Mixin, (base, ), origin=origin) for origin in ClassOrigin
		]
		styles =  [(0.35, LineStyle.Solid), (0.14, LineStyle.Solid), (0.14, LineStyle.Dashed), (None, LineStyle.Dashed)]
		for count, ownClasses in enumerate(OwnClasses, start=1):
			with self.subTest(ownClasses=ownClasses):
				graph =  createHierarchyGraph((base, *classes), 1, ownClasses)
				canvas = HierarchyGraphBuilder().Draw(graph)
				lines =  {
					shape.Value.ID: shape.Stroke.LineStyle for shape in canvas.Children if isinstance(shape.Value, Vertex)
				}
				fills =  [graph.GetVertexByID(item).Value.Style.HeaderFill for item in classes]

				self.assertListEqual(
					[styles[0]] * count + styles[count:],
					[
						(None if fill is None else round(fill.Color.Alpha, 2), lines[item])
						for item, fill in zip(classes, fills)
					]
				)
				for fill in fills:
					if fill is not None:
						self.assertTupleEqual((204, 121, 167), (fill.Color.Red, fill.Color.Green, fill.Color.Blue))

	@testcase("Graph")
	def Graph(self) -> None:
		"""An edge points from a base-class to the derived class, if both are drawn."""
		graph = createHierarchyGraph((self._base, self._mixin, self._node, self._node), 1)
		self.assertListEqual(
			[("Base", "Node"), ("NamedMixin", "Node")],
			[(edge.Source.ID.Name, edge.Destination.ID.Name) for edge in graph.IterateEdges()]
		)
		self.assertEqual(3, graph.VertexCount)
		self.assertEqual(0, createHierarchyGraph((self._node, )).EdgeCount)

	@testcase("Classes with the same name")
	def Namesakes(self) -> None:
		"""Classes with the same name show the parts distinguishing them, the others don't."""
		classes = (
			self._node, HierarchyClass("example.a.Same"), HierarchyClass("example.b.Same"), HierarchyClass("example.a.b.Same")
		)
		for selected, parts, descriptions in (
			(classes,                         1, [None, "example.a", "example.b", "a.b"]),
			((classes[0], *classes[1:3]),     1, [None, "a", "b"]),
			((classes[0], *classes[1:3]),     0, ["example", "example.a", "example.b"]),
			((classes[2], classes[3]),        2, ["example.b", "a.b"])
		):
			with self.subTest(descriptions=descriptions):
				graph = createHierarchyGraph(selected, parts)

				self.assertListEqual(descriptions, [vertex.Value.Description for vertex in graph.IterateVertices()])

	@testcase("Outlines and arrows")
	def Canvas(self) -> None:
		"""
		The named class has a thick outline, one of Python a dashed outline, and the arrows are at the base-classes.

		Draws a hierarchy to the bottom and to the right, and checks the outlines and the places of the boxes.
		"""
		for direction in (LayoutDirection.TopToBottom, LayoutDirection.LeftToRight):
			with self.subTest(direction=direction):
				canvas = HierarchyGraphBuilder(direction).Draw(createHierarchyGraph((self._base, self._mixin, self._node), 1))
				shapes = {shape.Value.ID: shape for shape in canvas.Children if isinstance(shape.Value, Vertex)}

				self.assertEqual(2, shapes[self._node].Stroke.Width)
				self.assertEqual(1, shapes[self._mixin].Stroke.Width)
				self.assertIs(LineStyle.Dashed, shapes[self._base].Stroke.LineStyle)
				self.assertIs(LineStyle.Solid, shapes[self._mixin].Stroke.LineStyle)
				base = shapes[self._base].BoundingBox
				node = shapes[self._node].BoundingBox
				if direction.IsHorizontal:
					self.assertLess(base.MaxX, node.MinX)
				else:
					self.assertLess(base.MaxY, node.MinY)

	@testcase("Parameters")
	def Parameters(self) -> None:
		"""A wrong parameter is rejected by its name."""
		for function, exceptionType, message in (
			(lambda: HierarchyBox(None),               ValueError, "Parameter 'hierarchyClass' is None."),
			(
				lambda: HierarchyBox(1), TypeError, "Parameter 'hierarchyClass' is not of type 'HierarchyClass'."
			),
			(lambda: HierarchyBox(self._node, None),   ValueError, "Parameter 'parts' is None."),
			(lambda: HierarchyBox(self._node, "1"),    TypeError,  "Parameter 'parts' is not of type 'int'."),
			(lambda: HierarchyBox(self._node, 1, None), ValueError, "Parameter 'ownClasses' is None."),
			(lambda: HierarchyBox(self._node, 1, 1),   TypeError,  "Parameter 'ownClasses' is not of type 'OwnClasses'."),
			(lambda: createHierarchyGraph(None),       ValueError, "Parameter 'classes' is None."),
			(lambda: createHierarchyGraph(1),          TypeError,  "Parameter 'classes' is not iterable."),
			(lambda: createHierarchyGraph((None, )),   ValueError, "Parameter 'hierarchyClass' is None.")
		):
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					function()

				self.assertEqual(message, str(context.exception))


@testsuite("Hierarchy in a document")
class Rendering(Project):
	"""What the 'inheritance-diagram' directive puts into a built page."""

	def _Draw(self, arguments: str, options: str = "", **config: Any) -> list[str]:
		"""
		Build a page with the directive in line 9, and return the texts of its drawing.

		The page describes class 'RowGroup' of module 'pyTooling.Table', which is the current module.

		:param arguments: The names of the classes.
		:param options:   Optional, the option lines, each ending in a line break. Default: ``""``.
		:param config:    Configuration values.
		:returns:         The texts.
		"""
		self._build(
			"Index\n#####\n\n.. py:currentmodule:: pyTooling.Table\n\n.. py:class:: RowGroup\n\n\n"
			f".. inheritance-diagram:: {arguments}\n{options}",
			**{"pyTooling_ReplaceInheritanceDiagram": True, **config}
		)

		return findall(r"<text[^>]*>([^<]*)</text>", self._html("index"))

	@testcase("Drawing")
	def Drawing(self) -> None:
		"""A class is drawn with its base-classes, in a zoom box, and in a figure, if it has a caption."""
		texts = self._Draw("RowGroup", "   :parts: 1\n")
		self.assertListEqual([], self._warningLines())
		for text in ("RowGroup", "BaseGroup", "KeyValuePairsMixin"):
			with self.subTest(text=text):
				self.assertIn(text, texts)

		html = self._html("index")
		self.assertNotIn("pyTooling.Table", texts)
		self.assertIn('data-automatic=""', html)
		self.assertIn('data-save="Inheritance diagram of RowGroup"', html)
		self.assertNotIn("<figure", html)

		texts = self._Draw("RowGroup", "   :caption: A group.\n   :no-zoom-box:\n   :no-save-button:\n   :alt: Rows.\n")
		html =  self._html("index")
		self.assertIn("pyTooling.Table", texts)
		self.assertIn("<figure", html)
		self.assertIn("<title>Rows.</title>", html)
		self.assertNotIn('class="pytooling-zoom', html)
		self.assertNotIn("data-save", html)

	@testcase("Links")
	def Links(self) -> None:
		"""The box of a described class is a link with the class' summary, the other boxes aren't links."""
		self._Draw("pyTooling.Table.RowGroup")

		links = findall(r'<a class="pytooling-drawing-link" href="([^"]*)"><title>([^<]*)</title>', self._html("index"))
		self.assertEqual(1, len(links))
		self.assertEqual("#pyTooling.Table.RowGroup", links[0][0])
		self.assertTrue(links[0][1].startswith("pyTooling.Table.RowGroup: "))

	@testcase("Options")
	def Options(self) -> None:
		"""The options select the classes and the direction, and the configuration sets their defaults."""
		arguments = "pyTooling.Sphinx.SphinxExtensionError"
		texts =     self._Draw(arguments, "   :parts: 1\n")
		self.assertIn("ToolingException", texts)
		self.assertIn("BaseException", texts)
		self.assertNotIn("ReportExtensionError", texts)

		self.assertNotIn("BaseException", self._Draw(arguments, "   :builtins: no\n"))
		self.assertNotIn("BaseException", self._Draw(arguments, pyTooling_InheritanceDiagram={"builtins": "no"}))
		self.assertIn(
			"BaseException", self._Draw(arguments, "   :builtins:\n", pyTooling_InheritanceDiagram={"builtins": "no"})
		)
		self.assertIn("ReportExtensionError", self._Draw(arguments, "   :include-subclasses:\n"))

		texts = self._Draw(arguments, f"   :include-subclasses:\n   :top-classes: {arguments}\n")
		self.assertNotIn("ToolingException", texts)
		self.assertListEqual([], self._warningLines())

		self._Draw(arguments, "   :top-classes: example.Missing\n")
		self.assertListEqual(
			[
				"src/index.rst:9: WARNING: inheritance-diagram: Class 'example.Missing' of option ':top-classes:' isn't in the "
				"diagram. [pyTooling.inheritance_diagram]"
			],
			self._warningLines()
		)

	@testcase("Direction")
	def Direction(self) -> None:
		"""
		A diagram is drawn to the right, unless an option or the configuration states another direction.

		With 'auto', it's drawn downwards, unless it's wide and narrower to the right.
		"""
		def isHigh(arguments: str, options: str = "", **config: Any) -> bool:
			"""
			Nested function returning whether a diagram is higher than half of its width.

			:param arguments: The names of the classes.
			:param options:   Optional, the option lines. Default: ``""``.
			:param config:    Configuration values.
			:returns:         ``True``, if it's high.
			"""
			self._Draw(arguments, f"   :parts: 1\n{options}", **config)
			size = search(r'<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"', self._html("index"))
			return float(size[2]) > float(size[1]) / 2

		wide = "pyTooling.Exceptions"
		self.assertFalse(isHigh("RowGroup"))
		self.assertTrue(isHigh(wide))
		for direction, rowGroup, exceptions in (
			("left-to-right", False, True),
			("top-to-bottom", True,  False),
			("right-to-left", False, True),
			("bottom-to-top", True,  False),
			("auto",          True,  True)
		):
			with self.subTest(direction=direction):
				self.assertEqual(rowGroup, isHigh("RowGroup", f"   :direction: {direction}\n"))
				self.assertEqual(exceptions, isHigh(wide, pyTooling_InheritanceDiagram={"direction": direction}))

	@testcase("Own classes")
	def OwnClasses(self) -> None:
		"""The option and the configuration state, which classes aren't drawn with a dashed outline."""
		arguments = "pyTooling.Sphinx.SphinxExtensionError"
		for options, config, count in (
			("",                               {},                            4),
			("   :own-classes: packages\n",    {},                            2),
			("",                               {"own-classes": "all"},        0),
			("   :own-classes: packages\n",    {"own-classes": "all"},        2)
		):
			with self.subTest(options=options, config=config):
				self._Draw(arguments, options, pyTooling_InheritanceDiagram=config)

				self.assertEqual(count, self._html("index").count("stroke-dasharray"))

	@testcase("Class without base-classes")
	def NoBases(self) -> None:
		"""A class without a base-class to draw is a line of text naming the hidden base-classes, or a figure."""
		for arguments, pattern in (
			("pyTooling.Sphinx.ClassReader.ClassReader", r"<p>Base-class: <[^>]*><[^>]*>object<"),
			(f"{MODULE}.Exceptional",                    r"<p>Base-classes: .*>ValueError<.*, .*>LookupError<")
		):
			with self.subTest(arguments=arguments):
				self.assertListEqual([], self._Draw(arguments, "   :builtins: no\n"))
				self.assertRegex(self._html("index"), pattern)

		self.assertIn("ClassReader", self._Draw("pyTooling.Sphinx.ClassReader.ClassReader", "   :caption: Alone.\n"))

	@testcase("Errors")
	def Errors(self) -> None:
		"""A name, which isn't found, and a module without classes are errors at the directive's line."""
		for arguments, message in (
			("Nope",                       "'Nope' is neither a class nor a module."),
			("pyTooling.Sphinx.Resources", "No class is defined in 'pyTooling.Sphinx.Resources'.")
		):
			with self.subTest(arguments=arguments):
				self._Draw(arguments)

				self.assertListEqual(
					[f"src/index.rst:9: ERROR: inheritance-diagram: {message} [docutils]"], self._warningLines()
				)

	@testcase("Text")
	def Text(self) -> None:
		"""A text document has a list of the classes with their base-classes, and the page depends on the source files."""
		app = self._build(
			"Index\n#####\n\n.. inheritance-diagram:: pyTooling.Sphinx.ClassModel.FieldMember\n", "text",
			pyTooling_ReplaceInheritanceDiagram=True
		)

		self.assertEqual(
			"Index\n*****\n\n   BaseMember\n   Variable(BaseMember)\n   ReferenceMixin\n"
			"   FieldMember(Variable, ReferenceMixin)\n",
			(self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8")
		)
		self.assertIn("ClassModel.py", {Path(file).name for file in app.env.dependencies["index"]})


@testsuite("Replacing Sphinx' directive")
class Replacement(Project):
	"""Which extension draws the directive 'inheritance-diagram'."""

	_DOCUMENT = "Index\n#####\n\n.. inheritance-diagram:: pyTooling.Sphinx.ClassModel.FieldMember\n   :parts: 1\n"

	@testcase("Order of the extensions")
	def Order(self) -> None:
		"""Sphinx' directive is replaced, wherever its extension is listed, and without a warning."""
		for extensions in (
			["pyTooling.Sphinx"],
			["pyTooling.Sphinx", "sphinx.ext.inheritance_diagram"],
			["sphinx.ext.inheritance_diagram", "pyTooling.Sphinx"]
		):
			with self.subTest(extensions=extensions):
				self._build(
					self._DOCUMENT, conf=f"extensions = {extensions}\n", pyTooling_ReplaceInheritanceDiagram=True
				)

				self.assertListEqual([], self._warningLines())
				self.assertIn("pytooling-drawing", self._html("index"))

	@testcase("Keeping Sphinx' directive")
	def Keep(self) -> None:
		"""By default, Sphinx' directive isn't replaced. The text of it is empty."""
		self._build(self._DOCUMENT, "text", inheritance_node_attrs={"color": "red"})

		self.assertListEqual([], self._warningLines())
		self.assertEqual("Index\n*****\n", (self._path / "build" / "text" / "index.txt").read_text(encoding="utf-8"))

	@testcase("Settings of Graphviz")
	def GraphvizSettings(self) -> None:
		"""A setting for Graphviz is warned about."""
		self._build(
			self._DOCUMENT, pyTooling_ReplaceInheritanceDiagram=True, inheritance_node_attrs={"color": "red"}
		)

		self.assertListEqual(
			[
				"WARNING: conf.py: 'inheritance_node_attrs' has no effect, as Graphviz doesn't draw the inheritance diagrams. "
				"Remove it, or remove 'pyTooling_ReplaceInheritanceDiagram' to use Graphviz. "
				"[pyTooling.inheritance_diagram]"
			],
			self._warningLines()
		)

	@testcase("Defaults without the directive")
	def UnusedDefaults(self) -> None:
		"""Defaults of the options are warned about, if the directive isn't replaced."""
		self._build(self._DOCUMENT, "text", pyTooling_InheritanceDiagram={"parts": "1"})

		self.assertListEqual(
			[
				"WARNING: conf.py: 'pyTooling_InheritanceDiagram' has no effect, as Sphinx' directive draws the inheritance "
				"diagrams. Set 'pyTooling_ReplaceInheritanceDiagram = True' to replace it. [pyTooling.inheritance_diagram]"
			],
			self._warningLines()
		)

	@testcase("Wrong configuration")
	def Configuration(self) -> None:
		"""An unknown option and a wrong value end the build."""
		for defaults, message, note in (
			({"caption": "x"}, "Unknown option 'caption'.", "Known options: parts, private-bases, builtins, "),
			({"parts": "x"},   "Wrong value for option 'parts'.", "Got value 'x'.")
		):
			with self.subTest(defaults=defaults):
				with self.assertRaises(SphinxExtensionError) as context:
					self._build(self._DOCUMENT, pyTooling_InheritanceDiagram=defaults)

				self.assertEqual(f"conf.py: pyTooling_InheritanceDiagram: {message}", str(context.exception))
				self.assertTrue(context.exception.__notes__[0].startswith(note))
