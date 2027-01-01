.. _DIR/Canvas:

pytooling:canvas
################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``pytooling:canvas`` directive of domain ``pytooling`` draws a picture built by Python code: its content is
      code using :mod:`pyTooling.Cartesian2D`, which puts shapes, line segments, texts and groups on ``canvas``.

      The drawing is computed, not drawn by hand: a derived element, like the altitude of a triangle, is where the
      geometry puts it, and moving a corner in the code moves everything derived from it.

      HTML gets an SVG image, LaTeX a TikZ picture. The **options** add a caption, an alternative text, a target, a
      Python file whose code runs first, a margin around the drawing, the image's format, a landscape page in LaTeX, and
      the code below the drawing.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. pytooling:canvas::
            :caption: A triangle and its altitude.
            :margin:  4

            triangle = Triangle(
              Point2D(0, 0), Point2D(160, 0), Point2D(50, 100),
              stroke=Stroke(1.5, CurrentColor()),
              fill=Fill(RGBAColor(220, 235, 255)),
              parent=canvas
            )

            altitude = triangle.Altitude(triangle.Points[2])
            LineSegment2D(
              altitude.Start, altitude.End,
              stroke=Stroke(1, CurrentColor(), LineStyle.Dashed),
              parent=canvas
            )

This is how the example renders:

.. pytooling:canvas::
   :caption: A triangle and its altitude.
   :margin:  4

   triangle = Triangle(
     Point2D(0, 0), Point2D(160, 0), Point2D(50, 100),
     stroke=Stroke(1.5, CurrentColor()),
     fill=Fill(RGBAColor(220, 235, 255)),
     parent=canvas
   )

   altitude = triangle.Altitude(triangle.Points[2])
   LineSegment2D(
     altitude.Start, altitude.End,
     stroke=Stroke(1, CurrentColor(), LineStyle.Dashed),
     parent=canvas
   )


.. _DIR/Canvas/Namespace:

Namespace
*********

The code runs in a new namespace per directive, which holds:

``canvas``
  |rarr| a new :class:`~pyTooling.Cartesian2D.Groups.Canvas2D` with the y-axis pointing up. The directive draws what
  the code puts on it - as a child of the canvas, by ``parent=canvas`` or ``canvas.AddChild(...)``. Code that binds
  ``canvas`` to something else than a canvas is an error.
the public names of the drawing model
  |rarr| of :mod:`pyTooling.Cartesian2D`, :mod:`pyTooling.Cartesian2D.Groups` and :mod:`pyTooling.Cartesian2D.Drawing`,
  e.g. ``Point2D``, ``Angle``, ``Group2D``, ``Circle``, ``Stroke`` and ``RGBAColor``. A drawable element shadows the
  geometric element of the same name: ``LineSegment2D`` is the drawable line segment.
``Shapes``
  |rarr| the module :mod:`pyTooling.Cartesian2D.Shapes`, for the geometric shapes, which have no style.

The code runs once, when the document is read.


.. _DIR/Canvas/File:

Code from a File
****************

Option ``:file:`` names a Python file, whose code runs before the content, in the same namespace. The file can be a
module of its own, e.g. an example of the documentation, which builds the model and is shown beside its drawing by
``literalinclude``; the content draws the model. Without content, the file's code draws on ``canvas`` itself.

* A relative path is relative to the document, an absolute path relative to the source directory, as for
  ``literalinclude``. The file is read as UTF-8; the whole file runs.
* The document depends on the file: when the file changes, an incremental build reads the document again and draws the
  drawing again.
* ``:show-code:`` shows the file's code and, below it, the content's code.

.. grid:: 2

   .. grid-item::
      :columns: 6

      :file:`Canvas/Triangle.py`:

      .. literalinclude:: Canvas/Triangle.py
         :language: python
         :start-at: from pyTooling
         :tab-width: 2

      The directive:

      .. code-block:: ReST

         .. pytooling:canvas::
            :file:   Canvas/Triangle.py
            :margin: 4

            canvas.AddChild(triangle)

            altitude = triangle.Altitude(triangle.Points[2])
            LineSegment2D(
              altitude.Start, altitude.End,
              stroke=Stroke(1, CurrentColor(), LineStyle.Dashed),
              parent=canvas
            )

   .. grid-item::
      :columns: 6

      .. pytooling:canvas::
         :file:   Canvas/Triangle.py
         :margin: 4

         canvas.AddChild(triangle)

         altitude = triangle.Altitude(triangle.Points[2])
         LineSegment2D(
           altitude.Start, altitude.End,
           stroke=Stroke(1, CurrentColor(), LineStyle.Dashed),
           parent=canvas
         )


.. _DIR/Canvas/Output:

Output
******

The canvas is rendered right after the code ran:

HTML
  |rarr| an inline SVG image, rendered by :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer`, in a ``<div>`` element
  with the classes ``pytooling-canvas`` and ``pytooling-drawing``. ``CurrentColor()`` is the text color of the page,
  also in a dark theme. A line on a light fill needs a fixed color, else it's light on light in a dark theme.
LaTeX
  |rarr| a TikZ picture, rendered by :class:`~pyTooling.Cartesian2D.Render.TikZ.TikZRenderer`. A drawing wider than the
  line is scaled down. If it had to be scaled below 60 %, and is wider than high, it gets a landscape page instead.
text, manual pages and Texinfo
  |rarr| a paragraph ``[image: <alternative text>]``.

With ``:format: png``, HTML and LaTeX get a PNG image, which needs matplotlib (extra :ref:`canvas <DEP/canvas>`). The
image of an unchanged drawing is kept between builds.


.. _DIR/Canvas/Errors:

Errors
******

A mistake in the code doesn't stop the build:

* An exception the code raises, or a syntax error, is reported as an error at the code's line in the document, e.g.
  ``index.rst:14: ERROR: pytooling:canvas: Line 2 of the code raised ZeroDivisionError: division by zero``.
* An exception or a syntax error in the code of ``:file:`` is reported at the file's line, e.g.
  ``Canvas/Triangle.py:9: ERROR: pytooling:canvas: Line 9 of file 'Canvas/Triangle.py' raised ZeroDivisionError:
  division by zero``; the line below names the directive's location: ``Drawing at index.rst:14.``
* A file of ``:file:``, which can't be read, and code binding ``canvas`` to something else than a canvas are reported
  at the directive's line.
* An element of the canvas, which can't be drawn, is reported at the directive's line.

The page shows the message in place of the drawing. A canvas without elements is reported as a warning of type
``pyTooling`` and subtype ``canvas``; nothing is drawn.


.. _DIR/Canvas/Options:

Options
*******

.. rst:directive:: .. pytooling:canvas::

   Draws the canvas the Python code in the content builds.

   .. rst:directive:option:: caption: <text>

      A caption under the drawing, which becomes a figure.

   .. rst:directive:option:: alt: <text>

      The alternative text of the image. Default: the caption, or ``Drawing`` without one.

   .. rst:directive:option:: name: <label>

      A target, which ``:ref:`` refers to: the figure, if a caption is given, else the drawing.

   .. rst:directive:option:: file: <path>

      A Python file, whose code runs before the content, in the same namespace (:ref:`DIR/Canvas/File`). A relative
      path is relative to the document, an absolute path relative to the source directory.

   .. rst:directive:option:: margin: <number>

      Space added on each side of the drawing, in points. Default: ``2``, so the half of an outline's stroke outside the
      shape isn't cut off at the image's edge.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The image's format. ``auto``, ``vector`` and ``svg`` are a vector graphic: an inline SVG image in HTML and a TikZ
      picture in LaTeX, about which ``svg`` warns there. ``raster`` and ``png`` are a PNG image. Default: ``auto``.

   .. rst:directive:option:: landscape

      Puts the drawing on a landscape page in LaTeX. Without this option, only a drawing much wider than the page gets
      one.

   .. rst:directive:option:: no-landscape

      Keeps a wide drawing on the page, scaled down to the line width. ``landscape`` wins over it.

   .. rst:directive:option:: no-save-button

      Leaves out the button, by which a reader :ref:`saves the drawing <STYLE/SaveButtons>`.

   .. rst:directive:option:: show-code

      Shows the code as a Python code block below the drawing. With ``:file:``, the file's code is shown in a code block
      of its own above the content's code.


.. _DIR/Canvas/Competitors:

Competing Solutions
*******************

.. _DIR/Canvas/Competitors/matplotlib:

matplotlib
==========

Source: the directive ``plot`` of :gh:`matplotlib <matplotlib/matplotlib>`. Version 3.11.2, compared in January 2027.

.. rubric:: Disadvantages

* By default, HTML shows the plot as PNG image.
* The fonts and colors of the plot don't follow the page.

.. rubric:: Standoff

* The plot is Python code in the document or in a file, too.
* LaTeX gets a vector graphic.

.. rubric:: Advantages

* It draws charts with axes, scales and legends.
* Option ``:context:`` lets a plot use the variables of the ones before. The code of each ``pytooling:canvas`` starts
  anew.
* Links download the plot as PDF, and its source code.


.. _DIR/Canvas/Competitors/graphviz:

sphinx.ext.graphviz
===================

Source: :mod:`sphinx.ext.graphviz`, which is part of Sphinx. Sphinx 9.2, compared in January 2027.

.. rubric:: Disadvantages

* The program Graphviz has to be installed.
* It's for graphs, not for shapes constructed from others. Only the nodes can have given coordinates, by attribute
  ``pos`` and the engines ``neato`` and ``fdp``.
* By default, HTML shows the graph as PNG image. The setting ``graphviz_output_format`` changes it to SVG.

.. rubric:: Standoff

* Both can write SVG images for HTML, and write vector graphics for LaTeX.

.. rubric:: Advantages

* A graph is described in the language DOT, without Python code.
* Graphviz computes the places of the nodes, so a graph needs no coordinates.


.. _DIR/Canvas/Competitors/tikz:

sphinxcontrib-tikz
==================

Source: :pypi:`sphinxcontrib-tikz`. Version 0.4.20, compared in January 2027.

.. rubric:: Disadvantages

* It runs LaTeX and a converter for each drawing, also for HTML.
* In HTML, the fonts and colors of the drawing don't follow the page.

.. rubric:: Standoff

* LaTeX gets a TikZ picture.

.. rubric:: Advantages

* TikZ has many libraries for special drawings.
* The role ``:tikz:`` draws within a line of text.
