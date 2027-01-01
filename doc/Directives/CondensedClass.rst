.. _DIR/CondensedClass:

condensed-class
###############

.. attention::

   This directive is deprecated and will be removed in v2.0.0. Use :rst:dir:`class-diagram`, which draws the class as a
   box.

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

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         .. condensed-class:: pyTooling.URI.Host

This is how the example renders - a class derived from a mixin, with its initializer, read-only properties, a method and
``__str__()``:

.. condensed-class:: pyTooling.URI.Host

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

      Column a signature is wrapped at, one parameter per line. Default: 100.

   .. rst:directive:option:: caption: <text>

      A caption for the code block.


.. _DIR/CondensedClass/Competitors:

Competing Solutions
*******************

.. _DIR/CondensedClass/Competitors/autodoc:

sphinx.ext.autodoc and autosummary
==================================

Source: :mod:`sphinx.ext.autodoc` and :mod:`sphinx.ext.autosummary`, which are part of Sphinx. Sphinx 9.2, compared in
January 2027.

.. rubric:: Disadvantages

* They document every member with its doc-string, or list members in a table, rather than showing a class' interface as
  one code block.
* :mod:`~sphinx.ext.autodoc` imports the module, so an annotation is rendered as it resolves, not as it is written.

.. rubric:: Standoff

* Signatures are shown with their type hints.

.. rubric:: Advantages

* Complete API documentation of modules, classes and functions, cross-referenced, not just one class' interface.


.. _DIR/CondensedClass/Competitors/sphinx-autoapi:

sphinx-autoapi
==============

Source: :pypi:`sphinx-autoapi` of :gh:`Read the Docs <readthedocs/sphinx-autoapi>`. Version 3.9.0, compared in January
2027.

.. rubric:: Disadvantages

* It documents every member with its doc-string, rather than showing a class' interface as one code block.

.. rubric:: Standoff

* It parses the source instead of importing it, as ``condensed-class`` does.

.. rubric:: Advantages

* Complete API documentation of modules, classes and functions, cross-referenced, not just one class' interface.
* It creates the pages by itself, without a directive per class.
