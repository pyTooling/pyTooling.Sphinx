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

      HTML gets an SVG image, LaTeX a PDF document. The **options** add a caption, an alternative text, a target, a
      Python file whose code runs first, a margin around the drawing, and the code below the drawing.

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

The code runs when the document is read, and again when an output format renders the drawing, unless the image file
exists already.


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

Each output format renders the drawing when it writes the page:

HTML
  |rarr| an SVG image, rendered by :class:`~pyTooling.Cartesian2D.Render.SVG.SVGRenderer`, shown by an ``<img>``
  element with class ``pytooling-canvas``.
LaTeX
  |rarr| a PDF document, rendered with matplotlib by
  :class:`~pyTooling.Cartesian2D.Render.Matplotlib.MatplotlibRenderer`, included by ``\sphinxincludegraphics``.
  matplotlib is installed by the extra :ref:`canvas <DEP/canvas>`; without it, the drawing is reported as an error and
  left out.
text, manual pages and Texinfo
  |rarr| a paragraph ``[image: <alternative text>]``.

An image file is named by a hash of the code, the code of ``:file:``, the margin and pyTooling's version, and written
to the builder's image directory. An unchanged drawing isn't rendered again.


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

   .. rst:directive:option:: show-code

      Shows the code as a Python code block below the drawing. With ``:file:``, the file's code is shown in a code block
      of its own above the content's code.
