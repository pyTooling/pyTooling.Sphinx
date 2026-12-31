.. _STYLE/SaveButtons:

Saving Drawings
###############

.. grid:: 2

   .. grid-item::
      :columns: 6

      A reader saves a drawing by the button beside it, an arrow down to a line. It opens a menu with the formats:

      * ``SVG`` |rarr| the vector graphic, e.g. for a program to edit it.
      * ``PNG`` |rarr| an image with a white background, and three times the size on the page.

      The button is shown, while the mouse is above the drawing. In a :ref:`zoom box <DIR/ZoomBox>`, it's one of the
      box' buttons, and saves the whole drawing, not only the visible part.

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
   :caption: A diagram with a button.


.. _STYLE/SaveButtons/Drawings:

Which Drawings Have a Button
****************************

By default, these are the drawings of :rst:dir:`class-diagram`, :rst:dir:`inheritance-diagram`,
:rst:dir:`xmlschema-graph`, :rst:dir:`jsonschema-graph` and :rst:dir:`pytooling:canvas`, and each other
:class:`~pyTooling.Sphinx.Node.Drawing`, also of another extension.

* ``pyTooling_SaveButtons = False`` in :file:`conf.py` leaves out all buttons.
* Option ``:no-save-button:`` of the directives leaves out the button of a single drawing. An extension sets attribute
  ``save`` of the node to ``False``.

A drawing with option ``:format: png`` is saved as the PNG image shown on the page, so its button has no menu. Pictures
of other directives, e.g. :rst:dir:`graphviz`, have no button.


.. _STYLE/SaveButtons/File:

The File
********

* The **name** is the alternative text of the drawing, e.g. :file:`Diagram of class Host.svg`. Characters, which aren't
  allowed in a file's name, are left out.
* Browsers based on Chromium **ask for the place** of the file. Other browsers save it as a download, and ask only if
  they are set up to do so.
* The images are created **in the browser**. Neither the server nor another program is needed.
* The **links** of a drawing aren't saved, as they are relative to the page.
* An SVG image names its **fonts**, but doesn't contain them, so its texts can look different in another program.
