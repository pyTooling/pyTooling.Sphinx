.. _DIR/InheritanceDiagram:

inheritance-diagram
###################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``inheritance-diagram`` directive draws classes with their base-classes, up to the roots of the hierarchy.
      Each box is a link to the description of the class. The mouse above a box shows the full name of the class, and
      the first sentence of its doc-string.

      A setting in :file:`conf.py` switches the directive on: it :ref:`replaces <DIR/InheritanceDiagram/Replacement>`
      the one of :mod:`sphinx.ext.inheritance_diagram`, and has the same name and options. So pages and templates don't
      change, and Graphviz isn't needed.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # doc/conf.py
         pyTooling_ReplaceInheritanceDiagram = True

      .. code-block:: ReST

         .. inheritance-diagram:: pyTooling.Cartesian2D.Drawing.Square
            :parts: 1

This is how the example renders: a class with several levels of base-classes, many of them mixins.

.. inheritance-diagram:: pyTooling.Cartesian2D.Drawing.Square
   :parts: 1


.. _DIR/InheritanceDiagram/Box:

Reading a Diagram
*****************

* An **arrow** points from a class to its base-class, as in UML. The base-classes are at the left side of the
  class. Option ``:direction:`` places them elsewhere.
* The **color** says what the class is, e.g. a mixin or an exception. The colors are the ones of
  :rst:dir:`class-diagram`.
* The **text** at the right side of a box says it, too, if the name of the class doesn't. A class ``NamedMixin`` has no
  text, neither has an ordinary class.
* The name of an **abstract** class is in italics.
* The class named by the directive has a **thick outline**, if at most half of the classes are named.
* **Lighter** colors, a **dashed** outline, and a box without color mark the classes of other packages and of Python.
  See :ref:`DIR/InheritanceDiagram/OwnClasses`.

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:     1
   :direction: top-to-bottom
   :caption:   An exception with two base-classes. One of them is a class of Sphinx.


.. _DIR/InheritanceDiagram/Classes:

Selecting Classes
*****************

The argument names classes, separated by whitespace. A name is looked for in the current module at first, which
``.. automodule::`` or ``.. currentmodule::`` sets. A module stands for each class defined in it:

.. code-block:: ReST

   .. inheritance-diagram:: pyTooling.Sphinx.ClassModel
      :parts: 1

.. inheritance-diagram:: pyTooling.Sphinx.ClassModel
   :parts: 1

**The classes are imported.** A diagram shows the base-classes a class really has, also if they are in another package.
These are left out:

* :class:`object` and :class:`~typing.Generic`.
* Private base-classes, whose names start with an underscore. The class is connected with the base-classes of the
  private one. Option ``:private-bases:`` shows them. A private class named by the directive is always drawn.

Option ``:builtins: no`` leaves out the other built-in classes, too. These are the classes of module :mod:`builtins`,
like :exc:`ValueError` and :class:`dict`, but not the ones of other modules, like :class:`~enum.Enum`:

.. code-block:: ReST

   .. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
      :parts:    1
      :builtins: no

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:    1
   :builtins: no

``:top-classes:`` ends the hierarchy at some classes. ``:include-subclasses:`` adds the classes derived from the named
ones:

.. code-block:: ReST

   .. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
      :parts:              1
      :top-classes:        pyTooling.Sphinx.SphinxExtensionError
      :include-subclasses:

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:              1
   :top-classes:        pyTooling.Sphinx.SphinxExtensionError
   :include-subclasses:

.. attention::

   Python knows only the derived classes of modules, which are imported already. So the diagram depends on the other
   pages. Use :rst:dir:`class-tree` for a stable result: it imports the modules named by an option.


.. _DIR/InheritanceDiagram/OwnClasses:

Own Classes and Others
**********************

A box shows, where its class is defined, seen from the classes named by the directive:

.. list-table::
   :header-rows: 1
   :widths: 26 40 34

   * - Origin
     - Classes
     - Style
   * - Own package
     - Same top-level name, imported from the same directory.
     - Normal colors.
   * - Package group
     - Other packages with the same top-level name.
     - Lighter colors.
   * - Foreign package
     - All other packages.
     - Lighter colors, dashed outline.
   * - Standard library
     - Python's modules and built-in classes.
     - No color, dashed outline.

This example has all four: :class:`~pyTooling.Sphinx.SphinxExtensionError` is the own class, ``DocumentationError`` and
``ToolingException`` are classes of pyTooling, ``SphinxError`` and ``ExtensionError`` of Sphinx, ``Exception`` and
``BaseException`` of Python:

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:     1
   :direction: top-to-bottom

``:own-classes:`` states, which classes are drawn like the ones of the own package: ``package``, ``package-group``,
``packages`` or ``all``. Each value includes the ones before. ``packages`` are all classes outside of the standard
library, and ``all`` switches the distinction off. The same class with ``packages``:

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:       1
   :direction:   top-to-bottom
   :own-classes: packages

.. note::

   The own package is told from its package group by the directory, e.g. if :mod:`pyTooling.Sphinx` is imported from its
   source directory, and pyTooling is installed. Two packages with the same top-level name, which are installed side by
   side, are one package.


.. _DIR/InheritanceDiagram/Direction:

Direction
*********

``:direction:`` is the direction from the base-classes to the derived classes. ``left-to-right`` is the default. A
hierarchy with many levels is narrower with ``top-to-bottom``. ``auto`` chooses between these two: ``top-to-bottom``,
unless the diagram is wider than a line on paper then, and narrower with ``left-to-right``.

.. code-block:: ReST

   .. inheritance-diagram:: pyTooling.Table.Row
      :parts:     1
      :direction: top-to-bottom

.. inheritance-diagram:: pyTooling.Table.Row
   :parts:     1
   :direction: top-to-bottom


.. _DIR/InheritanceDiagram/Names:

Names
*****

``:parts:`` is the number of parts of the dotted names shown, counted from the end. ``1`` shows only the name of the
class. The other parts are a second line in the box. Without the option, it's the whole name:

.. inheritance-diagram:: pyTooling.Sphinx.ClassModel.PropertyMember

Two classes with the same name show as many parts as needed to distinguish them, whatever ``:parts:`` states:

.. inheritance-diagram:: pyTooling.Cartesian2D.Drawing.LineSegment2D
   :parts: 1


.. _DIR/InheritanceDiagram/NoBase:

A Class without Base-Classes
****************************

If there is nothing to draw but the named class, the directive writes a line of text. By default, that's a class derived
from :class:`object` only. The line names all base-classes, also the ones a diagram leaves out. A template for API
pages can have the directive below each class.

.. code-block:: ReST

   .. inheritance-diagram:: pyTooling.Sphinx.ClassReader.ClassReader

.. inheritance-diagram:: pyTooling.Sphinx.ClassReader.ClassReader

With option ``:caption:``, the class is drawn, as a figure needs a drawing.


.. _DIR/InheritanceDiagram/Comparison:

Choosing a Directive
********************

Three directives show classes. Each of them answers another question:

:rst:dir:`inheritance-diagram`
   |rarr| Where does this class come from? It draws classes with **all** their base-classes, but without members.
:rst:dir:`class-diagram`
   |rarr| What does this class offer? It draws classes with their members, and which class a member refers to. The
   base-classes are only named.
:rst:dir:`class-tree`
   |rarr| Which classes are derived from this one? It writes a list, in which each class is below its **first**
   base-class. A list stays readable with 100 classes.


.. _DIR/InheritanceDiagram/Replacement:

Replacing Sphinx' Directive
***************************

By default, :mod:`sphinx.ext.inheritance_diagram` draws the diagrams by Graphviz. This setting replaces its directive,
also if :file:`conf.py` lists that extension. The order of the extensions doesn't matter:

.. code-block:: Python

   # doc/conf.py
   pyTooling_ReplaceInheritanceDiagram = True

These are the differences:

* ``inheritance_graph_attrs``, ``inheritance_node_attrs`` and ``inheritance_edge_attrs`` in :file:`conf.py` are settings
  of Graphviz. They have no effect, and a warning names them. Its type is ``pyTooling.inheritance_diagram`` for
  :confval:`suppress_warnings`. ``inheritance_alias`` replaces the dotted name of a class as before.
* Built-in base-classes are drawn, unless ``:builtins: no`` is given.
* A class without base-classes is a line of text.
* A private class named by the directive is drawn without option ``:private-bases:``. The base-classes of a private
  base-class are drawn, too.
* :class:`~typing.Generic` isn't drawn.
* Text, manual pages and Texinfo have a list of the classes with their base-classes. In LaTeX, the diagram is drawn by
  TikZ. Links exist in HTML only.


.. _DIR/InheritanceDiagram/Configuration:

Defaults for a Project
**********************

``pyTooling_InheritanceDiagram`` in :file:`conf.py` is a dictionary of options and their values, written as in the
directive. An option of a directive replaces the default.

.. code-block:: Python

   # doc/conf.py
   pyTooling_InheritanceDiagram = {
     "parts":       "1",
     "direction":   "auto",
     "own-classes": "packages"
   }

It applies only, if the directive of Sphinx is replaced, which is warned about otherwise.

Each option can have a default except ``:caption:``, ``:alt:``, ``:no-zoom-box:`` and ``:no-save-button:``. An unknown
option or a wrong value ends the build.


.. _DIR/InheritanceDiagram/Competitors:

Competing Solutions
*******************

.. _DIR/InheritanceDiagram/Competitors/Sphinx:

sphinx.ext.inheritance_diagram
==============================

Source: :mod:`sphinx.ext.inheritance_diagram`, which is part of Sphinx, and draws the diagrams by `Graphviz
<https://graphviz.org/>`__. Sphinx 9.2, compared in January 2027.

.. rubric:: Disadvantages

* Graphviz has to be installed, as it isn't a Python package. Its program :program:`dot` is started for each diagram.
* All boxes look the same. They don't tell a mixin, an abstract class or an exception from another class, nor a class
  of the own package from one of another package.
* Two classes with the same name are one box, if ``:parts: 1`` shortens their names. If one is derived from the other,
  the box has an arrow to itself.
* A diagram wider than the page is scaled down, until its text isn't readable anymore. There is no zoom box.
* A class without base-classes is a diagram with a single box.
* The colors don't follow the theme. On a dark page, the arrows are still black.
* Text and manual pages have no diagram, not even a list of the classes.

.. rubric:: Standoff

* Names and options are the same. So a page or template works with both. The classes drawn differ in a :ref:`few cases
  <DIR/InheritanceDiagram/Replacement>`.
* Both link a box to the description of its class, and show the first line of its doc-string, while the mouse is above
  it.
* Drawing takes about the same time. 789 diagrams of pyTooling took 8.3 s with Graphviz and 5.0 s with
  pyTooling.Sphinx, 623 diagrams of pyVHDLModel took 6.5 s and 6.7 s.

.. rubric:: Advantages

* It's part of Sphinx, and needs no other Python package.
* Graphviz has many attributes for shapes, colors and the layout, which can be set in :file:`conf.py`.
* Texinfo has a diagram, too. ``inheritance-diagram`` of pyTooling.Sphinx writes a list there.


.. _DIR/InheritanceDiagram/Competitors/mermaid:

sphinxcontrib-mermaid
=====================

Source: directive ``autoclasstree`` of :gh:`sphinxcontrib-mermaid <mgaitan/sphinxcontrib-mermaid>`. Version 2.1.1,
compared in January 2027.

.. rubric:: Disadvantages

* By default, the diagram is drawn by Mermaid in the reader's browser. Drawing it, while the documentation is built,
  needs the program :program:`mmdc` of Node.js, as does LaTeX.
* The boxes aren't links.
* A box has no module name, and two classes with the same name are one box.

.. rubric:: Standoff

* It draws the names of classes and their inheritance only, and imports the module.

.. rubric:: Advantages

* Option ``:namespace:`` leaves out the base-classes of other packages.
* Without option ``:full:``, it draws only the direct base-classes, so a diagram stays small.
* Mermaid has many themes and settings for colors and the layout, for a project or a single diagram.


.. _DIR/InheritanceDiagram/Competitors/pyreverse:

pyreverse
=========

Source: program ``pyreverse`` of :gh:`pylint <pylint-dev/pylint>`. Version 4.2.1, compared in January 2027.

.. rubric:: Disadvantages

* It's a program, not a directive. So a diagram is a file, which is created and included in separate steps, and can be
  outdated.
* It needs a further program: Graphviz or PlantUML, or Mermaid in the reader's browser.
* The boxes aren't links.

.. rubric:: Standoff

* Both can draw or leave out built-in base-classes.

.. rubric:: Advantages

* It draws the inheritance of a whole package. ``inheritance-diagram`` draws the one of modules and classes.
* It parses the source instead of importing it.


.. _DIR/InheritanceDiagram/Reference:

Directive Reference
*******************

.. rst:directive:: .. inheritance-diagram:: <names of classes or modules>

   Draws the classes with their base-classes.

   .. rst:directive:option:: parts: <number>

      The number of :ref:`parts of the dotted names <DIR/InheritanceDiagram/Names>` shown, counted from the end. A
      negative number is the number of parts left out at the beginning. Default: ``0``, the whole names.

   .. rst:directive:option:: top-classes: <names>

      Classes, whose base-classes aren't drawn: their names with their modules, separated by commas. A class, which
      isn't in the diagram, is warned about.

   .. rst:directive:option:: private-bases: yes | no

      Draws private base-classes, and the private classes of a named module. Without a value, it's ``yes``. Default:
      ``no``.

   .. rst:directive:option:: builtins: yes | no

      Draws built-in base-classes except :class:`object`. Default: ``yes``.

   .. rst:directive:option:: include-subclasses: yes | no

      Draws the classes derived from the named ones, as far as their modules are imported. Without a value, it's
      ``yes``. Default: ``no``.

   .. rst:directive:option:: own-classes: package | package-group | packages | all

      The :ref:`classes drawn like the ones of the own package <DIR/InheritanceDiagram/OwnClasses>`. Default:
      ``package``.

   .. rst:directive:option:: direction: left-to-right | top-to-bottom | right-to-left | bottom-to-top | auto

      The :ref:`direction <DIR/InheritanceDiagram/Direction>` from the base-classes to the derived classes. Default:
      ``left-to-right``.

   .. rst:directive:option:: caption: <text>

      A caption below the diagram.

   .. rst:directive:option:: alt: <text>

      The alternative text of the diagram. Default: ``Inheritance diagram of``, and the given names.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The format of the drawing, see :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. Default: ``auto``, a vector
      format.

   .. rst:directive:option:: height: <length>

      The height of the :ref:`zoom box <DIR/ZoomBox/Automatic>` around a large diagram, e.g. ``800px`` or ``70vh``.

   .. rst:directive:option:: no-zoom-box

      Writes the diagram without a zoom box, however large it is.

   .. rst:directive:option:: no-save-button

      Leaves out the button, by which a reader :ref:`saves the drawing <STYLE/SaveButtons>`.
