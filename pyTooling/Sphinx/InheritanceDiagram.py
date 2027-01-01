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
A Sphinx directive drawing classes with their base-classes.

.. code-block:: rest

   .. inheritance-diagram:: pyTooling.Table.Row
      :parts: 1

The directive has the name and the options of the one in :mod:`sphinx.ext.inheritance_diagram`.
``pyTooling_ReplaceInheritanceDiagram = True`` in :file:`conf.py` replaces the directive of Sphinx. Then pages and
templates written for that extension are drawn by pyTooling, without Graphviz.

:mod:`pyTooling.Sphinx.ClassHierarchy` imports the classes and reads their base-classes, and
:mod:`pyTooling.Sphinx.InheritanceDrawing` draws them. The files of the classes are dependencies of the page, so editing
a class rebuilds the page.

Configuration value ``pyTooling_InheritanceDiagram`` sets the options' defaults for a whole project:

.. code-block:: python

   pyTooling_InheritanceDiagram = {
     "parts":     "1",
     "direction": "top-to-bottom"
   }

.. seealso::

   :ref:`DIR/InheritanceDiagram`
      |rarr| The directive's options, with rendered examples.
"""
from pathlib                             import Path
from typing                              import Any, ClassVar

from docutils                            import nodes
from docutils.parsers.rst                import directives
from sphinx.application                  import Sphinx
from sphinx.config                       import Config
from sphinx.ext.graphviz                 import figure_wrapper
from sphinx.util.logging                 import getLogger

from pyTooling.Cartesian2D               import BoundingBox2D
from pyTooling.Cartesian2D.Groups        import Canvas2D
from pyTooling.Common                    import StringEnum
from pyTooling.Decorators                import export
from pyTooling.Graph                     import Graph, Vertex
from pyTooling.Sphinx                    import ConfigurableDirective, SphinxExtensionError, parseBoolean, strip
from pyTooling.Sphinx.ClassDiagram       import parseNames
from pyTooling.Sphinx.ClassHierarchy     import HierarchyClass, HierarchyReader, OwnClasses
from pyTooling.Sphinx.ClassTree          import ClassTree
from pyTooling.Sphinx.Drawing            import LINE_WIDTH, DiagramDirection, DrawingFormat
from pyTooling.Sphinx.InheritanceDrawing import HierarchyGraphBuilder, createHierarchyGraph
from pyTooling.Sphinx.Node               import Drawing, DrawingLink
from pyTooling.Sphinx.ZoomBox            import boxDrawing, cssLength


__all__ = ["INHERITANCE_DIAGRAM_CONFIG", "REPLACE_INHERITANCE_DIAGRAM_CONFIG", "GRAPHVIZ_CONFIGS"]

INHERITANCE_DIAGRAM_CONFIG = "pyTooling_InheritanceDiagram"
"""Name of the configuration value with the defaults of the directive's options."""

REPLACE_INHERITANCE_DIAGRAM_CONFIG = "pyTooling_ReplaceInheritanceDiagram"
"""
Name of the configuration value, whether the directive of :mod:`sphinx.ext.inheritance_diagram` is replaced. Default:
``False``.
"""

GRAPHVIZ_CONFIGS = ("inheritance_graph_attrs", "inheritance_node_attrs", "inheritance_edge_attrs")
"""Configuration values of :mod:`sphinx.ext.inheritance_diagram` with attributes for Graphviz, which have no effect."""


@export
class HierarchyDirection(StringEnum):
	"""
	The direction from the base-classes to the derived classes, as option ``:direction:`` states it.

	Each member but ``Auto`` is a member of :class:`~pyTooling.Sphinx.Drawing.DiagramDirection`, too.
	"""

	LeftToRight = "left-to-right"  #: The base-classes are at the left side.
	TopToBottom = "top-to-bottom"  #: The base-classes are at the top.
	RightToLeft = "right-to-left"  #: The base-classes are at the right side.
	BottomToTop = "bottom-to-top"  #: The base-classes are at the bottom.
	Auto =        "auto"           #: ``TopToBottom``, or ``LeftToRight`` for a wide diagram, which is narrower then.

	DEFAULT =     LeftToRight      #: An option without a value has the direction of Sphinx' directive.


@export
class InheritanceDiagram(ConfigurableDirective):
	"""
	The ``inheritance-diagram`` directive: classes with their base-classes, each a box linked to the class' description.

	The argument names classes and modules, separated by whitespace. A module stands for each class defined in it. A name
	is looked for in the current module of the Python domain at first.

	``:parts:`` is the number of parts of the dotted names shown. ``:top-classes:`` names classes, above which nothing is
	drawn. ``:private-bases:`` adds private base-classes, ``:include-subclasses:`` the classes derived from the named
	ones. ``:builtins: no`` leaves out built-in base-classes; :class:`object` is never drawn.

	``:direction:`` is the :class:`HierarchyDirection` from the base-classes to the derived ones. ``:own-classes:``
	are the :class:`~pyTooling.Sphinx.ClassHierarchy.OwnClasses`. All others have a style for their
	:class:`~pyTooling.Sphinx.ClassHierarchy.ClassOrigin`: lighter colors, a dashed outline, or no color.

	``:caption:`` writes a caption below the drawing, ``:alt:`` is its alternative text, and ``:format:`` its
	:class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. A drawing larger than the page is in a zoom box, whose height
	``:height:`` states; ``:no-zoom-box:`` leaves it out. ``:no-save-button:`` leaves out the button, by which a reader
	saves the drawing.

	A single class without a base-class to draw is described by a line of text, unless it has a caption.
	"""

	directiveName: str = "inheritance-diagram"       #: Name the directive is invoked by.
	configName:    str = INHERITANCE_DIAGRAM_CONFIG  #: Name of the configuration value with the options' defaults.

	has_content =               False  #: A boolean; ``True`` if content is allowed.
	required_arguments =        1      #: Number of required directive arguments: the names, separated by whitespace.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = True   #: A boolean; ``True`` if the last argument may contain spaces.

	#: Options having a default in the configuration, with their validator functions.
	configurableOptions: ClassVar[dict[str, Any]] = {
		"parts":              int,
		"private-bases":      parseBoolean,
		"builtins":           parseBoolean,
		"include-subclasses": parseBoolean,
		"top-classes":        parseNames,
		"own-classes":        OwnClasses.Parse,
		"direction":          HierarchyDirection.Parse,
		"format":             DrawingFormat.Parse,
		"height":             cssLength
	}
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		**configurableOptions,
		"caption":        strip,
		"alt":            strip,
		"no-zoom-box":    directives.flag,
		"no-save-button": directives.flag
	}

	def run(self) -> list[nodes.Node]:
		"""
		Read the classes and draw them.

		:returns: The drawing, in a zoom box unless ``:no-zoom-box:`` is given, and in a figure when a caption was given; a
		          line of text for a class without base-classes; or the message of whatever went wrong while importing the
		          classes.
		"""
		options = self._Options()
		names =   self.arguments[0].split()
		caption = options.get("caption", None)
		reader =  HierarchyReader(
			options.get("builtins", True), options.get("private-bases", False), options.get("top-classes", None),
			self.config["inheritance_alias"]
		)
		try:
			currentModule = self.env.ref_context.get("py:module", None)
			named =         [cls for name in names for cls in reader.Find(name, currentModule)]
		except SphinxExtensionError as ex:
			return [self.state.document.reporter.error(f"{self.directiveName}: {ex}", line=self.lineno)]

		if len(named) == 0:
			message = f"{self.directiveName}: No class is defined in '{', '.join(names)}'."
			return [self.state.document.reporter.error(message, line=self.lineno)]

		classes = reader.Read(named, options.get("include-subclasses", False))
		for sourceFile in reader.SourceFiles:
			self.env.note_dependency(str(sourceFile))

		for name in reader.MissingTopClasses:
			if name in self.options.get("top-classes", ()):
				getLogger(__name__).warning(
					f"{self.directiveName}: Class '{name}' of option ':top-classes:' isn't in the diagram.",
					location=self.get_location(), type="pyTooling", subtype="inheritance_diagram"
				)

		if len(classes) == 1 and caption is None:
			return [self._DescribeBases(named[0])]

		graph =  createHierarchyGraph(classes, options.get("parts", 0), options.get("own-classes", OwnClasses.DEFAULT))
		canvas = self._Draw(graph, options.get("direction", HierarchyDirection.DEFAULT))
		drawing = Drawing.FromCanvas(
			canvas,
			options.get("format", DrawingFormat.DEFAULT),
			options.get("alt", f"Inheritance diagram of {', '.join(name.rpartition('.')[2] for name in names)}"),
			location=self.get_location(),
			cacheDirectory=Path(self.env.doctreedir),
			links=[
				self._CreateLink(shape.Value.ID, shape.BoundingBox)
				for shape in canvas.Children if isinstance(shape.Value, Vertex)
			],
			save="no-save-button" not in options,
			text="\n".join(self._Text(hierarchyClass) for hierarchyClass in classes)
		)

		node = drawing if "no-zoom-box" in options else boxDrawing(drawing, options.get("height", None))
		self.set_source_info(node)
		return [node if caption is None else figure_wrapper(self, node, caption)]

	@staticmethod
	def _Draw(graph: Graph, direction: HierarchyDirection) -> Canvas2D:
		"""
		Draw a hierarchy.

		:param graph:     The graph of the hierarchy.
		:param direction: The direction from the base-classes to the derived ones.
		:returns:         The drawing.
		"""
		if direction is not HierarchyDirection.Auto:
			return HierarchyGraphBuilder(DiagramDirection(direction.value).ToLayoutDirection()).Draw(graph)

		canvas = HierarchyGraphBuilder(DiagramDirection.TopToBottom.ToLayoutDirection()).Draw(graph)
		if canvas.Size.Width > LINE_WIDTH:
			other = HierarchyGraphBuilder(DiagramDirection.LeftToRight.ToLayoutDirection()).Draw(graph)
			if other.Size.Width < canvas.Size.Width:
				return other

		return canvas

	def _CreateReferences(self, dottedName: str) -> list[nodes.Node]:
		"""
		Create the reference to a class, as role ``:class:`` does. It shows the class' name without its module.

		:param dottedName: Name of the class with its module.
		:returns:          The nodes of the reference.
		"""
		target =        f"~{dottedName}"
		references, _ = self.env.domains.python_domain.role("class")(
			"class", f":class:`{target}`", target, self.lineno, self.state.inliner
		)

		return references

	def _CreateLink(self, hierarchyClass: HierarchyClass, area: BoundingBox2D) -> DrawingLink:
		"""
		Create the link of a class' box.

		:param hierarchyClass: The class.
		:param area:           The box in the coordinates of the canvas.
		:returns:              The link, whose tooltip is the name of the class with its module, and its summary.
		"""
		summary = hierarchyClass.Summary
		return DrawingLink(
			"", *self._CreateReferences(hierarchyClass.DottedName),
			area=area,
			tooltip=f"{hierarchyClass.DottedName}{'' if summary == '' else f': {summary}'}"
		)

	def _DescribeBases(self, cls: type) -> nodes.paragraph:
		"""
		Describe a class, which has no base-class to draw, by naming all of its base-classes.

		:param cls: The class.
		:returns:   The line of text. A private class isn't linked.
		"""
		bases =     cls.__bases__
		paragraph = nodes.paragraph("", "Base-class: " if len(bases) < 2 else "Base-classes: ")
		for index, base in enumerate(bases):
			if index > 0:
				paragraph += nodes.Text(", ")

			if base.__name__.startswith("_"):
				paragraph += nodes.literal("", base.__name__)
			else:
				paragraph += self._CreateReferences(ClassTree._Name(base))

		self.set_source_info(paragraph)
		return paragraph

	@staticmethod
	def _Text(hierarchyClass: HierarchyClass) -> str:
		"""
		Return a class as text, which other formats than HTML and LaTeX write.

		:param hierarchyClass: The class.
		:returns:              The name, and the names of the base-classes in parentheses.
		"""
		bases = hierarchyClass.Bases
		return hierarchyClass.Name if len(bases) == 0 else f"{hierarchyClass.Name}({', '.join(bases)})"


@export
def replaceInheritanceDiagram(sphinx: Sphinx, config: Config) -> None:
	"""
	Call-back for Sphinx' ``config-inited`` event, replacing the directive of :mod:`sphinx.ext.inheritance_diagram`, if
	the configuration says so.

	A setting without effect is warned about: the ones for Graphviz, if the directive is replaced, else the defaults of
	the options.

	:param sphinx:                The Sphinx application.
	:param config:                The configuration.
	:raises SphinxExtensionError: If the configuration value names an unknown option.
	:raises SphinxExtensionError: If the value of an option is wrong.
	"""
	InheritanceDiagram.CheckConfiguration(config)
	if not config[REPLACE_INHERITANCE_DIAGRAM_CONFIG]:
		if len(config[INHERITANCE_DIAGRAM_CONFIG]) > 0:
			getLogger(__name__).warning(
				f"conf.py: '{INHERITANCE_DIAGRAM_CONFIG}' has no effect, as Sphinx' directive draws the inheritance diagrams. "
				f"Set '{REPLACE_INHERITANCE_DIAGRAM_CONFIG} = True' to replace it.",
				type="pyTooling", subtype="inheritance_diagram"
			)

		return

	sphinx.add_directive(InheritanceDiagram.directiveName, InheritanceDiagram, override=True)
	for name in GRAPHVIZ_CONFIGS:
		if len(config[name]) > 0:
			getLogger(__name__).warning(
				f"conf.py: '{name}' has no effect, as Graphviz doesn't draw the inheritance diagrams. Remove it, or "
				f"remove '{REPLACE_INHERITANCE_DIAGRAM_CONFIG}' to use Graphviz.",
				type="pyTooling", subtype="inheritance_diagram"
			)
