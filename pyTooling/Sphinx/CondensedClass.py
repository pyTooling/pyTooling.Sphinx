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

**The interface as a box.** ``:style: box`` draws the same members as a box like in UML
(:class:`~pyTooling.Sphinx.ClassDrawing.ClassBox`): a compartment each for the class variables, the properties and the
methods.
"""
from ast                           import AST, AnnAssign, Assign, AsyncFunctionDef, ClassDef, Constant, FunctionDef, \
                                          Module, Name, Subscript, get_source_segment, parse, unparse
from enum                          import Flag, auto
from re                            import sub as re_sub
from importlib.util                import find_spec
from pathlib                       import Path
from collections.abc               import Sequence
from typing                        import Any, ClassVar, Optional as Nullable, Union

from docutils                      import nodes
from docutils.parsers.rst          import directives
from sphinx.ext.graphviz           import figure_wrapper
from sphinx.util.docutils          import SphinxDirective

from pyTooling.Cartesian2D.Groups  import Canvas2D, YAxisDirection
from pyTooling.Common              import StringEnum
from pyTooling.Sphinx.ClassDrawing import ClassBox
from pyTooling.Sphinx.ClassModel   import ClassInterface, ClassKind, MethodKind, MethodMember, PropertyMember, Variable
from pyTooling.Sphinx.Drawing      import DrawingFormat
from pyTooling.Sphinx.Node         import Drawing
from pyTooling.Sphinx.ZoomBox      import boxDrawing, cssLength


Function = Union[FunctionDef, AsyncFunctionDef]
"""Definition of a function or a method."""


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


class ClassStyle(StringEnum):
	"""How the ``condensed-class`` directive shows a class, as option ``:style:`` states it."""

	Code = "code"   #: As Python code.
	Box =  "box"    #: As a box like in UML.

	DEFAULT = Code  #: Without a value, the class is shown as code.


class CondensedClass(SphinxDirective):
	"""
	The ``condensed-class`` directive: a class' public interface, rendered from its source.

	One argument, the dotted name of the class. ``:members:`` selects the :class:`kinds <MemberKind>` to render,
	``:exclude-members:`` drops names by name, ``:indent:`` sets the width of one indentation level, ``:width:`` the
	column a long signature is wrapped at, and ``:caption:`` puts a caption under the block.

	``:style: box`` draws a box. ``:alt:`` is its alternative text, ``:format:`` the drawing's
	:class:`~pyTooling.Sphinx.Drawing.DrawingFormat`, and ``:height:`` the height of the zoom box around a large drawing,
	which ``:no-zoom-box:`` leaves out.
	"""

	#: Decorators marking a function as a property getter.
	PROPERTY_DECORATORS: ClassVar[tuple[str, ...]] = ("property", "readonly", "cached_property")
	#: Decorators marking a method, which a derived class has to override.
	ABSTRACT_DECORATORS: ClassVar[tuple[str, ...]] = ("abstractmethod", "mustoverride", "notimplemented")
	#: Base classes of an enumeration.
	ENUMERATION_BASES:   ClassVar[tuple[str, ...]] = ("Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "StringEnum")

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
		"style":           ClassStyle.Parse,
		"alt":             directives.unchanged,
		"format":          DrawingFormat.Parse,
		"height":          cssLength,
		"no-zoom-box":     directives.flag,
	}

	def run(self) -> list[nodes.Node]:
		"""
		Parse the class' module, and render its interface as code or as a box.

		:returns: A ``literal_block`` node, a drawing, which is in a figure when a caption was given, or an error node when
		          the class couldn't be found.
		"""
		dottedName = self.arguments[0].strip()

		try:
			sourceFile, classPath = self._SplitDottedName(dottedName)
			kinds =    self._ParseMemberKinds(self.options.get("members", None))
			excluded = frozenset(
				name.strip() for name in self.options.get("exclude-members", "").split(",") if name.strip() != ""
			)
			source = sourceFile.read_text(encoding="utf-8")
			definition = self._FindClass(parse(source), classPath)
		except (OSError, SyntaxError, ValueError) as cause:
			return [self.state.document.reporter.error(
				f"condensed-class: {cause}", line=self.lineno
			)]

		self.env.note_dependency(str(sourceFile))

		code = self._RenderClass(
			definition, kinds, excluded, " " * self.options.get("indent", 2), self.options.get("width", 100), source
		)
		if self.options.get("style", ClassStyle.DEFAULT) is ClassStyle.Box:
			return [self._DrawClass(self._ReadInterface(definition, kinds, excluded, source), code)]

		node = nodes.literal_block(code, code)
		node["language"] = "Python"

		if (caption := self.options.get("caption")) is not None:
			node["caption"] = caption

		return [node]

	@staticmethod
	def _SplitDottedName(dottedName: str) -> tuple[Path, list[str]]:
		"""
		Split a dotted name into the file its module lives in and the path of class names within it.

		The longest prefix that names a module wins, so a class nested in a class is reachable and a module named like a
		class is not mistaken for one.

		:param dottedName:  Dotted name of the class, e.g. ``pyTooling.Stopwatch.Stopwatch``.
		:returns:           Tuple of the module's source file and the class names leading to the class.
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

	@staticmethod
	def _FindClass(tree: Module, classPath: list[str]) -> ClassDef:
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
					body = statement.body
					break
			else:
				raise ValueError(f"'{name}' is no class of the module or of the class containing it.")

		if definition is None:
			raise ValueError("No class was named.")

		return definition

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
		lines = [f"@{self._Render(decorator, source)}" for decorator in definition.decorator_list]
		inheritance = ", ".join((
			*(self._Render(base, source) for base in definition.bases),
			*(f"{keyword.arg}={self._Render(keyword.value, source)}" for keyword in definition.keywords),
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
		decorators = [self._DecoratorName(decorator) for decorator in function.decorator_list]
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
		return f"{indent}{self._Render(statement, source)}"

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
		lines = [f"{indent}@{self._Render(decorator, source)}" for decorator in function.decorator_list]
		prefix =    "async def" if isinstance(function, AsyncFunctionDef) else "def"
		returns =   "" if function.returns is None else f" -> {self._Render(function.returns, source)}"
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
		return [str(parameter) for parameter in self._ReadParameters(function, source)]

	def _ReadParameters(self, function: Function, source: str) -> list[Variable]:
		"""
		Read a function's parameters with their annotations and default values.

		:param function: The function or method to read the parameters of.
		:param source:   The source text the function was parsed from.
		:returns:        The parameters, and the separators ``/`` and ``*``.
		"""
		arguments = function.args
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
				None if argument.annotation is None else self._Render(argument.annotation, source),
				None if default is None else self._Render(default, source)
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

	def _ReadInterface(
		self,
		definition: ClassDef,
		kinds:      MemberKind,
		excluded:   frozenset[str],
		source:     str
	) -> ClassInterface:
		"""
		Read a class' public interface into a model.

		:param definition: The class to read.
		:param kinds:      The kinds of member to read.
		:param excluded:   Names not to read.
		:param source:     The source text the class was parsed from.
		:returns:          The interface.
		"""
		functions = [
			(statement, [self._DecoratorName(decorator) for decorator in statement.decorator_list])
			for statement in definition.body if isinstance(statement, (FunctionDef, AsyncFunctionDef))
		]
		isAbstract = (
			any(self._DecoratorName(decorator) == "abstractclass" for decorator in definition.decorator_list)
			or any(name in self.ABSTRACT_DECORATORS for _, decorators in functions for name in decorators)
		)
		classInterface = ClassInterface(
			definition.name, self._KindOf(definition), (self._Render(base, source) for base in definition.bases), isAbstract
		)

		if MemberKind.ClassVariables in kinds:
			for statement in definition.body:
				if self._IsClassVariable(statement):
					classInterface.AddMember(self._ReadClassVariable(statement, source))

		changeable = {function.name for function, decorators in functions if "setter" in decorators}
		for function, decorators in functions:
			if function.name in excluded or not self._IsSelected(function, kinds):
				continue

			returnType = None if function.returns is None else self._Render(function.returns, source)
			if any(name in self.PROPERTY_DECORATORS for name in decorators):
				classInterface.AddMember(PropertyMember(function.name, returnType, function.name not in changeable))
			elif "setter" not in decorators and "deleter" not in decorators:
				kind =       next((kind for kind in MethodKind if kind.value in decorators), MethodKind.Instance)
				parameters = self._ReadParameters(function, source)
				classInterface.AddMember(MethodMember(
					function.name,
					parameters if kind is MethodKind.Static else parameters[1:],
					returnType,
					kind,
					any(name in self.ABSTRACT_DECORATORS for name in decorators)
				))

		return classInterface

	@classmethod
	def _KindOf(cls, definition: ClassDef) -> ClassKind:
		"""
		Return what a class is, by its class keywords, its name and the names of its base classes.

		:param definition: The class.
		:returns:          The kind of the class.
		"""
		bases =   [cls._DecoratorName(base) for base in definition.bases]
		isMixin = any(
			keyword.arg == "mixin" and isinstance(keyword.value, Constant) and keyword.value.value is True
			for keyword in definition.keywords
		)
		if isMixin or definition.name.endswith("Mixin"):
			return ClassKind.Mixin
		elif any(base in cls.ENUMERATION_BASES for base in bases):
			return ClassKind.Enumeration
		elif any(base.endswith(("Error", "Exception", "Warning")) for base in bases):
			return ClassKind.Exception

		return ClassKind.Class

	def _ReadClassVariable(self, statement: Union[AnnAssign, Assign], source: str) -> Variable:
		"""
		Read a class variable. Its type is written without ``ClassVar[...]``.

		:param statement: The assignment.
		:param source:    The source text the assignment was parsed from.
		:returns:         The class variable.
		"""
		if isinstance(statement, Assign):
			return Variable(statement.targets[0].id, None, self._Render(statement.value, source))

		annotation = statement.annotation
		if isinstance(annotation, Subscript) and self._DecoratorName(annotation.value) == "ClassVar":
			annotation = annotation.slice

		return Variable(statement.target.id, self._Render(annotation, source), self._Render(statement.value, source))

	def _DrawClass(self, classInterface: ClassInterface, code: str) -> nodes.Element:
		"""
		Draw a class as a box.

		:param classInterface: The class.
		:param code:           The class as code, which other formats than HTML and LaTeX write.
		:returns:              The drawing, in a zoom box unless ``:no-zoom-box:`` is given, and in a figure when a caption
		                       was given.
		"""
		canvas = Canvas2D(YAxisDirection.Down)
		canvas.AddChild(ClassBox(classInterface, self.options.get("width", 60)).Draw())
		drawing = Drawing.FromCanvas(
			canvas,
			self.options.get("format", DrawingFormat.DEFAULT),
			self.options.get("alt", f"Interface of class {classInterface.Name}"),
			margin=1,
			location=self.get_location(),
			cacheDirectory=Path(self.env.doctreedir),
			text=code
		)
		node = drawing if "no-zoom-box" in self.options else boxDrawing(drawing, self.options.get("height", None))
		self.set_source_info(node)
		if (caption := self.options.get("caption")) is not None:
			return figure_wrapper(self, node, caption)

		return node

	@staticmethod
	def _DecoratorName(decorator: AST) -> str:
		"""
		Return the name a decorator expression ends in.

		``@readonly`` is a :class:`~ast.Name`, ``@functools.cached_property`` an :class:`~ast.Attribute` and
		``@Duration.setter`` an attribute of a name - all three are answered by their last component.

		:param decorator: The decorator expression.
		:returns:         The name the expression ends in, or an empty string for anything else.
		"""
		return getattr(decorator, "id", None) or getattr(decorator, "attr", None) or ""

	@staticmethod
	def _Render(node: AST, source: str) -> str:
		"""
		Render an expression the way it is **written**, not the way :func:`ast.unparse` would spell it.

		:func:`ast.unparse` normalizes as it goes: ``1.5e-3`` comes back as ``0.0015`` and a double-quoted string comes
		back single-quoted. Reading the source segment instead keeps the literal a reader would find in the file, which
		is the point of rendering from the source at all. An expression spanning several lines is folded onto one.

		:param node:   The expression to render.
		:param source: The source text the expression was parsed from.
		:returns:      The expression as it is written, or :func:`ast.unparse`'s spelling if the segment can't be read.
		"""
		segment = get_source_segment(source, node)

		return unparse(node) if segment is None else re_sub(r"\s*\n\s*", " ", segment).strip()
