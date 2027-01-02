.. _DIR/ZoomBox:

pytooling:zoom-box
##################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``pytooling:zoom-box`` directive of domain ``pytooling`` puts any content into a box, which a reader of the
      HTML page zooms and moves: a drawing, a graph, an image or a table, which is larger than the page.

      The box has buttons for full size, zoom, sliding in four directions, an overview of the whole content, and for
      restoring the start. The mouse, the keyboard and a touch screen do the same. Button ``?`` lists how.

      The **options** add a caption and a target, set the box' height and the width of its content, and say how far the
      content is moved.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. pytooling:zoom-box::
            :caption: The numbers from 1 to 1000 in a spiral. The prime numbers are filled.

            .. pytooling:canvas::

               from math import cos, sin, sqrt

               for number in range(1, 1001):
                 angle =    2.4 * number
                 distance = 24 * sqrt(number)
                 center =   Point2D(distance * cos(angle), distance * sin(angle))
                 divisors = [n for n in range(1, number + 1) if number % n == 0]
                 Circle(
                   center, 18,
                   stroke=Stroke(1, CurrentColor()),
                   fill=Fill(RGBAColor(86, 180, 233, 0.6)) if len(divisors) == 2 else None,
                   parent=canvas
                 )
                 Text(
                   center, str(number),
                   alignment=TextAlignment.Center,
                   anchor=VerticalAnchor.Middle,
                   fill=Fill(CurrentColor()),
                   parent=canvas
                 )

This is how the example renders. Enlarge the box, or zoom into it, to read the numbers:

.. pytooling:zoom-box::
   :caption: The numbers from 1 to 1000 in a spiral. The prime numbers are filled.

   .. pytooling:canvas::

      from math import cos, sin, sqrt

      for number in range(1, 1001):
        angle =    2.4 * number
        distance = 24 * sqrt(number)
        center =   Point2D(distance * cos(angle), distance * sin(angle))
        divisors = [n for n in range(1, number + 1) if number % n == 0]
        Circle(
          center, 18,
          stroke=Stroke(1, CurrentColor()),
          fill=Fill(RGBAColor(86, 180, 233, 0.6)) if len(divisors) == 2 else None,
          parent=canvas
        )
        Text(
          center, str(number),
          alignment=TextAlignment.Center,
          anchor=VerticalAnchor.Middle,
          fill=Fill(CurrentColor()),
          parent=canvas
        )


.. _DIR/ZoomBox/Usage:

Zooming and Moving
******************

.. list-table::
   :header-rows: 1

   * - Action
     - Button
     - Mouse and touch screen
     - Key
   * - Move
     - arrows
     - Drag the content; with two fingers on a touch screen.
     - arrows
   * - Zoom
     - ``+``, ``-``
     - :kbd:`Ctrl` and the wheel, a double click (with :kbd:`Shift`: smaller), or two fingers.
     - :kbd:`+`, :kbd:`-`
   * - Full size
     - corners of a square
     - The wheel moves the content up and down, with :kbd:`Shift` sideways, and one finger moves it.
     - :kbd:`f`, back: :kbd:`Esc`
   * - Overview
     - small in a large rectangle
     - Click or drag in the overview to show that part. Drag its title to move it, and its top left corner to resize it.
     - :kbd:`o`
   * - Fit all columns, or all rows, of a table; the width, or the height, of a drawing
     - arrows between two lines
     -
     - :kbd:`c`, :kbd:`r`
   * - Switch :ref:`sticky rows and columns <DIR/ZoomBox/Sticky>` of a table, or
       :ref:`sticky groups <DIR/ZoomBox/StickyGroups>` of a drawing, off and on
     - table with a marked edge
     -
     -
   * - Restore the start
     - round arrow
     -
     - :kbd:`0`
   * - :ref:`Save the drawing <STYLE/SaveButtons>`
     - arrow down to a line
     -
     -
   * - Show this list in the box
     - ``?``
     -
     - :kbd:`?`, back: :kbd:`Esc`

* The keys work, while the box has the focus: after a click into it, or by :kbd:`Tab`.
* If the box is higher than the window, the buttons and the overview stay in the window, while the page scrolls.
* If the content is flat and as wide as the box, e.g. a diagram with a long row of classes, it starts below the
  buttons, so they don't hide its right end.
* On a page, the wheel and a single finger scroll the page, also above a box.
* The overview is shown, while a part of the content is outside of the box, until the reader hides it. Its button is
  highlighted, while the overview is shown.
* :kbd:`Shift` and dragging selects text.
* Links in the content work.


.. _DIR/ZoomBox/Movement:

Diagrams and Tables
*******************

Option :rst:dir:`pytooling:zoom-box:movement` says how far the content is moved:

``free``
  |rarr| for a diagram: it can be moved partly out of the box. The box shows the whole diagram at first.
``limited``
  |rarr| for a table or a chart: its edges stay at the box' edges, so the box never shows an empty area, unless the
  table is smaller than the box. The box shows the table's top left corner in its original size at first. The buttons
  are above the table, so they don't cover its cells.
``auto``
  |rarr| ``limited``, if the content has a table or a drawing with :ref:`sticky groups <DIR/ZoomBox/StickyGroups>`,
  else ``free``. This is the default.

.. only:: html

   A table, which is larger than most screens:

   .. pytooling:zoom-box::
      :height: 400px

      .. csv-table::
         :file: ZoomBox/Multiplication.csv
         :header-rows: 1


.. _DIR/ZoomBox/Sticky:

Sticky Rows and Columns
***********************

The header rows of a table stay at the upper edge of the box, while the table is moved. More rows and columns can be
sticky, either by options of the box, or by CSS classes of the table:

.. list-table::
   :header-rows: 1
   :widths: 30 30 40

   * - Option of the box
     - Class of the table
     - Meaning
   * - ``:no-sticky-header:``
     - ``no-sticky-header``
     - The header rows move with the table.
   * - ``:sticky-footer:``, ``:sticky-footer: 2``
     - ``sticky-footer``, ``sticky-footer-2``
     - The last row, or the last two rows, stay at the lower edge, e.g. a sum.
   * - ``:sticky-columns:``, ``:sticky-columns: 2``
     - ``sticky-columns``, ``sticky-columns-2``
     - The first column, or the first two columns from the left, stay at the left edge.
   * - ``:sticky-right-columns:``, ``:sticky-right-columns: 2``
     - ``sticky-right-columns``, ``sticky-right-columns-2``
     - The last column, or the last two columns, stay at the right edge, e.g. a total of each row.

.. code-block:: ReST

   .. pytooling:zoom-box::
      :height: 400px
      :sticky-footer:
      :sticky-columns:
      :sticky-right-columns:

      .. csv-table::
         :file: ZoomBox/Multiplication.csv
         :header-rows: 1

.. only:: html

   This is the table from above with these options: the factors and the sums stay in view.

   .. pytooling:zoom-box::
      :height: 400px
      :sticky-footer:
      :sticky-columns:
      :sticky-right-columns:

      .. csv-table::
         :file: ZoomBox/Multiplication.csv
         :header-rows: 1

An option applies to each table in the box. A class of a table has priority, so two tables in one box can differ. If the
box has option ``:no-sticky-header:``, class ``sticky-header`` keeps the header of one table in view.

A reader switches each sticky part of a table off and on again by its button, which is highlighted, while the part is
sticky. There's a button only for the parts, which the table has. Restoring the start restores these states, too.

ReStructuredText can give a class to a table, but not to one of its rows, so the rows are counted. A cell, which spans
into the next column behind the sticky ones, moves with the table.

If the sticky rows would cover more than half of the box, they move with the table; the same goes for the columns. Then,
a reader can switch off one of the two sides.


.. _DIR/ZoomBox/StickyGroups:

Sticky Groups of a Drawing
**************************

The axis and the labels of a chart stay in view, too, while the chart is zoomed and moved. A drawing marks such groups
by CSS classes:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Class of the group
     - Meaning
   * - ``pytooling-sticky-top``
     - The group stays at the upper edge of the box, e.g. an axis above the chart.
   * - ``pytooling-sticky-bottom``
     - The group stays at the lower edge, e.g. an axis below the chart.
   * - ``pytooling-sticky-left``
     - The group stays at the left edge, e.g. the names of the rows.
   * - ``pytooling-sticky-right``
     - The group stays at the right edge, e.g. a total of each row.
   * - ``pytooling-sticky-corner``
     - The group covers a place, where an upper or lower group meets a left or right one.
   * - ``pytooling-sticky-background``
     - The background of a sticky group: a rectangle, or a group with a rectangle.

.. code-block:: xml

   <svg xmlns="http://www.w3.org/2000/svg" width="1468" height="424" viewBox="0 0 1468 424">
     <g> <!-- bars and grid lines --> </g>
     <g class="pytooling-sticky-left">
       <rect class="pytooling-sticky-background" x="0" y="40" width="130" height="384" fill="none" />
       <text x="8" y="60">Requirements</text>
     </g>
     <g class="pytooling-sticky-right">
       <rect class="pytooling-sticky-background" x="1378" y="40" width="90" height="384" fill="none" />
       <text x="1458" y="60" text-anchor="end">7 weeks</text>
     </g>
     <g class="pytooling-sticky-top">
       <rect class="pytooling-sticky-background" x="130" y="0" width="1248" height="40" fill="none" />
       <text x="134" y="26">Week 1</text>
     </g>
     <g class="pytooling-sticky-corner">
       <rect class="pytooling-sticky-background" x="0" y="0" width="130" height="40" fill="none" />
       <text x="8" y="26" font-weight="bold">Task</text>
     </g>
     <g class="pytooling-sticky-corner">
       <rect class="pytooling-sticky-background" x="1378" y="0" width="90" height="40" fill="none" />
       <text x="1458" y="26" text-anchor="end" font-weight="bold">Duration</text>
     </g>
   </svg>

.. only:: html

   This is such a drawing. The weeks, the names of the tasks and their durations stay in view:

   .. pytooling:zoom-box::
      :height: 300px

      .. raw:: html
         :file: ZoomBox/Plan.svg

* The sticky groups are the last ones in the drawing, the corners after the others, so they lie above the bars.
* A drawing has up to four corners. Each one moves with the nearer one of the upper and lower group, and with the nearer
  one of the left and right group.
* The background is the first element of the sticky group, or follows its ``<title>`` element. Its size is the size of
  the sticky group.
* The background is transparent in the drawing. While the group is moved, the box fills it in its own color,
  ``--pyTooling-zoom-background``.
* The drawing has to be an inline SVG image. In a PNG image, or in an image embedded by ``.. image::``, there are no
  groups to be moved.
* A reader switches the groups off and on by the same buttons as the rows and columns of a table. Here, too, groups
  covering more than half of the box move with the drawing, e.g. wide labels on a small screen.
* A saved drawing has its groups at their place.


.. _DIR/ZoomBox/Automatic:

Automatic Boxes
***************

The directive always creates a box, also around a small content. Some directives put their table or drawing into a box
by themselves. Such a box is shown, if the content is larger than the page. Else, the content is written as without a
box:

* The summary table of :rst:dir:`report:unittest-summary`, :rst:dir:`report:code-coverage` and
  :rst:dir:`report:doc-coverage` |rarr| in a box, if it's wider than the page's text. The box is as high as the table,
  so the page scrolls as usual. The first column is sticky, and the overview is hidden at first.

  With and without a box, the header rows, the last row and a legend below the table stay in the window, while the
  page scrolls.
* The diagram of :rst:dir:`xmlschema-graph` and :rst:dir:`jsonschema-graph`, and the box of
  :rst:dir:`class-diagram` |rarr| in a box, if it's wider than the page's text or higher than the window.

This is decided in the browser, again after each change of the text's width.

Option ``:height:`` of these directives sets the height, from which on the box is shown, also for a table. Option
``:no-zoom-box:`` writes the content without a box. In a ``pytooling:zoom-box``, there is only this box.


.. _DIR/ZoomBox/Output:

Output
******

HTML
  |rarr| a ``<div>`` element with class ``pytooling-zoom``. The script :file:`ZoomBox.js` adds the buttons and the
  overview; without JavaScript, the box is a scrollable area. Printed, the content has the page's width.
other formats
  |rarr| the content, as without the box. A caption makes it a figure.

The colors, the border and the buttons' size are CSS custom properties, whose names start with ``--pyTooling-zoom-``.

An SVG image of :mod:`sphinx.ext.graphviz` is a document of its own in the page: it's zoomed and moved, too, but its
links don't work in a box.


.. _DIR/ZoomBox/Options:

Options
*******

.. rst:directive:: .. pytooling:zoom-box::

   Puts the content into a box, which a reader zooms and moves.

   .. rst:directive:option:: caption: <text>

      A caption below the box, which becomes a figure. A box with a table has no caption, as LaTeX can't write a table
      in a figure: use the title of the table.

   .. rst:directive:option:: name: <label>

      A target, which ``:ref:`` refers to: the figure, if a caption is given, else the box.

   .. rst:directive:option:: movement: auto | free | limited

      How far the content is moved (:ref:`DIR/ZoomBox/Movement`). Default: ``auto``.

   .. rst:directive:option:: height: <length>

      The height of the box, e.g. ``400px`` or ``50vh``; a number without a unit is in pixels. Default: at least
      200 pixels, and

      * for a diagram as high as it is in the width of the page, so it's shown completely and as large as possible;
      * for a table, or a drawing with :ref:`sticky groups <DIR/ZoomBox/StickyGroups>`, as high as the content, but
        at most 480 pixels.

   .. rst:directive:option:: width: <length>

      The width the content is laid out in, e.g. for a table with long texts. Default: as wide as the content needs
      without breaking a line.

   .. rst:directive:option:: hide-overview

      Hides the overview, until the reader shows it.

   .. rst:directive:option:: no-sticky-header

      Lets the header rows of a table move with the table (:ref:`DIR/ZoomBox/Sticky`).

   .. rst:directive:option:: sticky-footer: <number>

      The number of last rows of a table staying at the lower edge. Without a value: ``1``.

   .. rst:directive:option:: sticky-columns: <number>

      The number of first columns of a table staying at the left edge. Without a value: ``1``.

   .. rst:directive:option:: sticky-right-columns: <number>

      The number of last columns of a table staying at the right edge. Without a value: ``1``.


.. _DIR/ZoomBox/Competitors:

Competing Solutions
*******************

.. _DIR/ZoomBox/Competitors/Lightbox2:

Lightbox2
=========

Source: :gh:`sphinxcontrib-images <sphinx-contrib/images>` and :gh:`sphinxcontrib-lightbox2
<jonasehrlich/sphinxcontrib-lightbox2>`, which use the library Lightbox2. Versions 1.0.1 and 0.7.0, compared in January
2027.

.. rubric:: Disadvantages

* It shows an image larger in a layer above the page, but doesn't zoom into it. It's for images, not for tables.
* It has no overview, and doesn't keep the header of a table in view.

.. rubric:: Standoff

* A large image doesn't need more space on the page.

.. rubric:: Advantages

* It groups images, so a reader steps from one to the next.
* sphinxcontrib-lightbox2 works for each image of a documentation, without a further directive.
* sphinxcontrib-images downloads images from other servers, while the documentation is built.


.. _DIR/ZoomBox/Competitors/sphinx-zoomable-images:

sphinx-zoomable-images
======================

Source: directive ``zoomable-figure`` of :gh:`sphinx-zoomable-images <bngoy/sphinx-zoomable-svg>`, on PyPI as
:pypi:`sphinx-zoomable-images`. Version 0.1.1, compared in January 2027.

.. rubric:: Disadvantages

* It's for image files only, neither for tables nor for drawings of other directives.
* It has no overview, and no keys.
* It writes HTML only. Other formats have neither the image nor its caption.

.. rubric:: Standoff

* An image is zoomed by the mouse and by buttons, and moved by the mouse. A button restores the start.
* A button shows the image as large as the window. It opens a new page for it.

.. rubric:: Advantages

* The wheel zooms without a key. In a ``pytooling:zoom-box`` on a page, it needs :kbd:`Ctrl`, as the wheel scrolls the
  page.


.. _DIR/ZoomBox/Competitors/mermaid:

sphinxcontrib-mermaid
=====================

Source: the zoom of :gh:`sphinxcontrib-mermaid <mgaitan/sphinxcontrib-mermaid>`. Version 2.1.1, compared in January
2027.

.. rubric:: Disadvantages

* It's for Mermaid's diagrams only.
* It has no overview.
* It has no buttons and keys for zooming, and nothing restores the start.

.. rubric:: Standoff

* A diagram is zoomed and moved with the mouse, and can fill the whole window.

.. rubric:: Advantages

* One setting in :file:`conf.py` switches on the zoom for all of Mermaid's diagrams. A ``pytooling:zoom-box`` is written
  around each of them.
* The wheel zooms without a key. In a ``pytooling:zoom-box`` on a page, it needs :kbd:`Ctrl`, as the wheel scrolls the
  page.
