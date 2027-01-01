[![Sourcecode on GitHub](https://img.shields.io/badge/pyTooling-Sphinx-63bf7f?longCache=true&style=flat-square&longCache=true&logo=GitHub)](https://GitHub.com/pyTooling/pyTooling.Sphinx)
[![Sourcecode License](https://img.shields.io/pypi/l/pyTooling.Sphinx?longCache=true&style=flat-square&logo=Apache&label=code)](LICENSE.md)
[![Documentation](https://img.shields.io/website?longCache=true&style=flat-square&label=pyTooling.github.io%2FpyTooling.Sphinx&logo=GitHub&logoColor=fff&up_color=blueviolet&up_message=Read%20now%20%E2%9E%9A&url=https%3A%2F%2FpyTooling.github.io%2FpyTooling.Sphinx%2Findex.html)](https://pyTooling.github.io/pyTooling.Sphinx/)
[![Documentation License](https://img.shields.io/badge/doc-CC--BY%204.0-green?longCache=true&style=flat-square&logo=CreativeCommons&logoColor=fff)](doc/Doc-License.rst)  
[![PyPI](https://img.shields.io/pypi/v/pyTooling.Sphinx?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072)](https://pypi.org/project/pyTooling.Sphinx/)
![PyPI - Status](https://img.shields.io/pypi/status/pyTooling.Sphinx?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072)
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pyTooling.Sphinx?longCache=true&style=flat-square&logo=PyPI&logoColor=FBE072)  
[![GitHub Workflow - Build and Test Status](https://img.shields.io/github/actions/workflow/status/pyTooling/pyTooling.Sphinx/Pipeline.yml?branch=main&longCache=true&style=flat-square&label=build%20and%20test&logo=GitHub%20Actions&logoColor=FFFFFF)](https://GitHub.com/pyTooling/pyTooling.Sphinx/actions/workflows/Pipeline.yml)
[![Libraries.io status for latest release](https://img.shields.io/librariesio/release/pypi/pyTooling.Sphinx?longCache=true&style=flat-square&logo=Libraries.io&logoColor=fff)](https://libraries.io/github/pyTooling/pyTooling.Sphinx)
[![Codacy - Quality](https://img.shields.io/codacy/grade/d80355705a634d59835eeb01e8536cce?longCache=true&style=flat-square&logo=Codacy)](https://app.codacy.com/gh/pyTooling/pyTooling.Sphinx/dashboard)
[![Codacy - Coverage](https://img.shields.io/codacy/coverage/d80355705a634d59835eeb01e8536cce?longCache=true&style=flat-square&logo=Codacy)](https://app.codacy.com/gh/pyTooling/pyTooling.Sphinx/dashboard)
[![Codecov - Branch Coverage](https://img.shields.io/codecov/c/github/pyTooling/pyTooling.Sphinx?longCache=true&style=flat-square&logo=Codecov)](https://codecov.io/gh/pyTooling/pyTooling.Sphinx)

# pyTooling.Sphinx

**pyTooling.Sphinx** adds roles and directives to [Sphinx](https://www.sphinx-doc.org/): styled inline text and line
breaks working in HTML and LaTeX, condensed class interfaces, dependency tables generated from requirements files and
the package index, badges, schema graphs, trees, lists of abbreviations, and unit test and coverage reports.

Other packages build on it: [pyTooling.GitHub](https://GitHub.com/pyTooling/pyTooling.GitHub) contributes the domain
`ghactions` for GitHub Actions workflows, enabled as the extension `pyTooling.GitHub.Sphinx`.

> [!IMPORTANT]
> pyTooling.Sphinx requires **Python 3.12 or newer**, because it requires Sphinx 9.1 and Sphinx 9.1 does.

The extension is enabled in `conf.py`:

```python
# doc/conf.py
extensions = [
  ...,
  "pyTooling.Sphinx",
]
```

It links its stylesheet into every HTML page, appends its substitutions to `rst_prolog`, and sets up
`sphinx.ext.graphviz` for schema graphs written in the DOT language.

The domain `report` - unit test, code coverage and documentation coverage reports as tables - reads the reports with
[pyEDAA.Reports](https://GitHub.com/edaa-org/pyEDAA.Reports), an optional dependency. A project using a report installs
it with the extra `reports`:

```bash
pip install pyTooling.Sphinx[reports]
```


## Roles and Directives

### Roles

* [Style roles][Roles/Style] - `:red:`, `:underline:`, `:deletion:` and more: CSS classes on inline text, with the
  stylesheet giving them their meaning.
* [Inline Python code][Roles/PythonCode] - `:pycode:`, syntax-highlighted inline code.
* [Line break and horizontal rule][Roles/Breaks] - `|br|` and `|hr|`, in HTML and LaTeX.

### Directives

* [condensed-class][Directives/CondensedClass] - A class' public interface as one code block, parsed from its source.
  Deprecated by `class-diagram`.
* [class-diagram][Directives/ClassDiagram] - Classes as boxes like in UML, parsed from their source.
* [inheritance-diagram][Directives/InheritanceDiagram] - Classes with their base-classes as linked boxes. On
  request, it replaces the directive of Sphinx, which needs Graphviz.
* [dependency-table][Directives/DependencyTable] - A project's dependencies with versions and licenses, from its
  requirements files and the package index.
* [jsonschema-graph][Directives/JSONSchemaGraph] - The types of a JSON schema as boxes, connected by edges.
* [xmlschema-graph][Directives/XMLSchemaGraph] - The types of an XML schema as boxes, connected by edges.
* [shields][Directives/Shields] - A project's badges from shields.io, in rows.
* [tree][Directives/Tree] - A hierarchy, written as an indented list, drawn as a tree with foldable nodes.
* [class-tree][Directives/ClassTree] - A part of a class hierarchy - the path to a class and the classes derived from
  it -, read from the classes and drawn as a tree.
* [abbreviations][Directives/Abbreviations] - A list of abbreviations, referred to by `:acs:`, `:acl:`, `:acf:` and
  their plurals; in HTML, a short form explains itself on hover.

### Directives of domain `report` (extra `reports`)

* [report:unittest-summary][Directives/UnittestSummary] - A unit test report in JUnit XML or pyTooling's XML format, per
  testsuite and testcase; optionally with a page per testsuite and testcase, referred to by the roles `:ts:` and `:tc:`.
* [report:code-coverage][Directives/CodeCoverage] - A code coverage report in Cobertura XML or coverage.py's JSON
  format, per directory and source file, and a legend of its coverage levels; optionally with a page per directory and
  source file showing a file's highlighted source, each line marked by its coverage, referred to by the role `:cov:`.
* [report:doc-coverage][Directives/DocCoverage] - A package's documentation coverage, per package and module, and a
  legend of its coverage levels.

### Pages

* [Python class reference documentation][Pages/Python] - A page per module of a Python package, describing its public
  variables, functions, exceptions and classes.

[Roles/Style]: https://pyTooling.github.io/pyTooling.Sphinx/Roles/Style.html
[Roles/PythonCode]: https://pyTooling.github.io/pyTooling.Sphinx/Roles/PythonCode.html
[Roles/Breaks]: https://pyTooling.github.io/pyTooling.Sphinx/Roles/Breaks.html
[Directives/CondensedClass]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/CondensedClass.html
[Directives/ClassDiagram]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/ClassDiagram.html
[Directives/InheritanceDiagram]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/InheritanceDiagram.html
[Directives/DependencyTable]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/DependencyTable.html
[Directives/JSONSchemaGraph]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/JSONSchemaGraph.html
[Directives/XMLSchemaGraph]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/XMLSchemaGraph.html
[Directives/Shields]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/Shields.html
[Directives/Tree]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/Tree.html
[Directives/ClassTree]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/ClassTree.html
[Directives/Abbreviations]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/Abbreviations.html
[Directives/UnittestSummary]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/UnittestSummary.html
[Directives/CodeCoverage]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/CodeCoverage.html
[Directives/DocCoverage]: https://pyTooling.github.io/pyTooling.Sphinx/Directives/DocCoverage.html
[Pages/Python]: https://pyTooling.github.io/pyTooling.Sphinx/Pages/Python.html


## Consumers

This layer is used by:

* [pyTooling.GitHub](https://GitHub.com/pyTooling/pyTooling.GitHub) - its Sphinx domain `ghactions` builds on this
  extension, and its documentation uses it.
* 🚧 [pyTooling](https://GitHub.com/pyTooling/pyTooling) - its documentation, which still uses pyTooling's own copy of
  this extension.


## Contributors

* [Patrick Lehmann](https://GitHub.com/Paebbels) (Maintainer)
* [and more...](https://GitHub.com/pyTooling/pyTooling.Sphinx/graphs/contributors)


## License

This Python package (source code) is licensed under [Apache License 2.0](LICENSE.md).  
The accompanying documentation is licensed under [Creative Commons - Attribution 4.0 (CC-BY 4.0)](doc/Doc-License.rst).  
Content of other projects - e.g. GitHub's emoji table from github/gemoji (MIT) - is listed with its license in
[NOTICE.md](NOTICE.md).


-------------------------

SPDX-License-Identifier: Apache-2.0
