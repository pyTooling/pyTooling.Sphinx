.. _PAGES/Python:

Pages of Python Modules
#######################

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
         pyTooling_ReplaceInheritanceDiagram = True

         pyTooling_APIPages_Packages = {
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

A page describes the names in the module's list ``__all__``. The decorator :deco:`~pyTooling.Decorators.export` adds a
class or function to this list. If a module has a list ``__api__``, that list is used instead.

A module without these lists has a page with its doc-string.


.. _PAGES/Python/Configuration:

Configuration
*************

``pyTooling_APIPages_Packages``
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
   pyTooling_APIPages_Packages = {
     "myPackage": {
       "directory":  "../myPackage",
       "title":      "Python Class Reference",
       "exclude":    ["myPackage.Resources"],
       "classes":    {"private": False},
       "modules": {
         "myPackage.Nodes":  {"classes": {"inherited": False}},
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

``classes`` and ``exceptions`` have these options:

``members``
  |rarr| Describe the members of a class. Default: ``True`` for classes, ``False`` for exceptions.
``undocumented``
  |rarr| Describe members without a doc-string, too. Default: ``False``.
``private``
  |rarr| Describe members starting with an underscore, too. Default: ``True``.
``special``
  |rarr| Describe methods like ``__len__``, too. Default: ``True``.
``inherited``
  |rarr| Describe the members of the base-classes, too. Default: ``True``.
``exclude``
  |rarr| A list of members, which aren't described. Default: ``__weakref__``, ``__init_subclass__`` and
  ``__class_getitem__``.
``skip``
  |rarr| A list of modules. A member defined in one of these modules isn't described, e.g. ``["builtins"]`` for the
  methods of :class:`str` or :class:`dict`. Default: empty.
``inheritance``
  |rarr| Draw an inheritance diagram with the directive :rst:dir:`inheritance-diagram`. Default: ``True``.


.. _PAGES/Python/Build:

Build
*****

* Sphinx reads the pages in **parallel** (option ``-j`` of :program:`sphinx-build`), if all extensions allow it.
* A build reads the page of a module again, if the file of the module changed, or the file of a base-class in the same
  package.
* A module that can't be imported gets a page with its name, and a warning is logged.
* A warning is logged, if Python imports a module from another directory than ``directory``, e.g. an installed copy.
* The warnings have the type ``pyTooling.api_pages`` for ``suppress_warnings``.
