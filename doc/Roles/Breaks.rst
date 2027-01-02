.. _ROLE/Breaks:

Line break and horizontal rule
##############################

.. grid:: 2

   .. grid-item::
      :columns: 6

      ``|br|`` is a line break, ``|hr|`` a horizontal rule - in HTML **and** in LaTeX. They are substitutions,
      appended to ``rst_prolog``, and delegate to the roles ``:br:`` and ``:hr:``. ``|degree|`` writes a degree sign.
      The prolog also includes docutils' substitution files ``isonum.txt`` and ``mmlalias.txt`` (``|rarr|``,
      ``|copy|``, ...). A substitution or file the project's own prolog defines already isn't added a second time.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         :param value: The first line. |br|
                       The second line.


.. _ROLE/Breaks/Competitors:

Competing Solutions
*******************

.. _ROLE/Breaks/Competitors/docutils:

Raw Text of docutils
====================

Source: the directive `raw <https://docutils.sourceforge.io/docs/ref/rst/directives.html#raw-data-pass-through>`__ of
docutils. Version 0.23.2, compared in January 2027.

.. rubric:: Disadvantages

* A line break written with ``raw`` is written once per output format - ``html`` and ``latex``.

.. rubric:: Standoff

* Both are usually written as a short substitution like ``|br|``.

.. rubric:: Advantages

* No extension is needed.
* It writes any code of an output format, not only breaks.
