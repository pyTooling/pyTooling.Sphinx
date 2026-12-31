.. _DIR/ClassDiagram:

class-diagram
#############

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``class-diagram`` directive draws a class as a box like in UML: its base classes, fields, class variables,
      properties and methods.

      **The source is parsed, not imported.** Annotations appear as they are written - ``Nullable[str]``, not the
      ``Optional[str]`` an import resolves it to - and members appear in the order of the file. The file becomes a
      dependency of the page, so editing the class rebuilds the page.

      Options select the members shown. :file:`conf.py` sets the :ref:`defaults <DIR/ClassDiagram/Configuration>` of
      these options for a whole project.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. class-diagram:: pyTooling.URI.Host
            :caption: The interface of a host.

This is how the example renders:

.. class-diagram:: pyTooling.URI.Host
   :caption: The interface of a host.


.. _DIR/ClassDiagram/Box:

Reading a Box
*************

* The **header** shows the name, and what the class is: ``class``, ``dataclass``, ``mixin``, ``enumeration``,
  ``exception``, ``warning`` or ``critical warning``, each with a color. The name of an abstract class is in italics.
* The row ``extends`` names the **base classes**. Class keywords and decorators aren't drawn.
* A **field** and a **class variable** have their type and value. An enumeration has values instead of class variables.
* A **property** is ``read-only``, or ``read/write``, if it has a setter.
* A **method** has its signature without ``self`` or ``cls``. If a signature has more characters than option ``:width:``
  allows, it's written as ``(…)``, and each parameter has a row of its own. At the right side, a method is marked as
  ``classmethod``, ``staticmethod`` or ``abstract``.

An exception or warning is recognized by the names of the class and its base classes, which end with ``Error``,
``Exception``, ``Warning`` or ``CriticalWarning``. The latter two are the base classes of :mod:`pyTooling.Warning`. A
warning is critical, too, if a base class of its base classes is.

A field is an annotated name without a value in the body of the class. In a ``dataclass``, it can have a value. A field,
which is only assigned in a method, isn't found.

If a box is larger than the page, it's in a :ref:`zoom box <DIR/ZoomBox/Automatic>`. The following two fit:

.. class-diagram:: pyTooling.URI.URL
   :caption: A class with long signatures: the parameters are nested rows.

.. class-diagram:: pyTooling.Graph.Layout.PortSide
   :caption: An enumeration.


.. _DIR/ClassDiagram/Selection:

Selecting Members
*****************

The options ``:fields:``, ``:class-variables:``, ``:properties:`` and ``:methods:`` name the members shown by their
visibility, separated by commas:

.. list-table::
   :header-rows: 1
   :widths: 15 20 65

   * - Name
     - Member
     - Meaning
   * - ``public``
     - ``Name``
     - For everyone.
   * - ``friend``
     - ``_name``
     - For the package.
   * - ``private``
     - ``__name``
     - For the class itself.
   * - ``dunder``
     - ``__name__``
     - For Python, e.g. an operator.
   * - ``init``
     - ``__init__``
     - The initializer.
   * - ``all``, ``none``
     -
     - Each member, or no member of this kind.

Fields aren't shown by default, as users access the data by properties. For a class storing data, they can replace the
methods:

.. code-block:: ReST

   .. class-diagram:: pyTooling.URI.Host
      :fields:  friend
      :methods: none

.. class-diagram:: pyTooling.URI.Host
   :fields:  friend
   :methods: none

``:method-kinds:`` selects methods by what they are bound to. ``:include:`` and ``:exclude:`` select single members by
their names, whatever the other options state. ``:exclude:`` has priority.


.. _DIR/ClassDiagram/Inherited:

Inherited Members
*****************

Option ``:inherited:`` adds the members of the base classes, and of the base classes of these. Each class has a
compartment, in the order Python looks for a member. The options select inherited members, too.

.. code-block:: ReST

   .. class-diagram:: pyTooling.Table.Row
      :methods:   none
      :inherited:

.. class-diagram:: pyTooling.Table.Row
   :methods:   none
   :inherited:

Left out are:

* overridden members,
* private members (``__name``), as Python binds their names to the class,
* members of built-in classes and of Python's standard library.

A base class is found through the imports of the module. If it isn't found, a warning names it. The files of the base
classes are dependencies of the page, too.


.. _DIR/ClassDiagram/Configuration:

Defaults for a Project
**********************

``pyTooling_ClassDiagram`` in :file:`conf.py` is a dictionary of options and their values, written as in the directive.
An option of a directive replaces the default.

.. code-block:: Python

   # doc/conf.py
   pyTooling_ClassDiagram = {
     "fields":  "public, friend",
     "methods": "public, init",
     "exclude": "_abc_*"
   }

Each option can have a default except ``:caption:``, ``:alt:`` and ``:no-zoom-box:``. An unknown option or a wrong value
ends the build.


.. _DIR/ClassDiagram/Reference:

Directive Reference
*******************

.. rst:directive:: .. class-diagram:: <name of a class with its module>

   Draws the class. The longest prefix of the name that is a module is the module; the rest is the class, and may name a
   class nested in a class.

   .. rst:directive:option:: fields: <visibilities>

      The :ref:`visibilities <DIR/ClassDiagram/Selection>` of the fields shown. Without a value, these are the public
      fields. Default: ``none``.

   .. rst:directive:option:: class-variables: <visibilities>

      The visibilities of the class variables or values shown. Default: ``public``.

   .. rst:directive:option:: properties: <visibilities>

      The visibilities of the properties shown. Default: ``public``.

   .. rst:directive:option:: methods: <visibilities>

      The visibilities of the methods shown. Default: ``public, init, dunder``.

   .. rst:directive:option:: method-kinds: <kinds>

      The kinds of the methods shown, separated by commas: ``instance``, ``classmethod`` or ``staticmethod``. Default:
      each kind.

   .. rst:directive:option:: inherited: yes | no

      Shows the :ref:`members of the base classes <DIR/ClassDiagram/Inherited>`. Without a value, it's ``yes``. Default:
      ``no``.

   .. rst:directive:option:: include: <names>

      Names of members shown in any case, separated by commas. ``*`` and ``?`` are wildcards.

   .. rst:directive:option:: exclude: <names>

      Names of members never shown, with the same wildcards.

   .. rst:directive:option:: width: <characters>

      The largest number of characters of a signature in one row. Default: 60.

   .. rst:directive:option:: caption: <text>

      A caption below the diagram.

   .. rst:directive:option:: alt: <text>

      The alternative text of the diagram. Default: ``Diagram of class`` and the class' name.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The format of the drawing, see :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. Default: ``auto``, a vector
      format.

   .. rst:directive:option:: height: <length>

      The height of the :ref:`zoom box <DIR/ZoomBox/Automatic>` around a large diagram, e.g. ``800px`` or ``70vh``.

   .. rst:directive:option:: no-zoom-box

      Writes the diagram without a zoom box, however large it is.
