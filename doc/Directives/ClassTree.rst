.. _DIR/ClassTree:

class-tree
##########

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``class-tree`` directive draws a part of a class hierarchy as a :ref:`tree <DIR/Tree>`: the path from a root
      class down to a class, and the classes derived from it. It reads the hierarchy from the classes themselves, so
      the tree doesn't go stale, when a class is added or derives from another one.

      The **argument** is the dotted name of the class. The **options** choose where the path starts, how many levels
      of derived classes are drawn and in which modules they are searched, which classes are left out, further roots,
      and whether a class' other base-classes are named. The options of :rst:dir:`tree` apply too.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. class-tree:: pyTooling.Sphinx.Tree.Tree
            :ancestors: pyTooling.Sphinx.BaseDirective
            :modules:   pyTooling.Sphinx.Tree
                        pyTooling.Sphinx.ClassTree

This is how the example renders:

.. class-tree:: pyTooling.Sphinx.Tree.Tree
   :ancestors: pyTooling.Sphinx.BaseDirective
   :modules:   pyTooling.Sphinx.Tree
               pyTooling.Sphinx.ClassTree


.. _DIR/ClassTree/Hierarchy:

Path and derived classes
************************

* The **path** follows each class' primary base-class - its first base-class other than :class:`object` and
  :class:`~typing.Generic` - up to the root. :rst:dir:`class-tree:ancestors` starts it at a class on that path, or
  leaves it out.
* The **derived classes** are those, whose primary base-class is the class above them, in the order they are defined.
  :rst:dir:`class-tree:descendants` limits how many levels are drawn, :rst:dir:`class-tree:exclude` leaves classes out
  together with the classes derived from them.
* The derived classes are searched in the modules named by :rst:dir:`class-tree:modules`, which the directive imports -
  by default the module of the class and of each further root. So the tree doesn't depend on what else was imported
  before, and a class of another module, e.g. a styled variant of a shape, stays out unless its module is named.
* A class appears once, below its primary base-class. With :rst:dir:`class-tree:mixins`, its other base-classes are
  named in the description column.
* The modules of the drawn classes are dependencies of the document, so a changed module rebuilds it.

The path of an exception up to :exc:`BaseException`, with the second base-class of
:exc:`~pyTooling.Sphinx.SphinxExtensionError` and the exceptions derived from it in two modules:

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. class-tree:: pyTooling.Sphinx.SphinxExtensionError
            :modules: pyTooling.Sphinx, pyTooling.Sphinx.ExternalLink
            :mixins:

   .. grid-item::
      :columns: 6

      .. class-tree:: pyTooling.Sphinx.SphinxExtensionError
         :modules: pyTooling.Sphinx, pyTooling.Sphinx.ExternalLink
         :mixins:


.. _DIR/ClassTree/Options:

Options
*******

.. rst:directive:: .. class-tree:: <dotted name of a class>

   Draws the path to the class and the classes derived from it as a tree.

   .. rst:directive:option:: ancestors: <dotted name> | none

      The class the path starts at; it must be on the path of primary base-classes. ``none`` draws the class without a
      path. Default: the root.

   .. rst:directive:option:: descendants: <levels>

      How many levels of derived classes are drawn: ``0`` draws none, ``1`` the classes derived directly. Default: all.

   .. rst:directive:option:: modules: <dotted name>[, <dotted name> ...]

      The modules, whose classes are drawn as derived classes; the directive imports them. The names are separated by
      commas or whitespace, so they may be written one per line. Default: the module of the class and of each further
      root.

   .. rst:directive:option:: exclude: <dotted name>[, <dotted name> ...]

      Classes left out as derived classes, together with the classes derived from them.

   .. rst:directive:option:: roots: <dotted name>[:<levels>][, <dotted name>[:<levels>] ...]

      Further classes, each drawn as a root of its own with its derived classes - e.g. the classes of a module, which
      don't share a base-class with the class. A root's own depth follows a colon, e.g. ``:0`` for the class alone;
      without it, :rst:dir:`class-tree:descendants` applies.

   .. rst:directive:option:: mixins

      Names a class' base-classes after the primary one in the description column, e.g. ``+ PortsMixin``.

   The options of :rst:dir:`tree` choose the icons, the legend, how many levels are expanded initially and additional
   CSS classes, as they do for a written tree.

A name, which isn't a class or a module that can be imported, and a class given to :rst:dir:`class-tree:ancestors`,
which isn't on the path, are reported as an error at the directive.
