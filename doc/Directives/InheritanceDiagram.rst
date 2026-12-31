.. _DIR/InheritanceDiagram:

inheritance-diagram
###################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``inheritance-diagram`` directive draws classes with their base-classes, up to the roots of the hierarchy.
      Each box is a link to the description of the class. The mouse above a box shows the full name of the class, and
      the first sentence of its doc-string.

      The directive has the name and the options of the one in :mod:`sphinx.ext.inheritance_diagram`, and
      :ref:`replaces it <DIR/InheritanceDiagram/Replacement>`. Pages and templates don't change, and Graphviz isn't
      needed.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. inheritance-diagram:: pyTooling.Table.Row
            :parts: 1

This is how the example renders:

.. inheritance-diagram:: pyTooling.Table.Row
   :parts: 1


.. _DIR/InheritanceDiagram/Box:

Reading a Diagram
*****************

* An **arrow** points from a class to its base-class, as in UML. The base-classes are above the class, or at its left
  side.
* The **color** says what the class is, e.g. a mixin or an exception. The colors are the ones of
  :rst:dir:`class-diagram`.
* The **text** at the right side of a box says it, too, if the name of the class doesn't. A class ``NamedMixin`` has no
  text, neither has an ordinary class.
* The name of an **abstract** class is in italics.
* The class named by the directive has a **thick outline**, if at most half of the classes are named.
* A class of **another package** has a dashed outline and no color. The packages are compared by the first part of their
  names.

.. inheritance-diagram:: pyTooling.Sphinx.SphinxExtensionError
   :parts:   1
   :caption: An exception with two base-classes. One of them is a class of Sphinx.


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
* Other built-in classes, like :exc:`Exception`. Option ``:builtins:`` shows them.
* Private base-classes, whose names start with an underscore. The class is connected with the base-classes of the
  private one. Option ``:private-bases:`` shows them. A private class named by the directive is always drawn.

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

If there is nothing to draw but the named class, the directive writes a line of text. It names all base-classes, also
the ones a diagram leaves out. A template for API pages can have the directive below each class.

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

Extension ``pyTooling.Sphinx`` replaces the directive of :mod:`sphinx.ext.inheritance_diagram`, also if :file:`conf.py`
lists that extension. The order of the extensions doesn't matter. This setting keeps the directive of Sphinx:

.. code-block:: Python

   # doc/conf.py
   pyTooling_ReplaceInheritanceDiagram = False

These are the differences:

* ``inheritance_graph_attrs``, ``inheritance_node_attrs`` and ``inheritance_edge_attrs`` in :file:`conf.py` are settings
  of Graphviz. They have no effect, and a warning names them. Its type is ``pyTooling.inheritance_diagram`` for
  :confval:`suppress_warnings`. ``inheritance_alias`` replaces the dotted name of a class as before.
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
     "parts":    "1",
     "builtins": "yes"
   }

Each option can have a default except ``:caption:``, ``:alt:``, ``:no-zoom-box:`` and ``:no-save-button:``. An unknown
option or a wrong value ends the build.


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

      Draws built-in classes except :class:`object`. Without a value, it's ``yes``. Default: ``no``.

   .. rst:directive:option:: include-subclasses: yes | no

      Draws the classes derived from the named ones, as far as their modules are imported. Without a value, it's
      ``yes``. Default: ``no``.

   .. rst:directive:option:: direction: top-to-bottom | bottom-to-top | left-to-right | right-to-left

      The direction from the base-classes to the derived classes. By default, a diagram is drawn downwards. If it's
      wider than a line on paper, and narrower from left to right, it's drawn from left to right.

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
