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
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
A Sphinx directive rendering a class' **public interface** as a condensed code block.

A reader arriving at a page wants to see the shape of a type before reading about it: what it is derived from, what
can be called on it, and what can be read from it. The API reference answers that in several screens of prose; a
hand-written summary answers it in one - and drifts from the code the day the class changes.

.. code-block:: rest

   .. condensed-class:: pyTooling.Stopwatch.Stopwatch
      :caption: The interface of a stopwatch.

renders the class line, its class variables, its methods and its properties, each with the signature it is declared
with and ``...`` for a body:

.. code-block:: python

   @export
   class Stopwatch(SlottedObject):
     def __init__(self, name: Nullable[str] = None, started: bool = False) -> None:
       ...

     def Start(self) -> None:
       ...

     @readonly
     def Duration(self) -> float:
       ...

**The source is parsed, not imported.** Three things follow from that: the annotations appear as they are *written*
(``Nullable[str]``, not the ``Optional[str]`` an import would resolve it to), the declaration order is the order in
the file, and a metaclass such as :class:`~pyTooling.MetaClasses.ExtendedType` can't hide a member behind a
descriptor it installed. The file is registered as a dependency of the page, so editing the class rebuilds the page.

**What is left out** is what the surrounding text is for: bodies, doc-strings, and the annotated attributes that
make up a slotted class' fields - those are implementation. Class *variables* are kept, because a name with a value
at class level is part of what a caller may read.

.. attention::

   The directive :rst:dir:`class-diagram` replaces this directive, which will be removed in v2.0.0.
"""
from ast                          import AST, AnnAssign, Assign, AsyncFunctionDef, ClassDef, FunctionDef, Name, \
                                         parse
from enum                         import Flag, auto
from typing                       import Any, ClassVar, Optional as Nullable, Union

from docutils                     import nodes
from docutils.parsers.rst         import directives
from sphinx.util.docutils         import SphinxDirective

from pyTooling.Sphinx.ClassReader import ClassReader, Function


class MemberKind(Flag):
	"""
	The kinds of member the ``condensed-class`` directive can render.

	A document selects them by name in ``:members:``, spelled in any case: ``:members: ClassVariables, Properties``.
	The order the members are declared in is the order they are rendered in.
	"""

	ClassVariables = auto()  #: A name assigned a value at class level.
	Dunders =        auto()  #: A method with leading and trailing double underscores.
	Methods =        auto()  #: A public method.
	Properties =     auto()  #: A method decorated as a property's getter, setter or deleter.

	All = ClassVariables | Dunders | Methods | Properties  #: Every kind of member.


class CondensedClass(SphinxDirective):
	"""
	The ``condensed-class`` directive: a class' public interface, rendered from its source.

	One argument, the dotted name of the class. ``:members:`` selects the :class:`kinds <MemberKind>` to render,
	``:exclude-members:`` drops names by name, ``:indent:`` sets the width of one indentation level, ``:width:`` the
	column a long signature is wrapped at, and ``:caption:`` puts a caption under the block.
	"""

	#: Decorators marking a function as a property getter.
	PROPERTY_DECORATORS: ClassVar[tuple[str, ...]] = ("property", "readonly", "cached_property")

	has_content =               False  #: A boolean; ``True`` if content is allowed.
	required_arguments =        1      #: Number of required directive arguments: the dotted name.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	option_spec:                dict[str, Any] = {  #: Mapping of option names to validator functions.
		"members":         directives.unchanged,
		"exclude-members": directives.unchanged,
		"indent":          directives.positive_int,
		"width":           directives.positive_int,
		"caption":         directives.unchanged,
	}

	def run(self) -> list[nodes.Node]:
		"""
		Parse the class' module, render its interface and return it as a literal block.

		:returns: A ``literal_block`` node, or an error node when the class couldn't be found.
		"""
		dottedName = self.arguments[0].strip()

		try:
			sourceFile, classPath = ClassReader.SplitDottedName(dottedName)
			kinds =    self._ParseMemberKinds(self.options.get("members", None))
			excluded = frozenset(
				name.strip() for name in self.options.get("exclude-members", "").split(",") if name.strip() != ""
			)
			source =     sourceFile.read_text(encoding="utf-8")
			definition = ClassReader.FindClass(parse(source), classPath)
		except (OSError, SyntaxError, ValueError) as cause:
			return [self.state.document.reporter.error(
				f"condensed-class: {cause}", line=self.lineno
			)]

		self.env.note_dependency(str(sourceFile))

		code = self._RenderClass(
			definition, kinds, excluded, " " * self.options.get("indent", 2), self.options.get("width", 100), source
		)
		node = nodes.literal_block(code, code)
		node["language"] = "Python"

		if (caption := self.options.get("caption")) is not None:
			node["caption"] = caption

		return [node]

	@staticmethod
	def _ParseMemberKinds(members: Nullable[str]) -> MemberKind:
		"""
		Read the ``:members:`` option.

		The names are matched against :class:`MemberKind`'s members without regard to case, so a document may spell
		them the way it reads best.

		:param members:     The option's value, or ``None`` if it wasn't given.
		:returns:           The kinds of member to render.
		:raises ValueError: If a name is not a member of :class:`MemberKind`.
		"""
		if members is None:
			return MemberKind.All

		# a Flag's 'name' is typed optional, because a combination of members has none
		byName = {kind.name.lower(): kind for kind in MemberKind if kind.name is not None}

		kinds = MemberKind(0)
		unknown = []
		for name in (name.strip() for name in members.split(",")):
			if name == "":
				continue
			elif (kind := byName.get(name.lower())) is None:
				unknown.append(name)
			else:
				kinds |= kind

		if len(unknown) > 0:
			raise ValueError(
				f"Unknown member kind(s): {', '.join(sorted(unknown))}. "
				f"Known are: {', '.join(kind.name for kind in MemberKind if kind.name is not None)}."
			)

		return kinds

	def _RenderClass(
		self,
		definition: ClassDef,
		kinds: MemberKind,
		excluded: frozenset[str],
		indent: str,
		width: int,
		source: str
	) -> str:
		"""
		Render a class' public interface as Python source.

		:param definition: The class to render.
		:param kinds:      The kinds of member to render.
		:param excluded:   Names not to render.
		:param indent:     Indentation of one level.
		:param width:      Column a signature is wrapped at.
		:param source:     The source text the class was parsed from.
		:returns:          The condensed class, ready for a literal block.
		"""
		lines = [f"@{ClassReader.RenderExpression(decorator, source)}" for decorator in definition.decorator_list]
		inheritance = ", ".join((
			*(ClassReader.RenderExpression(base, source) for base in definition.bases),
			*(f"{keyword.arg}={ClassReader.RenderExpression(keyword.value, source)}" for keyword in definition.keywords),
		))

		lines.append(f"class {definition.name}({inheritance}):" if inheritance != "" else f"class {definition.name}:")

		members: list[list[str]] = []
		variables: list[str] = []
		for statement in definition.body:
			if (MemberKind.ClassVariables in kinds and isinstance(statement, (AnnAssign, Assign))
					and self._IsClassVariable(statement)):
				variables.append(self._FormatClassVariable(statement, indent, source))
			elif isinstance(statement, (FunctionDef, AsyncFunctionDef)):
				if statement.name in excluded or not self._IsSelected(statement, kinds):
					continue

				members.append(self._FormatFunction(statement, indent, width, source))

		if len(variables) > 0:
			members.insert(0, variables)

		if len(members) == 0:
			lines.append(f"{indent}...")
		else:
			for member in members:
				lines.append("")
				lines.extend(member)

		return "\n".join(lines)

	def _IsSelected(self, function: Function, kinds: MemberKind) -> bool:
		"""
		Check if a method is one of the selected kinds and is public.

		A property is decided by its decorators - ``@property``, ``@readonly`` or a ``@<name>.setter`` - and everything
		else is a method. A name with one leading underscore is implementation and is never rendered; a dunder is not.

		:param function: The method to classify.
		:param kinds:    The kinds of member to render.
		:returns:        ``True``, if the method is to be rendered.
		"""
		decorators = [ClassReader.DecoratorName(decorator) for decorator in function.decorator_list]
		isProperty = (
			any(decorator in self.PROPERTY_DECORATORS for decorator in decorators)
			or any(decorator in ("setter", "deleter") for decorator in decorators)
		)

		if isProperty:
			return MemberKind.Properties in kinds

		if function.name.startswith("__") and function.name.endswith("__"):
			return MemberKind.Dunders in kinds

		return MemberKind.Methods in kinds and not function.name.startswith("_")

	@staticmethod
	def _IsClassVariable(statement: AST) -> bool:
		"""
		Check if a statement declares a public class variable rather than a field.

		A class' **fields** are annotated without a value - that is what ``ExtendedType(slots=True)`` reads them from -
		and are implementation. A name that is *assigned* at class level is a class variable, and a public one is part
		of what a caller may read.

		:param statement: The statement to classify.
		:returns:         ``True``, if the statement assigns a public name at class level.
		"""
		if isinstance(statement, AnnAssign):
			target, hasValue = statement.target, statement.value is not None
		elif isinstance(statement, Assign) and len(statement.targets) == 1:
			target, hasValue = statement.targets[0], True   # type: ignore[assignment]
		else:
			return False

		return hasValue and isinstance(target, Name) and not target.id.startswith("_")

	def _FormatClassVariable(self, statement: Union[AnnAssign, Assign], indent: str, source: str) -> str:
		"""
		Render a class variable with its annotation and its value.

		:param statement: The assignment to render.
		:param indent:    Indentation of one level.
		:param source:    The source text the assignment was parsed from.
		:returns:         The class variable as it is declared.
		"""
		return f"{indent}{ClassReader.RenderExpression(statement, source)}"

	def _FormatFunction(self, function: Function, indent: str, width: int, source: str) -> list[str]:
		"""
		Render a method as its decorators, its signature and an elided body.

		A signature longer than ``width`` is broken after each parameter, the way it would be written by hand - a
		``__exit__`` with three annotated parameters doesn't fit on any page.

		:param function: The method to render.
		:param indent:   Indentation of one level.
		:param width:    Column the signature is wrapped at.
		:param source:   The source text the method was parsed from.
		:returns:        The lines the method is rendered as.
		"""
		lines =     [f"{indent}@{ClassReader.RenderExpression(decorator, source)}" for decorator in function.decorator_list]
		prefix =    "async def" if isinstance(function, AsyncFunctionDef) else "def"
		returns =   "" if function.returns is None else f" -> {ClassReader.RenderExpression(function.returns, source)}"
		arguments = self._FormatArguments(function, source)
		signature = f"{indent}{prefix} {function.name}({', '.join(arguments)}){returns}:"

		if len(signature) <= width or len(arguments) == 0:
			lines.append(signature)
		else:
			lines.append(f"{indent}{prefix} {function.name}(")
			lines.extend(f"{indent}{indent}{argument}," for argument in arguments)
			lines.append(f"{indent}){returns}:")

		lines.append(f"{indent}{indent}...")

		return lines

	def _FormatArguments(self, function: Function, source: str) -> list[str]:
		"""
		Render a function's parameters the way they are declared, one string each.

		The parameters are returned **as a list** rather than joined: an annotation may contain a comma of its own -
		``dict[str, int]``, ``tuple[int, ...]``, ``Union[int, str]`` - so a joined string cannot be split back into
		parameters, which is what wrapping a long signature needs to do.

		:class:`ast.unparse` also writes ``name: str=None`` for an annotated parameter with a default; PEP 8 spaces that
		as ``name: str = None``, which is how the sources are written, so the parts are assembled here instead.

		:param function: The function or method to render the parameters of.
		:param source:   The source text the function was parsed from.
		:returns:        One string per parameter, without the enclosing parentheses.
		"""
		return [str(parameter) for parameter in ClassReader.ReadParameters(function, source)]
