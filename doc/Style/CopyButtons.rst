.. _STYLE/CopyButtons:

Copying Code
############

.. grid:: 2

   .. grid-item::
      :columns: 6

      Each code block has a button, which copies its code into the clipboard. It's shown in the upper right corner,
      while the mouse is above the block. On a touch screen, it's always shown.

      The extension :ref:`sphinx_copybutton <STYLE/CopyButtons/Competitors>` isn't needed. If it's loaded, its buttons
      are shown, and the ones described here are left out.

   .. grid-item::
      :columns: 6

      .. code-block:: Python

         # conf.py
         extensions = [
           "pyTooling.Sphinx"
         ]

         # leave out the buttons
         pyTooling_CopyButtons = False

This is what a button copies:

* The code without **line numbers**, and without the last line break. So a shell doesn't run a pasted command at once.
* Of a **session** only what was entered: the prompts, the outputs and a traceback are left out. If a line ends with a
  backslash, the command is continued in the next line, which is copied, too. A session is a block in the language
  ``console`` or ``pycon``:

.. code-block:: ReST

   .. code-block:: console

      $ pip install pyTooling.Sphinx
      Successfully installed pyTooling.Sphinx

.. code-block:: console

   $ pip install pyTooling.Sphinx
   Successfully installed pyTooling.Sphinx

For a single line in a text, there is role :ref:`:copy: <ROLE/Copy>`.


.. _STYLE/CopyButtons/Competitors:

Competing Solutions
*******************

.. _STYLE/CopyButtons/Competitors/sphinx-copybutton:

sphinx-copybutton
=================

Source: :gh:`sphinx-copybutton <executablebooks/sphinx-copybutton>`, on PyPI as :pypi:`sphinx-copybutton` (last release
2023). Version 0.5.2, compared in January 2027.

.. rubric:: Disadvantages

* It adds buttons to code blocks only. It has no role for a snippet in a text like :ref:`:copy: <ROLE/Copy>`.
* The prompts and outputs of a session are copied, unless a project describes them in :file:`conf.py`.
* A button is only shown, while the mouse is above the block. It stays invisible, when it gets the keyboard focus.

.. rubric:: Standoff

* Both copy the code without line numbers and without the last line break.
* Both work on a page without HTTPS.

.. rubric:: Advantages

* The labels are translated into six further languages.
* The prompts are configurable, e.g. as a regular expression. So a session is recognized in a block of any language, not
  only in ``console`` and ``pycon``.
* If it's configured, a here document in a session is copied, too.
* A CSS selector chooses the blocks, which get a button.
