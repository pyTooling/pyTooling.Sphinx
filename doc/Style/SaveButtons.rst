.. _STYLE/SaveButtons:

Saving Drawings
###############

.. grid:: 2

   .. grid-item::
      :columns: 6

      A reader saves a drawing by a click on one of its buttons:

      * ``SVG`` |rarr| the vector graphic, e.g. for a program to edit it.
      * ``PNG`` |rarr| an image with a white background, and three times the size on the page.

      The buttons are shown in the upper right corner, while the mouse is above the drawing. In a :ref:`zoom box
      <DIR/ZoomBox>`, they are below the other buttons, and save the whole drawing, not only the visible part.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # conf.py
         extensions = [
           "pyTooling.Sphinx"
         ]

         # leave out the buttons
         pyTooling_SaveButtons = False

Move the mouse above this diagram:

.. class-diagram:: pyTooling.URI.Host
   :caption: A diagram with buttons.


.. _STYLE/SaveButtons/Drawings:

Which Drawings Have Buttons
***************************

By default, these are the drawings of :rst:dir:`class-diagram`, :rst:dir:`xmlschema-graph`, :rst:dir:`jsonschema-graph`
and :rst:dir:`pytooling:canvas`, and each other :class:`~pyTooling.Sphinx.Node.Drawing`, also of another extension.

* ``pyTooling_SaveButtons = False`` in :file:`conf.py` leaves out all buttons.
* Option ``:no-save-buttons:`` of the directives leaves them out for a single drawing. An extension sets attribute
  ``save`` of the node to ``False``.

A drawing with option ``:format: png`` is saved as the PNG image shown on the page. Pictures of other directives, e.g.
:rst:dir:`inheritance-diagram`, have no buttons.


.. _STYLE/SaveButtons/File:

The File
********

* The **name** is the alternative text of the drawing, e.g. :file:`Diagram of class Host.svg`. Characters, which aren't
  allowed in a file's name, are left out.
* Browsers based on Chromium **ask for the place** of the file. Other browsers save it as a download, and ask only if
  they are set up to do so.
* The images are created **in the browser**. Neither the server nor another program is needed.
* An SVG image names its **fonts**, but doesn't contain them, so its texts can look different in another program.
