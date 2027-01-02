.. _DIR/DependencyTable:

dependency-table
################

The ``dependency-table`` directive renders a project's dependencies as a table - per package the version
required, its license and what it requires in turn - from the requirements themselves rather than by hand. The data
is fetched from the package index while the documentation is built.

.. attention::

   The directive reads the package index with pyTooling's ``dependencies`` extra, a requirement of this package.

.. rubric:: Configuration

A table names an **entrypoint**, which :file:`conf.py` declares:

.. code-block:: Python

   # doc/conf.py
   pyTooling_Dependency_Requirements = {
     "package":       {"file":      "../requirements.txt"},
     "documentation": {"file":      "requirements.txt"},
     "yaml":          {"package":   "pyTooling[yaml]"},
     "packaging":     {"pyproject": True},
   }

Each entrypoint states exactly one of:

``file`` / ``files``
  |rarr| a requirements file, or several, read relative to :file:`conf.py` with their ``-r`` includes followed.
  They are read while :file:`conf.py` is processed, so a path that doesn't exist ends the build with one message.
``package`` / ``packages``
  |rarr| a package, or several, as the package index publishes its **latest release**: ``pyTooling`` for its own
  requirements, ``pyTooling[yaml]`` for what the extra ``yaml`` adds.
``pyproject``
  |rarr| the project's :file:`pyproject.toml` file: the build requirements of its ``[build-system]`` table
  (:pep:`518`), which ``pip`` and ``build`` install into an isolated build environment. ``True`` reads
  :file:`pyproject.toml` in the project's root directory, a string is a path relative to that directory
  (``"package/pyproject.toml"``), and ``None`` declares a project without such a file - its table is empty. A file
  without a ``[build-system]`` table has no build requirements. Like a requirements file, it is read while
  :file:`conf.py` is processed. A project has one such file, so there is no plural form.

.. list-table:: Configuration values in :file:`conf.py`
   :header-rows: 1
   :widths: 40 60

   * - Name
     - Value
   * - ``pyTooling_Dependency_Requirements``
     - The entrypoints, by identifier.
   * - ``pyTooling_ProjectRoot``
     - Optional, the project's root directory, relative to :file:`conf.py`; a ``pyproject`` path is relative to it.
       Default: the parent of the directory :file:`conf.py` is in, e.g. ``"../.."`` for :file:`docs/sphinx/conf.py`.
   * - ``pyTooling_Dependency_PackageOverrides``
     - Optional, the license overrides: a YAML file stating the license of a package the index can't answer for,
       relative to :file:`conf.py`, or a list of sources (see :ref:`DIR/DependencyTable/overrides`). Default: the
       shared overrides.
   * - ``pyTooling_Dependency_IndexURL``
     - Optional, the package index. Default: ``https://pypi.org``.
   * - ``pyTooling_Dependency_APIURL``
     - Optional, the index's JSON API. Default: ``https://pypi.org/pypi/``.

The requirements are resolved by pyTooling's :class:`~pyTooling.Dependency.Resolver.Resolver`: per requirement the
newest release matching it - a pre-release only if the requirement names one or nothing else matches -, its
unconditional requirements and those of the extras the requirement names (``pyTooling[yaml]``), as deep as
``:depth:`` allows. A package already on the path isn't listed again, so a dependency cycle ends. The packages of one
level are downloaded in parallel.

The tables of a build share one view of the index, so a package several tables require is downloaded once. Each
table logs what it cost, and the build ends with the total and the packages whose license couldn't be resolved -
the list the override file answers.

.. _DIR/DependencyTable/overrides:

.. rubric:: License Overrides

A package index can't answer for every license: a package may publish only a classifier naming several licenses, or a
license's title instead of its SPDX identifier. Such a license is stated by hand, in a YAML file read by pyTooling's
:class:`~pyTooling.Dependency.Python.LicenseOverrides`.

The packages nearly every documentation build pulls in - Sphinx, its themes and extensions - are stated once, in the
**shared overrides** maintained in pyTooling. They are fetched once per build
(:meth:`~pyTooling.Dependency.Python.LicenseOverrides.FromSharedFile`), so a correction reaches every project once it is
released. A project's own file states only what is specific to it.

``pyTooling_Dependency_PackageOverrides`` names the sources, in order. When two sources state the same package key, the
later source wins the whole entry (:meth:`~pyTooling.Dependency.Python.LicenseOverrides.Combine`).

Unset or ``None``
  |rarr| the shared overrides only.
A string or :class:`~pathlib.Path`
  |rarr| the shared overrides, then the project's file, relative to :file:`conf.py`.
A list or tuple
  |rarr| exactly these sources: a path relative to :file:`conf.py`, or ``"pyTooling"`` for the shared overrides. A
  list without ``"pyTooling"`` uses no shared overrides; an empty list states no overrides at all. A file named
  :file:`pyTooling` is written ``"./pyTooling"``.

.. code-block:: Python

   # doc/conf.py
   pyTooling_Dependency_PackageOverrides = "Dependency.PackageOverrides.yaml"                 # shared, then own file
   pyTooling_Dependency_PackageOverrides = ["Dependency.PackageOverrides.yaml", "pyTooling"]  # own file, then shared
   pyTooling_Dependency_PackageOverrides = ["Dependency.PackageOverrides.yaml"]               # own file only

If the shared overrides can't be fetched - no network, no response in time, an HTTP error, content that isn't an
override file -, the copy shipped with the installed pyTooling release is read instead, and a warning names the URL, the
copy and the reason. The build goes on with the shipped copy; built with ``-W``, it then ends with a non-zero exit code.
A project accepting the shipped copy, e.g. in a build without network access, suppresses the warning in :file:`conf.py`:

.. code-block:: Python

   # doc/conf.py
   suppress_warnings = ["pyTooling.package_overrides"]

A statement carries a **justification**: why it is stated by hand - what the index publishes, and what the project's
license text says; the shared overrides state one for every entry. It may carry a **finding**: a caveat when the
statement is right as far as it goes, but the project's license text deviates from what it names - colorama's
:file:`LICENSE.txt` rewords the third clause of ``BSD-3-Clause``, for instance. The table marks both
(:ref:`Markers <DIR/DependencyTable/markers>`); their texts are Markdown
(:ref:`Note Texts <DIR/DependencyTable/notes>`).

A missing or malformed file of the project, or a source that is neither a string nor a path, ends the build with a
message naming it. Reading an override file needs ruamel.yaml, which pyTooling's ``dependencies`` extra includes.

A package is shown with the extras its requirement names, sorted: ``pyTooling[dependencies]``, as its dependencies
differ from those of ``pyTooling``. When several statements of an entrypoint require a package - e.g. a file and the
file it includes with ``-r`` -, the last statement's constraint is used with the extras of all of them, as ``pip``
installs every extra any statement names.

.. _DIR/DependencyTable/markers:

.. rubric:: Markers

A sign marks what the package index didn't say: a license or a repository link stated by a license override, and a
caveat on a license. In HTML, hovering the sign or giving it the keyboard focus opens a box with its note, styled like
an admonition of the Read the Docs theme: a title bar with the sign and the label - blue like a ``note`` for a
justification, orange like a ``warning`` for a finding -, then the note's text. LaTeX, text, manual pages and Texinfo
have no hover: the sign becomes a footnote reference, and the note a footnote opening with the label the box shows,
which LaTeX prints below the table.

.. list-table::
   :header-rows: 1
   :widths: 12 44 44

   * - Sign
     - Follows
     - Box and footnote
   * - ✎ (U+270E)
     - a license stated by an override, in the License column; the package's name, in the Package column, where it
       links to a repository stated by an override
     - **Stated by hand:** the override's justification
       (:attr:`~pyTooling.Dependency.PackageVersion.LicenseJustification`,
       :attr:`~pyTooling.Dependency.Package.RepositoryJustification`)
   * - ⚠ (U+26A0)
     - a license, in the License column
     - **Finding:** the caveat stated beside the override (:attr:`~pyTooling.Dependency.PackageVersion.Finding`)

A license stated by hand with a caveat carries both signs, the pencil first; without a hover, both notes are one
footnote, as LaTeX prints adjacent footnote marks as one number. A name links to its repository only if the project
names no documentation. An override without a justification gets no pencil, and the lines of the Dependencies column
get no signs.

.. _DIR/DependencyTable/notes:

.. rubric:: Note Texts

A justification and a finding are Markdown, of a subset: paragraphs, bullet lists, ordered lists, block quotes - e.g.
a cited clause of a license -, inline code - e.g. a license's identifier or a file name -, emphasis, strong emphasis,
links and hard line breaks. A text without Markdown is one paragraph. In the override file, a text is best written as a
literal block (``|-``): a single line break is a space, an empty line starts the next paragraph, and a backslash at the
end of a line breaks the line (trailing spaces, Markdown's other way, are removed by editors).

.. code-block:: YAML

   "colorama >=0.4.4, <=0.4.6":
     license:       BSD-3-Clause
     justification: |-
       The index publishes only the classifier `BSD License`, which names `BSD-2-Clause`, `BSD-3-Clause` and
       `BSD-4-Clause` at once.

       `LICENSE.txt` carries the three conditions of `BSD-3-Clause`, the third reworded (see the *finding*).

Any other construct - a heading, a code block, a table, raw HTML, an image, a horizontal rule, strikethrough - is
reported by a warning naming the package, the note and the construct
(``pyTooling.unsupported_markdown``, see :ref:`Warnings <DIR/DependencyTable/warnings>`), and kept as plain text: a
block construct as its Markdown lines, an image as its alternative text, raw HTML as written.

As the box sits inside the table cell's paragraph, HTML writes it as phrasing content only: the title bar, the
paragraphs, the lists and their items, and the block quotes are ``<span>`` elements with the classes
``pytooling-note-title``, ``pytooling-note-paragraph``, ``pytooling-note-list`` (plus ``pytooling-note-ordered``),
``pytooling-note-item`` and ``pytooling-note-quote``, which the stylesheet displays as blocks and list items. A footnote
holds the note as paragraphs, lists and block quotes, which each writer writes as anywhere else.

.. rubric:: Example

Four packages from a requirements file of this documentation (:file:`doc/Directives/DependencyTable-markers.txt`),
rendered against the package index and the shared license overrides: hover a sign to open its note.

* ``kiwisolver`` - the index publishes only the ambiguous classifier *BSD License*: the license is stated by hand, ✎.
* ``autoapi`` - its release names only its documentation as the homepage, no repository: the name links to the
  repository stated by hand, ✎ in the Package column.
* ``colorama`` - the license is stated by hand, and its text rewords a clause: ✎ and ⚠.
* ``pytest`` - the index answers in full: no sign.

.. dependency-table:: markers
   :caption: The markers of license overrides and findings.
   :depth: 1

The stylesheet colors the signs and the boxes from CSS custom properties, so a project changes them without replacing
the stylesheet - in a stylesheet of its own, listed in ``html_css_files``; the box's width and shadow are the
abbreviations' box's (:ref:`DIR/Abbreviations/Styling`). The boxes take the colours of sphinx_design's *info* and
*warning* (``--sd-color-*``), if the page loads sphinx_design, so they follow a project's sphinx_design colours; without
sphinx_design, the colours of the Read the Docs theme's ``note`` and ``warning`` admonitions apply. As a box floats over
the table, its text's background is an opaque tint of its title bar's colour:

.. list-table::
   :header-rows: 1
   :widths: 40 25 35

   * - Property
     - Default
     - Sets
   * - ``--pyTooling-justification-color``
     - ``#666``
     - the color of the pencil
   * - ``--pyTooling-justification-title-background``
     - ``var(--sd-color-info, #6ab0de)``
     - the background of a justification's title bar
   * - ``--pyTooling-justification-title-color``
     - ``var(--sd-color-info-text, #fff)``
     - the color of a justification's sign and label in the title bar
   * - ``--pyTooling-justification-background``
     - 20 % of the title bar's background, on white
     - the background of a justification's text
   * - ``--pyTooling-finding-color``
     - ``#c60``
     - the color of the warning sign
   * - ``--pyTooling-finding-title-background``
     - ``var(--sd-color-warning, #f0b37e)``
     - the background of a finding's title bar
   * - ``--pyTooling-finding-title-color``
     - ``var(--sd-color-warning-text, #fff)``
     - the color of a finding's sign and label in the title bar
   * - ``--pyTooling-finding-background``
     - 20 % of the title bar's background, on white
     - the background of a finding's text
   * - ``--pyTooling-note-color``
     - ``#404040``
     - the color of a note's text

.. _DIR/DependencyTable/warnings:

.. rubric:: Warnings

Every warning a dependency table reports is a Sphinx warning of type ``pyTooling`` with a subtype naming what went
wrong. Sphinx appends both to the message, e.g. ``[pyTooling.unsupported_version]``. ``suppress_warnings`` hides all of
them with ``"pyTooling"``, or one kind with ``"pyTooling.<subtype>"``:

.. code-block:: Python

   # doc/conf.py
   suppress_warnings = ["pyTooling.unsupported_version"]

.. list-table:: Subtypes of the warnings of type ``pyTooling``
   :header-rows: 1
   :widths: 30 70

   * - Subtype
     - Reported when
   * - ``unparsable_requirement``
     - A line of a requirements file or a build requirement of a :file:`pyproject.toml` file can't be parsed; the
       other requirements are read.
   * - ``undeclared_extra``
     - A requirement names an extra the selected release doesn't declare.
   * - ``broken_requirement``
     - Any other broken requirement.
   * - ``undeclared_extra_marker``
     - A release has requirements whose marker matches no extra it declares.
   * - ``unresolved_requirement``
     - The package index doesn't know a package, or can't describe a release.
   * - ``package_index_failure``
     - The package index failed to answer for a package or a release.
   * - ``resolution_timeout``
     - The resolution's timeout expired before every requirement was resolved.
   * - ``release_details``
     - A release was dropped, as its details couldn't be downloaded.
   * - ``unsupported_version``
     - A release was skipped, as its version format isn't supported.
   * - ``unparsable_url``
     - A URL a release publishes isn't a URL.
   * - ``unknown_license``
     - At the end of the build: the packages whose license the index couldn't answer for, which need an override.
   * - ``package_overrides``
     - The shared license overrides couldn't be fetched; the copy shipped with pyTooling is used.
   * - ``unsupported_markdown``
     - A justification or a finding uses Markdown beyond the subset of :ref:`note texts <DIR/DependencyTable/notes>`;
       the construct is kept as plain text.
   * - ``dependency_table``
     - Any other warning of :mod:`pyTooling.Dependency`.

.. rst:directive:: .. dependency-table:: <entrypoint>

   Renders the dependencies of the entrypoint the argument names.

   .. rst:directive:option:: depth: <levels>

      Levels of sub-dependencies to expand. Default: 0, which expands until the tree ends.

      A package whose own dependencies the limit cuts off says so below its line, e.g.
      *… 2 more dependencies not expanded*.

   .. rst:directive:option:: simplified-versions: yes | no

      Whether a version constraint is reduced to its lower bound: ``≥9.1`` instead of ``≥9.1, <10``. Default: ``yes``.

   .. rst:directive:option:: version-format: major | major-minor | major-minor-patch | all

      How many parts of a version number are printed. Default: ``major-minor``.

   .. rst:directive:option:: dependency-format: package | package-version | package-license | package-version-license

      What a line of a dependency tree states. Default: ``package-version-license``.

   .. rst:directive:option:: duplicates: expanded | collapsed | reference

      How a tree shows the dependencies of a **duplicate**, a package whose dependencies an earlier line of the table
      already shows. Default: ``collapsed``.

      ``expanded``
         |rarr| shown again, as at the earlier line.
      ``collapsed``
         |rarr| folded below a marker, e.g. *… same 12 dependencies as listed at sphinx*, which links to the earlier
         line. In HTML, a click on the marker unfolds them; LaTeX, text, manual pages and Texinfo show the marker alone.
      ``reference``
         |rarr| replaced by the marker.

      Every package of the table's first column is an original, so a dependency the table lists in a row of its own
      links to that row. Any other package's first line in reading order is the original - also a package two trees
      share, several levels down. The duplicate's own line keeps its version constraint and license, as these differ
      by what requires the package. A line whose dependencies the ``:depth:`` limit cut off is no original.

      The marker links to the original's row or line by a readable ID, ``#dependency-<entrypoint>-<package>``, e.g.
      ``#dependency-documentation-requests``. In HTML, the row or line with its dependencies is highlighted after the
      jump, the color fading out in 2.5 seconds - or staying, if the reader's system asks for reduced motion. The
      stylesheet's custom property ``--pyTooling-table-target-color`` sets the color, by default Sphinx' highlight
      yellow.

   .. rst:directive:option:: duplicate-match: exact | subset | name

      When a line is a duplicate of an earlier line of the same package. Default: ``subset``.

      ``exact``
         |rarr| the same release with the same extras.
      ``subset``
         |rarr| the same release with the earlier line's extras or fewer: ``pyTooling`` is a duplicate of
         ``pyTooling[dependencies]``, as everything it requires is shown there; ``pyTooling[yaml]`` is not.
      ``name``
         |rarr| any release with any extras.

   .. rst:directive:option:: caption: <text>

      A caption for the table.

.. code-block:: ReST

   .. dependency-table:: package
      :caption: Mandatory dependencies of the pyTooling package.
      :depth: 4

`pyTooling's dependency page <https://pyTooling.github.io/pyTooling/Dependency.html>`__ shows the tables its
documentation renders.


.. _DIR/DependencyTable/Process:

From the Requirements to the Table
**********************************

The steps are done at three times: while :file:`conf.py` is read, for each table, and when the build ends. How a
requirement becomes a release, and which warnings it can cause, is described in pyTooling's documentation:
:external+pyTool:ref:`DEPENDENCIES/Resolver`.

.. pytooling:canvas::
   :file:    DependencyTable/Process.py
   :caption: The steps (blue), the configuration values and options they read (orange), and pyTooling's classes they use
             (green).
   :alt:     Steps from the configuration in conf.py to the rows of a dependency table.

   canvas = drawProcess()

#. **Combine the license overrides.** The sources are read and combined in the order they are named
   (:ref:`License Overrides <DIR/DependencyTable/overrides>`).
#. **Read the files of the entrypoints.** A requirements file is read by
   :class:`~pyTooling.Dependency.Python.RequirementsFile`, a :file:`pyproject.toml` file by
   :class:`~pyTooling.Dependency.Python.PyProjectFile`. Each entrypoint becomes an
   :class:`~pyTooling.Sphinx.DependencyTable.Entrypoint`. The package index isn't asked yet.
#. **Find the entrypoint.** The directive's argument names it. An entrypoint stated by ``package`` or ``packages`` gets
   its requirements now: the index is asked for the newest release. The answer is kept for the next table of this
   entrypoint.
#. **Resolve the requirements.** The :class:`~pyTooling.Sphinx.DependencyTable.DependencyCollector` creates a
   :class:`~pyTooling.Dependency.Resolver.Resolver` per table, as each table has its own ``:depth:``. All levels are
   resolved before the table is created. The resolvers share one
   :class:`~pyTooling.Dependency.Python.PythonPackageIndex`, which keeps what was downloaded.

   Environment markers aren't evaluated, so a table doesn't depend on the computer it's built on: a dependency needed on
   Windows only (``colorama; sys_platform == "win32"``) is listed, too.
#. **Find the duplicates.** ``:duplicates:`` and ``:duplicate-match:`` decide which lines are folded or replaced by a
   link.
#. **Create the rows.** Each requirement of the entrypoint becomes a row, sorted by name.
#. **Report.** The log gets the time spent on the package index, and a warning lists the packages with an unknown
   license.

All other warnings are reported by the step causing them (:ref:`Warnings <DIR/DependencyTable/warnings>`).

.. note::

   If Sphinx reads the documents in parallel (``sphinx-build -j``), each process has a package index of its own. So a
   package can be downloaded once per process. The last step reports the time and the licenses of all processes.

The cells of a row show:

Package
  |rarr| the package's name, and the extras named by the requirement. The link is the first one known of: documentation,
  repository, page on the package index.
Version
  |rarr| the version constraint of the **requirement**, not the version of the selected release. Options
  ``:simplified-versions:`` and ``:version-format:`` shorten it.
License
  |rarr| the license of the selected release. If several licenses apply at the same time, each has its own line. The
  link is the license file stated by an override, else the license's page of its publisher, OSI or SPDX. An unknown
  license is shown in italics, as the package index published it.
Dependencies
  |rarr| the requirements of the selected release, and of the extras named by the requirement, as a tree. Option
  ``:dependency-format:`` selects what a line states.

A requirement without a selected release still gets its row: the license is *unknown*, the dependencies are *not
evaluated*.


.. _DIR/DependencyTable/Competitors:

Competing Solutions
*******************

.. _DIR/DependencyTable/Competitors/requirements-txt:

sphinxcontrib-requirements-txt
==============================

Source: :gh:`sphinxcontrib-requirements-txt <sphinx-contrib/requirements-txt>`, on PyPI as
:pypi:`sphinxcontrib-requirements-txt` (last release 2023). Version 0.0.4, compared in January 2027.

.. rubric:: Disadvantages

* It renders the lines of requirements files through a Jinja2 template. It asks no package index, so it shows neither
  licenses nor the dependencies of a dependency.
* A file included by ``-r`` isn't read.

.. rubric:: Standoff

* Both read requirements files.

.. rubric:: Advantages

* The template is written by the project, so the output can have any form.
* The comments of a requirements file are shown, too.
* A pattern like ``requirements/*.txt`` names several files.


.. _DIR/DependencyTable/Competitors/pip-licenses:

pip-licenses
============

Source: :pypi:`pip-licenses`. Version 6.0.2, compared in January 2027.

.. rubric:: Disadvantages

* It's a command line tool, not a directive. It reports the packages **installed** in the environment it runs in, as a
  flat list, so its table is generated and committed, or included by another extension.

.. rubric:: Standoff

* Both show the license of each package.

.. rubric:: Advantages

* It writes many formats - among them a reST grid table - and can fail on licenses that aren't allowed.
* It needs no network, and shows the installed versions.
* It can add the authors, and the text of each license.


.. _DIR/DependencyTable/Competitors/sphinx-sbom-generator:

sphinx-sbom-generator
=====================

Source: :gh:`sphinx-sbom-generator <ifdd-de/tools-sbom>`, on PyPI as :pypi:`sphinx-sbom-generator`. Version 0.3.1,
compared in January 2027.

.. rubric:: Disadvantages

* It's a program, not a directive. So its page is created in a separate step, and can be outdated.
* It writes Markdown, so Sphinx needs a further extension, e.g. MyST-Parser.
* The dependencies of the dependencies are a flat list, which names one parent per package, not a tree.
* A file included by ``-r`` isn't read.

.. rubric:: Standoff

* Both ask the package index, and show the license of each package, also of the dependencies of a dependency.

.. rubric:: Advantages

* It lists the known vulnerabilities of each package, from `OSV.dev <https://osv.dev>`__.
* It reads the dependencies of a project in :file:`pyproject.toml`, and the ones of JavaScript in :file:`package.json`.
  ``dependency-table`` reads only the build requirements in :file:`pyproject.toml`.
* It shows the latest version and a description of each package.
