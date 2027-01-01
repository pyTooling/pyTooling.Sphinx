.. _DIR/ClassDiagram:

class-diagram
#############

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``class-diagram`` directive draws a class as a box like in UML: its base classes, fields, class variables,
      properties and methods. Several classes are :ref:`one diagram <DIR/ClassDiagram/Several>`, in which edges connect
      a field or property with the class it refers to.

      **The source is parsed, not imported.** Annotations appear as they are written - ``Nullable[str]``, not the
      ``Optional[str]`` an import resolves it to - and members appear in the order of the file. The file becomes a
      dependency of the page, so editing the class rebuilds the page.

      In HTML, the texts are :ref:`links <DIR/ClassDiagram/Links>` to the descriptions of the classes and members.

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

``:method-kinds:`` selects methods by what they are bound to. ``:include-members:`` and ``:exclude-members:`` select
single members by their names, whatever the other options state. ``:exclude-members:`` has priority.


.. _DIR/ClassDiagram/Several:

Several Classes
***************

The content of the directive names further classes, one per line. ``:module:`` is a common beginning of the names.

.. code-block:: ReST

   .. class-diagram::
      :module:          pyTooling.Table
      :methods:         none
      :inherited:
      :exclude-members: Parent, Root, Value, *Alignment
      :caption:         The way from a table to its cells.

      Table
      RowGroup
      Row
      Cell

.. class-diagram::
   :module:          pyTooling.Table
   :methods:         none
   :inherited:
   :exclude-members: Parent, Root, Value, *Alignment
   :caption:         The way from a table to its cells.

   Table
   RowGroup
   Row
   Cell

An **edge** starts at the row of a field or property, and ends at the class, which is its type. These rules apply:

* Each class named in the type has an edge, if the diagram shows it: ``Row`` in ``Nullable[Row]``, ``tuple[Row, ...]``,
  ``dict[str, Row]`` or ``Row | None``. An alias of a type, a quoted name and ``Self`` are followed, too.
* The parameters and the result of a ``Callable`` have no edge, neither has a type variable.
* A row referring to its own class has a loop.
* Only a shown member has an edge. By default, the edges start at the properties.
* If a field and its property are shown, only the field has the edge. A property belongs to the field with the same
  name, regardless of underscores and case, like ``Rows`` to ``_rows``.
* A base class has no edge. The row ``extends`` names it. Use :rst:dir:`inheritance-diagram` to draw the hierarchy.

In the example, ``Cells`` is a property of the base class of ``Row``. So the edge to ``Cell`` needs option
:ref:`:inherited: <DIR/ClassDiagram/Inherited>`. ``Parent`` and ``Root`` are references back to a row group or table.
``:exclude-members:`` leaves them out, which removes their edges, too.

``:direction:`` states the direction, in which the edges point. For a class storing data, the fields can replace the
properties:

.. code-block:: ReST

   .. class-diagram::
      :module:          pyTooling.Table
      :fields:          friend
      :properties:      none
      :methods:         none
      :inherited:
      :exclude-members: _parent, _root, _value, _dict, *Alignment
      :direction:       left-to-right

      RowGroup
      Row
      Cell

.. class-diagram::
   :module:          pyTooling.Table
   :fields:          friend
   :properties:      none
   :methods:         none
   :inherited:
   :exclude-members: _parent, _root, _value, _dict, *Alignment
   :direction:       left-to-right

   RowGroup
   Row
   Cell


.. _DIR/ClassDiagram/Depth:

Classes up to a Distance
========================

``:depth:`` adds the classes, which the shown fields and properties refer to. ``1`` adds the classes, which the named
classes refer to. ``2`` adds the classes, which these refer to, too.

.. code-block:: ReST

   .. class-diagram:: pyTooling.Table.RowGroup
      :depth:           2
      :methods:         none
      :inherited:
      :exclude-members: Parent, Root, Value, *Alignment
      :exclude:         GroupKind

.. class-diagram:: pyTooling.Table.RowGroup
   :depth:           2
   :methods:         none
   :inherited:
   :exclude-members: Parent, Root, Value, *Alignment
   :exclude:         GroupKind

Built-in classes and the ones of Python's standard library are never added. Two options keep a diagram small:

* ``:exclude-members:`` leaves out members in each class. They aren't followed, e.g. references back to a parent.
* ``:exclude:`` names classes, which aren't added. The members referring to them are still shown, but have no edge,
  like ``Kind`` in the example.

A class is found through the imports of the module. If a type isn't found, and its edge or its class can be missing in
the diagram, a warning names it. Its type is ``pyTooling.class_diagram`` for :confval:`suppress_warnings`.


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


.. _DIR/ClassDiagram/Links:

Links
*****

In HTML, the texts of a box are links to the descriptions in the documentation, e.g. the ones written by
:mod:`sphinx.ext.autodoc`:

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Text
     - Description
   * - the **header**
     - the class
   * - the name of a **field**, **class variable**, **property** or **method**
     - this member
   * - a class behind ``extends``
     - this base class
   * - the headline ``inherited from ...``
     - the base class having the members
   * - a class in the **type** of a member, a parameter or a result, e.g. ``Graph`` in ``Nullable[Graph]``
     - this class

.. class-diagram:: pyTooling.Sphinx.ClassModel.FieldMember
   :inherited:
   :caption: Move the mouse over the texts: a linked one gets a gray cover, and a tooltip names the target.

Sphinx resolves the links like a role. The description can be on the same page, on another page, or in another
documentation, which extension :mod:`sphinx.ext.intersphinx` knows. These rules apply:

* If nothing describes a class or member, e.g. a private one, its text isn't a link. This is never reported, also if
  :confval:`nitpicky` is set.
* A type is found through the imports of the module. Built-in types like ``str``, and the names of module
  :mod:`typing` like ``Optional``, aren't links.
* An inherited member is linked to its description in the base class. If there is none, it's linked to the one in the
  drawn class, where option ``:inherited-members:`` of :mod:`sphinx.ext.autodoc` writes it.
* The edges aren't links.

The key :kbd:`Tab` moves from class to class. It skips the other links, as a class can have a hundred of them. Their
targets are on the page of the class, too.

``:links: no`` leaves out the links.


.. _DIR/ClassDiagram/Configuration:

Defaults for a Project
**********************

``pyTooling_ClassDiagram`` in :file:`conf.py` is a dictionary of options and their values, written as in the directive.
An option of a directive replaces the default.

.. code-block:: Python

   # doc/conf.py
   pyTooling_ClassDiagram = {
     "fields":          "public, friend",
     "methods":         "public, init",
     "exclude-members": "_abc_*"
   }

Each option can have a default except ``:module:``, ``:caption:``, ``:alt:``, ``:no-zoom-box:`` and
``:no-save-button:``. An unknown option or a wrong value ends the build.


.. _DIR/ClassDiagram/Competitors:

Competing Solutions
*******************

Directives drawing the inheritance of classes without their members are compared to directive :ref:`inheritance-diagram
<DIR/InheritanceDiagram/Competitors>`.

.. _DIR/ClassDiagram/Competitors/pyreverse:

pyreverse
=========

Source: program ``pyreverse`` of :gh:`pylint <pylint-dev/pylint>`. Version 4.2.1, compared in January 2027.

.. rubric:: Disadvantages

* It's a program, not a directive. So a diagram is a file, which is created and included in separate steps, and can be
  outdated.
* It needs a further program: Graphviz or PlantUML, or Mermaid in the reader's browser.
* The texts of a box aren't links to the descriptions.

.. rubric:: Standoff

* It parses the source instead of importing it, as ``class-diagram`` does.

.. rubric:: Advantages

* It draws the classes of a whole package with their inheritance, and the dependencies between its modules, too.
* It finds fields, which are only assigned in a method.


.. _DIR/ClassDiagram/Competitors/sphinx-uml:

sphinx-uml
==========

Source: directive ``uml`` of :gh:`sphinx-uml <ibgp2/sphinx-uml>`, on PyPI as :pypi:`sphinx-uml`. It extends pyreverse.
Version 0.4.0, compared in January 2027.

.. rubric:: Disadvantages

* Graphviz has to be installed.
* A diagram shows a whole module or package. Which members and related classes it shows, is set in :file:`conf.py` for
  all diagrams, not by options of the directive.
* The links expect a page per module, which is named like the module, and is in the root directory of the documentation.

.. rubric:: Standoff

* It's a directive, and parses the source instead of importing it.
* The names of the classes and members are links to their descriptions.

.. rubric:: Advantages

* It draws the inheritance in the same diagram, and the dependencies between modules in a second one.
* It finds fields, which are only assigned in a method.


.. _DIR/ClassDiagram/Competitors/py2puml:

py2puml
=======

Source: :gh:`py2puml <lucsorel/py2puml>`. Version 0.11.0, compared in January 2027.

.. rubric:: Disadvantages

* It's a program, not a directive. So a diagram is a file, which is created and included in separate steps, and can be
  outdated.
* It draws attributes and relations, but no methods.
* It imports the modules.
* It needs PlantUML.

.. rubric:: Standoff

* It draws the attributes with their types, and the references between the classes.

.. rubric:: Advantages

* It draws the classes of a whole package, and the inheritance in the same diagram.
* It finds fields, which are only assigned in the initializer.
* The diagram is a text, which can be changed before it's drawn.


.. _DIR/ClassDiagram/Competitors/erdantic:

erdantic
========

Source: :gh:`erdantic <drivendataorg/erdantic>`, a program drawing entity relationship diagrams of data models, e.g. of
`Pydantic <https://docs.pydantic.dev/>`__. Version 1.2.1, compared in January 2027.

.. rubric:: Disadvantages

* It's a program, not a directive. So a diagram is a file, which is created and included in separate steps, and can be
  outdated.
* It draws data models only: dataclasses and the models of Pydantic, attrs and msgspec.
* It imports the classes.
* It needs Graphviz.

.. rubric:: Standoff

* It draws the fields with their types, and the references between the classes.

.. rubric:: Advantages

* It reads the fields of Pydantic, attrs and msgspec by the interfaces of these packages.
* The end of an edge shows, whether a field refers to one or many objects, and whether it's optional.
* It's a Python library, too. So a program can change a diagram before it's drawn.
* It also writes a diagram in the language D2.


.. _DIR/ClassDiagram/Reference:

Directive Reference
*******************

.. rst:directive:: .. class-diagram:: <name of a class with its module>

   Draws the class named by the argument, and the classes named in the content, one per line. The argument is optional,
   if the content names a class. A class named again is drawn once.

   The longest prefix of a name that is a module is the module; the rest is the class, and may name a class nested in a
   class.

   .. rst:directive:option:: module: <name>

      A common beginning of all names, e.g. ``pyTooling.Table`` for ``Row`` and ``Cell``.

   .. rst:directive:option:: depth: <number>

      Adds the classes, which the shown fields and properties refer to, up to this :ref:`distance
      <DIR/ClassDiagram/Depth>`. Default: ``0``, only the named classes.

   .. rst:directive:option:: exclude: <names>

      Classes, which ``:depth:`` doesn't add, separated by commas: their names, e.g. ``Cell``, or their names with their
      modules, e.g. ``pyTooling.Table.*``. ``*`` and ``?`` are wildcards. A class named by the argument or the content
      is drawn in any case.

   .. rst:directive:option:: direction: top-to-bottom | bottom-to-top | left-to-right | right-to-left

      The direction, in which the edges point. Default: ``top-to-bottom``.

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

   .. rst:directive:option:: include-members: <names>

      Names of members shown in any case, separated by commas. ``*`` and ``?`` are wildcards.

   .. rst:directive:option:: exclude-members: <names>

      Names of members never shown, with the same wildcards.

   .. rst:directive:option:: width: <characters>

      The largest number of characters of a signature in one row. Default: 60.

   .. rst:directive:option:: links: yes | no

      Whether the texts are :ref:`links <DIR/ClassDiagram/Links>` in HTML. Default: ``yes``.

   .. rst:directive:option:: caption: <text>

      A caption below the diagram.

   .. rst:directive:option:: alt: <text>

      The alternative text of the diagram. Default: ``Diagram of class`` or ``Diagram of classes``, and the given names.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The format of the drawing, see :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. Default: ``auto``, a vector
      format.

   .. rst:directive:option:: height: <length>

      The height of the :ref:`zoom box <DIR/ZoomBox/Automatic>` around a large diagram, e.g. ``800px`` or ``70vh``.

   .. rst:directive:option:: no-zoom-box

      Writes the diagram without a zoom box, however large it is.

   .. rst:directive:option:: no-save-button

      Leaves out the button, by which a reader :ref:`saves the drawing <STYLE/SaveButtons>`.
