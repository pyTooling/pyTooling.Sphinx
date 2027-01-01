.. raw:: latex

   \part{Introduction}

.. shields::
   :github:                pyTooling/pyTooling.Sphinx
   :pypi:                  pyTooling.Sphinx
   :codacy:                d80355705a634d59835eeb01e8536cce
   :source-license:        github:LICENSE.md
   :documentation-license: CC-BY-4.0 github:doc/Doc-License.rst
   :github-action:         Pipeline.yml@main
   :documentation:         github-pages

   github, src-license, ghp-doc, doc-license
   pypi-tag, pypi-status, pypi-python
   github-action, lib-status, codacy-quality, codacy-coverage, codecov-coverage

--------------------------------------------------------------------------------

The pyTooling.Sphinx Documentation
##################################

**pyTooling.Sphinx** adds roles and directives to `Sphinx <https://www.sphinx-doc.org/>`__: styled inline text and
line breaks working in HTML and LaTeX, condensed class interfaces, dependency tables generated from requirements files
and the package index, badges, schema graphs, trees, tables of icons, lists of abbreviations, and unit test and coverage
reports.

Other packages build on it: :gh:`pyTooling.GitHub <pyTooling/pyTooling.GitHub>` contributes the
domain ``ghactions`` for GitHub Actions workflows, enabled as the extension ``pyTooling.GitHub.Sphinx``.

.. attention::

   pyTooling.Sphinx requires **Python 3.12 or newer**, because it requires Sphinx 9.1 and Sphinx 9.1 does.

The extension is enabled in :file:`conf.py`:

.. code-block:: Python

   # doc/conf.py
   extensions = [
     ...,
     "pyTooling.Sphinx",
   ]

It links its stylesheet into every HTML page, appends its substitutions to ``rst_prolog``, and sets up
:mod:`sphinx.ext.graphviz` for schema graphs written in the DOT language.

Appended to ``rst_prolog``, after the project's own prolog:

``.. include:: <isonum.txt>``, ``.. include:: <mmlalias.txt>``
  |rarr| docutils' substitution files with pre-defined aliases and graphical characters (``|rarr|``, ``|copy|``,
  ...). ``<file>`` denotes docutils' include directory, :file:`<Python>/Lib/site-packages/docutils/parsers/rst/include`,
  which holds further substitution files a project can include itself.
``|degree|``
  |rarr| a degree sign.
``|br|``, ``|hr|``
  |rarr| a line break and a horizontal rule in HTML and LaTeX - see :ref:`the break roles <ROLE/Breaks>`.

A substitution or substitution file the project's prolog defines already is not appended a second time, so the
project's definition stays and docutils reports no duplicate definition.

For LaTeX, it sets two configuration values, unless :file:`conf.py` sets them:

``latex_table_style``
  |rarr| ``["booktabs"]``. Sphinx' default adds ``colorrows``, which stops a PDF build with MiKTeX in the first table
  (*TeX capacity exceeded*).
``latex_elements["maxlistdepth"]``
  |rarr| ``"10"``. LaTeX nests lists at most 4 levels deep, and a :rst:dir:`tree` is a nested list.

The domain ``report`` - unit test, code coverage and documentation coverage reports as tables - reads the reports with
:gh:`pyEDAA.Reports <edaa-org/pyEDAA.Reports>`, an optional dependency. A project using a report installs it with the
extra ``reports``:

.. code-block:: bash

   pip install pyTooling.Sphinx[reports]


.. _FEATURES:

Roles and Directives
********************

.. rubric:: Roles

:ref:`Style roles <ROLE/Style>`
  |rarr| ``:red:``, ``:underline:``, ``:deletion:`` and more: CSS classes on inline text, with the stylesheet giving
  them their meaning.
:ref:`Inline Python code <ROLE/PythonCode>`
  |rarr| ``:pycode:``, syntax-highlighted inline code.
:ref:`Line break and horizontal rule <ROLE/Breaks>`
  |rarr| ``|br|`` and ``|hr|``, in HTML and LaTeX.

.. rubric:: Directives

:ref:`condensed-class <DIR/CondensedClass>`
  |rarr| A class' public interface as one code block, parsed from its source. Deprecated by ``class-diagram``.
:ref:`class-diagram <DIR/ClassDiagram>`
  |rarr| Classes as boxes like in UML, and the references between them, parsed from their source.
:ref:`inheritance-diagram <DIR/InheritanceDiagram>`
  |rarr| Classes with their base-classes as linked boxes. On request, it replaces the directive of Sphinx, which needs
  Graphviz.
:ref:`dependency-table <DIR/DependencyTable>`
  |rarr| A project's dependencies with versions and licenses, from its requirements files and the package index.
:ref:`jsonschema-graph <DIR/JSONSchemaGraph>`
  |rarr| The types of a JSON schema as boxes listing their properties, connected by edges.
:ref:`xmlschema-graph <DIR/XMLSchemaGraph>`
  |rarr| The types of an XML schema as boxes listing their attributes and elements, connected by edges.
:ref:`shields <DIR/Shields>`
  |rarr| A project's badges from shields.io, in rows.
:ref:`tree <DIR/Tree>`
  |rarr| A hierarchy, written as an indented list, drawn as a tree with foldable nodes.
:ref:`class-tree <DIR/ClassTree>`
  |rarr| A part of a class hierarchy - the path to a class and the classes derived from it -, read from the classes and
  drawn as a tree.
:ref:`unicode-table <DIR/UnicodeTable>`
  |rarr| Icons with their Unicode names and code points, computed from the icons; in HTML, a button copies an icon or
  its code points. :ref:`DIR/Tree/CommonIcons` lists icons commonly used in a tree.
:ref:`abbreviations <DIR/Abbreviations>`
  |rarr| A list of abbreviations, referred to by ``:acs:``, ``:acl:``, ``:acf:`` and their plurals; in HTML, a
  short form explains itself on hover.

.. rubric:: Directives of domain ``report`` (extra ``reports``)

:ref:`report:unittest-summary <DIR/UnittestSummary>`
  |rarr| A unit test report in JUnit XML or pyTooling's XML format, per testsuite and testcase; optionally with a
  :ref:`page per testsuite and testcase <DIR/UnittestSummary/Pages>`, referred to by the roles
  :ref:`:ts: and :tc: <DIR/UnittestSummary/Roles>`.
:ref:`report:code-coverage <DIR/CodeCoverage>`
  |rarr| A code coverage report in Cobertura XML or coverage.py's JSON format, per directory and source file, and a
  legend of its coverage levels; optionally with a :ref:`page per directory and source file <DIR/CodeCoverage/Pages>`
  showing a file's highlighted source, each line marked by its coverage, referred to by the role
  :ref:`:cov: <DIR/CodeCoverage/Role>`.
:ref:`report:doc-coverage <DIR/DocCoverage>`
  |rarr| A package's documentation coverage, per package and module, and a legend of its coverage levels.

.. rubric:: Directives of domain ``pytooling``

:ref:`pytooling:canvas <DIR/Canvas>`
  |rarr| A drawing built by Python code with pyTooling's 2D drawing model: an SVG image in HTML, a TikZ picture in
  LaTeX.
:ref:`pytooling:zoom-box <DIR/ZoomBox>`
  |rarr| A box around any content, e.g. a large drawing or table, which a reader of the HTML page zooms and moves.

.. rubric:: Pages

:ref:`Python class reference documentation <PAGES/Python>`
  |rarr| A page per module of a Python package, describing its public variables, functions, exceptions and classes.

.. rubric:: Links

:ref:`External link icons <LINK/External>`
  |rarr| In HTML, an icon behind each external link, chosen by its target: e.g. GitHub's mark, Python's logo, an
  envelope for an e-mail address.

.. rubric:: Style

:ref:`Read the Docs style <STYLE/ReadTheDocs>`
  |rarr| The common look of pyTooling's documentations for the theme ``sphinx_rtd_theme``.


.. _CONSUMERS:

Consumers
*********

This layer is used by:

* :gh:`pyTooling.GitHub <pyTooling/pyTooling.GitHub>` - its Sphinx domain ``ghactions`` builds on this
  extension, and its documentation uses it.
* 🚧 :gh:`pyTooling <pyTooling/pyTooling>` - its documentation, which still uses pyTooling's own copy
  of this extension.


.. _CONTRIBUTORS:

Contributors
************

* :gh:`Patrick Lehmann <Paebbels>` (Maintainer)
* :gh:`and more... <pyTooling/pyTooling.Sphinx/graphs/contributors>`


.. _LICENSE:

License
*******

.. only:: html

   This Python package (source code) is licensed under `Apache License 2.0 <License.html>`__. |br|
   The accompanying documentation is licensed under
   `Creative Commons - Attribution 4.0 (CC-BY 4.0) <Doc-License.html>`__.

.. only:: latex

   This Python package (source code) is licensed under **Apache License 2.0**. |br|
   The accompanying documentation is licensed under **Creative Commons - Attribution 4.0 (CC-BY 4.0)**.


.. toctree::
   :hidden:

   Subnamespace of pyTooling ➚ <https://pyTooling.github.io/pyTooling/>

.. toctree::
   :caption: Introduction
   :hidden:

   News
   Installation
   Dependency
   CompetingSolutions

.. raw:: latex

   \part{Main Documentation}

.. toctree::
   :caption: Roles
   :hidden:

   Roles/Style
   Roles/PythonCode
   Roles/Copy
   Roles/Breaks
   Roles/DOI

.. toctree::
   :caption: Directives
   :hidden:

   Directives/CondensedClass
   Directives/ClassDiagram
   Directives/InheritanceDiagram
   Directives/DependencyTable
   Directives/JSONSchemaGraph
   Directives/XMLSchemaGraph
   Directives/Shields
   Directives/Tree
   Directives/ClassTree
   Directives/UnicodeTable
   Directives/Abbreviations
   Directives/Canvas
   Directives/ZoomBox

.. toctree::
   :caption: Reports
   :hidden:

   Directives/UnittestSummary
   Directives/CodeCoverage
   Directives/DocCoverage

.. toctree::
   :caption: Pages
   :hidden:

   Pages/Python

.. toctree::
   :caption: Links and Style
   :hidden:

   Links/External
   Style/ReadTheDocs
   Style/SaveButtons
   Style/CopyButtons

.. raw:: latex

   \part{References and Reports}

.. toctree::
   :caption: References and Reports
   :hidden:

   Python Class Reference <pyTooling.Sphinx/pyTooling.Sphinx>
   unittests/index
   coverage/index
   Doc. Coverage Report <doccoverage/index>
   Static Type Check Report ➚ <typing/index>

.. raw:: latex

   \part{Appendix}

.. toctree::
   :caption: Appendix
   :hidden:

   License
   Doc-License
   Glossary
   genindex
   Python Module Index <modindex>
