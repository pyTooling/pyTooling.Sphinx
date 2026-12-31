.. _ROLE/Copy:

Copying a Snippet
#################

.. grid:: 2

   .. grid-item::
      :columns: 6

      ``:copy:`` writes a snippet as inline literal with a button, which copies it into the clipboard. It's for a single
      line in a text, which isn't worth a code block: :copy:`pip install pyTooling.Sphinx`.

      A code block has a :ref:`button <STYLE/CopyButtons>`, too.

   .. grid-item::
      :columns: 6

      .. code-block:: ReST

         :copy:`pip install pyTooling.Sphinx`

* Only the snippet is copied, without a line break. So a shell doesn't run a pasted command at once.
* Backslashes stay in the snippet, e.g. :copy:`C:\Tools\GHDL\bin`.
* After a click, the button shows a check mark for a moment, and a screen reader says what was copied. If the browser
  doesn't copy the snippet, the button turns red.
* Other formats than HTML have the literal without a button.
