.. _PAGES/Python:

Python Class Reference Documentation
####################################

.. grid:: 2

   .. grid-item::
      :columns: 6

      Each module and package of a Python package gets a page. The page shows the module's doc-string and describes its
      public variables, functions, exceptions and classes. :mod:`sphinx.ext.autodoc` reads the doc-strings, so its
      options in :file:`conf.py` are valid, too.

      The pages are created in the memory of Sphinx. No files are written into the source directory.

      The :doc:`class reference </pyTooling.Sphinx/pyTooling.Sphinx>` of this documentation is made this way.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # conf.py
         extensions = [
           "sphinx.ext.autodoc",
           "pyTooling.Sphinx"
         ]

         pyTooling_ClassReference_Packages = {
           "myPackage": {
             "directory": "../myPackage"
           }
         }

The page of the package is listed in a table of contents of the documentation. The pages of the modules are below it:

.. code-block:: ReST

   .. toctree::

      Python Class Reference <myPackage/myPackage>


.. _PAGES/Python/Names:

Names of the Pages
******************

A page is named by the full name of its module, below the document name set by ``pages``:

.. code-block:: text

   myPackage/myPackage.html
   myPackage/myPackage.Module.html
   myPackage/myPackage.SubPackage.html
   myPackage/myPackage.SubPackage.Module.html

A role links to a described object, e.g. ``:class:`myPackage.Module.MyClass```.


.. _PAGES/Python/Public:

Public Members
**************

.. grid:: 2

   .. grid-item::
      :columns: 6

      A page describes the names in the module's list ``__all__``. The decorator :deco:`~pyTooling.Decorators.export`
      adds a class or function to this list. A variable has no decorator, so its name is written into the list.

      If a module has a list ``__api__``, that list is used instead. A module without these lists has a page with its
      doc-string.

      The members are grouped by their kind:

      * **Constants** - variables named in upper case
      * **Variables** - other variables, type variables and type aliases
      * **Functions**
      * **Exceptions**
      * **Critical Warnings** - classes derived from :class:`pyTooling.Warning.CriticalWarning`
      * **Warnings** - classes derived from :class:`pyTooling.Warning.Warning` or Python's :class:`Warning`
      * **Classes**

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         """Measuring of temperatures."""
         from pyTooling.Decorators import export

         __all__ = ["ABSOLUTE_ZERO"]

         ABSOLUTE_ZERO = -273.15
         """Lowest temperature in °C."""

         _CACHE = {}  # not listed: no description


         @export
         def toKelvin(temperature: float) -> float:
           """Convert a temperature from °C to K."""
           return temperature - ABSOLUTE_ZERO


         @export
         class Thermometer:
           """A device measuring a temperature."""

           def Measure(self) -> float:
             """Measure the temperature in °C."""


.. _PAGES/Python/Configuration:

Configuration
*************

``pyTooling_ClassReference_Template``
  |rarr| Optional, a :ref:`template of the project <PAGES/Python/Template>`, relative to :file:`conf.py`. Default: the
  template of pyTooling.Sphinx.
``pyTooling_ClassReference_Packages``
  |rarr| The packages, by their full name. An entry has these fields:

  ``directory``
    |rarr| The directory of the package, relative to :file:`conf.py`. The modules are found in this directory. For a
    package in a namespace, it's the directory of the package itself, e.g. ``../pyTooling/Sphinx``.
  ``pages``
    |rarr| Optional, the document name the pages are created below. Default: the name of the package.
  ``title``
    |rarr| Optional, the title of the package's page. Default: the name of the package.
  ``exclude``
    |rarr| Optional, a list of modules without a page. A name may have wildcards, e.g. ``"myPackage.Resources*"``. The
    modules of an excluded package are excluded, too.
  ``variables``, ``classes``, ``exceptions``
    |rarr| Optional, :ref:`how these members are described <PAGES/Python/Options>`.
  ``modules``
    |rarr| Optional, options for some modules. A key is a module's name, which may have wildcards. A value has the
    fields ``title``, ``variables``, ``classes`` and ``exceptions``. An option which isn't set is taken from the
    package. If several keys match, the later one wins.

.. code-block:: Python

   # conf.py
   pyTooling_ClassReference_Packages = {
     "myPackage": {
       "directory":  "../myPackage",
       "title":      "Python Class Reference",
       "exclude":    ["myPackage.Resources"],
       "classes":    {"private": True, "inheritance": True},
       "modules": {
         "myPackage.Nodes":  {"classes": {"inherited": True}},
         "myPackage.Data.*": {"variables": {"value": False}}
       }
     }
   }

A mistake in the configuration stops the build with a message naming the option.


.. _PAGES/Python/Options:

Options of the Members
**********************

``variables`` has one option:

``value``
  |rarr| Show the value of a variable. Default: ``True``.

``classes`` and ``exceptions`` have these options. The ones of ``exceptions`` are used for warnings, too. By default,
the public members are described, as autodoc does:

``members``
  |rarr| Describe the members of a class. Default: ``True``.
``undocumented``
  |rarr| Describe members without a doc-string, too. Default: ``False``.
``private``
  |rarr| Describe members starting with an underscore, too. Default: ``False``.
``special``
  |rarr| Describe methods like ``__len__``, too. Default: ``False``.
``inherited``
  |rarr| Describe the members of the base-classes, too. Default: ``False``.
``exclude``
  |rarr| A list of members, which aren't described. Default: ``__weakref__``, ``__init_subclass__`` and
  ``__class_getitem__``.
``skip``
  |rarr| A list of modules. A member defined in one of these modules isn't described, e.g. ``["builtins"]`` for the
  methods of :class:`str` or :class:`dict`. Default: empty.
``inheritance``
  |rarr| Draw an inheritance diagram with the directive :rst:dir:`inheritance-diagram`. Default: ``False``. Without
  ``pyTooling_ReplaceInheritanceDiagram = True``, the diagrams need Graphviz.


.. _PAGES/Python/Fields:

Fields of Type Hints
********************

The type hints of a method are shown in fields like *Parameters* and *Return type*. They are added by autodoc, or by the
extension :pypi:`sphinx-autodoc-typehints`. On the pages of the class reference, two kinds of these fields are left out:

* The parameters of a class without a description, if the class' method ``__init__`` is described: it lists the same
  parameters. Parameters described in the doc-string of the class stay.
* The return type ``None``. Any other return type stays, and the text of a field ``:returns:``, too.

No setting is needed for it. If ``__init__`` isn't described, e.g. without the option ``special``, the class lists its
parameters. Other pages of the documentation aren't changed.


.. _PAGES/Python/Template:

Template
********

A page is written by a `Jinja <https://jinja.palletsprojects.com/>`__ template. pyTooling.Sphinx ships a default
template. ``pyTooling_ClassReference_Template`` names another one. It either writes the whole page, or extends the
default template and replaces some of its blocks:

.. grid:: 2

   .. grid-item::
      :columns: 6

      The blocks are ``title``, ``description``, ``modules``, ``overview``, and one per kind of member: ``constants``,
      ``variables``, ``functions``, ``exceptions``, ``criticalWarnings``, ``warnings`` and ``classes``.
      ``{{ super() }}`` writes the block of the default template.

      In this example, a note is added below the doc-string of each module, and the lists of the public members are left
      out.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # conf.py
         pyTooling_ClassReference_Template = "_templates/Module.rst.jinja"

      .. code-block:: jinja

         {% extends "pyTooling.Sphinx/ClassReference.rst.jinja" %}

         {% block description %}
         {{ super() }}
         .. note:: Import it by ``import {{ name }}``.

         {% endblock %}

         {% block overview %}
         {% endblock %}

.. hint::

   Name the file ``*.rst.jinja``. Editors like PyCharm know this double extension, and highlight both languages.

An unknown variable in a template is an error. If a template changes, all pages are read again.


.. _PAGES/Python/Template/Variables:

Variables
=========

These variables are defined by pyTooling.Sphinx for its templates. They aren't variables of Sphinx or autodoc:

.. list-table::
   :header-rows: 1
   :widths: 25 30 45

   * - Variable
     - Type
     - Content
   * - ``name``
     - :class:`str`
     - Full name of the module.
   * - ``title``
     - :class:`str`
     - Title of the page.
   * - ``isImported``
     - :class:`bool`
     - ``False``, if the module can't be imported. Then it has no members.
   * - ``modules``
     - list of :class:`str`
     - Document names of a package's modules. |br|
       In a ``toctree``, a slash is written before each name.
   * - ``constants``, ``variables``
     - list of :class:`~pyTooling.Sphinx.ClassReference.MemberEntry`
     - ``Value`` is ``None``, if the value isn't shown.
   * - ``functions``
     - list of :class:`~pyTooling.Sphinx.ClassReference.MemberEntry`
     - ``Value`` is ``None``.
   * - ``exceptions``, ``criticalWarnings``, ``warnings``
     - list of :class:`~pyTooling.Sphinx.ClassReference.ClassEntry`
     - Classes described by the directive ``autoexception``.
   * - ``classes``
     - list of :class:`~pyTooling.Sphinx.ClassReference.ClassEntry`
     - Classes described by the directive ``autoclass``.

The entries of the lists have these properties. Their descriptions are linked:

.. class-diagram::
   :inherited:

   pyTooling.Sphinx.ClassReference.MemberEntry
   pyTooling.Sphinx.ClassReference.ClassEntry


.. _PAGES/Python/Template/Default:

Default Template
================

To change more than some blocks, copy this template:

.. dropdown:: ClassReference.rst.jinja

   .. literalinclude:: ../../pyTooling/Sphinx/Resources/ClassReference.rst.jinja
      :language: jinja


.. _PAGES/Python/Build:

Build
*****

* Sphinx reads the pages in **parallel** (option ``-j`` of :program:`sphinx-build`), if all extensions allow it.
* A build reads the page of a module again, if the file of the module changed, or the file of a base-class in the same
  package.
* A module that can't be imported gets a page with its name, and a warning is logged.
* A warning is logged, if Python imports a module from another directory than ``directory``, e.g. an installed copy.
* The warnings have the type ``pyTooling.class_reference`` for ``suppress_warnings``.


.. _PAGES/Python/Competitors:

Competing Solutions
*******************

These extensions create pages for the modules of a Python package, too. Programs creating a documentation without
Sphinx, like :pypi:`pdoc` and :pypi:`mkdocstrings`, aren't compared.

.. _PAGES/Python/Competitors/autoapi:

autoapi
=======

Source: :pypi:`autoapi` by Carlos Jenkins. The names and the layout of its pages are the model for the pages of
pyTooling.Sphinx. Version 2.0.1, compared in January 2027.

.. rubric:: Disadvantages

* It writes a file per page into the source directory, and writes all of them in every build.
* It doesn't allow Sphinx to read documents in parallel.
* A module that can't be imported has no page, and the message isn't a warning of Sphinx.
* It knows variables, functions, exceptions and classes only. Constants are listed as variables, and Python's warnings
  as exceptions. The warnings of pyTooling are listed as classes.
* Classes and exceptions share the same options. Describing them differently needs an own template.
* Its latest release is from 2020.

.. rubric:: Standoff

* It imports the modules, and describes the names in ``__api__`` or ``__all__``.
* Its pages are written by a Jinja template, which a project can replace.

.. rubric:: Advantages

* The pages are files. With setting ``override`` set to ``False``, an existing file is kept. So a page can be generated
  once, and then be edited by hand.
* Each module can have another template.
* A template reads the Python objects themselves and the tree of all modules, not prepared entries.
* Setting ``prune`` leaves out a module, if it and its submodules have no public members.
* It needs Sphinx only.


.. _PAGES/Python/Competitors/apidoc:

sphinx.ext.apidoc
=================

Source: :mod:`sphinx.ext.apidoc`, which is part of Sphinx. Sphinx 9.2, compared in January 2027.

.. rubric:: Disadvantages

* It writes a file per page into the source directory.
* All classes and exceptions share the same options.
* A page has no list of its members, and no inheritance diagrams.

.. rubric:: Standoff

* The names of the pages are the same.

.. rubric:: Advantages

* It's part of Sphinx, and needs no other Python package.


.. _PAGES/Python/Competitors/autosummary:

sphinx.ext.autosummary
======================

Source: :mod:`sphinx.ext.autosummary`, which is part of Sphinx. Sphinx 9.2, compared in January 2027.

.. rubric:: Disadvantages

* It writes a file per page into the source directory.
* It lists the names found in a module, and ignores ``__all__``, unless ``autosummary_ignore_module_all`` is ``False``.

.. rubric:: Standoff

* Its pages are written by Jinja templates, which a project can replace.

.. rubric:: Advantages

* It's part of Sphinx, and needs no other Python package.
* It can write a page per class or function, too.


.. _PAGES/Python/Competitors/sphinx-autoapi:

sphinx-autoapi
==============

Source: :pypi:`sphinx-autoapi` of :gh:`Read the Docs <readthedocs/sphinx-autoapi>`. Version 3.9.0, compared in January
2027.

.. rubric:: Disadvantages

* It writes a file per page into the source directory.
* It reads the list ``__all__`` from the source. If a module has this list, a name added to it by a decorator like
  :deco:`~pyTooling.Decorators.export` isn't described.

.. rubric:: Standoff

* Its pages are written by Jinja templates, which a project can replace.

.. rubric:: Advantages

* It parses the source instead of importing it: a package can be described without its dependencies.


.. _PAGES/Python/Competitors/sphinx-autodoc2:

sphinx-autodoc2
===============

Source: :pypi:`sphinx-autodoc2`. Version 0.5.0, compared in January 2027.

.. rubric:: Disadvantages

* It writes a file per page into the source directory.
* It reads the list ``__all__`` from the source, like sphinx-autoapi.

.. rubric:: Standoff

* An incremental build analyzes only what changed.

.. rubric:: Advantages

* It parses the source instead of importing it: a package can be described without its dependencies.
* It can write MyST Markdown, too.
