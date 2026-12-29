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
Unit tests for :mod:`pyTooling.Sphinx.SchemaModel`: the types of a schema and their members.
"""
from typing                       import Any, Callable

from pyTooling.Sphinx.SchemaModel import CompositorKind, ConstraintKind, DerivationKind, DuplicateTypeError, \
                                         MemberKind, Schema, SchemaCompositor, SchemaConstraint, SchemaMember, \
                                         SchemaModelError, SchemaType, TypeKind
from pyTooling.Testing            import Testcase, testsuite, testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


@testsuite("Model of a schema")
class Model(Testcase):
	"""Creating the types of a schema and their members."""

	@testcase("Type")
	def Type(self) -> None:
		"""
		A type registers in its schema.

		Creates two types, the second derived from the first, and checks their properties and the schema.
		"""
		schema =  Schema()
		base =    SchemaType("base", "Base", TypeKind.ComplexType, True, "A base type.", parent=schema)
		derived = SchemaType("derived", "Derived", TypeKind.ComplexType, parent=schema)

		self.assertTupleEqual((base, derived), schema.Types)
		self.assertIn("base", schema)
		self.assertNotIn("Base", schema)
		self.assertIs(schema, base.Parent)
		self.assertTupleEqual(
			("base", "Base", TypeKind.ComplexType, True, "A base type."),
			(base.ID, base.Name, base.Kind, base.IsAbstract, base.Documentation)
		)
		self.assertTupleEqual((None, "", None), (derived.Derivation, derived.BaseName, derived.BaseType))

		derived.DeriveFrom(DerivationKind.Extension, "Base", base)

		self.assertTupleEqual(
			(DerivationKind.Extension, "Base", base), (derived.Derivation, derived.BaseName, derived.BaseType)
		)

	@testcase("Content")
	def Content(self) -> None:
		"""
		Members and compositors register in their type or compositor.

		Creates an attribute, and a choice holding an element, and checks their properties and parents.
		"""
		schemaType = SchemaType("type", "Type", TypeKind.ComplexType)
		attribute =  SchemaMember(MemberKind.Attribute, "unit", "string", None, 0, 1, "mm", True, parent=schemaType)
		choice =     SchemaCompositor(CompositorKind.Choice, "group", 1, None, parent=schemaType)
		element =    SchemaMember(MemberKind.Element, "Type", "Type", schemaType, parent=choice)

		self.assertIsNone(schemaType.Parent)
		self.assertTupleEqual((attribute, choice), schemaType.Content)
		self.assertTupleEqual((element, ), choice.Content)
		self.assertIs(schemaType, choice.Parent)
		self.assertIs(choice, element.Parent)
		self.assertTupleEqual((CompositorKind.Choice, "group"), (choice.Kind, choice.Name))
		self.assertTupleEqual(
			(MemberKind.Attribute, "unit", "string", None, "mm", True),
			(attribute.Kind, attribute.Name, attribute.TypeName, attribute.Type, attribute.Default, attribute.IsFixed)
		)
		self.assertIs(schemaType, element.Type)
		self.assertIsNone(element.Default)
		self.assertFalse(element.IsFixed)

	@testcase("Occurrence")
	def Occurrence(self) -> None:
		"""
		The number of occurrences is a number or a range.

		Creates a member per pair of numbers, and checks the numbers and the text.
		"""
		for minimum, maximum, text in (
			(1,    1,    "required"),
			(0,    1,    "optional"),
			(2,    None, "2..*"),
			(None, None, "")
		):
			with self.subTest(minimum=minimum, maximum=maximum):
				member = SchemaMember(MemberKind.Element, "a", minimum=minimum, maximum=maximum)

				self.assertEqual(minimum, member.Minimum)
				self.assertEqual(maximum, member.Maximum)
				self.assertEqual(text, member.Occurrence)


@testsuite("Parameter checks")
class Parameters(Testcase):
	"""Missing and wrong parameters are rejected."""

	def _AssertRaises(self, function: Callable[..., Any], *checks: tuple[tuple, dict[str, Any], type, str]) -> None:
		"""
		Call a function with wrong parameters, and check the exceptions and their messages.

		:param function: The function or class.
		:param checks:   Per call the positional and the named parameters, the exception's type and its message.
		"""
		for arguments, parameters, exceptionType, message in checks:
			with self.subTest(message=message):
				with self.assertRaises(exceptionType) as context:
					function(*arguments, **parameters)
				self.assertEqual(message, str(context.exception))

	@testcase("Member")
	def Member(self) -> None:
		"""
		Every parameter of a member is checked.

		Creates members with one wrong parameter each.
		"""
		kind = MemberKind.Element
		self._AssertRaises(
			SchemaMember,
			((None, "a"), {},                ValueError, "Parameter 'kind' is None."),
			((1, "a"),    {},                TypeError,  "Parameter 'kind' is not of type 'MemberKind'."),
			((kind, None), {},               ValueError, "Parameter 'name' is None."),
			((kind, 1),    {},               TypeError,  "Parameter 'name' is not of type 'str'."),
			((kind, "a", None), {},          ValueError, "Parameter 'typeName' is None."),
			((kind, "a", 1),    {},          TypeError,  "Parameter 'typeName' is not of type 'str'."),
			((kind, "a"), {"schemaType": 1}, TypeError,  "Parameter 'schemaType' is not of type 'SchemaType'."),
			((kind, "a"), {"minimum": "1"},  TypeError,  "Parameter 'minimum' is not of type 'int'."),
			((kind, "a"), {"minimum": -1},   ValueError, "Parameter 'minimum' is negative."),
			((kind, "a"), {"maximum": "1"},  TypeError,  "Parameter 'maximum' is not of type 'int'."),
			((kind, "a"), {"maximum": -1},   ValueError, "Parameter 'maximum' is negative."),
			((kind, "a"), {"default": 1},    TypeError,  "Parameter 'default' is not of type 'str'."),
			((kind, "a"), {"isFixed": None}, ValueError, "Parameter 'isFixed' is None."),
			((kind, "a"), {"isFixed": 1},    TypeError,  "Parameter 'isFixed' is not of type 'bool'."),
			(
				(kind, "a"), {"parent": Schema()},
				TypeError, "Parameter 'parent' is not of type 'SchemaType' or 'SchemaCompositor'."
			)
		)

	@testcase("Constraint")
	def Constraint(self) -> None:
		"""
		Every parameter of a constraint is checked, and a rejected constraint isn't added to its parent.

		Creates constraints with one wrong parameter each, then a valid one, and checks its properties.
		"""
		kind =       ConstraintKind.KeyReference
		schemaType = SchemaType("a", "A", TypeKind.Element)
		parent =     {"parent": schemaType}
		self._AssertRaises(
			SchemaConstraint,
			((None, "a", "b", ()),        parent, ValueError, "Parameter 'kind' is None."),
			(("key", "a", "b", ()),       parent, TypeError,  "Parameter 'kind' is not of type 'ConstraintKind'."),
			((kind, None, "b", ()),       parent, ValueError, "Parameter 'name' is None."),
			((kind, 1, "b", ()),          parent, TypeError,  "Parameter 'name' is not of type 'str'."),
			((kind, "a", None, ()),       parent, ValueError, "Parameter 'selector' is None."),
			((kind, "a", 1, ()),          parent, TypeError,  "Parameter 'selector' is not of type 'str'."),
			((kind, "a", "b", None),      parent, ValueError, "Parameter 'fields' is None."),
			((kind, "a", "b", "@c"),      parent, TypeError,  "Parameter 'fields' is not an iterable of paths."),
			((kind, "a", "b", 1),         parent, TypeError,  "Parameter 'fields' is not an iterable of paths."),
			((kind, "a", "b", (1, )),     parent, TypeError,  "An element of parameter 'fields' is not of type 'str'."),
			((kind, "a", "b", (), 1),     parent, TypeError,  "Parameter 'keyName' is not of type 'str'."),
			((kind, "a", "b", ()), {"parent": 1}, TypeError,  "Parameter 'parent' is not of type 'SchemaType'.")
		)
		self.assertTupleEqual((), schemaType.Constraints)

		constraint = SchemaConstraint(kind, "a", "b", ["@c", "@d"], "k", parent=schemaType)
		self.assertTupleEqual((constraint, ), schemaType.Constraints)
		self.assertIs(schemaType, constraint.Parent)
		self.assertIs(kind, constraint.Kind)
		self.assertEqual(["a", "b", "k"], [constraint.Name, constraint.Selector, constraint.KeyName])
		self.assertTupleEqual(("@c", "@d"), constraint.Fields)

	@testcase("Rejected content")
	def Content(self) -> None:
		"""
		A member or compositor with a wrong parameter isn't added to its parent.

		Creates such a member and such a compositor in a type and in a compositor, and checks both have no content.
		"""
		schemaType = SchemaType("a", "A", TypeKind.ComplexType)
		compositor = SchemaCompositor(CompositorKind.Choice)
		for parent in (schemaType, compositor):
			for cls, arguments in (
				(SchemaMember,     (None, "a")),
				(SchemaMember,     (MemberKind.Element, "a", "b", "c")),
				(SchemaCompositor, (None, )),
				(SchemaCompositor, (CompositorKind.Choice, 1))
			):
				with self.subTest(parent=parent.__class__.__name__, cls=cls.__name__, arguments=arguments):
					with self.assertRaises((TypeError, ValueError)):
						cls(*arguments, parent=parent)
					self.assertTupleEqual((), parent.Content)

	@testcase("Exceptions of the model")
	def Exceptions(self) -> None:
		"""
		The model's exceptions have a common base-class, and a rejected type isn't added to the schema.

		Creates a second type 'a' and checks the exception's class, its note and the schema's types.
		"""
		schema = Schema()
		first =  SchemaType("a", "A", TypeKind.ComplexType, parent=schema)
		with self.assertRaises(SchemaModelError) as context:
			SchemaType("a", "B", TypeKind.ComplexType, parent=schema)

		self.assertIsInstance(context.exception, DuplicateTypeError)
		self.assertListEqual(["Got identifier 'a'."], context.exception.__notes__)
		self.assertTupleEqual((first, ), schema.Types)

	@testcase("Compositor")
	def Compositor(self) -> None:
		"""
		Every parameter of a compositor is checked.

		Creates compositors with one wrong parameter each.
		"""
		self._AssertRaises(
			SchemaCompositor,
			((None, ),                     {}, ValueError, "Parameter 'kind' is None."),
			(("all", ),                    {}, TypeError,  "Parameter 'kind' is not of type 'CompositorKind'."),
			((CompositorKind.Sequence, 1), {}, TypeError,  "Parameter 'name' is not of type 'str'.")
		)

	@testcase("Type")
	def Type(self) -> None:
		"""
		Every parameter of a type is checked, and its identifier is unique in the schema.

		Creates types with one wrong parameter each, and a second type 'a'.
		"""
		schema =     Schema()
		kind =       TypeKind.ComplexType
		schemaType = SchemaType("a", "A", kind, parent=schema)
		self._AssertRaises(
			SchemaType,
			((None, "A", kind),           {},                 ValueError, "Parameter 'identifier' is None."),
			((1, "A", kind),              {},                 TypeError,  "Parameter 'identifier' is not of type 'str'."),
			(("a", None, kind),           {},                 ValueError, "Parameter 'name' is None."),
			(("a", 1, kind),              {},                 TypeError,  "Parameter 'name' is not of type 'str'."),
			(("a", "A", None),            {},                 ValueError, "Parameter 'kind' is None."),
			(("a", "A", "object"),        {},                 TypeError,  "Parameter 'kind' is not of type 'TypeKind'."),
			(("a", "A", kind, None),      {},                 ValueError, "Parameter 'isAbstract' is None."),
			(("a", "A", kind, 1),         {},                 TypeError,  "Parameter 'isAbstract' is not of type 'bool'."),
			(("a", "A", kind, True, None), {},                ValueError, "Parameter 'documentation' is None."),
			(("a", "A", kind, True, 1),   {},                 TypeError,  "Parameter 'documentation' is not of type 'str'."),
			(("a", "A", kind), {"parent": schemaType}, TypeError, "Parameter 'parent' is not of type 'Schema'."),
			(("a", "A", kind), {"parent": schema}, DuplicateTypeError, "Schema has a type of this identifier already.")
		)
		self._AssertRaises(
			schemaType.DeriveFrom,
			((None, "b"),                        {}, ValueError, "Parameter 'derivation' is None."),
			(("extends", "b"),                   {}, TypeError,  "Parameter 'derivation' is not of type 'DerivationKind'."),
			((DerivationKind.Extension, None),   {}, ValueError, "Parameter 'baseName' is None."),
			((DerivationKind.Extension, 1),      {}, TypeError,  "Parameter 'baseName' is not of type 'str'."),
			((DerivationKind.Extension, "b", 1), {}, TypeError,  "Parameter 'baseType' is not of type 'SchemaType'.")
		)
