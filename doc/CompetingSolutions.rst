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
