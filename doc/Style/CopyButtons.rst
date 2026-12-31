.. _STYLE/CopyButtons:

Copying Code
############

.. grid:: 2

   .. grid-item::
      :columns: 6

      Each code block has a button, which copies its code into the clipboard. It's shown in the upper right corner,
      while the mouse is above the block. On a touch screen, it's always shown.

      The extension :ref:`sphinx_copybutton <COMPETITORS/CopyButtons>` isn't needed. If it's loaded, its buttons are
      shown, and the ones described here are left out.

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
* Of a **session** only what was entered: the prompts, the outputs and a traceback are left out. A session is a block in
  the language ``console`` or ``pycon``:

.. code-block:: ReST

   .. code-block:: console

      $ pip install pyTooling.Sphinx
      Successfully installed pyTooling.Sphinx

.. code-block:: console

   $ pip install pyTooling.Sphinx
   Successfully installed pyTooling.Sphinx

For a single line in a text, there is role :ref:`:copy: <ROLE/Copy>`.
