{#- Page of a Python module, written by pyTooling.Sphinx.ClassReference. A template of a project extends this one by
    "pyTooling.Sphinx/ClassReference.rst", and replaces blocks. -#}
{%- macro overview(heading, role, entries) %}
{% if entries %}
**{{ heading }}**

{% for entry in entries %}
- :py:{{ role }}:`{{ entry.Name }}`:
  {{ entry.Summary }}

{% endfor %}
{% endif %}
{% endmacro %}
{%- macro describe(heading, directive, entries) %}
{% if entries %}
---------------------

**{{ heading }}**

{% for entry in entries %}
.. {{ directive }}:: {{ entry.Name }}
{% for option in entry.Options %}
   {{ option }}
{% endfor %}

{% if entry.HasDiagram %}
   .. rubric:: Inheritance
   .. inheritance-diagram:: {{ entry.Name }}
      :parts: 1
{% if entry.Name.startswith("_") %}
      :private-bases:
{% endif %}

{% endif %}
{% endfor %}
{% endif %}
{% endmacro %}
{% block title %}
{{ "=" * title|length }}
{{ title }}
{{ "=" * title|length }}

{% endblock %}
{% block description %}
{% if isImported %}
.. automodule:: {{ name }}

{% endif %}
{% endblock %}
{% block modules %}
{% if modules %}
**Submodules**

.. toctree::
   :maxdepth: 1

{% for document in modules %}
   /{{ document }}
{% endfor %}

{% endif %}
{% endblock %}
{% if isImported %}
.. currentmodule:: {{ name }}

{% block overview %}
{% if variables %}
**Variables**

{% for entry in variables %}
- :py:data:`{{ entry.Name }}`
{% endfor %}

{% endif %}
{{ overview("Functions", "func", functions) -}}
{{ overview("Exceptions", "exc", exceptions) -}}
{{ overview("Classes", "class", classes) -}}
{% endblock %}
{% block variables %}
{% if variables %}
---------------------

**Variables**

{% for entry in variables %}
.. autodata:: {{ entry.Name }}
   :annotation:

{% if entry.Value is not none %}
   .. code-block:: text

      {{ entry.Value | indent(6) }}

{% endif %}
{% endfor %}
{% endif %}
{% endblock %}
{% block functions %}
{% if functions %}
---------------------

**Functions**

{% for entry in functions %}
.. autofunction:: {{ entry.Name }}

{% endfor %}
{% endif %}
{% endblock %}
{% block exceptions %}
{{ describe("Exceptions", "autoexception", exceptions) -}}
{% endblock %}
{% block classes %}
{{ describe("Classes", "autoclass", classes) -}}
{% endblock %}
{% endif %}
