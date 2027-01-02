/* Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
   SPDX-License-Identifier: Apache-2.0 */

/* Script of pyTooling.Sphinx: the copy buttons of the 'copy' role, the 'unicode-table' directive and the code blocks.

   A copy button is a '<button class="pytooling-copy">', whose attribute 'data-copy' holds the text it copies. Attribute
   'data-name' is optional: how a status message calls the text, if it's too long to be read out. A click
   copies the text into the clipboard; the button shows a check mark for a moment, or the stylesheet's failure colour,
   and a status message tells a screen reader what was copied. One listener on the document serves every button. */
(() => {
  "use strict";

  /* How long a button shows that it copied its text, in milliseconds. */
  const FEEDBACK_DURATION = 2000;

  /* The live region announcing the result to a screen reader, created on the first click. */
  let statusRegion = null;

  /* Announce a message to a screen reader. */
  function announce(message) {
    if (statusRegion === null) {
      statusRegion = document.createElement("span");
      statusRegion.className = "pytooling-copy-status";
      statusRegion.setAttribute("role", "status");
      document.body.appendChild(statusRegion);
    }
    statusRegion.textContent = message;
  }

  /* Show a result - class 'copied' or 'copy-failed' - on a button for a moment, and announce it. */
  function showResult(button, result, message) {
    clearTimeout(button.pytoolingCopyTimer);
    button.classList.remove("copied", "copy-failed");
    button.classList.add(result);
    announce(message);
    button.pytoolingCopyTimer = setTimeout(() => button.classList.remove(result), FEEDBACK_DURATION);
  }

  /* The clipboard is available to a secure context only: a page served by HTTPS or from localhost. Elsewhere, the
     browser copies a selected text. */
  async function copy(text) {
    if (navigator.clipboard !== undefined) {
      return navigator.clipboard.writeText(text);
    }

    const active = document.activeElement;
    const area =   document.createElement("textarea");
    area.value =     text;
    area.className = "pytooling-copy-status";
    document.body.appendChild(area);
    area.select();
    const isCopied = document.execCommand("copy");
    area.remove();
    active?.focus({preventScroll: true});
    if (!isCopied) {
      throw new Error("The browser doesn't copy the text.");
    }
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest("button.pytooling-copy");
    if (button === null) {
      return;
    }

    /* A heading can be a link to the table of contents, which a click on its button doesn't follow. */
    event.preventDefault();

    const text = button.dataset.copy;
    const name = button.dataset.name ?? text;
    copy(text).then(
      () => showResult(button, "copied", `Copied ${name}`),
      () => showResult(button, "copy-failed", `Copying ${name} failed.`)
    );
  });
})();

/* Script of pyTooling.Sphinx: the box explaining a report table.

   The browser opens and closes the box '<span popover class="report-info-box">' by a click on its button
   '<button popovertarget="...">'. This script puts it below the header of the table, at the right edge, so it hides no
   title of a column. In a zoom box, the button isn't in the table, so the box is below the button. Without the script,
   the box is in the middle of the window. */
(() => {
  "use strict";

  /* The space between a box and its button, and between a box and the window's edges, in pixels. */
  const MARGIN = 6;

  /* The event doesn't bubble, so it's caught on its way down. */
  document.addEventListener("toggle", (event) => {
    const box = event.target;
    if (!(box instanceof Element) || !box.matches("span.report-info-box") || event.newState !== "open") {
      return;
    }

    const button =    document.querySelector(`button[popovertarget="${box.id}"]`);
    const header =    button.closest("thead");
    const edges =     (header ?? button).getBoundingClientRect();
    const left =      header === null ? edges.left : edges.right - box.offsetWidth;
    const rightmost = document.documentElement.clientWidth - box.offsetWidth - MARGIN;
    const lowest =    window.innerHeight - box.offsetHeight - MARGIN;
    box.style.inset =  "auto";
    box.style.margin = "0";
    box.style.left =   `${Math.max(MARGIN, Math.min(left, rightmost))}px`;
    box.style.top =    `${Math.max(MARGIN, Math.min(edges.bottom + MARGIN, lowest))}px`;
  }, true);

  /* The box doesn't move with the page. */
  window.addEventListener("scroll", () => {
    for (const box of document.querySelectorAll("span.report-info-box:popover-open")) {
      box.hidePopover();
    }
  }, {passive: true});
})();

/* Script of pyTooling.Sphinx: the boxes of abbreviations and of a dependency table's notes.

   A box is a '<span role="tooltip">', which the stylesheet shows below its sign - an '<abbr>' or a note's sign - while
   the sign is hovered or has the keyboard focus. The stylesheet positions it absolutely, so an ancestor clipping its
   overflow clips the box: e.g. the '<div class="wy-table-responsive">', which the Read the Docs theme wraps around
   every table. When a box is shown, the script positions it fixed, relative to the viewport, below its sign; the box
   moves left, if it overflows the viewport's right edge, and above the sign, if it overflows the bottom edge. */
(() => {
  "use strict";

  /* The signs, each holding its box as a child. */
  const SIGNS = "abbr.pytooling-abbreviation, span.pytooling-finding, span.pytooling-justification";

  /* The space kept between a box and the viewport's edges, in pixels. */
  const VIEWPORT_MARGIN = 8;

  /* The sign, whose box is shown, or null. */
  let shownSign = null;

  /* The box of a sign. */
  function boxOf(sign) {
    return sign.querySelector(":scope > span[role='tooltip']");
  }

  /* Position a sign's box fixed, below the sign, inside the viewport; a hidden box is left as it is. */
  function place(sign) {
    const box = boxOf(sign);
    if (box === null || getComputedStyle(box).display === "none") {
      return;
    }

    const signRect = sign.getBoundingClientRect();
    box.style.position = "fixed";
    box.style.left =     `${signRect.left}px`;
    box.style.top =      `${signRect.bottom}px`;

    const boxRect =    box.getBoundingClientRect();
    const rightEdge =  document.documentElement.clientWidth - VIEWPORT_MARGIN;
    const bottomEdge = document.documentElement.clientHeight - VIEWPORT_MARGIN;
    if (boxRect.right > rightEdge) {
      box.style.left = `${Math.max(VIEWPORT_MARGIN, rightEdge - boxRect.width)}px`;
    }

    if (boxRect.bottom > bottomEdge && signRect.top - boxRect.height >= VIEWPORT_MARGIN) {
      box.style.top = `${signRect.top - boxRect.height}px`;
    }
  }

  /* Position the box of the sign, which an event entered, after the stylesheet showed it. */
  function show(sign) {
    shownSign = sign;
    requestAnimationFrame(() => {
      if (shownSign === sign) {
        place(sign);
      }
    });
  }

  document.addEventListener("mouseover", (event) => {
    const sign = event.target.closest(SIGNS);
    if (sign !== null) {
      show(sign);
    }
  });

  /* An abbreviation's link takes the keyboard focus; a note's sign takes it itself. */
  document.addEventListener("focusin", (event) => {
    const sign = event.target.matches(SIGNS) ? event.target : event.target.querySelector(SIGNS);
    if (sign !== null) {
      show(sign);
    }
  });

  /* A scrolled page or table moves the sign, but not the fixed box. */
  document.addEventListener("scroll", () => {
    if (shownSign !== null) {
      place(shownSign);
    }
  }, {capture: true, passive: true});
})();
