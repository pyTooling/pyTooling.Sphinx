.. _COMPETITORS:

Competing Solutions
###################

The roles and each directive have competitors solving a part of their task; none of them is one extension covering
all of them.

Outside Python, XML editors generate the documentation of an XML schema - e.g. `Oxygen XML Editor
<https://www.oxygenxml.com/doc/ug-editor/topics/documentation-XML-Schema.html>`__ writes HTML or PDF pages listing
every component, with diagrams - but outside the Sphinx build.

.. _COMPETITORS/Roles:

docutils Roles
**************

Source: the `role <https://docutils.sourceforge.io/docs/ref/rst/directives.html#custom-interpreted-text-roles>`__
and `raw <https://docutils.sourceforge.io/docs/ref/rst/directives.html#raw-data-pass-through>`__ directives of
docutils, compared to the roles.

.. rubric:: Disadvantages

* A role created by ``.. role::`` only sets a CSS class, so every project writes the stylesheet itself, and declares the
  role in every document or in ``rst_prolog``.
* A line break written with ``raw`` is written once per output format - ``html`` and ``latex``.

.. rubric:: Advantages

* No extension is needed.

.. _COMPETITORS/autodoc:

autodoc and AutoAPI
*******************

Source: :mod:`sphinx.ext.autodoc` and :mod:`sphinx.ext.autosummary` of Sphinx, and
:gh:`Sphinx AutoAPI <readthedocs/sphinx-autoapi>`, on PyPI as
`sphinx-autoapi <https://pypi.org/project/sphinx-autoapi/>`__, compared to ``condensed-class``.

.. rubric:: Disadvantages

* They document every member with its doc-string, or list members in a table, rather than showing a class' interface
  as one code block.
* :mod:`~sphinx.ext.autodoc` imports the module, so an annotation is rendered as it resolves, not as it is written.

.. rubric:: Standoff

* AutoAPI parses the source instead of importing it, as ``condensed-class`` does.

.. rubric:: Advantages

* Complete API documentation of modules, classes and functions, cross-referenced, not just one class' interface.

.. _COMPETITORS/ClassReference:

Pages of Python Modules
***********************

These extensions create pages for the modules of a Python package, compared to the :ref:`pages of Python modules
<PAGES/Python>`. Programs creating a documentation without Sphinx, like :pypi:`pdoc` and :pypi:`mkdocstrings`, aren't
compared.

* :mod:`sphinx.ext.apidoc` and :mod:`sphinx.ext.autosummary` of Sphinx
* :pypi:`autoapi` by Carlos Jenkins, whose page names and page layout are the model for the pages of pyTooling.Sphinx
* :pypi:`sphinx-autoapi` of :gh:`Read the Docs <readthedocs/sphinx-autoapi>`
* :pypi:`sphinx-autodoc2`

.. rubric:: Disadvantages

* They write a file per page into the source directory.
* Classes and exceptions share the same options. Describing them differently needs an own template.
* apidoc writes no list of the members, and no inheritance diagrams.
* autosummary lists the names found in a module, and ignores ``__all__``, unless ``autosummary_ignore_module_all`` is
  ``False``.
* autoapi doesn't allow Sphinx to read in parallel, and writes all files in every build. Its latest release is from
  2020.
* sphinx-autoapi and sphinx-autodoc2 read the list ``__all__`` from the source. If a module has this list, a name added
  to it by a decorator like :deco:`~pyTooling.Decorators.export` isn't described.

.. rubric:: Standoff

* autoapi, autosummary and sphinx-autoapi write their pages by Jinja templates, which a project can replace.

.. rubric:: Advantages

* sphinx-autoapi and sphinx-autodoc2 parse the source instead of importing it: a package can be described without its
  dependencies.
* autosummary can write a page per class or function, too.
* sphinx-autodoc2 writes MyST Markdown, too.

.. _COMPETITORS/ClassDiagrams:

Class Diagrams
**************

Source: :mod:`sphinx.ext.inheritance_diagram` of Sphinx, directive ``autoclasstree`` of :gh:`sphinxcontrib-mermaid
<mgaitan/sphinxcontrib-mermaid>`, ``pyreverse`` of :gh:`pylint <pylint-dev/pylint>`, :gh:`py2puml <lucsorel/py2puml>`,
and :gh:`erdantic <drivendataorg/erdantic>`, compared to ``class-diagram``,
``inheritance-diagram`` and ``class-tree``.

.. rubric:: Disadvantages

* :mod:`~sphinx.ext.inheritance_diagram` and ``autoclasstree`` draw names of classes and their inheritance only, without
  fields, properties and methods. Both import the module.
* pyreverse, py2puml and erdantic are programs, not directives. So a diagram is a file, which is created and included in
  separate steps, and can be outdated.
* py2puml draws attributes and relations, but no methods. erdantic draws data models, e.g. of dataclasses or pydantic.
* Each of them needs a further program or library: Graphviz, PlantUML, or Mermaid in the reader's browser.

.. rubric:: Standoff

* pyreverse parses the source instead of importing it, as ``class-diagram`` does.
* :mod:`~sphinx.ext.inheritance_diagram` and ``inheritance-diagram`` have the same options, and import the module.

.. rubric:: Advantages

* :mod:`~sphinx.ext.inheritance_diagram` passes attributes to Graphviz, so shapes and colors can be changed.
* pyreverse draws the inheritance of a whole package. ``inheritance-diagram`` draws the one of modules and classes.
* pyreverse draws the dependencies between the modules of a package, too.

.. _COMPETITORS/Trees:

Trees
*****

Source: :gh:`sphinx-treeview <Altearn/Sphinx-Tree-View>`, compared to ``tree``.

.. rubric:: Disadvantages

* The icon is a role in front of each entry. There is no icon per kind of entry.
* An entry has no description in a second column, and the icons have no legend.
* It has no directive, which reads a class hierarchy.

.. rubric:: Standoff

* Both write a tree as a list, and an entry with children can fold and unfold on a click.

.. rubric:: Advantages

* A marker at an entry states, whether this entry can fold, and whether it's folded at first.

.. _COMPETITORS/Icons:

Icons and Emoji
***************

Source: :gh:`sphinxemoji <sphinx-contrib/emojicodes>`, compared to ``unicode-table``.

.. rubric:: Disadvantages

* It has no table of icons with their Unicode names and code points.

.. rubric:: Advantages

* An emoji is written by its name as a substitution, e.g. ``|:package:|``, in any text.

.. _COMPETITORS/Abbreviations:

Abbreviations
*************

Source: the role :rst:role:`abbr` and the directive :rst:dir:`glossary` of Sphinx, and :gh:`sphinx-tippy
<sphinx-extensions2/sphinx-tippy>`, compared to ``abbreviations`` and its roles.

.. rubric:: Disadvantages

* The role :rst:role:`abbr` repeats the long form at each use, and there is no list of the abbreviations.
* A :rst:dir:`glossary` has no short and long forms, and no plurals. The text of a reference is the term, or written by
  hand.

.. rubric:: Advantages

* No extension is needed for the role and the glossary.
* sphinx-tippy shows a box for each kind of link, e.g. to a section, a class or an article of Wikipedia, not only for an
  abbreviation.

.. _COMPETITORS/Dependencies:

Dependency Lists
****************

Source: :gh:`sphinxcontrib-requirements-txt <sphinx-contrib/requirements-txt>`, on PyPI as
`sphinxcontrib-requirements-txt <https://pypi.org/project/sphinxcontrib-requirements-txt/>`__ (last release 2023),
and `pip-licenses <https://pypi.org/project/pip-licenses/>`__, compared to ``dependency-table``.

.. rubric:: Disadvantages

* sphinxcontrib-requirements-txt renders the lines of requirements files through a Jinja2 template. It asks no
  package index, so it shows neither licenses nor the dependencies of a dependency.
* pip-licenses is a command line tool, not a directive. It reports the packages **installed** in the environment it
  runs in, as a flat list, so its table is generated and committed, or included by another extension.

.. rubric:: Advantages

* pip-licenses writes many formats - among them a reST grid table - and can fail on licenses that aren't allowed.

.. _COMPETITORS/Schemas:

Schema Documentation
********************

Source: :gh:`sphinx-jsonschema <lnoor/sphinx-jsonschema>`, on PyPI as
`sphinx-jsonschema <https://pypi.org/project/sphinx-jsonschema/>`__, compared to ``jsonschema-graph``.

.. rubric:: Disadvantages

* sphinx-jsonschema renders a JSON schema as tables rather than as a graph, and no XML schema.

.. rubric:: Advantages

* sphinx-jsonschema shows every property with its description.

.. _COMPETITORS/Drawings:

Drawings
********

Source: the ``plot`` directive of :gh:`matplotlib <matplotlib/matplotlib>`, :mod:`sphinx.ext.graphviz` of Sphinx, and
`sphinxcontrib-tikz <https://pypi.org/project/sphinxcontrib-tikz/>`__, compared to ``pytooling:canvas``.

.. rubric:: Disadvantages

* HTML shows matplotlib's plot as PNG image, and its fonts and colors don't follow the page.
* Graphviz computes the places of the nodes. So it's for graphs, not for a drawing with given coordinates.
* sphinxcontrib-tikz runs LaTeX and a converter for each drawing, also for HTML.

.. rubric:: Standoff

* matplotlib's plot is Python code in the document or in a file, too.

.. rubric:: Advantages

* matplotlib draws charts with axes, scales and legends.
* TikZ has many libraries for special drawings.

.. _COMPETITORS/ZoomBox:

Zooming
*******

Source: :gh:`sphinxcontrib-images <sphinx-contrib/images>` and :gh:`sphinxcontrib-lightbox2
<jonasehrlich/sphinxcontrib-lightbox2>`, which use the library Lightbox2, and the zoom of
:gh:`sphinxcontrib-mermaid <mgaitan/sphinxcontrib-mermaid>`, compared to ``pytooling:zoom-box``.

.. rubric:: Disadvantages

* Lightbox2 shows an image larger in a layer above the page, but doesn't zoom into it. It's for images, not for tables.
* The zoom of sphinxcontrib-mermaid is for Mermaid's diagrams only.
* None of them has an overview, or keeps the header of a table in view.

.. rubric:: Advantages

* Lightbox2 groups images, so a reader steps from one to the next.

.. _COMPETITORS/Reports:

Reports
*******

Source: :gh:`sphinx-test-reports <useblocks/sphinx-needs>`, :mod:`sphinx.ext.coverage` of Sphinx, the HTML reports of
:gh:`coverage.py <coveragepy/coveragepy>` and :gh:`pytest-html <pytest-dev/pytest-html>`, and the programs
:gh:`interrogate <econchick/interrogate>` and :gh:`docstr_coverage <HunterMcGushion/docstr_coverage>`, compared to the
directives of domain ``report``.

.. rubric:: Disadvantages

* Directive ``test-results`` of sphinx-test-reports writes a table per testsuite with a row per testcase, but no
  hierarchy of testsuites with their sums. The extension needs sphinx-needs.
* :mod:`sphinx.ext.coverage` lists the undocumented objects in a file of its own builder, not on a page.
* The reports of coverage.py and pytest-html are websites or pages of their own, with another look, and can't be
  referred to by a role.
* interrogate and docstr_coverage write to the console or create a badge.
* None of them covers unit tests, code coverage and documentation coverage together.

.. rubric:: Advantages

* sphinx-test-reports links test results with requirements, as it's a part of sphinx-needs.
* coverage.py's report shows, which tests ran a line, if contexts are recorded.
* interrogate and docstr_coverage end with an error, if the coverage is too low, so a pipeline stops.

.. _COMPETITORS/Shields:

sphinx-toolbox Shields
**********************

Source: :gh:`sphinx-toolbox <sphinx-toolbox/sphinx-toolbox>`, on PyPI as
`sphinx-toolbox <https://pypi.org/project/sphinx-toolbox/>`__, its extension ``sphinx_toolbox.shields``, compared
to ``shields``.

.. rubric:: Disadvantages

* Every badge is a directive of its own - ``pypi-shield``, ``github-shield``, ``actions-shield`` and others - so the
  project's coordinates are repeated per badge, and the rows are laid out by hand.

.. rubric:: Advantages

* Badges of services ``shields`` doesn't know, e.g. Read the Docs, Coveralls, CodeFactor and pre-commit.
* It is one extension of a larger collection.

.. _COMPETITORS/CopyButtons:

sphinx-copybutton
*****************

Source: :gh:`sphinx-copybutton <executablebooks/sphinx-copybutton>`, on PyPI as
`sphinx-copybutton <https://pypi.org/project/sphinx-copybutton/>`__ (last release 2023), compared to the :ref:`copy
buttons of code blocks <STYLE/CopyButtons>` and role :ref:`:copy: <ROLE/Copy>`.

.. rubric:: Disadvantages

* It adds buttons to code blocks only. It has no role for a snippet in a text.
* The prompts and outputs of a session are copied, unless a project describes them in :file:`conf.py`.
* A button is only shown, while the mouse is above the block. It stays invisible, when it gets the keyboard focus.

.. rubric:: Standoff

* Both copy the code without line numbers and without the last line break.
* Both work on a page without HTTPS.

.. rubric:: Advantages

* The labels are translated into six further languages.
* The prompts are configurable, e.g. as a regular expression. So a session is recognized in a block of any language, not
  only in ``console`` and ``pycon``.
* A CSS selector chooses the blocks, which get a button.
