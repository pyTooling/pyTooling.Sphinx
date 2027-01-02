.. _DIR/JSONSchemaGraph:

jsonschema-graph
################

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``jsonschema-graph`` directive draws the types of a JSON schema, from the schema file itself: every object and
      every enumeration is a box, and an edge leads from a property to its type.

      It draws like :ref:`xmlschema-graph <DIR/XMLSchemaGraph>`, has the same **options**, and needs no further package.
      The schema file becomes a dependency of the page.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. jsonschema-graph:: Drawing.schema.json
            :caption: The types of a drawing.

This is how the example renders, drawing :download:`Drawing.schema.json <JSONSchemaGraph/Drawing.schema.json>`:

.. jsonschema-graph:: JSONSchemaGraph/Drawing.schema.json
   :caption: The types of a drawing.


.. _DIR/JSONSchemaGraph/Box:

Reading a Box
*************

:ref:`DIR/XMLSchemaGraph/Box` explains rows, dots, rings and loops. In a JSON schema:

* The **schema itself** is a box named by its ``title``, or by the file's name. Each definition in ``$defs`` or
  ``definitions`` is named by its key, and an object without a name by the property holding it.
* A **property** is ``required`` or ``optional``. A constant (``const``) is written as fixed value.
* An object with exactly one of its properties, stated by ``oneOf`` with an alternative per property, has the kind
  ``oneOf`` and a purple header. Its properties have no occurrence. The row ``none`` states, that the object may have
  none of them. Any other property, row ``*``, is below a line, as it's allowed beside each alternative.
* An object with a **base type**, stated by ``allOf`` with nothing but a reference to another object, has a row
  ``extends``, and an edge with a hollow arrowhead leads to the base type. A property of the base type, which the object
  only repeats without a schema, is left out: such a property is repeated, because the object forbids any other one.
* The type of an **array** is the type of its items followed by ``[]``, and its bounds in braces.
* An array of listed items (``prefixItems``) has the kind ``tuple`` and a row per item, in the order of their positions.
  An item is ``required``, if ``minItems`` includes it. A last row ``0..*`` is any further item. A tuple without this
  row has no further items (``items: false``, or ``maxItems``).
* The row ``*`` is any **other property**, i.e. one the schema doesn't name. Its type is the schema stated by
  ``additionalProperties``, or ``any``, if the keyword is ``true`` or missing. An object without this row has no other
  properties (``additionalProperties: false``).
* An object stating only the type of its values (``additionalProperties`` without ``properties``) is a **map**: its
  keys are any strings. It's written in the row of a property as ``map of`` the type of its values, and the edge leads
  to this type. A definition, and a map with restrictions, is a box of the kind ``map``, whose row ``*`` is a property
  of any name.
* The pattern of ``patternProperties`` is written instead of a name.
* ``allOf``, ``anyOf`` and ``oneOf`` hold a row per **alternative**. If at most one alternative is an object, they are
  written in one row, e.g. ``Style | null``.
* A value with **restrictions**, e.g. ``minimum`` or ``pattern``, has a box of its own. With ``:simple-types:
  enumerations``, a property's restrictions are in braces behind its type. Those of an object are below its properties.

.. note::

   Conditions like ``not``, ``if`` or ``dependentSchemas`` are named, but their content isn't drawn: their value is
   ``…``. Any other keyword and a keyword beside a reference aren't drawn, and the file of a reference to another file
   isn't read: the directive warns about them as ``pyTooling.schema_graph``.


.. _DIR/JSONSchemaGraph/Competitors:

Competing Solutions
*******************

.. _DIR/JSONSchemaGraph/Competitors/sphinx-jsonschema:

sphinx-jsonschema
=================

Source: :gh:`sphinx-jsonschema <lnoor/sphinx-jsonschema>`, on PyPI as :pypi:`sphinx-jsonschema`. Version 1.20.1,
compared in January 2027.

.. rubric:: Disadvantages

* It renders a JSON schema as tables rather than as a graph.

.. rubric:: Standoff

* Both read a schema from a file, when the documentation is built.

.. rubric:: Advantages

* It shows every property with its description.
* A schema can be written into the document, or be read from an URL or a Python object, and can be written in YAML.
* It shows the content of conditions like ``if`` and ``not``, too.


.. _DIR/JSONSchemaGraph/Competitors/jsonschema-diagram:

jsonschema-diagram
==================

Source: the Sphinx extension of :gh:`jsonschema-diagram <miskler/jsonschema-diagram>`, on PyPI as
:pypi:`jsonschema-diagram`. Version 0.1.0, compared in January 2027.

.. rubric:: Disadvantages

* It draws in HTML only, by JavaScript in the reader's browser. Other formats get the text of the schema.
* Each diagram embeds the whole viewer into the page, which is a file of 2 MB.
* It has no option for drawing a part of a large schema.

.. rubric:: Standoff

* Both draw a schema as a graph, which a reader can zoom and move.

.. rubric:: Advantages

* A reader searches names in the graph, and copies the path of a property.
* A schema can be written into the document.
* It has several themes.


.. _DIR/JSONSchemaGraph/Reference:

Directive Reference
*******************

.. rst:directive:: .. jsonschema-graph:: <path of a JSON schema>

   Draws the schema the argument names: a file relative to the document, or with option ``:package:`` a resource file of
   a package.

   Its options are those of :rst:dir:`xmlschema-graph`: ``:package:``, ``:caption:``, ``:alt:``, ``:start:``,
   ``:depth:``, ``:exclude:``, ``:simple-types:``, ``:documentation:``, ``:direction:``, ``:format:``, ``:height:``,
   ``:no-zoom-box:`` and ``:no-save-button:``. A type is named by its name, or by its JSON pointer, e.g.
   ``#/$defs/Point``, or ``#`` for the schema itself.
