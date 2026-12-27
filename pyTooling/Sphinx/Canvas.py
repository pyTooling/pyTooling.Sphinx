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
A Sphinx directive drawing with :mod:`pyTooling.Cartesian2D`: its content is Python code, which builds the drawing.

The directive ``pytooling:canvas`` of domain ``pytooling`` runs its content in a new namespace, which offers the
drawing model's names and a canvas named ``canvas`` (:meth:`Canvas._CreateNamespace`). What the code puts on
``canvas`` is drawn:

.. code-block:: ReST

   .. pytooling:canvas::
      :caption: A triangle and its altitude.
      :margin:  4

      triangle = Triangle(Point2D(0, 0), Point2D(160, 0), Point2D(50, 100), stroke=Stroke(1.5, CurrentColor()))
      canvas.AddChild(triangle)

      altitude = triangle.Altitude(triangle.Points[2])
      LineSegment2D(altitude.Start, altitude.End, stroke=Stroke(1, CurrentColor(), LineStyle.Dashed), parent=canvas)

Option ``:file:`` names a Python file, whose code runs before the content in the same namespace, e.g. an example module
building the model, which the content draws. The page is read again when the file changes.

The code runs when the document is read, so a mistake in it is reported at the code's line in the document, or in the
file. Each output format renders the drawing when it writes the page (:meth:`Canvas.WriteImage`): HTML as an SVG image,
LaTeX with matplotlib as a PDF document, which needs the extra ``canvas``.

.. seealso::

   :ref:`DIR/Canvas`
      |rarr| The directive's options, with a rendered example.
   :mod:`pyTooling.Cartesian2D.Drawing`
      |rarr| The drawable elements.
   :mod:`pyTooling.Sphinx`
      |rarr| The extension this belongs to, and what else it brings.
"""
from hashlib                                 import sha1
from math                                    import isfinite
from pathlib                                 import Path
from posixpath                               import join as joinPosixPath
from traceback                               import extract_tb
from typing                                  import Any, ClassVar, Iterable, Optional as Nullable

from docutils                                import nodes
from docutils.parsers.rst                    import directives
from sphinx.builders                         import Builder
from sphinx.ext.graphviz                     import figure_wrapper
from sphinx.transforms.post_transforms       import SphinxPostTransform
from sphinx.util.logging                     import getLogger

from pyTooling.Common                        import __version__ as pyToolingVersion, getFullyQualifiedName, getTypeName
from pyTooling.Decorators                    import export
from pyTooling.Exceptions                    import MissingDependencyError
from pyTooling                               import Cartesian2D
from pyTooling.Cartesian2D                   import Drawing, Groups, Shapes
from pyTooling.Cartesian2D.Groups            import Canvas2D, YAxisDirection
from pyTooling.Cartesian2D.Render.Matplotlib import MatplotlibRenderer
from pyTooling.Cartesian2D.Render.SVG        import SVGRenderer
from pyTooling.Sphinx                        import BaseDirective, SphinxExtensionError, strip
from pyTooling.Sphinx.Node                   import CanvasDrawing


__all__ = ["RENDERERS"]

RENDERERS = {
	"svg": SVGRenderer,
	"pdf": MatplotlibRenderer,
}
"""
The renderer writing a drawing into an image file, by the file's suffix: SVG for HTML, and PDF with matplotlib for
LaTeX.
"""


@export
class CanvasError(SphinxExtensionError):
	"""
	The exception raised by directive ``pytooling:canvas``, if its code leaves no canvas in ``canvas``.
	"""


@export
def nonNegativeFloat(option: str) -> float:
	"""
	Option converter reading a finite number, which isn't negative.

	:param option:      The option's value as it was written.
	:returns:           The number.
	:raises ValueError: If the option has no value.
	:raises ValueError: If the value isn't a number.
	:raises ValueError: If the number isn't finite.
	:raises ValueError: If the number is negative.
	"""
	if option is None:
		raise ValueError("Value is missing")

	value = float(option)
	if not isfinite(value):
		raise ValueError("Value isn't finite")
	elif value < 0:
		raise ValueError("Value is negative")

	return value


@export
class Canvas(BaseDirective):
	"""
	The ``pytooling:canvas`` directive: a drawing built by the Python code in its content.

	The code runs in the namespace of :meth:`_CreateNamespace` and draws on ``canvas``. ``:file:`` names a Python file
	relative to the document, whose code runs first in the same namespace; the document depends on the file. A mistake in
	the code - an exception, a syntax error, or ``canvas`` bound to something else - is logged as an error naming the
	code's line, in the document or in the file, and its message replaces the drawing in the document. A file that can't
	be read is an error at the directive. A canvas without elements is warned about and not drawn.

	``:caption:`` wraps the drawing into a figure, ``:alt:`` sets the alternative text, ``:name:`` makes the drawing - or
	its figure - a target, ``:margin:`` adds space around the drawing, and ``:show-code:`` shows the file's code and the
	content's code below it.
	"""

	directiveName: str = "pytooling:canvas"  #: Name the directive is invoked by.

	_DEFAULT_MARGIN: ClassVar[float] = 2.0  #: Space around the drawing in points, if ``:margin:`` isn't given.

	has_content =               True   #: A boolean; ``True`` if content is allowed.
	required_arguments =        0      #: Number of required directive arguments.
	optional_arguments =        0      #: Number of optional arguments after the required ones.
	final_argument_whitespace = False  #: A boolean; ``True`` if the last argument may contain spaces.
	# docutils declares 'option_spec' on 'Directive' and 'BaseDirective' assigns it, so mypy calls every
	# spelling of this override a conflict with one of them
	#: Mapping of option names to validator functions.
	option_spec: dict[str, Any] = {  # type: ignore[misc]
		"caption":   strip,
		"alt":       strip,
		"name":      strip,
		"file":      directives.path,
		"margin":    nonNegativeFloat,
		"show-code": directives.flag,
	}

	def run(self) -> list[nodes.Node]:
		"""
		Run the file's code and the content's code, and return a node drawing the canvas they leave in ``canvas``.

		:returns: The drawing, wrapped in a figure when a caption was given, followed by the file's code and the content's
		          code if ``:show-code:`` was given, or the message of what went wrong in the code.
		"""
		code =     "\n".join(self.content)
		filename = f"<{self.directiveName} in {self.env.docname}>"

		fileCode: Nullable[str] = None
		filePath: Nullable[str] = None
		if (file := self.options.get("file", None)) is not None:
			relativePath, filePath = self.env.relfn2path(file)
			self.env.note_dependency(relativePath)
			try:
				with Path(filePath).open("r", encoding="utf-8") as sourceFile:
					fileCode = sourceFile.read()
			except (OSError, UnicodeDecodeError) as ex:
				reason =       ex.strerror if isinstance(ex, OSError) else str(ex)
				source, line = self.state_machine.get_source_and_line(self.lineno)
				return self._Error(
					f"{self.directiveName}: Couldn't read file '{file}': {getTypeName(ex)}: {reason}",
					source,
					line,
					getattr(ex, "__notes__", [])
				)

		try:
			canvas = self._ExecuteCode(code, filename, fileCode, filePath)
		except CanvasError as ex:
			source, line = self.state_machine.get_source_and_line(self.lineno)
			return self._Error(f"{self.directiveName}: {ex}", source, line, ex.__notes__)
		except Exception as ex:
			if isinstance(ex, SyntaxError) and ex.filename in (filename, filePath):
				codeFile = ex.filename
				codeLine = ex.lineno
				reason =   ex.msg
			else:
				frame =    [frame for frame in extract_tb(ex.__traceback__) if frame.filename in (filename, filePath)][-1]
				codeFile = frame.filename
				codeLine = frame.lineno
				reason =   str(ex)

			notes = list(getattr(ex, "__notes__", []))
			if codeFile == filename:
				message =      f"{self.directiveName}: Line {codeLine} of the code raised {getTypeName(ex)}: {reason}"
				source, line = self.state_machine.get_source_and_line(self.content_offset + codeLine)
			else:
				message = f"{self.directiveName}: Line {codeLine} of file '{file}' raised {getTypeName(ex)}: {reason}"
				source =  codeFile
				line =    codeLine
				notes.append(f"Drawing at {self.get_location()}.")

			return self._Error(message, source, line, notes)

		result: list[nodes.Node] = []
		if len(canvas.Children) == 0:
			getLogger(__name__).warning(
				f"{self.directiveName}: Canvas has no elements, so nothing is drawn.",
				location=self.get_location(),
				type="pyTooling",
				subtype="canvas"
			)
		else:
			caption = self.options.get("caption", None)
			drawing = CanvasDrawing(
				"",
				code=code,
				filename=filename,
				margin=self.options.get("margin", self._DEFAULT_MARGIN),
				alt=self.options.get("alt", "Drawing" if caption is None else caption)
			)
			drawing["fileCode"] = fileCode
			drawing["filePath"] = filePath
			self.set_source_info(drawing)

			if caption is None:
				self.add_name(drawing)
				result.append(drawing)
			else:
				figure = figure_wrapper(self, drawing, caption)
				self.add_name(figure)
				result.append(figure)

		if "show-code" in self.options:
			if fileCode is not None:
				fileText =         fileCode.strip("\n")
				codeBlock =        nodes.literal_block(fileText, fileText, language="python")
				codeBlock.source = filePath
				codeBlock.line =   1
				result.append(codeBlock)

			if code != "":
				codeBlock = nodes.literal_block(code, code, language="python")
				self.set_source_info(codeBlock)
				result.append(codeBlock)

		return result

	def _Error(self, message: str, source: str, line: int, notes: Iterable[str]) -> list[nodes.Node]:
		"""
		Report a mistake in the code, in the log **and** on the page.

		The log names the file and line, and the notes below the message; the page gets the message in place of the
		drawing.

		:param message: What went wrong, in one sentence.
		:param source:  The file, which the mistake is reported in: the document, or the file of ``:file:``.
		:param line:    The line in the file, which the mistake is reported at.
		:param notes:   Lines logged below the message, e.g. the notes of the exception that was caught.
		:returns:       A container holding the message, as the list a directive's ``run`` returns.
		"""
		paragraph =        nodes.paragraph(text=message)
		paragraph.source = source
		paragraph.line =   line

		lines = "".join(f"\n  {note}" for note in notes)
		getLogger(__name__).error(f"{message}{lines}", location=paragraph)

		return [nodes.container("", paragraph)]

	@classmethod
	def WriteImage(cls, builder: Builder, node: CanvasDrawing, suffix: str) -> str:
		"""
		Render a drawing into an image file in the builder's image directory, unless the file exists already.

		The file is named by a hash of the code, the code of ``:file:``, the margin, the suffix and pyTooling's version, so
		a drawing is rendered again only when one of them changed. To render it, the code runs again (:meth:`_ExecuteCode`),
		and the renderer of :data:`RENDERERS` writes the file. A drawing without the attributes of ``:file:``, read from a
		doctree of an earlier version, is rendered as a drawing without the option.

		If the drawing can't be rendered, the error is logged at the drawing's location, and the drawing is skipped.

		:param builder:   The builder writing the document.
		:param node:      The drawing.
		:param suffix:    The image file's suffix, a key of :data:`RENDERERS`.
		:returns:         The image file's path relative to the page, with ``/`` as separator.
		:raises SkipNode: If the drawing couldn't be rendered.
		"""
		fileCode =  node.get("fileCode", None)
		hashKey =   "\n".join((node["code"], fileCode or "", str(node["margin"]), suffix, pyToolingVersion))
		fileName =  f"canvas-{sha1(hashKey.encode('utf-8'), usedforsecurity=False).hexdigest()}.{suffix}"
		imageFile = Path(builder.outdir) / builder.imagedir / fileName

		if not imageFile.exists():
			try:
				canvas = cls._ExecuteCode(node["code"], node["filename"], fileCode, node.get("filePath", None))
				RENDERERS[suffix](canvas, margin=node["margin"]).Write(imageFile)
			except MissingDependencyError as ex:
				getLogger(__name__).error(
					f"{cls.directiveName}: Rendering a drawing as {suffix.upper()} needs 'matplotlib', which isn't installed."
					"\n  Install it with: pip install pyTooling.Sphinx[canvas]",
					location=node
				)
				raise nodes.SkipNode from ex
			except Exception as ex:
				notes = "".join(f"\n  {note}" for note in getattr(ex, "__notes__", ()))
				getLogger(__name__).error(
					f"{cls.directiveName}: Couldn't render the drawing as {suffix.upper()}: {getTypeName(ex)}: {ex}{notes}",
					location=node
				)
				raise nodes.SkipNode from ex

		return joinPosixPath(builder.imgpath, fileName)

	@classmethod
	def _ExecuteCode(cls, code: str, filename: str, fileCode: Nullable[str], filePath: Nullable[str]) -> Canvas2D:
		"""
		Run the code of a ``pytooling:canvas`` directive in a new namespace (:meth:`_CreateNamespace`), and return the
		canvas it leaves in ``canvas``.

		The code of ``:file:`` runs first, then the content's code, in the same namespace. An exception the code raises is
		passed on.

		:param code:         The Python code of the content.
		:param filename:     The file name the content's code is compiled with, which a traceback names.
		:param fileCode:     The Python code of the file, or ``None`` without ``:file:``.
		:param filePath:     The file's path, which its code is compiled with, or ``None`` without ``:file:``.
		:returns:            The canvas holding the drawing.
		:raises ValueError:  If parameter 'code' is None.
		:raises TypeError:   If parameter 'code' is not of type :class:`str`.
		:raises ValueError:  If parameter 'filename' is None.
		:raises TypeError:   If parameter 'filename' is not of type :class:`str`.
		:raises TypeError:   If parameter 'fileCode' is not of type :class:`str`.
		:raises ValueError:  If parameter 'filePath' is None, but parameter 'fileCode' isn't.
		:raises TypeError:   If parameter 'filePath' is not of type :class:`str`.
		:raises SyntaxError: If the code isn't valid Python.
		:raises CanvasError: If the code bound ``canvas`` to something else than a
		                     :class:`~pyTooling.Cartesian2D.Groups.Canvas2D`, or deleted it.
		"""
		if code is None:
			raise ValueError("Parameter 'code' is None.")
		elif not isinstance(code, str):
			ex = TypeError("Parameter 'code' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(code)}'.")
			raise ex

		if filename is None:
			raise ValueError("Parameter 'filename' is None.")
		elif not isinstance(filename, str):
			ex = TypeError("Parameter 'filename' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(filename)}'.")
			raise ex

		if fileCode is not None and not isinstance(fileCode, str):
			ex = TypeError("Parameter 'fileCode' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(fileCode)}'.")
			raise ex

		if filePath is None:
			if fileCode is not None:
				raise ValueError("Parameter 'filePath' is None, but parameter 'fileCode' isn't.")
		elif not isinstance(filePath, str):
			ex = TypeError("Parameter 'filePath' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(filePath)}'.")
			raise ex

		namespace = cls._CreateNamespace()
		if fileCode is not None:
			exec(compile(fileCode, filePath, "exec"), namespace)  # nosec B102 - the documentation's own code, as in conf.py

		exec(compile(code, filename, "exec"), namespace)  # nosec B102 - the documentation's own code, as in conf.py

		if not isinstance(canvas := namespace.get("canvas", None), Canvas2D):
			ex = CanvasError("Name 'canvas' isn't bound to a 'Canvas2D'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(canvas)}'.")
			raise ex

		return canvas

	@staticmethod
	def _CreateNamespace() -> dict[str, Any]:
		"""
		Create the namespace the code of a ``pytooling:canvas`` directive runs in.

		It holds ``canvas``, a new :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` with the y-axis pointing up, the public
		names of :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian2D.Groups` and :mod:`pyTooling.Cartesian2D.Drawing`,
		and the module :mod:`pyTooling.Cartesian2D.Shapes` as ``Shapes``. A name of :mod:`~pyTooling.Cartesian2D.Drawing`
		shadows the same name of :mod:`pyTooling.Cartesian2D`, so e.g. ``LineSegment2D`` is the drawable line segment; the
		geometric shapes of the same names are reached through ``Shapes``.

		:returns: A new namespace.
		"""
		namespace: dict[str, Any] = {}
		for module in (Cartesian2D, Groups, Drawing):
			for name in module.__all__:
				namespace[name] = getattr(module, name)

		namespace["Shapes"] = Shapes
		namespace["canvas"] = Canvas2D(YAxisDirection.Up)

		return namespace


@export
class ReplaceCanvasDrawings(SphinxPostTransform):
	"""
	A post-transform replacing the drawings of the ``pytooling:canvas`` directive by their alternative text, in the
	output formats that get no image of them: text, manual pages and Texinfo.

	A drawing becomes a paragraph ``[image: <alternative text>]``, as text and manual pages write an image.
	"""

	default_priority = 200                         #: Priority among the post-transforms.
	formats =          ("text", "man", "texinfo")  #: Output formats the transform runs for.

	def run(self, **kwargs: Any) -> None:
		"""
		Replace every drawing by a paragraph of its alternative text.

		:param kwargs: Keyword arguments Sphinx passes to a post-transform; none is used.
		"""
		for drawing in list(self.document.findall(CanvasDrawing)):
			drawing.replace_self(nodes.paragraph("", f"[image: {drawing['alt']}]"))
