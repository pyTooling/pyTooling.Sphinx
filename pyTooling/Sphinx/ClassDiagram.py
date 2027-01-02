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
A Sphinx directive drawing classes as boxes like in UML.

.. code-block:: rest

   .. class-diagram:: pyTooling.URI.Host
      :caption: The interface of a host.

A diagram of several classes has an edge from a field or property to the class, which is its type:

.. code-block:: rest

   .. class-diagram::
      :module: pyTooling.Table

      RowGroup
      Row

:mod:`pyTooling.Sphinx.ClassReader` reads the classes from their source, without importing them, and
:mod:`pyTooling.Sphinx.ClassDrawing` draws them. Each file read is registered as a dependency of the page, so editing a
class rebuilds the page.

The options select the members shown. Configuration value ``pyTooling_ClassDiagram`` sets the options' defaults for a
whole project:

.. code-block:: python

   pyTooling_ClassDiagram = {
     "fields":          "public, friend",
     "exclude-members": "__repr__, _abc_*"
   }

.. seealso::

   :ref:`DIR/ClassDiagram`
      |rarr| The directive's options, with rendered examples.
"""
from pathlib                         import Path
from typing                          import Any, ClassVar, Optional as Nullable

from docutils                        import nodes
from docutils.parsers.rst            import directives
from sphinx.addnodes                 import pending_xref
from sphinx.application              import Sphinx
from sphinx.config                   import Config
from sphinx.ext.graphviz             import figure_wrapper
from sphinx.util.logging             import getLogger

from pyTooling.Cartesian2D.Groups    import Canvas2D
from pyTooling.Decorators            import export
from pyTooling.Sphinx                import ConfigurableDirective, parseBoolean, strip
from pyTooling.Sphinx.ClassDrawing   import ClassBox, createClassGraph
from pyTooling.Sphinx.ClassModel     import MemberSelection, MethodKind, Visibility
from pyTooling.Sphinx.ClassReader    import ClassGraphReader
from pyTooling.Sphinx.Drawing        import DiagramDirection, DrawingFormat
from pyTooling.Sphinx.Node           import Drawing, DrawingLink
from pyTooling.Sphinx.StructureGraph import StructureGraphBuilder
from pyTooling.Sphinx.ZoomBox        import boxDrawing, cssLength


__all__ = ["CLASS_DIAGRAM_CONFIG"]

CLASS_DIAGRAM_CONFIG = "pyTooling_ClassDiagram"
"""Name of the configuration value with the defaults of the directive's options."""


@export
def parseVisibility(option: Nullable[str]) -> Visibility:
	"""
	Option converter reading the visibilities of members.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The visibilities; without a value, the public members.
	:raises ValueError: If the option has an unknown name.
	"""
	return Visibility.Public if option is None or option.strip() == "" else Visibility.Parse(option)


@export
def parseMethodKinds(option: Nullable[str]) -> list[MethodKind]:
	"""
	Option converter reading kinds of methods, separated by commas.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The kinds.
	:raises ValueError: If the option names nothing, or an unknown kind.
	"""
	return [MethodKind.Parse(name) for name in parseNames(option)]


@export
def parseNames(option: Nullable[str]) -> list[str]:
	"""
	Option converter reading names of members, separated by commas.

	:param option:      The option's value as it was written; ``None`` if the option has no value.
	:returns:           The names, which can have the wildcards ``*`` and ``?``.
	:raises ValueError: If the option names nothing.
	"""
	names = [] if option is None else [name.strip() for name in option.split(",") if name.strip() != ""]
	if len(names) == 0:
		raise ValueError("No name given.")

	return names


@export
class ClassDiagram(ConfigurableDirective):
	"""
	The ``class-diagram`` directive: classes, drawn as boxes, with an edge from a field or property to its class.

	The argument is the name of a class with its module, and the content names further classes, one per line. ``:module:``
	is a common beginning of these names. ``:depth:`` adds the classes, which the drawn fields and properties refer to,
	except the ones named by ``:exclude:``. ``:direction:`` is the :class:`~pyTooling.Sphinx.Drawing.DiagramDirection` of
	the edges.

	``:fields:``, ``:class-variables:``, ``:properties:`` and ``:methods:`` state the
	:class:`~pyTooling.Sphinx.ClassModel.Visibility` of the members shown, and ``:method-kinds:`` the kinds of methods.
	``:inherited:`` adds the members of the base classes. ``:include-members:`` and ``:exclude-members:`` name members
	shown in any case, and never. ``:width:`` is the largest number of characters of a signature in one row.

	``:links: no`` leaves out the links in HTML.

	``:caption:`` writes a caption below the drawing, ``:alt:`` is its alternative text, and ``:format:`` its
	:class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. A drawing larger than the page is in a zoom box, whose height
	``:height:`` states; ``:no-zoom-box:`` leaves it out. ``:no-save-button:`` leaves out the button, by which a
	reader saves the drawing.
	"""

	directiveName: str = "class-diagram"       #: Name the directive is invoked by.
	configName:    str = CLASS_DIAGRAM_CONFIG  #: Name of the configuration value with the options' defaults.

	has_content =               True   #: A boolean; ``True`` if content is allowed.
	required_arguments =        0      #: Number of required directive arguments.
	optional_arguments =        1      #: Number of optional arguments after the required ones: the name of a class.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.

	#: Options having a default in the configuration, with their validator functions.
	configurableOptions: ClassVar[dict[str, Any]] = {
		"fields":          parseVisibility,
		"class-variables": parseVisibility,
		"properties":      parseVisibility,
		"methods":         parseVisibility,
		"method-kinds":    parseMethodKinds,
		"inherited":       parseBoolean,
		"include-members": parseNames,
		"exclude-members": parseNames,
		"exclude":         parseNames,
		"depth":           directives.nonnegative_int,
		"direction":       DiagramDirection.Parse,
		"links":           parseBoolean,
		"width":           directives.positive_int,
		"format":          DrawingFormat.Parse,
		"height":          cssLength
	}
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		**configurableOptions,
		"module":         strip,
		"caption":        strip,
		"alt":            strip,
		"no-zoom-box":    directives.flag,
		"no-save-button": directives.flag
	}

	#: Members of a selection by the option stating them.
	_SELECTION: ClassVar[dict[str, str]] = {
		"fields":          "fields",
		"class-variables": "variables",
		"properties":      "properties",
		"methods":         "methods",
		"method-kinds":    "methodKinds",
		"include-members": "include",
		"exclude-members": "exclude"
	}

	def run(self) -> list[nodes.Node]:
		"""
		Read the classes and draw them.

		:returns: The drawing, in a zoom box unless ``:no-zoom-box:`` is given, and in a figure when a caption was given;
		          or the message of whatever went wrong while reading the classes.
		"""
		options =   self._Options()
		selection = MemberSelection(**{
			parameter: options[option] for option, parameter in self._SELECTION.items() if option in options
		})
		module =    options.get("module", None)
		names =     [
			name if module is None else f"{module}.{name}"
			for line in (*self.arguments, *self.content) if (name := line.strip()) != ""
		]
		if len(names) == 0:
			return [self.state.document.reporter.error(f"{self.directiveName}: No class is named.", line=self.lineno)]

		hasLinks = options.get("links", True)
		reader =   ClassGraphReader(selection, options.get("inherited", False), hasLinks)
		try:
			classes = reader.Read(names, options.get("depth", 0), options.get("exclude", None))
		except (OSError, SyntaxError, ValueError) as cause:
			return [self.state.document.reporter.error(f"{self.directiveName}: {cause}", line=self.lineno)]
		finally:
			for sourceFile in reader.SourceFiles:
				self.env.note_dependency(str(sourceFile))

		for problem in reader.Problems:
			getLogger(__name__).warning(
				f"{self.directiveName}: {problem}", location=self.get_location(), type="pyTooling", subtype="class_diagram"
			)

		graph =     createClassGraph(classes, selection, options.get("width", 60))
		direction = options.get("direction", DiagramDirection.DEFAULT).ToLayoutDirection()
		named =     [name.rpartition(".")[2] for name in dict.fromkeys(names)]
		canvas =    StructureGraphBuilder(direction).Draw(graph)
		drawing =   Drawing.FromCanvas(
			canvas,
			options.get("format", DrawingFormat.DEFAULT),
			options.get("alt", f"Diagram of {'class' if len(named) == 1 else 'classes'} {', '.join(named)}"),
			location=self.get_location(),
			cacheDirectory=Path(self.env.doctreedir),
			links=self._CreateLinks(canvas) if hasLinks else None,
			save="no-save-button" not in options,
			text="\n".join(self._Text(vertex.Value) for vertex in graph.IterateVertices())
		)

		node = drawing if "no-zoom-box" in options else boxDrawing(drawing, options.get("height", None))
		self.set_source_info(node)
		if (caption := options.get("caption", None)) is not None:
			return [figure_wrapper(self, node, caption)]

		return [node]

	@staticmethod
	def _CreateLinks(canvas: Canvas2D) -> list[DrawingLink]:
		"""
		Create the links of the drawn boxes.

		Sphinx resolves a link like role ``:obj:``. If nothing describes the target, the area isn't a link, and it isn't
		reported. The key :kbd:`Tab` moves from class to class.

		:param canvas: The drawing.
		:returns:      A list of the links, box by box. The tooltip is the name of the target.
		"""
		links = []
		for group in canvas.Children:
			if not isinstance(group.Value, ClassBox):
				continue

			for index, (area, dottedNames) in enumerate(group.Value.IterateLinks(group)):
				references = (
					pending_xref("", nodes.inline(), refdomain="py", reftype="obj", reftarget=dottedName)
					for dottedName in dottedNames
				)
				links.append(DrawingLink(
					"", *references, area=area, tooltip=dottedNames[0], optional=True, focusable=index == 0
				))

		return links

	@staticmethod
	def _Text(box: ClassBox) -> str:
		"""
		Return a box as text, which other formats than HTML and LaTeX write.

		:param box: The box.
		:returns:   A line per headline and row.
		"""
		lines = [f"{box.Name} {box.Kind}"]
		for compartment in box.Compartments:
			if compartment.Headline is not None:
				lines.append(f"  {compartment.Headline}")

			for row in compartment.IterateRows():
				depth = 1 if row.Parent is compartment else 2
				texts = (cell.Text for cell in row.Cells if cell is not None)
				lines.append(f"{'  ' * (depth + 1)}{'  '.join(texts)}")

		return "\n".join(lines)


@export
def checkClassDiagramConfiguration(sphinx: Sphinx, config: Config) -> None:
	"""
	Call-back for Sphinx' ``config-inited`` event, checking the defaults of the options of ``class-diagram``.

	:param sphinx:                The Sphinx application.
	:param config:                The configuration.
	:raises SphinxExtensionError: If the configuration value names an unknown option.
	:raises SphinxExtensionError: If the value of an option is wrong.
	"""
	ClassDiagram.CheckConfiguration(config)
