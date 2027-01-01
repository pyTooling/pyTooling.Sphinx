/* Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
   SPDX-License-Identifier: Apache-2.0 */

/* Script of pyTooling.Sphinx: the copy buttons of the code blocks.

   Each highlighted block gets a '<button class="pytooling-copy">', whose attribute 'data-copy' holds the block's code.
   The script 'pyTooling.js' copies it on a click. The configuration value 'pyTooling_CopyButtons' switches this script
   off. */
(() => {
  "use strict";

  /* The highlighted blocks, the line numbers, and the prompts in a session of a shell or an interpreter, as Pygments
     classifies them. */
  const BLOCKS =       "div.highlight > pre";
  const LINE_NUMBERS = ".linenos";
  const PROMPTS =      ".gp";

  /* Replaces a prompt, while the lines of a session are read. */
  const MARK = "\u0000";

  /* Two sheets of paper, and a check mark, which is shown instead, when the code was copied. */
  const SVG = 'aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 24 24" fill="none" '
    + 'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
  const ICONS = `<svg class="copy-icon" ${SVG}><rect x="8" y="8" width="12" height="12" rx="2"/>`
    + '<path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/></svg>'
    + `<svg class="copied-icon" ${SVG}><path d="M5 12l5 5L20 7"/></svg>`;

  /* The code of a block without line numbers; of a session only what was entered: the text behind the prompts, and the
     lines continuing a command, whose line ends with a backslash. */
  function codeOf(block) {
    const copy = block.cloneNode(true);
    for (const element of copy.querySelectorAll(LINE_NUMBERS)) {
      element.remove();
    }

    const prompts = copy.querySelectorAll(PROMPTS);
    for (const element of prompts) {
      element.textContent = MARK;
    }

    let code = copy.textContent;
    if (prompts.length > 0) {
      const entered = [];
      let isContinued = false;
      for (const line of code.split("\n")) {
        if (isContinued || line.includes(MARK)) {
          entered.push(line.slice(line.indexOf(MARK) + 1));
          isContinued = line.endsWith("\\");
        }
      }

      code = entered.join("\n");
    }

    /* Without the last line break, a shell doesn't run a pasted command at once. */
    return code.replace(/\n+$/, "");
  }

  document.addEventListener("DOMContentLoaded", () => {
    for (const block of document.querySelectorAll(BLOCKS)) {
      const button = document.createElement("button");
      button.type =         "button";
      button.className =    "pytooling-copy pytooling-copy-code";
      button.title =        "Copy the code";
      button.innerHTML =    ICONS;
      button.dataset.copy = codeOf(block);
      button.dataset.name = "the code";
      button.setAttribute("aria-label", button.title);
      block.after(button);
    }
  });
})();
