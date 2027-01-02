.. _NEWS:

News
####

See :gh:`pyTooling.Sphinx Release Pages <pyTooling/pyTooling.Sphinx/releases>` for detail release
notes on every release.


Version 1.x (2026)
******************

.. topic:: :gh:`v1.7.1 - unreleased <pyTooling/pyTooling.Sphinx/releases/v1.7.1>`

   .. rubric:: Bug Fixes

   * If Sphinx reads documents in parallel (``sphinx-build -j``), the report of all :rst:dir:`dependency-table` was
     missing at the end of the build: the time spent on the package index, and the warning listing the packages with an
     unknown license.
   * In a :rst:dir:`dependency-table`, a package was linked to the package index instead of its documentation or
     repository, if the selected release isn't the newest one.

   .. rubric:: Documentation

   * The page of :ref:`dependency-table <DIR/DependencyTable>` explains the steps from the requirements to the rows of
     the table, with a drawing (:ref:`DIR/DependencyTable/Process`).

.. topic:: :gh:`v1.7.0 - 02.01.2027 <pyTooling/pyTooling.Sphinx/releases/v1.7.0>`

   .. rubric:: New Features

   * The button saving a drawing also copies it as PNG image into the clipboard, to paste it e.g. into a chat or an
     email (:ref:`STYLE/SaveButtons`).
   * Directive :rst:dir:`inheritance-diagram` draws classes with their base-classes as linked boxes, without Graphviz
     (:ref:`DIR/InheritanceDiagram`). ``pyTooling_ReplaceInheritanceDiagram = True`` in :file:`conf.py` switches it on:
     it replaces the directive of :mod:`sphinx.ext.inheritance_diagram`, so pages and templates don't change.
     ``pyTooling_InheritanceDiagram`` sets the options' defaults.
   * An area of a :class:`~pyTooling.Sphinx.Node.Drawing` can be a link in HTML. An extension passes
     :class:`~pyTooling.Sphinx.Node.DrawingLink` nodes to :meth:`Drawing.FromCanvas()
     <pyTooling.Sphinx.Node.Drawing.FromCanvas>`.
   * In the boxes of :rst:dir:`class-diagram`, the class, its members, base classes and types are links to their
     descriptions, also in other documentations. Option ``:links: no`` leaves them out (:ref:`DIR/ClassDiagram/Links`).
   * Groups of an inline SVG image stay in view in a zoom box, e.g. the axis and the labels of a chart. The drawing
     marks them by CSS classes like ``pytooling-sticky-top``. Such a drawing moves up to its edges, like a table
     (:ref:`DIR/ZoomBox/StickyGroups`).
   * A page per Python module, describing its public variables, functions, exceptions and classes.
     ``pyTooling_ClassReference_Packages`` in :file:`conf.py` names the packages and sets options for a package, for
     some of its modules, and per kind of member (:ref:`PAGES/Python`). ``pyTooling_ClassReference_Template`` replaces
     the template writing the pages.
   * Class :class:`~pyTooling.Sphinx.Pages.SourcePages`: generated pages, which Sphinx reads like documents - in
     parallel, and only if the described source file changed.

   .. rubric:: Changes

   * In the tables of :rst:dir:`report:code-coverage` and ``report:doc-coverage``, the title of a column has a tooltip
     with its description. The button explaining the table is a pale icon at the right edge of the header, and its box
     doesn't hide the titles anymore.
   * The button saving a drawing is on the drawing, in its upper right corner, and only shown, while the mouse is above
     the drawing. Before, it was beside the drawing. There it still is, if it would hide a text.
   * In a zoom box without a table, the buttons and the help say *Fit the width* and *Fit the height* instead of *Fit
     all columns* and *Fit all rows*.
   * With ``pyTooling_ExternalLink_Icons = "all"``, the links of a Python class reference to other documentations get no
     icon (:ref:`LINK/External`).

   .. rubric:: Bug Fixes

   * In a Python class reference, type variables of other packages had the icon of an external link, if extension
     ``sphinx_autodoc_typehints`` is used.
   * In a zoom box with ``:movement: limited``, the button saving a drawing was outside of the box, if the drawing is
     wider than the box.
   * A directive reporting an error, e.g. a missing report file, stopped the build, if Sphinx reads documents in
     parallel.
   * A documentation with pages of a report was built very slowly or stopped, if Sphinx reads documents in parallel:
     the environment was copied for each written page.
   * An option without a value stopped the build, e.g. ``:class:`` of :rst:dir:`abbreviations`. It's reported as an
     error on the page; ``:ordered:`` and ``:simplified-versions:`` without a value mean ``yes``.
   * :rst:dir:`class-tree` stopped the build, if a class of the tree is a meta-class.
   * ``report:doc-coverage`` and its legend stopped the build, if ``:reportid:`` names no configured package.
   * ``fail_below`` of a coverage report accepted values up to 10000. Values above 100 are reported.
   * In :rst:dir:`jsonschema-graph`, a property, which can also be ``null``, showed ``object`` instead of ``map`` or
     ``oneOf``, and ``array`` instead of ``tuple``.
   * A zoom box, which a directive adds by itself, e.g. :rst:dir:`class-diagram`, was shown in a narrow window, and
     stayed after the window got wider again (:ref:`DIR/ZoomBox/Automatic`).
   * In a zoom box, the buttons hid the right end of a flat and wide drawing. It starts below the buttons now.
   * In a Python class reference, an exception in the ``:raises:`` field of a method inherited from another package
     wasn't a link.
   * In the table of a report without pages, quotes, dashes and dots in the name of a testcase, file or module were
     replaced by typographic ones: ``test_option[--verbose]`` was shown with one long dash.
   * In the text builder, the cells of the report tables were written letter by letter: ``F i l e`` in several lines.
   * The copy button of a session left out the second line of a command, whose first line ends with a backslash
     (:ref:`STYLE/CopyButtons`).
   * The mark on the scale of :rst:dir:`report:code-coverage` was neither the line coverage nor the branch coverage of
     the table, but computed from lines and branches together. The mark, the colors of the rows, and the coverage on the
     pages are now the lower one of both (:ref:`DIR/CodeCoverage/Scale`).

.. topic:: :gh:`v1.6.1 - 31.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.6.1>`

   .. rubric:: Bug Fixes

   * The button saving a drawing was above the drawing instead of beside the other buttons of the zoom box, if the
     drawing is narrower than the page, e.g. a high diagram of :rst:dir:`xmlschema-graph`.

.. topic:: :gh:`v1.6.0 - 31.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.6.0>`

   .. rubric:: New Features

   * Directive :rst:dir:`class-diagram` draws a class as a box like in UML: base classes, fields, class variables,
     properties and methods. Options select the members shown, and ``pyTooling_ClassDiagram`` in :file:`conf.py` sets
     their defaults (:ref:`DIR/ClassDiagram`).
   * Option ``:inherited:`` of :rst:dir:`class-diagram` adds the members of the base classes, with a compartment per
     class (:ref:`DIR/ClassDiagram/Inherited`).
   * :rst:dir:`class-diagram` draws several classes, with an edge from a field or property to the class it refers to.
     The content names the classes. Option ``:depth:`` adds the classes these refer to, and ``:exclude:`` names classes
     not to add (:ref:`DIR/ClassDiagram/Several`).
   * Button ``?`` of a zoom box lists what the mouse, the keyboard and a touch screen do (:ref:`DIR/ZoomBox/Usage`).
   * A button saves a drawing as SVG or PNG image, e.g. a diagram of :rst:dir:`class-diagram` or
     :rst:dir:`xmlschema-graph` (:ref:`STYLE/SaveButtons`). ``pyTooling_SaveButtons = False`` in :file:`conf.py` or
     option ``:no-save-button:`` leaves it out.
   * Role ``:copy:`` writes a snippet with a button, which copies it into the clipboard (:ref:`ROLE/Copy`).
   * Each code block has a copy button, so extension ``sphinx_copybutton`` isn't needed anymore
     (:ref:`STYLE/CopyButtons`). ``pyTooling_CopyButtons = False`` in :file:`conf.py` leaves the buttons out.
   * The tables of :rst:dir:`report:code-coverage` and :rst:dir:`report:doc-coverage` have a scale of the coverage
     levels below them, with marks for the coverage and the limit ``fail_below``, and a button explaining the columns.
     So a legend beside the table isn't needed anymore. Option ``:legend:`` places the scale or leaves it out
     (:ref:`DIR/CodeCoverage/Scale`).

   .. rubric:: Changes

   * The zoom box of a diagram is as high as the diagram in the width of the page. It was at most 480 pixels high. The
     buttons and the overview stay in the window, while the page scrolls through a high box. Option ``:height:`` sets
     another height.
   * The summary tables of :rst:dir:`report:unittest-summary`, :rst:dir:`report:code-coverage` and
     :rst:dir:`report:doc-coverage` have a zoom box only, if they are wider than the page. The box is as high as the
     table. With and without a box, header, sum and the legend below the table stay in the window, while the page
     scrolls.
   * The button for full size is in the upper right corner of a zoom box, the scale beside the buttons.
   * Options with a boolean value accept ``on`` and ``off``, too, e.g. ``:ordered:`` of :rst:dir:`abbreviations`.
   * Directive :rst:dir:`condensed-class` is deprecated: :rst:dir:`class-diagram` replaces it. It will be removed in
     v2.0.0.

   .. rubric:: Bug Fixes

   * A row of :rst:dir:`shields`, which is wider than the page, is continued in the next line in LaTeX, too. Its last
     badges were cut off.
   * Sphinx' search finds the names in the diagrams of :rst:dir:`xmlschema-graph` and :rst:dir:`jsonschema-graph`.
   * A source file of more than about 1000 lines in a coverage report doesn't stop LaTeX anymore: its listing is
     divided into blocks, which share a frame.

.. topic:: :gh:`v1.5.0 - 30.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.5.0>`

   .. rubric:: New Features

   * The summary tables of :rst:dir:`report:unittest-summary`, :rst:dir:`report:code-coverage` and
     :rst:dir:`report:doc-coverage` are in a zoom box, if they are larger than the page: header, names and sum stay in
     view (:ref:`DIR/ZoomBox/Automatic`). Options ``:height:`` and ``:no-zoom-box:`` change it.
   * So is a diagram of :rst:dir:`xmlschema-graph` and :rst:dir:`jsonschema-graph`, with the same options: it doesn't
     need a :rst:dir:`pytooling:zoom-box` around it.

   .. rubric:: Changes

   * An enumeration in a diagram of :rst:dir:`xmlschema-graph` or :rst:dir:`jsonschema-graph` is light blue, a simple
     type is green (:ref:`DIR/XMLSchemaGraph/Box`). Both were green.
   * :rst:dir:`jsonschema-graph` draws an object, which has exactly one of its properties, as kind ``oneOf`` with a
     color of its own (:ref:`DIR/JSONSchemaGraph/Box`). It listed the properties twice: as optional ones, and as
     alternatives.
   * :rst:dir:`jsonschema-graph` draws ``allOf`` with a single reference as base type: row ``extends`` and a hollow
     arrowhead, like :rst:dir:`xmlschema-graph`. Properties repeated from the base type are left out.
   * :rst:dir:`jsonschema-graph` draws ``prefixItems`` as kind ``tuple``, not ``array``. A row states, if further items
     are allowed.
   * :rst:dir:`jsonschema-graph` writes an object, whose properties have any name and one type, as ``map of`` this type.
     A definition of such an object is a box of the kind ``map``.

   .. rubric:: Documentation

   * The examples of :rst:dir:`pytooling:zoom-box` are larger than a screen, so there is something to zoom and move.

.. topic:: :gh:`v1.4.0 - 30.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.4.0>`

   .. rubric:: New Features

   * Option ``:file:`` of :ref:`pytooling:canvas <DIR/Canvas>` names a Python file, whose code runs before the
     content, e.g. an example module shown beside its drawing. The document depends on the file: an incremental build
     draws a changed file's drawing again. A mistake in the file's code is reported at the file's line
     (:ref:`Code from a File <DIR/Canvas/File>`). ``:show-code:`` shows the file's code, too.

   * Option ``:format:`` of :ref:`pytooling:canvas <DIR/Canvas>` draws a PNG image. LaTeX puts a wide drawing on a
     landscape page; options ``:landscape:`` and ``:no-landscape:`` decide it.

   * Module :mod:`pyTooling.Sphinx.Drawing` holds the options shared by the directives with a drawing, also of
     other extensions: ``DrawingFormat`` for ``:format:``, ``DiagramDirection`` for ``:direction:``, and
     ``LegendPosition`` for ``:legend:`` with the four corners as new positions.
   * New node :class:`~pyTooling.Sphinx.Node.Drawing` for a finished drawing of :mod:`pyTooling.Cartesian2D`, e.g. a
     laid out graph, which a directive of another extension returns: inline SVG or PNG in HTML, TikZ or PNG in LaTeX -
     a wide drawing on a landscape page -, and a text in other formats. The other extension loads
     ``pyTooling.Sphinx`` by ``sphinx.setup_extension("pyTooling.Sphinx")``. The PNG image of an unchanged drawing is
     kept beside Sphinx' stored documents, and isn't rendered again.

   * Directive :ref:`pytooling:zoom-box <DIR/ZoomBox>` puts any content into a box, which a reader of the HTML page
     zooms and moves, e.g. a large drawing or table: with buttons, mouse, keyboard or touch screen, in full size, and
     with an overview. The header rows of a table are sticky; its last rows, and columns at the left and
     the right can be sticky. A reader switches them off and on.

   * Module :mod:`pyTooling.Sphinx.SchemaModel` holds the types of a schema, independent of the schema language:
     attributes, elements, sequences, choices, enumerations, restrictions and base types.
   * :ref:`xmlschema-graph <DIR/XMLSchemaGraph>` got options: ``:start:``, ``:depth:`` and ``:exclude:`` draw a part of
     a large schema, ``:simple-types:`` states which simple types have a box, ``:documentation:`` writes the
     documentation of the types, and ``:direction:``, ``:format:`` and ``:alt:`` are those of other drawings.
   * New directive :ref:`jsonschema-graph <DIR/JSONSchemaGraph>` draws the types of a JSON schema: its definitions,
     objects and enumerations. It has the options of :ref:`xmlschema-graph <DIR/XMLSchemaGraph>`.
   * :class:`~pyTooling.Sphinx.SchemaGraph.SchemaDiagram` is the base-class of a directive drawing another schema
     language: it reads a schema into the model of :mod:`pyTooling.Sphinx.SchemaModel`.

   * Configuration value ``pyTooling_ReadTheDocsStyle`` gives a documentation with the theme ``sphinx_rtd_theme`` the
     common look of pyTooling's documentations (:ref:`STYLE/ReadTheDocs`). A project doesn't need a copy of the
     stylesheet anymore.

   .. rubric:: Changes

   * pyTooling 10.11 is required.
   * :ref:`pytooling:canvas <DIR/Canvas>` draws an inline SVG image in HTML, whose lines have the text color of the
     page, and a TikZ picture in LaTeX. LaTeX doesn't need the extra ``canvas`` any more, and the code runs only once.
     ``CanvasDrawing``, the directive's former node, is replaced by :class:`~pyTooling.Sphinx.Node.Drawing`.
   * :ref:`xmlschema-graph <DIR/XMLSchemaGraph>` draws a type as a box with a row per attribute and element, whose edge
     starts at the row, instead of a Graphviz record. The box shows sequences, choices, groups, default values and base
     types, too, and the identity constraints and the substitution group of an element. Graphviz isn't needed anymore,
     and the drawing takes the text color of a dark page.
   * ``Shields.ShieldFormat`` is the former name of ``DrawingFormat``, and ``LegendPosition`` moved from ``Tree`` to
     ``Drawing``; both old names can still be imported.

   .. rubric:: Bug Fixes

   * :ref:`xmlschema-graph <DIR/XMLSchemaGraph>` failed for a schema having a complex type with simple content, a
     wildcard attribute, or an enumeration of numbers, and drew every anonymous type as the same node ``(anonymous)``.

.. topic:: :gh:`v1.3.0 - 17.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.3.0>`

   .. rubric:: New Features

   * The justifications and findings of a :ref:`dependency-table <DIR/DependencyTable>` are Markdown, of a subset:
     paragraphs, bullet and ordered lists, block quotes, inline code, emphasis, strong emphasis, links and hard line
     breaks. Any other construct is reported by a warning ``pyTooling.unsupported_markdown`` naming the package, and
     kept as plain text; a text without Markdown is one paragraph as before
     (:ref:`Note Texts <DIR/DependencyTable/notes>`).

   .. rubric:: Changes

   * The License column of :rst:dir:`dependency-table` shows one line per license a release is under together with
     the others - per operand of ``AND`` -, and a choice (``OR``) or an exception (``WITH``) on its line:
     ``MIT AND (Apache-2.0 OR BSD-2-Clause)`` is ``MIT License`` and ``Apache License 2.0 or BSD 2-Clause Simplified
     License``. Before, the licenses were one comma-separated list, which dropped the choice and repeated a license
     named by two operands. The Dependencies column names them the same way, separated by commas.
   * A dependency table's note box (✎, ⚠) looks like an admonition: a title bar with the sign and the label, then the
     text in paragraphs. A justification takes sphinx_design's *info* colours, a finding its *warning* colours; without
     sphinx_design, the Read the Docs theme's ``note`` and ``warning`` colours apply. The colors are CSS custom
     properties. LaTeX, text, manual pages and Texinfo write the note's
     paragraphs and bullet lists into its footnote.
   * markdown-it-py is a mandatory dependency, as the notes of a dependency table are Markdown; the extra
     :ref:`markdown <DEP/markdown>` installs mdit-py-plugins only.
   * pyTooling v10.7 is required: its license identifiers parse the shared license overrides of networkx and igraph,
     and it reads year-letter releases like pytz' ``2004b`` as versions.

   .. rubric:: Bug Fixes

   * The box of an abbreviation or of a dependency table's note (✎, ⚠) inside a table was clipped by the table's scroll
     container, which the Read the Docs theme wraps around every table: a scrollbar appeared instead of the box. The
     box is now positioned relative to the viewport.

   .. rubric:: Documentation

   * The dependency tables read only the license overrides shared by every repository
     (:gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`): they state every package
     :file:`doc/Dependency.PackageOverrides.yaml` named, so the file is removed.
   * :ref:`DEP` opens with a hint where the licenses come from and what the pencil (✎) and the warning sign (⚠)
     show.

.. topic:: :gh:`v1.2.0 - 14.12.2026 <pyTooling/pyTooling.Sphinx/releases/v1.2.0>`

   .. rubric:: New Features

   * Directive :rst:dir:`class-tree` draws a part of a class hierarchy as a tree: the path from a root class down to a
     class and the classes derived from it, read from the classes themselves; options choose where the path starts, the
     depth, the modules searched, excluded classes, further roots and the mixin-classes as descriptions.
   * Role ``:doi:`` links a Digital Object Identifier to ``https://doi.org/``, with ``doi:`` and the identifier or an
     explicit title as link text; an identifier not of a DOI's form is reported as a warning.
   * Directive :ref:`shields <DIR/Shields>` chooses the badges' image format with ``:format:``: ``auto`` (default) is
     SVG for HTML and PNG for LaTeX as before; ``raster``, ``vector``, ``png`` and ``svg`` give every builder the same
     image, other builders too. A badge names its :class:`~pyTooling.Sphinx.Shields.BadgeSource`, which declares the
     formats it serves; a LaTeX build of SVG badges warns, if no converter program is found on ``PATH``.
   * :ref:`dependency-table <DIR/DependencyTable>` uses the license overrides shared by every repository, fetched once
     per build from pyTooling, or the copy shipped with pyTooling if the fetch fails, reported as a warning.
     ``pyTooling_Dependency_PackageOverrides`` names a file of the project's own, read after the shared overrides, or
     a list of sources in order, ``"pyTooling"`` naming the shared overrides; a later source wins per package key
     (:ref:`License Overrides <DIR/DependencyTable/overrides>`).
   * A license's finding - a caveat stated beside its override - is shown as a warning sign after the license; HTML
     opens a box with the finding on hover or keyboard focus, LaTeX and text print it as a footnote.
   * A license or repository link stated by a license override is marked with a pencil (U+270E) showing the override's
     justification, like a finding: a box in HTML, a footnote in LaTeX and text; a license's justification and finding
     share one footnote (:ref:`Markers <DIR/DependencyTable/markers>`).
   * Every warning a :ref:`dependency-table <DIR/DependencyTable>` reports is of type ``pyTooling`` with a subtype per
     kind, e.g. ``pyTooling.package_overrides`` or ``pyTooling.unsupported_version``, so ``suppress_warnings`` hides all
     of them or one kind (:ref:`Warnings <DIR/DependencyTable/warnings>`). A warning names its cause too.
   * pyTooling 10.5 is required, for the shared license overrides and their justifications.
   * Directive :ref:`pytooling:canvas <DIR/Canvas>` of the new domain ``pytooling`` draws what Python code builds with
     pyTooling's :mod:`~pyTooling.Cartesian2D`: an SVG image in HTML, a PDF document in LaTeX (new extra
     :ref:`canvas <DEP/canvas>`, matplotlib). A mistake in the code is reported at its line and shown on the page;
     ``:show-code:`` shows the code below the drawing.

.. topic:: :gh:`v1.1.0 - 18.11.2026 <pyTooling/pyTooling.Sphinx/releases/v1.1.0>`

   .. rubric:: New Features

   * The prolog includes docutils' substitution files ``isonum.txt`` and ``mmlalias.txt`` (``|rarr|``, ``|copy|``,
     ...), so a project's own prolog no longer needs to. A substitution or substitution file the project's prolog
     defines already is not appended a second time; the project's definition stays.

   .. rubric:: Bug Fixes

   * pyTooling 10.3 is required. With pyTooling 10.1.0, a ``dependency-table`` in a project whose ``conf.py`` sets
     ``pyTooling_Dependency_PackageOverrides`` failed with ``MissingDependencyError``: reading the overrides file needs
     ruamel.yaml, which pyTooling's extra ``dependencies`` includes since pyTooling 10.1.1.
   * Without markdown-it-py or mdit-py-plugins, the error's installation hint named ``pyTooling[markdown]``, an extra
     pyTooling doesn't have. It names ``pyTooling.Sphinx[markdown]`` now.

.. topic:: :gh:`v1.0.0 - 29.10.2026 <pyTooling/pyTooling.Sphinx/releases/v1.0.0>`

   .. rubric:: New Features

   * First release: pyTooling's Sphinx extension :mod:`pyTooling.Sphinx` becomes a package of its own. It was
     developed in the ``dev`` branch of :doc:`pyTooling <pyTool:index>` and moved here before any pyTooling release
     contained it. The first release is v1.0.0, a stable one (Production/Stable).
   * Python 3.12 to 3.15 (Sphinx 9.1 requires Python 3.12) and pyTooling 10.1; the extras
     :ref:`reports <DEP/reports>` (pyEDAA.Reports 1.0) and :ref:`markdown <DEP/markdown>` install the optional
     requirements.
   * Roles: :ref:`style roles <ROLE/Style>`, :ref:`inline Python code <ROLE/PythonCode>`, and
     :ref:`line break and horizontal rule <ROLE/Breaks>` in HTML and LaTeX.
   * Directives: :ref:`condensed-class <DIR/CondensedClass>`,
     :ref:`dependency-table <DIR/DependencyTable>`, :ref:`xmlschema-graph <DIR/XMLSchemaGraph>`,
     :ref:`shields <DIR/Shields>`, :ref:`tree <DIR/Tree>` and :ref:`abbreviations <DIR/Abbreviations>` with the
     abbreviation roles ``:acs:``, ``:acl:``, ``:acf:`` and their plurals.
   * A :ref:`dependency-table <DIR/DependencyTable>` limited by ``:depth:`` marks each package whose dependencies
     weren't expanded.
   * A :ref:`dependency-table <DIR/DependencyTable>` reports a broken requirement line, also one in a file included
     with ``-r``, a warning of a release's details and a warning from loading a project as a Sphinx warning. A package
     whose license needs an override is reported once, by its canonical name - the key the override file is looked up
     by.
   * A :ref:`dependency-table <DIR/DependencyTable>` resolves the requirements with pyTooling's
     :class:`~pyTooling.Dependency.Resolver.Resolver`, which downloads the packages of one level in parallel; a
     requirement naming extras lists their requirements too.
   * A :ref:`dependency-table <DIR/DependencyTable>` lists the build requirements of a :file:`pyproject.toml` file,
     declared with the entrypoint field ``pyproject``; the file is found in the project's root directory,
     ``pyTooling_ProjectRoot``.
   * A :ref:`dependency-table <DIR/DependencyTable>` folds the dependencies of a duplicate - a package an earlier
     line already shows - below a link to that line (``:duplicates:``, ``:duplicate-match:``), and names a package's
     extras: ``pyTooling[dependencies]``.
   * A :ref:`tree <DIR/Tree>` explains its icons in a :ref:`legend <DIR/Tree/Legend>`: an icon option takes a text
     behind a ``|``, and ``:legend:`` draws the legend above or below the tree.
   * A :ref:`tree <DIR/Tree>` entry may have a :ref:`description <DIR/Tree/Descriptions>` behind a ``|``, drawn as a
     second, aligned column.
   * Directive :ref:`unicode-table <DIR/UnicodeTable>`: icons with their Unicode names and code points, computed with
     :mod:`unicodedata`; in HTML, a button copies an icon or its code points into the clipboard. It lists the
     :ref:`icons commonly used in a tree <DIR/Tree/CommonIcons>`. A tree's icon option rejects a surrogate code point.
   * :class:`~pyTooling.Sphinx.SchemaGraph.DotGraph` is built on :mod:`pyTooling.Graph.GraphViz`.
   * :ref:`xmlschema-graph <DIR/XMLSchemaGraph>` draws a schema shipped in a package with the option ``:package:``.
   * Domain ``report`` from :gh:`sphinx-reports <pyTooling/sphinx-reports>` (v0.11.2), with the directives
     :ref:`report:unittest-summary <DIR/UnittestSummary>`, :ref:`report:code-coverage <DIR/CodeCoverage>` and
     :ref:`report:doc-coverage <DIR/DocCoverage>`. Reading a report needs the extra ``reports``.
   * The domain ``report`` takes part in a parallel build (``sphinx-build -j N``).
   * A package's ``levels`` may be a palette of its own, a dictionary checked like the palettes in
     ``pyTooling_CodeCoverage_Levels`` or ``pyTooling_DocCoverage_Levels``.
   * A unit test report declared with ``pages`` gets a
     :ref:`page per testsuite and testcase <DIR/UnittestSummary/Pages>`, generated without source files, linked
     from the summary table and listed in the navigation below the summary's page, and the roles
     :ref:`:tc: and :ts: <DIR/UnittestSummary/Roles>` refer to them. A report may be in
     :ref:`pyTooling's XML format <DIR/UnittestSummary/Formats>` too.
   * A project :ref:`derives its own unit test table <DIR/UnittestSummary/Deriving>` from
     :class:`~pyTooling.Sphinx.Unittest.UnittestSummaryBase`, its columns declared as
     :class:`~pyTooling.Sphinx.Unittest.Column` and :class:`~pyTooling.Sphinx.Unittest.ColumnGroup`; its pages
     extend :class:`~pyTooling.Sphinx.UnittestPages.UnittestReportPages`, and a domain of its own with roles of its
     own derives from :class:`~pyTooling.Sphinx.ReportDomain`.
   * A unit test summary explains its status symbols in a :ref:`legend <DIR/UnittestSummary/Legend>` below the
     table; ``:legend:`` draws it above the table or leaves it out.
   * A code coverage report is read with pyEDAA.Reports' language-neutral model, from
     :ref:`Cobertura XML or coverage.py's JSON report <DIR/CodeCoverage/Formats>`, and shown per directory and source
     file. Declared with ``pages`` and ``sources``, it gets a
     :ref:`page per directory and source file <DIR/CodeCoverage/Pages>`; a file's page shows its source, syntax
     highlighted with Pygments, each line marked by its coverage state. The role
     :ref:`:cov: <DIR/CodeCoverage/Role>` refers to a page, optionally to a line, and the directive
     :ref:`report:file-coverage <DIR/CodeCoverage/FileCoverage>` shows a file's listing anywhere.
   * A package's documentation coverage is :ref:`analyzed <DIR/DocCoverage/Analysis>` by pyEDAA.Reports'
     language-neutral model and its Python reader, which counts fields and variables too; ``docstr_coverage`` isn't
     needed anymore. A package declared with ``pages`` gets a
     :ref:`page per package and module <DIR/DocCoverage/Pages>`; a module's page shows its source condensed to the
     decorators, signatures and doc-strings of its classes and functions - bodies elided to ``...`` - and its fields
     and variables, each marked by its documentation state. The role :ref:`:doccov: <DIR/DocCoverage/Role>` refers to
     a page.
   * :ref:`External link icons <LINK/External>`: in HTML, an icon behind each external link, chosen by its target -
     GitHub's mark, GitLab's tanuki, the logos of Python, NumPy, PyPy, pytest, Pydantic, Read the Docs and
     Sphinx, an envelope for an e-mail address, or a square with an arrow; a link of the ``:download:`` role gets a
     download icon, a link to an archive an archive icon. The configuration value ``pyTooling_ExternalLink_Icons``
     adds the intersphinx links or disables the icons, and ``pyTooling_ExternalLink_Hosts`` adds hosts. A link with an
     icon opens in a new browser tab, unless ``pyTooling_ExternalLink_NewTab`` is ``False``.
   * :ref:`Download sizes <LINK/External/Downloads>`: a download's file size follows its link, for an archive with its
     format, e.g. *(ZIP, 1.2 MiB)*; another site's file is asked for with an HTTP ``HEAD`` request, if its URI matches
     a pattern of ``pyTooling_ExternalLink_RemoteSizes``. ``pyTooling_ExternalLink_DownloadSizes`` switches the sizes
     off, ``pyTooling_ExternalLink_RemoteSizeTimeout`` sets the time to wait for an answer.
   * :mod:`pyTooling.Sphinx.GitHubMarkdown` converts GitHub-flavoured Markdown into docutils nodes - GitHub alerts as
     admonitions, task lists, tables, footnotes, linked GitHub references and emoji -, installed with the extra
     :ref:`markdown <DEP/markdown>`.
   * For LaTeX, ``latex_table_style`` defaults to ``["booktabs"]`` and ``latex_elements["maxlistdepth"]`` to ``"10"``,
     unless :file:`conf.py` or ``-D`` sets them.

   .. rubric:: Breaking Changes

   .. attention::

      **Migrating from** :gh:`sphinx-reports <pyTooling/sphinx-reports>` **v0.11.2:** pyTooling.Sphinx takes over its
      domain ``report``. These items break a documentation set up for sphinx-reports; a project new to
      pyTooling.Sphinx isn't affected.

      * ⚠️ Package and extension: ``pip install sphinx-reports`` |rarr| ``pip install pyTooling.Sphinx[reports]``;
        ``extensions = ["sphinx_reports"]`` |rarr| ``extensions = ["pyTooling.Sphinx"]``.
      * ⚠️ Configuration values in :file:`conf.py`: ``report_unittest_testsuites`` |rarr|
        ``pyTooling_Unittest_Testsuites``, ``report_codecov_packages`` |rarr| ``pyTooling_CodeCoverage_Packages``,
        ``report_codecov_levels`` |rarr| ``pyTooling_CodeCoverage_Levels``, ``report_doccov_packages`` |rarr|
        ``pyTooling_DocCoverage_Packages``, ``report_doccov_levels`` |rarr| ``pyTooling_DocCoverage_Levels``.
      * ⚠️ Directive ``report:module-coverage`` |rarr| :ref:`report:file-coverage <DIR/CodeCoverage/FileCoverage>`.
      * ⚠️ Directive ``report:dependency-table`` is removed; the directive
        :ref:`dependency-table <DIR/DependencyTable>` renders an entrypoint's requirements, configured in
        :file:`conf.py`.

   .. rubric:: Changes compared to sphinx-reports

   * ⚠️ The domain is registered by the extension ``pyTooling.Sphinx`` instead of ``sphinx_reports``; it is still
     ``report``.
   * ⚠️ The configuration values are renamed: ``report_unittest_testsuites`` |rarr| ``pyTooling_Unittest_Testsuites``,
     ``report_codecov_packages``/``report_codecov_levels`` |rarr|
     ``pyTooling_CodeCoverage_Packages``/``pyTooling_CodeCoverage_Levels``, and
     ``report_doccov_packages``/``report_doccov_levels`` |rarr|
     ``pyTooling_DocCoverage_Packages``/``pyTooling_DocCoverage_Levels``.
   * ⚠️ ``report:dependency-table`` is dropped in favour of :ref:`dependency-table <DIR/DependencyTable>`.
   * ⚠️ ``report:code-coverage`` shows directories and files instead of Python packages and modules, and reads
     Cobertura XML too; the prototype ``report:module-coverage`` is replaced by
     :ref:`report:file-coverage <DIR/CodeCoverage/FileCoverage>`.
   * The report styles are part of the stylesheet of :mod:`pyTooling.Sphinx`, and a theme's row stripes are reset for
     the report tables only, no longer for every table.
   * A report table indents a name by markup instead of em quads, so a wrapped name stays at its indentation and a
     copied name has no leading spaces; ``--pyTooling-report-indentation`` (HTML) and
     ``\pyToolingReportIndentationStep`` (LaTeX) set the step.
   * A legend in style ``horizontal-table`` renders.
   * An invalid ``levels`` is reported with a message; it was empty.
