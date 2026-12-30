.. _DIR/CondensedClass:

condensed-class
###############

.. grid:: 2

   .. grid-item::
      :columns: 6

      The ``condensed-class`` directive renders a class' **public interface** as a code block: the class line, its
      class variables, its methods and its properties, each with the signature it is declared with, and ``...`` for
      a body.

      **The source is parsed, not imported.** Annotations appear as they are written - ``Nullable[str]``, not the
      ``Optional[str]`` an import resolves it to - members appear in the order of the file, and the file becomes a
      dependency of the page, so editing the class rebuilds the page.

      Left out is what the surrounding text is for: bodies, doc-strings, private members (one leading underscore),
      and the annotated fields of a slotted class.

      ``:style: box`` draws the interface as a **box**, like a class in UML.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. condensed-class:: pyTooling.URI.Host

         .. condensed-class:: pyTooling.URI.Host
            :style:   box
            :caption: The interface of a host.

This is how the example renders - a class derived from a mixin, with its initializer, read-only properties, a method and
``__str__()``:

.. condensed-class:: pyTooling.URI.Host

And this is the same class as a box:

.. condensed-class:: pyTooling.URI.Host
   :style:   box
   :caption: The interface of a host.


.. _DIR/CondensedClass/Box:

Reading a Box
*************

* The **header** shows the name, and what the class is: ``class``, ``mixin``, ``enumeration`` or ``exception``. The name
  of an abstract class is in italics.
* The row ``extends`` names the **base classes**. Class keywords and decorators aren't drawn.
* A **class variable** has its type and value. An enumeration has values instead.
* A **property** is ``read-only``, or ``read/write``, if it has a setter.
* A **method** has its signature without ``self`` or ``cls``. If a signature has more characters than option ``:width:``
  allows, it's written as ``(…)``, and each parameter has a row of its own. At the right side, a method is marked as
  ``classmethod``, ``staticmethod`` or ``abstract``.

If a box is larger than the page, it's in a :ref:`zoom box <DIR/ZoomBox/Automatic>`. The following two fit:

.. condensed-class:: pyTooling.URI.URL
   :style:   box
   :caption: A class with long signatures: the parameters are nested rows.

.. condensed-class:: pyTooling.Graph.Layout.PortSide
   :style:   box
   :caption: An enumeration.


.. _DIR/CondensedClass/Reference:

Directive Reference
*******************

.. rst:directive:: .. condensed-class:: <dotted name of a class>

   Renders the interface of the class the argument names. The longest prefix of the name that is a module is
   the module; the rest is the class, and may name a class nested in a class.

   .. rst:directive:option:: members: <kinds>

      The kinds of member to render, separated by commas, in any case: ``ClassVariables``, ``Dunders``,
      ``Methods``, ``Properties`` or ``All``. Default: ``All``.

      A property is a method decorated with ``@property``, ``@readonly``, ``@cached_property`` or as a setter or
      deleter; a dunder is a method named ``__<name>__``.

   .. rst:directive:option:: exclude-members: <names>

      Names of methods not to render, separated by commas.

   .. rst:directive:option:: indent: <columns>

      Width of one indentation level. Default: 2.

   .. rst:directive:option:: width: <columns>

      Column a signature is wrapped at, one parameter per line. In a box, it's the number of characters of a signature.
      Default: 100, in a box 60.

   .. rst:directive:option:: caption: <text>

      A caption for the code block or box.

   .. rst:directive:option:: style: code | box

      Shows the class as Python code, or as a :ref:`box <DIR/CondensedClass/Box>`. Default: ``code``.

   .. rst:directive:option:: alt: <text>

      The alternative text of the box. Default: ``Interface of class`` and the class' name.

   .. rst:directive:option:: format: auto | vector | raster | svg | png

      The format of the box' drawing, see :class:`~pyTooling.Sphinx.Drawing.DrawingFormat`. Default: ``auto``, a vector
      format.

   .. rst:directive:option:: height: <length>

      The height of the :ref:`zoom box <DIR/ZoomBox/Automatic>` around a large box, e.g. ``800px`` or ``70vh``.

   .. rst:directive:option:: no-zoom-box

      Writes the box without a zoom box, however large it is.
