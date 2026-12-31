/* Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
   SPDX-License-Identifier: Apache-2.0 */

/* Script of pyTooling.Sphinx: the buttons saving a drawing as SVG or PNG image.

   A drawing is a '<div class="pytooling-drawing">' holding an inline SVG image or a PNG image. If it has the attribute
   'data-save', which is the name of the file without its suffix, this script adds a button per format: an SVG image is
   saved as SVG or PNG image, and a PNG image as it is. The images are created in the browser.

   The browser asks for the place of the file, if it offers a dialog to a page (File System Access API). Else, the file
   is a download. The script 'ZoomBox.js' moves the buttons of a drawing to the ones of its zoom box. */
(() => {
  "use strict";

  /* Pixels of a PNG image per pixel of the page. */
  const PNG_SCALE = 3;

  /* The largest side and area of a PNG image in pixels: browsers can't create larger ones. */
  const PNG_MAXIMUM_SIDE = 16384;
  const PNG_MAXIMUM_AREA = 100000000;

  /* How long a button shows a failure, and how long the browser has time to read a download, in milliseconds. */
  const FAILURE_DURATION =  4000;
  const DOWNLOAD_DURATION = 60000;

  /* The formats by the suffix of their files. */
  const FORMATS = {
    svg: {label: "SVG", type: "image/svg+xml", create: createSVG},
    png: {label: "PNG", type: "image/png",     create: createPNG}
  };

  /* An arrow down to a line. */
  const ICON = '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    + 'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
    + '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>';

  function createSVG(drawing) {
    const text = new XMLSerializer().serializeToString(drawing.querySelector(":scope > svg"));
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

  function createButton(drawing, suffix) {
    const button = document.createElement("button");
    const title =  `Save as ${FORMATS[suffix].label}`;
    button.type =      "button";
    button.className = "pytooling-save";
    button.title =     title;
    button.innerHTML = `${ICON}<span>${FORMATS[suffix].label}</span>`;
    button.setAttribute("aria-label", title);
    button.addEventListener("click", () => save(drawing, suffix).catch((error) => {
      console.error(`pyTooling.Sphinx: ${title} failed.`, error);
      button.classList.add("save-failed");
      button.title = `${title} failed`;
      setTimeout(() => {
        button.classList.remove("save-failed");
        button.title = title;
      }, FAILURE_DURATION);
    }));

    return button;
  }

  /* Before the images are loaded, as the zoom boxes are created afterwards. */
  document.addEventListener("DOMContentLoaded", () => {
    for (const drawing of document.querySelectorAll("div.pytooling-drawing[data-save]")) {
      const suffixes = drawing.querySelector(":scope > svg") === null ? ["png"] : ["svg", "png"];
      const buttons =  document.createElement("div");
      buttons.className = "pytooling-save-buttons";
      buttons.append(...suffixes.map((suffix) => createButton(drawing, suffix)));
      drawing.prepend(buttons);
    }
  });
})();
