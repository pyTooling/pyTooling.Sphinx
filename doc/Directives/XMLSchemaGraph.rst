.. _DIR/XMLSchemaGraph:

xmlschema-graph
###############

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``xmlschema-graph`` directive draws the types of an XML schema, from the schema file itself: every type is a
      box listing its attributes and child elements, and an edge leads from an element or attribute to its type.

      The schema is read with :mod:`xmlschema`, a requirement of this package, and laid out by
      :mod:`pyTooling.Graph.Layout`; Graphviz isn't needed. HTML gets an inline SVG image in the text color of the page,
      LaTeX a TikZ picture. The schema file becomes a dependency of the page.

      The **options** select the drawn types of a large schema, and state how simple types are drawn, and in which
      direction the edges point.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. xmlschema-graph:: TestReport-v0.1.xsd
            :package: pyTooling.Resources
            :caption: The types of TestReport-v0.1.xsd.

This is how the example renders, drawing pyTooling's test report schema from the package pyTooling ships it in:

.. xmlschema-graph:: TestReport-v0.1.xsd
   :package: pyTooling.Resources
   :caption: The types of TestReport-v0.1.xsd.


.. _DIR/XMLSchemaGraph/Box:

Reading a Box
*************

The next example is drawn from :download:`Shapes.xsd <XMLSchemaGraph/Shapes.xsd>`:

.. xmlschema-graph:: XMLSchemaGraph/Shapes.xsd
   :caption: The types of Shapes.xsd.

* The **header** names the type and its kind: a global ``element``, a ``complexType``, a ``simpleType`` or an
  ``enumeration``. The name of an abstract type is italic. An anonymous type is named by the element or attribute using
  it.
* The **color** of the header states the kind: orange for a global element, blue for a complex type, green for a simple
  type, and light blue for an enumeration. An edge to a simple type or an enumeration has its color.
* A **row** has three columns:

  * the name, starting with ``@`` for an attribute; ``text()`` is the text of an element, and ``*`` any other element;
  * the type, followed by the default value; for any other element or attribute, the namespaces it may have;
  * the number of occurrences: ``required`` for once, ``optional`` for at most once, otherwise a range, e.g. ``1..*``
    without an upper limit.

* A **sequence**, **choice** or **all** is a row of its own, and a bracket holds its elements. A sequence that occurs
  once isn't written. An alternative of a choice, which occurs once, has no number of occurrences. The name of a group
  follows, if the elements are taken from a group.
* The row ``extends`` or ``restricts`` names the **base type**, and its edge has a hollow arrowhead. A type extending
  another one lists only the attributes and elements it adds.
* A **dot** at a row's end is the start of an edge. A **ring** states that the type isn't drawn, because an option left
  it out. A **loop** states that the type contains itself.
* The **identity constraints** of an element, ``key``, ``keyref`` and ``unique``, are its first rows: the path of the
  identified elements, ``/``, and the fields identifying them; ``→`` names the key a ``keyref`` refers to. A constraint
  of an element, which has a named type, is in the box containing the element.
* The row ``substitutes`` names the head of a **substitution group**: the element can be used in place of the head. Its
  edge has a hollow arrowhead, too.
* A long pattern is continued in up to four rows, a long default value is shortened, and an enumeration of more than 12
  values says how many are left out.


.. _DIR/XMLSchemaGraph/LargeSchema:

Drawing a Part of a Schema
**************************

A schema of many types is drawn in parts: ``:start:`` names the types to start at, ``:depth:`` limits how many
references are followed from there, and ``:exclude:`` leaves types out, which many others refer to. ``:documentation:``
adds what the schema says about each type:

.. code-block:: ReST

   .. xmlschema-graph:: XMLSchemaGraph/Shapes.xsd
      :start:   Drawing
      :depth:   2
      :exclude: Point
      :documentation:

.. xmlschema-graph:: XMLSchemaGraph/Shapes.xsd
   :start:   Drawing
   :depth:   2
   :exclude: Point
   :documentation:


.. _DIR/XMLSchemaGraph/SimpleTypes:

Simple Types
************

By default, each simple type of the schema has a box. ``:simple-types: enumerations`` draws a box for an enumeration
only, and any other simple type is named. ``:simple-types: inline`` writes the values or restrictions into the rows
using the type:

.. code-block:: ReST

   .. xmlschema-graph:: XMLSchemaGraph/Shapes.xsd
      :start: Shape
      :simple-types: inline

.. xmlschema-graph:: XMLSchemaGraph/Shapes.xsd
   :start: Shape
   :simple-types: inline


.. _DIR/XMLSchemaGraph/Competitors:

Competing Solutions
*******************

.. _DIR/XMLSchemaGraph/Competitors/editors:

XML Editors
===========

Source: XML editors generate the documentation of an XML schema, e.g. `Oxygen XML Editor
<https://www.oxygenxml.com/doc/ug-editor/topics/documentation-XML-Schema.html>`__. Version 29.0, compared in January
2027.

.. rubric:: Disadvantages

* The pages are created outside of the Sphinx build, and have a look of their own.

.. rubric:: Standoff

* Both draw diagrams of the components of a schema.

.. rubric:: Advantages

* HTML or PDF pages list every component, with diagrams.
* A component is shown with its source, an example, and the components using it.


.. _DIR/XMLSchemaGraph/Reference:

Directive Reference
*******************

.. rst:directive:: .. xmlschema-graph:: <path of an XML schema>

   Draws the schema the argument names: a file relative to the document, or with :rst:dir:`xmlschema-graph:package` a
   resource file of a package.

   .. rst:directive:option:: package: <package>

      A package whose resource file the argument names, e.g. ``pyTooling.Resources``. It is imported, and the file is
      found wherever the package is installed - so a documentation draws a schema another package ships, without a
      copy of it.

   .. rst:directive:option:: caption: <text>

      A caption under the drawing.

   .. rst:directive:option:: alt: <text>

      The alternative text. Default: ``Diagram of`` and the file's name.

   .. rst:directive:option:: start: <names>

      The types and global elements drawn, with everything they refer to; the names are separated by commas or spaces.
      If an element and a type have the same name, the element is meant. Default: every type of the schema.

   .. rst:directive:option:: depth: <number>

      How many references are followed from the types of :rst:dir:`xmlschema-graph:start`; ``0`` draws only these types.
      Default: as many as there are.

   .. rst:directive:option:: exclude: <names>

      Types and global elements, which aren't drawn.

   .. rst:directive:option:: simple-types: boxes | enumerations | inline

      Which simple types of the schema have a box: each of them, the enumerations, or none. A builtin type like
      ``xsd:string`` never has one. Default: ``boxes``.

   .. rst:directive:option:: documentation

      Writes the documentation of a type below its name, in up to 150 characters.

   .. rst:directive:option:: direction: top-to-bottom | bottom-to-top | left-to-right | right-to-left

      The direction of the edges, see :class:`~pyTooling.Sphinx.Drawing.DiagramDirection`. Default: ``top-to-bottom``,
      which fits the width of a page.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The format of the drawing, see :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. Default: ``auto``, a vector
      format.

   .. rst:directive:option:: height: <length>

      The height of the :ref:`zoom box <DIR/ZoomBox/Automatic>` around the drawing, e.g. ``800px`` or ``70vh``. Default:
      as high as the drawing in the width of the page.

   .. rst:directive:option:: no-zoom-box

      Writes the drawing without a zoom box, however large it is.

   .. rst:directive:option:: no-save-button

      Leaves out the button, by which a reader :ref:`saves the drawing <STYLE/SaveButtons>`.

`pyTooling's schema pages <https://pyTooling.github.io/pyTooling/Schemas/index.html>`__ show the graphs of the schemas
pyTooling ships.


.. _DIR/XMLSchemaGraph/Language:

Another Schema Language
***********************

:class:`~pyTooling.Sphinx.SchemaGraph.SchemaDiagram` is the directive's language-neutral base-class with all options.
A directive for another schema language derives from it, names itself, and overrides ``_ReadSchema()`` to fill the model
of :mod:`pyTooling.Sphinx.SchemaModel`:

.. code-block:: Python

   class PersonSchemaGraph(SchemaDiagram):
     directiveName: str = "person-schema-graph"

     @classmethod
     def _ReadSchema(cls, schemaFile: Path) -> Schema:
       schema =  Schema()
       address = SchemaType("Address", "Address", TypeKind.Object, parent=schema)
       person =  SchemaType("Person", "Person", TypeKind.Object, parent=schema)
       SchemaMember(MemberKind.Element, "name", "string", parent=person)
       SchemaMember(MemberKind.Element, "address", "Address", address, 0, 1, parent=person)
       ...
       return schema

The former base-class :class:`~pyTooling.Sphinx.SchemaGraph.SchemaGraph`, whose ``_RenderGraph()`` returns a
:class:`~pyTooling.Sphinx.SchemaGraph.DotGraph` for Graphviz, is still available.
