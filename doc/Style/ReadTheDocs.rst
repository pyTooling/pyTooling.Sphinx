.. _STYLE/ReadTheDocs:

Read the Docs Style
###################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The documentations of pyTooling and its related packages use the theme ``sphinx_rtd_theme`` with a common look: a
      wide page, a gray navigation, underlined headings, less space between paragraphs, justified texts, and the Python
      module index in two columns.

      The extension brings this look as a stylesheet. The configuration value ``pyTooling_ReadTheDocsStyle`` adds it to
      each page. By default, it's ``False``, and a documentation looks as before.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # conf.py
         extensions = [
           "pyTooling.Sphinx"
         ]

         html_theme = "sphinx_rtd_theme"

         pyTooling_ReadTheDocsStyle = True

This documentation uses it, too.


.. _STYLE/ReadTheDocs/Values:

Changing a Value
****************

The stylesheet has custom properties for the values, which a project might want to change:

.. list-table::
   :header-rows: 1
   :widths: 40 15 45

   * - Custom property
     - Default
     - Meaning
   * - ``--pyTooling-rtd-font-size``
     - ``15px``
     - Size of the text. Other sizes follow from it.
   * - ``--pyTooling-rtd-content-width``
     - ``1600px``
     - Largest width of the text beside the navigation.
   * - ``--pyTooling-rtd-navigation-color``
     - ``#333333``
     - Color behind the logo and the search field, and of the link under the mouse.
   * - ``--pyTooling-rtd-card-header-color``
     - ``#eeeeee``
     - Color of the header of a card.

A project changes them, and adds rules, by a stylesheet of its own. Sphinx links it behind the one of the extension, so
its rules have priority:

.. code-block:: Python

   # conf.py
   html_static_path = ["_static"]
   html_css_files =   ["css/override.css"]

.. code-block:: CSS

   /* _static/css/override.css */
   :root {
     --pyTooling-rtd-content-width: 1200px;
   }
