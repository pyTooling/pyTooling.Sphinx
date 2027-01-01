/* Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
   SPDX-License-Identifier: Apache-2.0 */

/* Script of pyTooling.Sphinx: the button saving a drawing as SVG or PNG image, or copying it into the clipboard.

   A drawing is a '<div class="pytooling-drawing">' holding an inline SVG image or a PNG image. If it has the attribute
   'data-save', which is the name of the file without its suffix, this script adds a button to the image. A click
   opens a menu with the formats: an SVG image is saved as SVG or PNG image, a PNG image as it is. The last entry copies
   the PNG image into the clipboard. The images are created in the browser.

   A browser offers the clipboard only to a page loaded by HTTPS, from the same computer, or from a disk. Else, the
   entry is left out, and a button with a single format saves the image without a menu.

   The browser asks for the place of the file, if it offers a dialog to a page (File System Access API). Else, the file
   is a download. The script 'ZoomBox.js' moves the button of a drawing to the ones of its zoom box. */
(() => {
  "use strict";

  /* Pixels of a PNG image per pixel of the page. */
  const PNG_SCALE = 3;

  /* The largest side and area of a PNG image in pixels: browsers can't create larger ones. */
  const PNG_MAXIMUM_SIDE = 16384;
  const PNG_MAXIMUM_AREA = 100000000;

  /* The space between the button and its menu, and between the menu and the window's edges, in pixels. */
  const MENU_MARGIN = 3;

  /* The distance of the button from the upper and right edge of the image in pixels: a drawing has an empty edge, and
     the button is inside of what is drawn. And the smallest image it's shown on: a smaller one has it beside. */
  const BUTTON_MARGIN =  17;
  const MINIMUM_WIDTH =  120;
  const MINIMUM_HEIGHT = 60;

  /* A text naming the kind of a box, e.g. '«class»'. */
  const STEREOTYPE = /^\s*«.*»\s*$/;

  /* How long a button shows a copied image, and a failure, and how long the browser has time to read a download, in
     milliseconds. */
  const COPIED_DURATION =   2000;
  const FAILURE_DURATION =  4000;
  const DOWNLOAD_DURATION = 60000;

  /* The formats by the suffix of their files. */
  const FORMATS = {
    svg: {label: "SVG", type: "image/svg+xml", create: createSVG},
    png: {label: "PNG", type: "image/png",     create: createPNG}
  };

  /* An arrow down to a line, and a check mark, which is shown instead, when the image was copied. */
  const SVG = 'aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    + 'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
  const ICON = `<svg class="save-icon" ${SVG}><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>`
    + `<svg class="copied-icon" ${SVG}><path d="M5 12l5 5L20 7"/></svg>`;

  function createSVG(drawing) {
    const image = drawing.querySelector(":scope > svg").cloneNode(true);

    /* The links are relative to the page, so they don't work in a file. */
    image.querySelector(".pytooling-drawing-links")?.remove();

    /* The script 'ZoomBox.js' moves the sticky groups: the file shows them at their place. */
    for (const group of image.querySelectorAll("[class*='pytooling-sticky-'][style]")) {
      group.classList.remove("is-moved");
      group.style.removeProperty("translate");
      if (group.style.length === 0) {
        group.removeAttribute("style");
      }
    }

    const text = new XMLSerializer().serializeToString(image);
    return new Blob(['<?xml version="1.0" encoding="UTF-8"?>\n', text, "\n"], {type: FORMATS.svg.type});
  }

  async function createPNG(drawing) {
    const raster = drawing.querySelector(":scope > img");
    if (raster !== null) {
      return (await fetch(raster.src)).blob();
    }

    const url =   URL.createObjectURL(createSVG(drawing));
    const image = new Image();
    try {
      image.src = url;
      await image.decode();
    } finally {
      URL.revokeObjectURL(url);
    }

    const {width, height} = image;
    const scale =   Math.min(
      PNG_SCALE, PNG_MAXIMUM_SIDE / Math.max(width, height), Math.sqrt(PNG_MAXIMUM_AREA / (width * height))
    );
    const canvas =  document.createElement("canvas");
    canvas.width =  Math.max(1, Math.floor(width * scale));
    canvas.height = Math.max(1, Math.floor(height * scale));

    /* The texts and lines are black in a file, so the background is white. */
    const context =     canvas.getContext("2d");
    context.fillStyle = "white";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);

    const content = await new Promise((resolve) => canvas.toBlob(resolve, FORMATS.png.type));
    if (content === null) {
      throw new Error("The browser can't create the PNG image.");
    }

    return content;
  }

  /* A browser, which doesn't download an image from the disk, shows it in a new tab, so the page stays open. */
  function download(url, name) {
    const link = document.createElement("a");
    link.href =     url;
    link.download = name;
    link.target =   "_blank";
    link.click();
  }

  /* Ask for a place, and write the file there. Returns false, if the browser can't ask. */
  async function writeFile(content, name, suffix) {
    if (window.showSaveFilePicker === undefined) {
      return false;
    }

    const {label, type} = FORMATS[suffix];
    let file;
    try {
      file = await window.showSaveFilePicker({
        suggestedName: name,
        types:         [{description: `${label} image`, accept: {[type]: [`.${suffix}`]}}]
      });
    } catch (error) {
      if (error.name === "AbortError") {  /* The reader closed the dialog. */
        return true;
      }

      return false;  /* E.g. a page in a frame of another site isn't allowed to ask. */
    }

    const stream = await file.createWritable();
    await stream.write(content);
    await stream.close();
    return true;
  }

  async function save(drawing, suffix) {
    const name = `${drawing.dataset.save}.${suffix}`;
    let content;
    try {
      content = await FORMATS[suffix].create(drawing);
    } catch (error) {
      const raster = drawing.querySelector(":scope > img");
      if (raster === null) {
        throw error;
      }

      /* A page opened from a disk can't read its images, but it can link them. */
      download(raster.src, name);
      return;
    }

    if (!await writeFile(content, name, suffix)) {
      const url = URL.createObjectURL(content);
      download(url, name);
      setTimeout(() => URL.revokeObjectURL(url), DOWNLOAD_DURATION);
    }
  }

  /* A page opened from a disk can't read its images, so it can't copy a PNG image. */
  function canCopy(image) {
    return navigator.clipboard?.write !== undefined && window.ClipboardItem !== undefined
      && (image.localName === "svg" || window.location.protocol !== "file:");
  }

  /* Chats and mail programs accept a PNG image, but not an SVG image. The clipboard gets the promise of the image:
     after waiting for the image, a browser wouldn't relate the access to the reader's click anymore. */
  function copy(drawing) {
    return navigator.clipboard.write([new ClipboardItem({[FORMATS.png.type]: createPNG(drawing)})]);
  }

  /* The button of a drawing with its menu. */
  class SaveButton {
    constructor(drawing) {
      this.drawing = drawing;
      this.image =   drawing.querySelector(":scope > svg, :scope > img");
      this.element = document.createElement("div");
      this.element.className = "pytooling-save";

      const suffixes = this.image.localName === "svg" ? ["svg", "png"] : ["png"];
      const isCopied = canCopy(this.image);
      const hasMenu =  suffixes.length > 1 || isCopied;
      this.timer =  null;
      this.title =  hasMenu ? "Save the drawing" : `Save as ${FORMATS[suffixes[0]].label}`;
      if (isCopied) {
        this.title = "Save or copy the drawing";
      }

      this.button = this.createButton("", this.title, () => hasMenu ? this.toggle() : this.save(suffixes[0]));
      this.button.innerHTML = ICON;
      this.element.append(this.button);

      this.menu = null;
      if (hasMenu) {
        this.menu = document.createElement("div");
        this.menu.className = "pytooling-save-menu";
        this.menu.hidden =    true;
        this.menu.append(...suffixes.map((suffix) => {
          const {label} = FORMATS[suffix];
          return this.createButton(label, `Save as ${label}`, () => this.save(suffix));
        }));
        if (isCopied) {
          this.menu.append(this.createButton("Copy PNG", "Copy as PNG into the clipboard", () => this.copy()));
        }

        this.button.setAttribute("aria-expanded", false);
        this.element.append(this.menu);
        this.addListeners();
      }

      /* The button stays at the image, also if the image gets another place, e.g. in a tab, which is opened later. */
      drawing.prepend(this.element);
      new ResizeObserver(() => this.place()).observe(drawing);
    }

    createButton(text, title, action) {
      const button = document.createElement("button");
      button.type =        "button";
      button.title =       title;
      button.textContent = text;
      button.setAttribute("aria-label", title);
      button.addEventListener("click", action);
      return button;
    }

    /* The menu is closed by a click elsewhere, by Esc, and if the page moves, as the menu doesn't move with it. */
    addListeners() {
      document.addEventListener("pointerdown", (event) => {
        if (!this.element.contains(event.target)) {
          this.toggle(false);
        }
      });
      this.element.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !this.menu.hidden) {
          event.stopPropagation();
          this.toggle(false);
          this.button.focus();
        }
      });
      window.addEventListener("scroll", () => this.toggle(false), {passive: true});
      window.addEventListener("resize", () => this.toggle(false));
    }

    /* In the upper right corner of the image, if it doesn't hide a text there. It's only shown, while the mouse is
       above the image. Else, it's beside the image, or above its right edge, if the page has no room beside it: for
       a small image, a PNG image, whose texts aren't known, and on a touch screen, which shows the button always. */
    place() {
      if (this.element.parentElement !== this.drawing) {
        return;  /* It's in a zoom box. */
      }

      const {right, top, width, height} = this.image.getBoundingClientRect();
      const isInside =
        !window.matchMedia("(hover: none)").matches && width >= MINIMUM_WIDTH && height >= MINIMUM_HEIGHT
        && this.isCornerFree(right - BUTTON_MARGIN, top + BUTTON_MARGIN);
      this.element.classList.toggle("is-inside", isInside);
      this.element.style.setProperty("--pyTooling-save-margin", `${BUTTON_MARGIN}px`);

      const edge = isInside ? right - BUTTON_MARGIN : right + this.button.offsetWidth + MENU_MARGIN;
      const free = this.drawing.getBoundingClientRect().right - edge;
      this.element.style.paddingRight = `${Math.max(0, free)}px`;
    }

    /* The button, whose upper right corner is at the position, covers no text. In a large box, e.g. of a class with its
       members, it may cover a stereotype like '«class»', as the drawing is understood without it. */
    isCornerFree(right, top) {
      if (this.image.localName !== "svg") {
        return false;
      }

      const left =   right - this.button.offsetWidth;
      const bottom = top + this.button.offsetHeight;
      const covered = [...this.image.querySelectorAll("text")].filter((text) => {
        const area = text.getBoundingClientRect();
        return area.right > left && area.left < right && area.bottom > top && area.top < bottom;
      });
      if (covered.length === 0) {
        return true;
      }

      return covered.every((text) => STEREOTYPE.test(text.textContent))
        && [...this.image.querySelectorAll("rect, path")].some((box) => {
          const area = box.getBoundingClientRect();
          return area.left <= left && area.right >= right && area.top <= top && area.bottom >= bottom;
        });
    }

    /* The menu is below the button, or above it, if the window has no room below it. */
    toggle(isShown = this.menu.hidden) {
      if (this.menu.hidden === !isShown) {
        return;
      }

      this.menu.hidden = !isShown;
      this.button.setAttribute("aria-expanded", isShown);
      if (isShown) {
        const {left, top, bottom} =         this.button.getBoundingClientRect();
        const {offsetWidth, offsetHeight} = this.menu;
        const isBelow =   bottom + MENU_MARGIN + offsetHeight <= window.innerHeight;
        const rightmost = document.documentElement.clientWidth - offsetWidth - MENU_MARGIN;
        this.menu.style.left = `${Math.max(MENU_MARGIN, Math.min(left, rightmost))}px`;
        this.menu.style.top =  `${isBelow ? bottom + MENU_MARGIN : top - MENU_MARGIN - offsetHeight}px`;
      }
    }

    save(suffix) {
      if (this.menu !== null) {
        this.toggle(false);
      }

      const {label} = FORMATS[suffix];
      save(this.drawing, suffix).catch((error) => this.showFailure(`Saving as ${label} failed`, error));
    }

    copy() {
      this.toggle(false);
      copy(this.drawing).then(
        () => this.showResult("copied", "Copied as PNG", COPIED_DURATION),
        (error) => this.showFailure("Copying as PNG failed", error)
      );
    }

    showFailure(message, error) {
      console.error(`pyTooling.Sphinx: ${message}.`, error);
      this.showResult("save-failed", message, FAILURE_DURATION);
    }

    /* Show a result by a class and the title of the button for a moment; the label tells it to a screen reader. */
    showResult(result, message, duration) {
      clearTimeout(this.timer);
      this.button.classList.remove("copied", "save-failed");
      this.button.classList.add(result);
      this.setTitle(message);
      this.timer = setTimeout(() => {
        this.button.classList.remove(result);
        this.setTitle(this.title);
      }, duration);
    }

    setTitle(title) {
      this.button.title = title;
      this.button.setAttribute("aria-label", title);
    }
  }

  /* Before the images are loaded, as the zoom boxes are created afterwards. */
  document.addEventListener("DOMContentLoaded", () => {
    for (const drawing of document.querySelectorAll("div.pytooling-drawing[data-save]")) {
      new SaveButton(drawing);
    }
  });
})();
