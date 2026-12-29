/* Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany
   SPDX-License-Identifier: Apache-2.0 */

/* Script of pyTooling.Sphinx: the boxes of the 'pytooling:zoom-box' directive, whose content a reader zooms and moves.

   A box is a '<div class="pytooling-zoom">' holding the view '<div class="pytooling-zoom-view">', which holds the
   content '<div class="pytooling-zoom-content">'. Without this script, the view is a scrollable part of the page. The
   script adds the buttons and the overview, and moves the content by a CSS transformation, so any content can be in a
   box: an inline SVG image, a raster image, a table or a graph.

   Attribute 'data-movement' says how far the content moves: 'free' - a diagram, which can be moved partly out of the
   view - or 'limited' - a table, whose edges stay at the view's edges. A free content starts as a whole, a limited one
   at its original size, showing its top left corner. */
(() => {
  "use strict";

  /* Factor of a click on a zoom button, of a double click, and of a wheel's step per pixel. */
  const ZOOM_STEP =    1.25;
  const ZOOM_DOUBLE =  2;
  const ZOOM_WHEEL =   0.002;

  /* The largest scale, and how much smaller than the whole content a free content gets. */
  const MAXIMUM_SCALE = 20;
  const MINIMUM_RATIO = 0.5;

  /* The largest scale showing a whole small content in full size. */
  const FULL_SIZE_SCALE = 4;

  /* Height of a box without option ':height:' in pixels: as high as its content within these limits. */
  const MINIMUM_HEIGHT = 200;
  const MAXIMUM_HEIGHT = 480;

  /* The pixels of a line and of a page, if a wheel counts lines or pages. */
  const WHEEL_LINE = 20;
  const WHEEL_PAGE = 400;

  /* The part of the view a slide button moves the content by. */
  const SLIDE_PART = 0.25;

  /* The pixels of a free content, which stay visible. */
  const VISIBLE_REST = 40;

  /* The pixels a pointer moves, before a click becomes a movement; a click on a link isn't one. */
  const DRAG_THRESHOLD = 4;

  /* The largest size of the overview in pixels, its smallest width, and the largest part of the view it covers. */
  const OVERVIEW_WIDTH =         300;
  const OVERVIEW_HEIGHT =        220;
  const OVERVIEW_MINIMUM_WIDTH = 80;
  const OVERVIEW_PART =          0.6;

  /* Distance of the overview from the view's edges in pixels, as in the stylesheet. */
  const OVERVIEW_MARGIN = 8;

  /* The paths of the buttons' icons, in a box of 24 by 24. */
  const ICONS = {
    enlarge:  "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
    minimize: "M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5",
    up:       "M6 15l6-6 6 6",
    down:     "M6 9l6 6 6-6",
    left:     "M15 6l-6 6 6 6",
    right:    "M9 6l6 6-6 6",
    zoomIn:   "M12 5v14M5 12h14",
    zoomOut:  "M5 12h14",
    restore:  "M5 5v5h5M5.5 10a7.5 7.5 0 1 1-1 4",
    overview: "M4 5h16v14H4zM12 12h8v7h-8z",
    columns:  "M3 5v14M21 5v14M6 12h12M9 9l-3 3 3 3M15 9l3 3-3 3",
    rows:     "M5 3h14M5 21h14M12 6v12M9 9l3-3 3 3M9 15l3 3 3-3"
  };

  /* The buttons, row by row: name of the icon, title, and what a click does. */
  const BUTTONS = [
    ["enlarge",  "Full size (f)",      (box) => box.toggleFullSize()],
    ["up",       "Slide up (\u2191)",       (box) => box.slide(0, 1)],
    ["zoomIn",   "Zoom in (+)",        (box) => box.zoom(ZOOM_STEP)],
    ["left",     "Slide left (\u2190)",     (box) => box.slide(1, 0)],
    ["restore",  "Restore (0)",        (box) => box.restore()],
    ["right",    "Slide right (\u2192)",    (box) => box.slide(-1, 0)],
    ["overview", "Overview (o)",       (box) => box.toggleOverview()],
    ["down",     "Slide down (\u2193)",     (box) => box.slide(0, -1)],
    ["zoomOut",  "Zoom out (-)",       (box) => box.zoom(1 / ZOOM_STEP)]
  ];

  /* More buttons of a limited content. */
  const FIT_BUTTONS = [
    ["columns", "Fit all columns (c)", (box) => box.fit("columns")],
    ["rows",    "Fit all rows (r)",    (box) => box.fit("rows")]
  ];

  /* The buttons of a limited content in one row: above the view, as they would always cover the same part of it. */
  const ROW = [
    "restore", "zoomOut", "zoomIn", "columns", "rows", "left", "right", "up", "down", "overview", "enlarge"
  ];

  /* The keys, while the view has the focus. */
  const KEYS = {
    "f":          (box) => box.toggleFullSize(),
    "o":          (box) => box.toggleOverview(),
    "0":          (box) => box.restore(),
    "+":          (box) => box.zoom(ZOOM_STEP),
    "-":          (box) => box.zoom(1 / ZOOM_STEP),
    "ArrowUp":    (box) => box.slide(0, 1),
    "ArrowDown":  (box) => box.slide(0, -1),
    "ArrowLeft":  (box) => box.slide(1, 0),
    "ArrowRight": (box) => box.slide(-1, 0),
    "c":          (box) => box.fit("columns"),
    "r":          (box) => box.fit("rows")
  };

  /* The largest part of the view covered by the sticky rows, and by the sticky columns: more, and they move along. */
  const STICKY_PART = 0.5;

  function limit(value, minimum, maximum) {
    return Math.min(maximum, Math.max(minimum, value));
  }

  function createElement(name, className, parent) {
    const element = document.createElement(name);
    element.className = className;
    parent.appendChild(element);
    return element;
  }

  function icon(name) {
    return '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
      + `stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${ICONS[name]}"/></svg>`;
  }

  /* The sticky parts of a table: the header rows, unless the table has the class 'no-sticky-header', the last rows with
     the class 'sticky-footer', and the first columns with the class 'sticky-columns'. A number behind the class, like
     'sticky-footer-2', is the number of rows or columns. They stay at the view's edges, while the table is moved. */
  class StickyParts {
    constructor(table, content) {
      const rows =        table.tBodies.length > 0 ? [...table.tBodies[table.tBodies.length - 1].rows] : [];
      const footerCount = this.countOf(table, "sticky-footer");

      this.table =   table;
      this.content = content;
      this.header =  table.classList.contains("no-sticky-header") ? null : table.tHead;
      this.footer =  footerCount > 0 && footerCount < rows.length ? rows.slice(-footerCount) : [];
      this.columns = this.cellsOf(table, this.countOf(table, "sticky-columns"));

      this.header?.classList.add("pytooling-zoom-sticky");
      this.footer[0]?.classList.add("pytooling-zoom-sticky-footer");
      /* An upper row lies above the lower ones, as one of its cells can span them. */
      for (const [index, row] of this.footer.entries()) {
        row.classList.add("pytooling-zoom-sticky");
        row.style.zIndex = 1 + this.footer.length - index;
      }
      for (const cell of this.columns) {
        cell.classList.add("pytooling-zoom-sticky-cell");
      }

      /* Position of the table in the content, and the sizes, all at scale 1. */
      const contentRectangle = content.getBoundingClientRect();
      const tableRectangle =   table.getBoundingClientRect();
      this.left =         tableRectangle.left - contentRectangle.left;
      this.top =          tableRectangle.top - contentRectangle.top;
      this.width =        table.offsetWidth;
      this.height =       table.offsetHeight;
      this.headerHeight = this.header?.offsetHeight ?? 0;
      this.footerHeight = this.footer.reduce((sum, row) => sum + row.offsetHeight, 0);
      const rightEdges =  this.columns.map((cell) => cell.getBoundingClientRect().right - tableRectangle.left);
      this.columnsWidth = Math.max(0, ...rightEdges);
      for (const [index, cell] of this.columns.entries()) {
        cell.classList.toggle("pytooling-zoom-sticky-edge", rightEdges[index] > this.columnsWidth - 1);
      }
    }

    /* The number behind a class of the table; 1 for the class without a number, and 0 without the class. */
    countOf(table, name) {
      for (const tableClass of table.classList) {
        const match = tableClass.match(/^(.+?)(?:-(\d+))?$/);
        if (match[1] === name) {
          return Number(match[2] ?? 1);
        }
      }

      return 0;
    }

    /* The cells in the first columns of all rows. A cell can span columns, and rows, in which the following cells are
       further to the right. A cell reaching beyond the first columns isn't sticky. */
    cellsOf(table, count) {
      const cells = [];
      for (const section of [table.tHead, ...table.tBodies, table.tFoot]) {
        const spans = [];  /* Number of further rows, in which a cell above covers the column. */
        for (const row of section?.rows ?? []) {
          let column = 0;
          for (const cell of row.cells) {
            while ((spans[column] ?? 0) > 0) {
              spans[column++]--;
            }

            for (let i = 0; i < cell.colSpan; i++) {
              spans[column + i] = cell.rowSpan - 1;
            }

            column += cell.colSpan;
            if (column <= count) {
              cells.push(cell);
            }
          }

          for (; column < spans.length; column++) {
            spans[column] = Math.max((spans[column] ?? 0) - 1, 0);
          }
        }
      }

      return cells;
    }

    /* Move the parts to the edges of the view, whose size and position are given in the content's coordinates. */
    show(left, top, width, height) {
      const fitsRows =    this.headerHeight + this.footerHeight <= height * STICKY_PART;
      const fitsColumns = this.columnsWidth <= width * STICKY_PART;
      const lastY =       this.height - this.headerHeight - this.footerHeight;
      const y =           fitsRows ? limit(top - this.top, 0, lastY) : 0;
      const x =           fitsColumns ? limit(left - this.left, 0, this.width - this.columnsWidth) : 0;
      const footerY =     fitsRows ? limit(top + height - this.top - this.height, -lastY, 0) : 0;

      this.move(this.header, 0, y);
      for (const row of this.footer) {
        this.move(row, 0, footerY);
      }
      for (const cell of this.columns) {
        this.move(cell, x, 0);
      }
    }

    move(element, x, y) {
      if (element !== null) {
        element.style.transform = x === 0 && y === 0 ? "" : `translate(${x}px, ${y}px)`;
        element.classList.toggle("is-moved", x !== 0 || y !== 0);
      }
    }
  }

  class ZoomBox {
    constructor(element) {
      this.element =   element;
      this.view =      element.querySelector(":scope > .pytooling-zoom-view");
      this.content =   this.view.querySelector(":scope > .pytooling-zoom-content");
      this.isLimited = element.dataset.movement === "limited";

      this.width =         0;      /* Size of the content at scale 1; 0 until it's measured. */
      this.height =        0;
      this.scale =         1;
      this.x =             0;      /* Position of the content's top left corner in the view. */
      this.y =             0;
      this.isUntouched =   true;   /* The reader didn't zoom or move since the start or a restore. */
      this.overviewState = null;   /* The reader's choice, or null: shown, if a part of the content is hidden. */
      this.overviewWidth = null;   /* Width of the overview set by the reader. */
      this.overviewX =     0;      /* Offset of the overview from the bottom right corner, set by the reader. */
      this.overviewY =     0;
      this.fitted =        null;   /* 'columns' or 'rows', while the content is fitted to the view. */
      this.pointers =      new Map();
      this.dragged =       0;
      this.anchor =        null;   /* Start of a text selected together with Shift. */

      /* A box in a closed tab or dropdown has no size: it's measured when it gets one. */
      new ResizeObserver(() => this.resize()).observe(element);
    }

    /* Measure the content, and add the buttons and the overview. */
    initialize() {
      this.element.classList.add("is-active");
      this.width =  this.content.offsetWidth;
      this.height = this.content.offsetHeight;
      if (this.element.style.getPropertyValue("--pyTooling-zoom-height") === "") {
        const scale = this.isLimited ? 1 : Math.min(1, this.view.clientWidth / this.width);
        const height = limit(Math.ceil(this.height * scale), MINIMUM_HEIGHT, MAXIMUM_HEIGHT);
        this.element.style.setProperty("--pyTooling-zoom-height", `${height}px`);
      }

      this.addButtons();
      this.addOverview();
      this.addListeners();
      this.tables = [...this.content.querySelectorAll("table")].map((table) => new StickyParts(table, this.content));
      this.viewWidth =  this.view.clientWidth;
      this.viewHeight = this.view.clientHeight;
      this.restore();
    }

    addButtons() {
      const buttons = this.isLimited ? [...BUTTONS, ...FIT_BUTTONS] : [...BUTTONS];
      this.bar =      createElement("div", "pytooling-zoom-buttons", this.element);
      if (this.isLimited) {
        buttons.sort(([first], [second]) => ROW.indexOf(first) - ROW.indexOf(second));
      }

      this.buttons = {};
      for (const [name, title, action] of buttons) {
        const button = createElement("button", `pytooling-zoom-button-${name}`, this.bar);
        button.type =      "button";
        button.title =     title;
        button.innerHTML = icon(name);
        button.setAttribute("aria-label", title);
        button.addEventListener("click", () => action(this));
        this.buttons[name] = button;
      }

      this.scaleLabel = createElement("div", "pytooling-zoom-scale", this.isLimited ? this.bar : this.element);
    }

    addOverview() {
      this.overview = createElement("div", "pytooling-zoom-overview", this.element);
      this.overview.setAttribute("aria-hidden", "true");
      this.title =             createElement("div", "pytooling-zoom-overview-title", this.overview);
      this.title.textContent = "Overview";
      this.handle =            createElement("div", "pytooling-zoom-overview-handle", this.overview);
      this.handle.title =      "Resize the overview";
      this.map =               createElement("div", "pytooling-zoom-map", this.overview);

      /* A copy's references, e.g. to a gradient, find the original's IDs, which have to stay unique. */
      this.copy =           this.content.cloneNode(true);
      this.copy.className = "pytooling-zoom-copy";
      this.copy.inert =     true;
      for (const element of [this.copy, ...this.copy.querySelectorAll("[id]")]) {
        element.removeAttribute("id");
      }

      this.copy.style.width = `${this.width}px`;
      this.map.appendChild(this.copy);
      this.frame = createElement("div", "pytooling-zoom-frame", this.map);
    }

    addListeners() {
      const view = this.view;
      view.tabIndex = 0;
      view.setAttribute("role", "region");
      view.setAttribute("aria-label", "Zoomable content");

      /* The wheel scrolls the page, or in full size the content: sideways together with Shift. With Ctrl, it zooms. */
      view.addEventListener("wheel", (event) => {
        if (!event.ctrlKey && !this.isFullSize()) {
          return;
        }

        event.preventDefault();
        const unit =   [1, WHEEL_LINE, WHEEL_PAGE][event.deltaMode];
        const deltaX = event.deltaX * unit;
        const deltaY = event.deltaY * unit;
        if (event.ctrlKey) {
          this.zoom(Math.exp(-deltaY * ZOOM_WHEEL), this.positionOf(event));
        } else if (event.shiftKey && deltaX === 0) {
          this.move(-deltaY, 0);
        } else {
          this.move(-deltaX, -deltaY);
        }
      }, {passive: false});

      view.addEventListener("dblclick", (event) => {
        if (event.target.closest("a") === null) {
          this.zoom(event.shiftKey ? 1 / ZOOM_DOUBLE : ZOOM_DOUBLE, this.positionOf(event));
        }
      });

      view.addEventListener("dragstart", (event) => event.preventDefault());

      /* The browser would extend an old selection, wherever it is on the page. */
      view.addEventListener("mousedown", (event) => {
        if (event.shiftKey) {
          event.preventDefault();
          view.focus({preventScroll: true});
        }
      });

      view.addEventListener("pointerdown", (event) => this.pointerDown(event));
      view.addEventListener("pointermove", (event) => this.pointerMove(event));
      view.addEventListener("pointerup", (event) => this.pointerUp(event));
      view.addEventListener("pointercancel", (event) => this.pointerUp(event));

      /* One finger scrolls the page, two fingers zoom and move the content; in full size, one finger moves it. */
      view.addEventListener("touchmove", (event) => {
        if (event.touches.length > 1 || this.isFullSize()) {
          event.preventDefault();
        }
      }, {passive: false});

      /* The end of a movement on a link doesn't follow the link. */
      view.addEventListener("click", (event) => {
        if (this.dragged >= DRAG_THRESHOLD) {
          event.preventDefault();
          event.stopPropagation();
        }
      }, true);

      view.addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey) {
          return;
        }

        if (event.key === "Escape" && this.isFullSize()) {
          this.toggleFullSize();
        } else if (event.key in KEYS) {
          event.preventDefault();
          KEYS[event.key](this);
        }
      });

      /* The browser scrolls the view to a focused link or a target: move the content instead. */
      view.addEventListener("scroll", () => {
        if (view.scrollLeft !== 0 || view.scrollTop !== 0) {
          const [x, y] = [view.scrollLeft, view.scrollTop];
          view.scrollTo(0, 0);
          this.move(-x, -y);
        }
      });

      this.element.addEventListener("fullscreenchange", () => this.showFullSize());

      this.map.addEventListener("pointerdown", (event) => {
        this.map.setPointerCapture(event.pointerId);
        this.jump(event);
      });
      this.map.addEventListener("pointermove", (event) => {
        if (event.buttons !== 0) {
          this.jump(event);
        }
      });

      /* The title moves the overview, e.g. away from a detail below it. */
      let grip = [0, 0];
      this.title.addEventListener("pointerdown", (event) => {
        this.title.setPointerCapture(event.pointerId);
        grip = [event.clientX - this.overviewX, event.clientY - this.overviewY];
      });
      this.title.addEventListener("pointermove", (event) => {
        if (event.buttons !== 0) {
          this.overviewX = event.clientX - grip[0];
          this.overviewY = event.clientY - grip[1];
          this.showOverview();
        }
      });

      /* The overview's bottom right corner is fixed, so its width grows to the left. */
      this.handle.addEventListener("pointerdown", (event) => this.handle.setPointerCapture(event.pointerId));
      this.handle.addEventListener("pointermove", (event) => {
        if (event.buttons !== 0) {
          this.overviewWidth = this.map.getBoundingClientRect().right - event.clientX;
          this.show();
        }
      });
    }

    /* Position of a pointer in the view. */
    positionOf(event) {
      const rectangle = this.view.getBoundingClientRect();
      return [event.clientX - rectangle.left, event.clientY - rectangle.top];
    }

    pointerDown(event) {
      if (event.button !== 0) {
        return;
      }

      /* Together with Shift, the pointer selects text. */
      this.view.classList.toggle("is-selecting", event.shiftKey);
      if (event.shiftKey) {
        this.anchor = this.caretOf(event);
        return;
      }

      if (this.pointers.size === 0) {
        this.dragged = 0;
      }
      this.pointers.set(event.pointerId, this.positionOf(event));
    }

    /* Position of a pointer in the text, or null. */
    caretOf(event) {
      return document.caretPositionFromPoint?.(event.clientX, event.clientY) ?? null;
    }

    pointerMove(event) {
      if (this.anchor !== null) {
        const caret = this.caretOf(event);
        if (caret !== null && this.view.contains(caret.offsetNode)) {
          getSelection().setBaseAndExtent(this.anchor.offsetNode, this.anchor.offset, caret.offsetNode, caret.offset);
        }
        return;
      }

      const old = this.pointers.get(event.pointerId);
      if (old === undefined || (event.pointerType === "touch" && this.pointers.size === 1 && !this.isFullSize())) {
        return;
      }

      const position = this.positionOf(event);
      this.dragged += Math.hypot(position[0] - old[0], position[1] - old[1]);
      this.pointers.set(event.pointerId, position);
      if (this.dragged < DRAG_THRESHOLD) {
        return;
      }

      this.view.setPointerCapture(event.pointerId);
      this.view.classList.add("is-moving");
      const other = [...this.pointers].find(([pointerId]) => pointerId !== event.pointerId);
      if (other === undefined) {
        this.move(position[0] - old[0], position[1] - old[1]);
        return;
      }

      /* Two fingers: their distance zooms, their center moves. */
      const [x, y] =      other[1];
      const oldDistance = Math.hypot(old[0] - x, old[1] - y);
      const distance =    Math.hypot(position[0] - x, position[1] - y);
      this.move((position[0] - old[0]) / 2, (position[1] - old[1]) / 2);
      if (oldDistance > 0) {
        this.zoom(distance / oldDistance, [(position[0] + x) / 2, (position[1] + y) / 2]);
      }
    }

    pointerUp(event) {
      this.anchor = null;
      this.pointers.delete(event.pointerId);
      if (this.pointers.size === 0) {
        this.view.classList.remove("is-moving");
      }
    }

    /* The scale, at which the view shows the whole content. */
    wholeScale() {
      const largest = this.isFullSize() && !this.isLimited ? FULL_SIZE_SCALE : 1;
      return Math.min(largest, this.viewWidth / this.width, this.viewHeight / this.height);
    }

    restore() {
      this.scale = this.isLimited ? 1 : this.wholeScale();
      this.x =     this.isLimited ? 0 : (this.viewWidth - this.width * this.scale) / 2;
      this.y =     this.isLimited ? 0 : (this.viewHeight - this.height * this.scale) / 2;
      this.isUntouched =   true;
      this.fitted =        null;
      this.overviewX =     0;
      this.overviewY =     0;
      this.overviewState = this.element.dataset.overview === "hidden" ? false : null;
      this.show();
    }

    /* Zoom by a factor around a position in the view, by default its center. */
    zoom(factor, position = [this.viewWidth / 2, this.viewHeight / 2]) {
      const minimum = this.isLimited ? this.wholeScale() : this.wholeScale() * MINIMUM_RATIO;
      const scale =   limit(this.scale * factor, minimum, MAXIMUM_SCALE);
      const ratio =   scale / this.scale;
      this.scale =    scale;
      this.x =        position[0] - (position[0] - this.x) * ratio;
      this.y =        position[1] - (position[1] - this.y) * ratio;
      this.isUntouched = false;
      this.fitted =      null;
      this.show();
    }

    /* Show all columns or all rows of a limited content, at most in the original size, and keep the shown rows or
       columns. */
    fit(what) {
      if (!this.isLimited) {
        return;
      }

      const scale = what === "columns" ? this.viewWidth / this.width : this.viewHeight / this.height;
      this.zoom(Math.min(1, scale) / this.scale, [0, 0]);
      this.fitted = what;
    }

    move(x, y) {
      this.x += x;
      this.y += y;
      this.isUntouched = false;
      this.show();
    }

    slide(x, y) {
      this.move(x * this.viewWidth * SLIDE_PART, y * this.viewHeight * SLIDE_PART);
    }

    /* Show the part of the content, whose copy in the overview is below the pointer. */
    jump(event) {
      const rectangle = this.map.getBoundingClientRect();
      const ratio =     this.scale / this.mapScale;
      this.x = this.viewWidth / 2 - (event.clientX - rectangle.left) * ratio;
      this.y = this.viewHeight / 2 - (event.clientY - rectangle.top) * ratio;
      this.isUntouched = false;
      this.show();
    }

    toggleOverview() {
      this.overviewState = !this.isOverviewShown();
      this.show();
    }

    isFullSize() {
      return document.fullscreenElement === this.element || this.element.classList.contains("is-maximized");
    }

    /* Full size is the whole screen, or the browser's window, if the browser has no full screen for elements. */
    toggleFullSize() {
      if (document.fullscreenElement === this.element) {
        document.exitFullscreen();
      } else if (this.element.classList.contains("is-maximized")) {
        this.maximize(false);
      } else if (this.element.requestFullscreen === undefined) {
        this.maximize(true);
      } else {
        this.element.requestFullscreen().catch(() => this.maximize(true));
      }
    }

    maximize(isMaximized) {
      this.element.classList.toggle("is-maximized", isMaximized);
      this.showFullSize();
    }

    showFullSize() {
      const isFullSize = this.isFullSize();
      const title =      isFullSize ? "Minimize (Esc)" : "Full size (f)";
      const button =     this.buttons.enlarge;
      this.element.classList.toggle("is-full-size", isFullSize);
      button.innerHTML = icon(isFullSize ? "minimize" : "enlarge");
      button.title =     title;
      button.setAttribute("aria-label", title);
      this.view.focus({preventScroll: true});
      this.resize();
    }

    /* The box got another size: show the start again, or keep the center. */
    resize() {
      if (this.width === 0) {
        if (this.content.offsetWidth !== 0) {
          this.initialize();
        }
        return;
      }

      const [width, height] = [this.view.clientWidth, this.view.clientHeight];
      if (width === 0 || (width === this.viewWidth && height === this.viewHeight)) {
        return;
      }

      this.x += (width - this.viewWidth) / 2;
      this.y += (height - this.viewHeight) / 2;
      this.viewWidth =  width;
      this.viewHeight = height;
      if (this.isUntouched) {
        this.restore();
      } else if (this.fitted !== null) {
        this.fit(this.fitted);
      } else {
        this.show();
      }
    }

    /* Keep the content in the view. */
    limitPosition(position, contentSize, viewSize) {
      if (this.isLimited) {
        return contentSize <= viewSize ? 0 : limit(position, viewSize - contentSize, 0);
      }
      return limit(position, VISIBLE_REST - contentSize, viewSize - VISIBLE_REST);
    }

    isOverviewShown() {
      if (this.overviewState !== null) {
        return this.overviewState;
      }
      return this.width * this.scale > this.viewWidth + 1 || this.height * this.scale > this.viewHeight + 1;
    }

    show() {
      this.x = this.limitPosition(this.x, this.width * this.scale, this.viewWidth);
      this.y = this.limitPosition(this.y, this.height * this.scale, this.viewHeight);
      this.content.style.transform = `translate(${this.x}px, ${this.y}px) scale(${this.scale})`;
      this.scaleLabel.textContent =  `${Math.round(this.scale * 100)} %`;
      for (const table of this.tables) {
        table.show(
          -this.x / this.scale, -this.y / this.scale, this.viewWidth / this.scale, this.viewHeight / this.scale
        );
      }

      const isShown = this.isOverviewShown();
      this.overview.hidden = !isShown;
      this.buttons.overview.setAttribute("aria-pressed", isShown);
      if (isShown) {
        this.showOverview();
      }
    }

    showOverview() {
      const ratio =   this.height / this.width;
      const margin =  this.bar.offsetTop;  /* The buttons of a limited content are above the view: no margin. */
      const above =   this.isLimited ? 0 : 2 * margin + this.bar.offsetHeight;
      const room =    this.viewHeight - above - margin - this.title.offsetHeight;
      const largest = Math.min(this.viewWidth * OVERVIEW_PART, this.viewHeight * OVERVIEW_PART / ratio, room / ratio);
      const wished =  this.overviewWidth ?? Math.min(OVERVIEW_WIDTH, OVERVIEW_HEIGHT / ratio);
      const width =   Math.min(Math.max(wished, OVERVIEW_MINIMUM_WIDTH), largest);

      this.mapScale =             width / this.width;
      this.map.style.width =      `${width}px`;
      this.map.style.height =     `${width * ratio}px`;
      this.copy.style.transform = `scale(${this.mapScale})`;

      /* The overview stays in the view. */
      const highestX = this.viewWidth - this.overview.offsetWidth - 2 * OVERVIEW_MARGIN;
      const highestY = this.viewHeight - this.overview.offsetHeight - 2 * OVERVIEW_MARGIN;
      this.overviewX = limit(this.overviewX, -Math.max(highestX, 0), 0);
      this.overviewY = limit(this.overviewY, -Math.max(highestY, 0), 0);
      this.overview.style.transform = `translate(${this.overviewX}px, ${this.overviewY}px)`;

      const frameScale = this.mapScale / this.scale;
      this.frame.style.left =   `${-this.x * frameScale}px`;
      this.frame.style.top =    `${-this.y * frameScale}px`;
      this.frame.style.width =  `${this.viewWidth * frameScale}px`;
      this.frame.style.height = `${this.viewHeight * frameScale}px`;
    }
  }

  /* After the images are loaded, as the content's size depends on them. */
  window.addEventListener("load", () => {
    for (const element of document.querySelectorAll("div.pytooling-zoom")) {
      new ZoomBox(element);
    }
  });
})();
