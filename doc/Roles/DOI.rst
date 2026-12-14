.. _ROLE/DOI:

Digital Object Identifiers
##########################

.. grid:: 2

   .. grid-item::
      :columns: 6

      ``:doi:`` links a Digital Object Identifier (DOI) - the persistent identifier of a paper, a book or a data set -
      to its resolver at ``https://doi.org/``: :doi:`10.1109/32.221135`. The link text is ``doi:`` and the identifier,
      as DOIs are cited; an explicit title replaces it: :doi:`Gansner et al. <10.1109/32.221135>`.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         :doi:`10.1109/32.221135`
         :doi:`Gansner et al. <10.1109/32.221135>`

The role checks an identifier for a DOI's form - ``10.``, the registrant code of four or more digits (optionally with
``.``-separated subdivisions), ``/`` and a suffix. An identifier of another form, like ``doi:10.1109/32.221135`` (the
prefix belongs into the link text, not into the role) is reported as a warning and written as text.

Whether a DOI exists is checked by Sphinx' ``linkcheck`` builder, like every other external link: the resolver answers
an unknown DOI with *404 Not Found*.

.. code-block:: Bash

   sphinx-build -b linkcheck doc doc/_build/linkcheck

The links are references like any other: the HTML builder writes them with the CSS class ``doi``, the LaTeX builder as
``\sphinxhref`` (Sphinx' wrapper of ``\href``).
