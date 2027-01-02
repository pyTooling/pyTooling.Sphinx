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

  /* Height of a box without option ':height:' in pixels: as high as its content in the width of the page, but not
     smaller than the first value. The box of a limited content isn't higher than the second one, unless the box is
     automatic: then it's only shown for a wide content, and is as high as the content. */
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

  /* The pixels, which an automatic box is wider than its content, before it's left out again: wider than a scroll bar
     of the page, which can appear, as the page gets higher without the box. */
  const RELEASE_MARGIN = 20;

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
    rows:     "M5 3h14M5 21h14M12 6v12M9 9l3-3 3 3M9 15l3 3 3-3",
    header:   "M4 4h16v16H4zM4 6.5h16M4 9h16",
    footer:   "M4 4h16v16H4zM4 15h16M4 17.5h16",
    first:    "M4 4h16v16H4zM6.5 4v16M9 4v16",
    last:     "M4 4h16v16H4zM15 4v16M17.5 4v16",
    help:     "M8.5 9a3.5 3.5 0 1 1 5.3 3c-1.2.7-1.8 1.4-1.8 2.8M12 19v.01"
  };

  /* The buttons, row by row: name of the icon, title, and what a click does. */
  const BUTTONS = [
    ["zoomIn",   "Zoom in (+)",        (box) => box.zoom(ZOOM_STEP)],
    ["up",       "Slide up (\u2191)",       (box) => box.slide(0, 1)],
    ["enlarge",  "Full size (f)",      (box) => box.toggleFullSize()],
    ["left",     "Slide left (\u2190)",     (box) => box.slide(1, 0)],
    ["restore",  "Restore (0)",        (box) => box.reset()],
    ["right",    "Slide right (\u2192)",    (box) => box.slide(-1, 0)],
    ["zoomOut",  "Zoom out (-)",       (box) => box.zoom(1 / ZOOM_STEP)],
    ["down",     "Slide down (\u2193)",     (box) => box.slide(0, -1)],
    ["overview", "Overview (o)",       (box) => box.toggleOverview()]
  ];

  /* The button showing the help. */
  const HELP_BUTTON = ["help", "Help (?)", (box) => box.toggleHelp()];

  /* More buttons of a limited content. The last value is the title in a box without a table. */
  const FIT_BUTTONS = [
    ["columns", "Fit all columns (c)", (box) => box.fit("columns"), "Fit the width (c)"],
    ["rows",    "Fit all rows (r)",    (box) => box.fit("rows"),    "Fit the height (r)"]
  ];

  /* The buttons switching the sticky parts, by the part's name. Only the parts a content has get a button.
     The last value is the title in a box without a table. */
  const STICKY_BUTTONS = [
    ["header", "Sticky header rows",   (box) => box.toggleSticky("header"), "Sticky upper part"],
    ["footer", "Sticky last rows",     (box) => box.toggleSticky("footer"), "Sticky lower part"],
    ["first",  "Sticky left columns",  (box) => box.toggleSticky("first"),  "Sticky left part"],
    ["last",   "Sticky right columns", (box) => box.toggleSticky("last"),   "Sticky right part"]
  ];

  /* The buttons of a limited content in one row: above the view, as they would always cover the same part of it. */
  const ROW = [
    "help", "restore", "zoomOut", "zoomIn", "columns", "rows", "header", "footer", "first", "last", "left", "right",
    "up", "down", "overview", "enlarge"
  ];

  /* The keys, while the view or a button has the focus. */
  const KEYS = {
    "f":          (box) => box.toggleFullSize(),
    "o":          (box) => box.toggleOverview(),
    "0":          (box) => box.reset(),
    "+":          (box) => box.zoom(ZOOM_STEP),
    "-":          (box) => box.zoom(1 / ZOOM_STEP),
    "ArrowUp":    (box) => box.slide(0, 1),
    "ArrowDown":  (box) => box.slide(0, -1),
    "ArrowLeft":  (box) => box.slide(1, 0),
    "ArrowRight": (box) => box.slide(-1, 0),
    "c":          (box) => box.fit("columns"),
    "r":          (box) => box.fit("rows"),
    "?":          (box) => box.toggleHelp()
  };

  /* The help: what a reader can do, and how. The third value states, whether it's for a limited content only,
     and the last one is the name in a box without a table. */
  const HELP = [
    ["Move",             "drag, <kbd>\u2190</kbd> <kbd>\u2191</kbd> <kbd>\u2193</kbd> <kbd>\u2192</kbd>", false],
    ["Zoom",             "<kbd>Ctrl</kbd> + wheel, <kbd>+</kbd> <kbd>-</kbd>",                              false],
    ["Zoom in",          "double click",                                                                   false],
    ["Zoom out",         "<kbd>Shift</kbd> + double click",                                                false],
    ["Touch screen",     "move and zoom with two fingers",                                                 false],
    ["Fit all columns",  "<kbd>c</kbd>", true, "Fit the width"],
    ["Fit all rows",     "<kbd>r</kbd>", true, "Fit the height"],
    ["Full size",        "<kbd>f</kbd>, back: <kbd>Esc</kbd>",                                             false],
    ["Overview",         "<kbd>o</kbd>",                                                                   false],
    ["Restore",          "<kbd>0</kbd>",                                                                   false],
    ["Select text",      "<kbd>Shift</kbd> + drag",                                                        false],
    ["Help",             "<kbd>?</kbd>",                                                                   false]
  ];

  /* The largest part of the view covered by the sticky rows, and by the sticky columns: more, and they move along. */
  const STICKY_PART = 0.5;

  /* The groups of an inline SVG image, which are sticky parts, by the part's name; and the ones between two parts. */
  const STICKY_GROUPS = {
    header: ".pytooling-sticky-top",
    footer: ".pytooling-sticky-bottom",
    first:  ".pytooling-sticky-left",
    last:   ".pytooling-sticky-right"
  };
  const STICKY_CORNER =     ".pytooling-sticky-corner";
  const STICKY_BACKGROUND = ":scope > .pytooling-sticky-background";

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

  /* The parts of a content, which stay at the view's edges, while the content is moved: 'header' at the upper edge,
     'footer' at the lower one, 'first' at the left and 'last' at the right one. The reader switches each part off and
     on again.

     A derived class finds the elements of each part, measures them, and moves them by 'move(name, x, y)'. Positions and
     sizes are the ones at scale 1. */
  class StickyParts {
    constructor() {
      this.elements =        {header: [], footer: [], first: [], last: []};
      this.sizes =           {header: 0, footer: 0, first: 0, last: 0};
      this.distances =       {header: 0, footer: 0, first: 0, last: 0};  /* From a part to the content's edge. */
      this.isSticky =        {};    /* The state of each part, by its name. */
      this.hasStickyHeader = true;  /* The state of the header set by the writer. */

      /* Position in the content, and the size, of the table or drawing. */
      this.left =   0;
      this.top =    0;
      this.width =  0;
      this.height = 0;
    }

    /* A part exists, if the table has a header, or if the writer marked the rows, columns or groups. */
    has(name) {
      return this.elements[name].length > 0;
    }

    /* The state set by the writer. */
    reset() {
      for (const name of Object.keys(this.elements)) {
        this.set(name, name !== "header" || this.hasStickyHeader);
      }
    }

    set(name, isSticky) {
      this.isSticky[name] = isSticky && this.has(name);
    }

    /* The parts are at their places, and not marked anymore. */
    release() {
      for (const name of Object.keys(this.elements)) {
        this.set(name, false);
      }

      this.show(0, 0, this.width, this.height);
    }

    /* Size of a part, which is switched on. */
    sizeOf(name) {
      return this.isSticky[name] ? this.sizes[name] : 0;
    }

    /* Move the parts to the edges of the view, whose size and position are given in the content's coordinates. */
    show(left, top, width, height) {
      const stickyHeight = this.sizeOf("header") + this.sizeOf("footer");
      const stickyWidth =  this.sizeOf("first") + this.sizeOf("last");
      const restHeight =   stickyHeight <= height * STICKY_PART ? this.height - stickyHeight : 0;
      const restWidth =    stickyWidth <= width * STICKY_PART ? this.width - stickyWidth : 0;

      const {header, footer, first, last} = this.distances;
      const [right, bottom] = [this.left + this.width, this.top + this.height];
      this.move("header", 0, limit(top - this.top - header, 0, Math.max(restHeight - header, 0)));
      this.move("footer", 0, limit(top + height - bottom + footer, Math.min(footer - restHeight, 0), 0));
      this.move("first", limit(left - this.left - first, 0, Math.max(restWidth - first, 0)), 0);
      this.move("last", limit(left + width - right + last, Math.min(last - restWidth, 0), 0), 0);
    }
  }

  /* The sticky parts of a table:

     header - the header rows, unless the table has the class 'no-sticky-header',
     footer - the last rows with the class 'sticky-footer',
     first  - the columns at the left with the class 'sticky-columns',
     last   - the columns at the right with the class 'sticky-right-columns'.

     A number behind the class, like 'sticky-footer-2', is the number of rows or columns. */
  class StickyCells extends StickyParts {
    constructor(table, content) {
      super();
      const rows =        table.tBodies.length > 0 ? [...table.tBodies[table.tBodies.length - 1].rows] : [];
      const footerCount = this.countOf(table, "sticky-footer");
      const cells =       this.cellsOf(table);
      const columnCount = Math.max(0, ...cells.map(({end}) => end));
      const firstEnd =    this.countOf(table, "sticky-columns");
      const lastStart =   Math.max(columnCount - this.countOf(table, "sticky-right-columns"), firstEnd);

      this.elements = {
        header: table.tHead === null ? [] : [table.tHead],
        footer: footerCount > 0 && footerCount < rows.length ? rows.slice(-footerCount) : [],
        first:  cells.filter(({end}) => end <= firstEnd).map(({cell}) => cell),
        last:   cells.filter(({start}) => start >= lastStart).map(({cell}) => cell)
      };
      this.hasStickyHeader = !table.classList.contains("no-sticky-header");

      /* An upper row lies above the lower ones, as one of its cells can span them. */
      for (const [index, row] of this.elements.footer.entries()) {
        row.style.zIndex = 1 + this.elements.footer.length - index;
      }

      /* Position of the table in the content, and the sizes, all at scale 1. */
      const contentRectangle = content.getBoundingClientRect();
      const tableRectangle =   table.getBoundingClientRect();
      const rightEdges =       this.elements.first.map((cell) => cell.getBoundingClientRect().right);
      const leftEdges =        this.elements.last.map((cell) => cell.getBoundingClientRect().left);
      const firstEdge =        Math.max(tableRectangle.left, ...rightEdges);
      const lastEdge =         Math.min(tableRectangle.right, ...leftEdges);
      this.left =   tableRectangle.left - contentRectangle.left;
      this.top =    tableRectangle.top - contentRectangle.top;
      this.width =  table.offsetWidth;
      this.height = table.offsetHeight;
      this.sizes =  {
        header: table.tHead?.offsetHeight ?? 0,
        footer: this.elements.footer.reduce((sum, row) => sum + row.offsetHeight, 0),
        first:  firstEdge - tableRectangle.left,
        last:   tableRectangle.right - lastEdge
      };

      /* The cells beside the moving part of the table. */
      for (const [index, cell] of this.elements.first.entries()) {
        cell.classList.toggle("pytooling-zoom-sticky-first", rightEdges[index] > firstEdge - 1);
      }
      for (const [index, cell] of this.elements.last.entries()) {
        cell.classList.toggle("pytooling-zoom-sticky-last", leftEdges[index] < lastEdge + 1);
      }
    }

    set(name, isSticky) {
      const isRow =     name === "header" || name === "footer";
      const className = isRow ? "pytooling-zoom-sticky" : "pytooling-zoom-sticky-cell";

      super.set(name, isSticky);
      for (const element of this.elements[name]) {
        element.classList.toggle(className, this.isSticky[name]);
      }
      if (name === "footer") {
        this.elements.footer[0]?.classList.toggle("pytooling-zoom-sticky-footer", this.isSticky.footer);
      }
    }

    release() {
      super.release();
      for (const row of this.elements.footer) {
        row.style.removeProperty("z-index");
      }
      for (const cell of [...this.elements.first, ...this.elements.last]) {
        cell.classList.remove("pytooling-zoom-sticky-first", "pytooling-zoom-sticky-last");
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

    /* The cells of all rows, each with its first column and the column behind its last one. A cell can span columns,
       and rows, in which the following cells are further to the right. */
    cellsOf(table) {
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

            cells.push({cell, start: column, end: column + cell.colSpan});
            column += cell.colSpan;
          }

          for (; column < spans.length; column++) {
            spans[column] = Math.max((spans[column] ?? 0) - 1, 0);
          }
        }
      }

      return cells;
    }

    move(name, x, y) {
      const isMoved = this.isSticky[name] && (x !== 0 || y !== 0);
      for (const element of this.elements[name]) {
        element.style.transform = isMoved ? `translate(${x}px, ${y}px)` : "";
        element.classList.toggle("is-moved", isMoved);
      }
    }
  }

  /* The sticky parts of an inline SVG image: groups marked by a class.

     header - the groups with the class 'pytooling-sticky-top',
     footer - the groups with the class 'pytooling-sticky-bottom',
     first  - the groups with the class 'pytooling-sticky-left',
     last   - the groups with the class 'pytooling-sticky-right'.

     A group with the class 'pytooling-sticky-corner' is, where a row - the header or the footer - meets a column - the
     first or the last part: it moves with both. The first child of a group is its background with the class
     'pytooling-sticky-background', which the stylesheet fills, while the group is moved. The background's size is the
     group's size. */
  class StickyGroups extends StickyParts {
    constructor(image, content) {
      super();

      const contentRectangle = content.getBoundingClientRect();
      const imageRectangle =   image.getBoundingClientRect();
      this.left =   imageRectangle.left - contentRectangle.left;
      this.top =    imageRectangle.top - contentRectangle.top;
      this.width =  imageRectangle.width;
      this.height = imageRectangle.height;

      const edges = {};
      for (const [name, selector] of Object.entries(STICKY_GROUPS)) {
        const groups = [...image.querySelectorAll(selector)];
        if (groups.length > 0) {
          this.elements[name] = groups;
          edges[name] =         this.edgesOf(groups);
        }
      }

      if (this.has("header")) {
        this.sizes.header =     edges.header.bottom - edges.header.top;
        this.distances.header = edges.header.top - imageRectangle.top;
      }
      if (this.has("footer")) {
        this.sizes.footer =     edges.footer.bottom - edges.footer.top;
        this.distances.footer = imageRectangle.bottom - edges.footer.bottom;
      }
      if (this.has("first")) {
        this.sizes.first =     edges.first.right - edges.first.left;
        this.distances.first = edges.first.left - imageRectangle.left;
      }
      if (this.has("last")) {
        this.sizes.last =     edges.last.right - edges.last.left;
        this.distances.last = imageRectangle.right - edges.last.right;
      }

      /* A corner belongs to the nearer one of two rows, and to the nearer one of two columns. */
      this.corners = [...image.querySelectorAll(STICKY_CORNER)].map((group) => {
        const corner =   this.edgesOf([group]);
        const distance = (name, edge) => name in edges ? Math.abs(corner[edge] - edges[name][edge]) : Infinity;
        return {
          group,
          row:    distance("footer", "top") < distance("header", "top") ? "footer" : "header",
          column: distance("last", "left") < distance("first", "left") ? "last" : "first"
        };
      });

      /* A group is moved in the coordinates of its parent, which can be scaled, mirrored or rotated. */
      this.matrices = new Map();
      for (const group of [...Object.values(this.elements).flat(), ...this.corners.map(({group}) => group)]) {
        this.matrices.set(group, group.parentNode.getScreenCTM().inverse());
      }
    }

    /* The edges of the area, which the groups cover. */
    edgesOf(groups) {
      const areas = groups.map((group) => (group.querySelector(STICKY_BACKGROUND) ?? group).getBoundingClientRect());
      return {
        left:   Math.min(...areas.map(({left}) => left)),
        top:    Math.min(...areas.map(({top}) => top)),
        right:  Math.max(...areas.map(({right}) => right)),
        bottom: Math.max(...areas.map(({bottom}) => bottom))
      };
    }

    show(left, top, width, height) {
      this.positions = {};
      super.show(left, top, width, height);

      for (const {group, row, column} of this.corners) {
        this.moveGroup(group, this.positions[column].x, this.positions[row].y);
      }
    }

    move(name, x, y) {
      this.positions[name] = this.isSticky[name] ? {x, y} : {x: 0, y: 0};
      for (const group of this.elements[name]) {
        this.moveGroup(group, this.positions[name].x, this.positions[name].y);
      }
    }

    /* The property 'translate' is applied before the attribute 'transform' of the group. */
    moveGroup(group, x, y) {
      const {a, b, c, d} = this.matrices.get(group);
      const isMoved =      x !== 0 || y !== 0;
      group.style.translate = isMoved ? `${a * x + c * y}px ${b * x + d * y}px` : "";
      group.classList.toggle("is-moved", isMoved);
    }
  }

  class ZoomBox {
    constructor(element) {
      this.element =   element;
      this.view =      element.querySelector(":scope > .pytooling-zoom-view");
      this.content =   this.view.querySelector(":scope > .pytooling-zoom-content");
      this.isLimited = element.dataset.movement === "limited";
      this.isAutomatic = "automatic" in element.dataset;  /* The box is left out, while the content fits. */
      this.legend =      element.matches(".report-table-with-legend > *") ? element.nextElementSibling : null;
      this.hasHeight =   element.style.getPropertyValue("--pyTooling-zoom-height") !== "";  /* Set by the writer. */
      this.listeners =   null;     /* Ends the listeners, when the box is left out. */
      this.places =      [];       /* The places of the content's buttons, before they moved to the others. */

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
      this.shownOverviewY = 0;     /* The vertical offset, which the overview has on the page. */
      this.fitted =        null;   /* 'columns' or 'rows', while the content is fitted to the view. */
      this.pointers =      new Map();
      this.dragged =       0;
      this.anchor =        null;   /* Start of a text selected together with Shift. */

      /* A box in a closed tab or dropdown has no size: it's measured when it gets one. */
      new ResizeObserver(() => this.resize()).observe(element);

      /* The last row of the table is above the legend, which has more lines in a narrow window. */
      if (this.legend !== null) {
        new ResizeObserver(() => {
          element.style.setProperty("--pyTooling-zoom-legend-height", `${this.legend.offsetHeight}px`);
        }).observe(this.legend);
      }
    }

    /* Measure the content, and add the buttons and the overview. */
    initialize() {
      this.element.classList.remove("is-fitting");
      this.element.classList.add("is-active");
      this.legend?.style.removeProperty("--pyTooling-zoom-table-width");
      this.width =  this.content.offsetWidth;
      this.height = this.content.offsetHeight;
      if (this.isAutomatic && this.isFitting()) {
        this.element.classList.remove("is-active");
        this.element.classList.add("is-fitting");
        this.width = 0;

        /* A scale is as wide as the table above it. */
        const table = this.content.querySelector("table");
        this.legend?.style.setProperty("--pyTooling-zoom-table-width", `${table?.offsetWidth ?? 0}px`);
        return;
      }

      this.isWhole = this.isLimited && this.isAutomatic && !this.hasHeight;  /* The box isn't moved up and down. */
      this.element.classList.toggle("is-whole", this.isWhole);
      this.setHeight();

      this.hasTable =    this.content.querySelector("table") !== null;
      this.stickyParts = this.findStickyParts();
      this.addButtons();
      this.addOverview();
      this.addListeners();
      this.setHeight();  /* Again, as the height of the buttons is known. */
      this.viewWidth =  this.view.clientWidth;
      this.viewHeight = this.view.clientHeight;
      this.reset();
    }

    /* Undo 'initialize': the page has enough room for the content again. */
    release() {
      this.listeners.abort();
      for (const parts of this.stickyParts) {
        parts.release();
      }

      for (const {button, parent, next} of this.places.splice(0)) {
        parent.insertBefore(button, next);
      }

      this.tools.remove();
      this.overview.parentElement.remove();
      this.view.removeAttribute("tabindex");
      this.view.removeAttribute("role");
      this.view.removeAttribute("aria-label");
      this.view.classList.remove("is-moving", "is-selecting");
      this.element.classList.remove("is-active", "is-whole");
      this.content.style.removeProperty("transform");
      if (!this.hasHeight) {
        this.element.style.removeProperty("--pyTooling-zoom-height");
      }

      this.pointers.clear();
      this.anchor =        null;
      this.overviewWidth = null;
      this.width =         0;
    }

    /* Without option ':height:', the box is as high as the content in the width of the page. */
    setHeight() {
      if (this.hasHeight || this.isFullSize()) {
        return;
      }

      if (this.isWhole) {
        const wholeHeight = Math.ceil(this.height * Math.min(1, this.scale));
        this.element.style.setProperty("--pyTooling-zoom-height", `${wholeHeight}px`);
        return;
      }

      const scale =   this.isLimited ? 1 : Math.min(1, this.view.clientWidth / this.width);
      const maximum = this.isLimited ? MAXIMUM_HEIGHT : Infinity;
      const height =  limit(Math.ceil(this.height * scale) + this.buttonsHeight(scale), MINIMUM_HEIGHT, maximum);
      this.element.style.setProperty("--pyTooling-zoom-height", `${height}px`);
    }

    /* The height of the buttons above a flat drawing: at the start, they don't cover its right end. It's 0, if the
       drawing fits beside the buttons, or if it's high. */
    buttonsHeight(scale) {
      if (this.isLimited || this.bar === undefined || this.height * scale > MAXIMUM_HEIGHT) {
        return 0;
      }

      const box =  this.element.getBoundingClientRect();
      const edge = Math.min(...[...this.tools.children].filter((part) => !part.hidden)
        .map((part) => part.getBoundingClientRect().left));
      const room = this.view.clientWidth - (this.view.clientWidth - this.width * scale) / 2;
      return room <= edge - box.left ? 0 : this.bar.offsetHeight + 2 * OVERVIEW_MARGIN;
    }

    /* The page has enough room for the content: without a height, a table can be as high as it is, and a drawing as the
       window. */
    isFitting(margin = 0) {
      const maximum = this.isLimited ? Infinity : window.innerHeight;
      const height =  this.hasHeight ? this.view.clientHeight : maximum;
      return this.width + margin <= this.view.clientWidth && this.height <= height;
    }

    /* The sticky parts of each table, and of each inline SVG image with marked groups. An image, which isn't shown, has
       no size, e.g. in a closed tab. */
    findStickyParts() {
      const marks =  [...Object.values(STICKY_GROUPS), STICKY_CORNER].join();
      const tables = [...this.content.querySelectorAll("table")];
      const images = [...this.content.querySelectorAll("svg")].filter((image) =>
        image.ownerSVGElement === null && image.querySelector(marks) !== null && image.getBoundingClientRect().width > 0
      );
      return [
        ...tables.map((table) => new StickyCells(table, this.content)),
        ...images.map((image) => new StickyGroups(image, this.content))
      ];
    }

    addButtons() {
      const sticky =  STICKY_BUTTONS.filter(([name]) => this.stickyParts.some((parts) => parts.has(name)));
      const buttons = this.isLimited ? [HELP_BUTTON, ...BUTTONS, ...FIT_BUTTONS, ...sticky] : [HELP_BUTTON, ...BUTTONS];

      /* The tools stay at the upper edge of the window, while the reader scrolls through a high box. */
      this.tools = createElement("div", "pytooling-zoom-tools", this.element);
      this.element.prepend(this.tools);
      this.addHelp();
      this.bar =   createElement("div", "pytooling-zoom-buttons", this.tools);
      if (this.isLimited) {
        buttons.sort(([first], [second]) => ROW.indexOf(first) - ROW.indexOf(second));
      }

      this.buttons = {};
      for (const [name, tableTitle, action, otherTitle = tableTitle] of buttons) {
        const title =  this.hasTable ? tableTitle : otherTitle;
        const button = createElement("button", `pytooling-zoom-button-${name}`, this.bar);
        button.type =      "button";
        button.title =     title;
        button.innerHTML = icon(name);
        button.setAttribute("aria-label", title);
        button.addEventListener("click", () => action(this));
        this.buttons[name] = button;
      }

      /* The help button and the scale of a free content are beside the block of the other buttons. */
      let side = this.bar;
      if (!this.isLimited) {
        side = createElement("div", "pytooling-zoom-side", this.tools);
        side.append(this.buttons.help);
        this.bar.before(side);
      }

      this.buttons.help.setAttribute("aria-expanded", false);
      this.scaleLabel = createElement("div", "pytooling-zoom-scale", side);

      /* The button saving the drawing stays at its place, while the drawing is moved. */
      const saveButtons = this.content.querySelectorAll(".pytooling-save");
      if (saveButtons.length === 1) {
        this.rememberPlace(saveButtons[0]);
        if (this.isLimited) {
          this.buttons.overview.before(saveButtons[0]);
        } else {
          side.append(saveButtons[0]);
        }
        saveButtons[0].style.removeProperty("padding-right");  /* its distance to the drawing beside it */
      }

      /* So does the button explaining a report table. */
      const infoButtons = this.content.querySelectorAll("button.report-info");
      if (infoButtons.length === 1) {
        this.rememberPlace(infoButtons[0]);
        this.buttons.help.after(infoButtons[0]);
      }
    }

    rememberPlace(button) {
      this.places.push({button, parent: button.parentNode, next: button.nextSibling});
    }

    addHelp() {
      const rows = HELP
        .filter(([, , isLimited]) => this.isLimited || !isLimited)
        .map(([name, how, , otherName = name]) =>
          `<tr><th>${this.hasTable ? name : otherName}</th><td>${how}</td></tr>`
        );
      this.help = createElement("div", "pytooling-zoom-help", this.tools);
      this.help.hidden =    true;
      this.help.innerHTML = `<table>${rows.join("")}</table><p>The keys work after a click into the box.</p>`;
      this.help.setAttribute("role", "note");
      this.help.setAttribute("aria-label", "Help");
    }

    /* The view gets the focus, so the keys work at once. */
    toggleHelp(isShown = this.help.hidden) {
      this.help.hidden = !isShown;
      this.buttons.help.setAttribute("aria-expanded", isShown);
      this.view.focus({preventScroll: true});
    }

    addOverview() {
      const layer = createElement("div", "pytooling-zoom-layer", this.element);
      this.overview = createElement("div", "pytooling-zoom-overview", layer);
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
      this.listeners = new AbortController();
      const signal =   this.listeners.signal;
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
      }, {passive: false, signal});

      view.addEventListener("dblclick", (event) => {
        if (event.target.closest("a") === null) {
          this.zoom(event.shiftKey ? 1 / ZOOM_DOUBLE : ZOOM_DOUBLE, this.positionOf(event));
        }
      }, {signal});

      view.addEventListener("dragstart", (event) => event.preventDefault(), {signal});

      /* The browser would extend an old selection, wherever it is on the page. */
      view.addEventListener("mousedown", (event) => {
        if (event.shiftKey) {
          event.preventDefault();
          view.focus({preventScroll: true});
        }
      }, {signal});

      view.addEventListener("pointerdown", (event) => {
        if (!this.help.hidden) {
          this.toggleHelp(false);
        }

        this.pointerDown(event);
      }, {signal});
      view.addEventListener("pointermove", (event) => this.pointerMove(event), {signal});
      view.addEventListener("pointerup", (event) => this.pointerUp(event), {signal});
      view.addEventListener("pointercancel", (event) => this.pointerUp(event), {signal});

      /* One finger scrolls the page, two fingers zoom and move the content; in full size, one finger moves it. */
      view.addEventListener("touchmove", (event) => {
        if (event.touches.length > 1 || this.isFullSize()) {
          event.preventDefault();
        }
      }, {passive: false, signal});

      /* The end of a movement on a link doesn't follow the link. */
      view.addEventListener("click", (event) => {
        if (this.dragged >= DRAG_THRESHOLD) {
          event.preventDefault();
          event.stopPropagation();
        }
      }, {capture: true, signal});

      /* The keys work in the whole box, also after a click on a button. */
      this.element.addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey) {
          return;
        }

        if (event.key === "Escape" && !this.help.hidden) {
          this.toggleHelp(false);
        } else if (event.key === "Escape" && this.isFullSize()) {
          this.toggleFullSize();
        } else if (event.key in KEYS) {
          event.preventDefault();
          KEYS[event.key](this);
        }
      }, {signal});

      /* The browser scrolls the view to a focused link or a target: move the content instead. */
      view.addEventListener("scroll", () => {
        if (view.scrollLeft !== 0 || view.scrollTop !== 0) {
          const [x, y] = [view.scrollLeft, view.scrollTop];
          view.scrollTo(0, 0);
          this.move(-x, -y);
        }
      }, {signal});

      this.element.addEventListener("fullscreenchange", () => this.showFullSize(), {signal});

      /* The sticky rows of a whole table stay at the edges of the window. */
      if (this.isWhole) {
        window.addEventListener("scroll", () => this.show(), {passive: true, signal});
        window.addEventListener("resize", () => this.show(), {signal});
      }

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

    /* The state at the start, also of the sticky parts and the overview. */
    reset() {
      this.overviewX =     0;
      this.overviewY =     0;
      this.overviewState = this.element.dataset.overview === "hidden" ? false : null;
      for (const parts of this.stickyParts) {
        parts.reset();
      }

      this.restore();
    }

    /* The scale and the position at the start. */
    restore() {
      this.scale = this.isLimited ? 1 : this.wholeScale();
      this.x =     this.isLimited ? 0 : (this.viewWidth - this.width * this.scale) / 2;
      this.y =     0;
      if (!this.isLimited) {
        const rest = this.viewHeight - this.height * this.scale;
        this.y = Math.max(rest / 2, Math.min(rest, this.buttonsHeight(this.scale)));
      }

      this.isUntouched = true;
      this.fitted =      null;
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

    isStickyShown(name) {
      return this.stickyParts.some((parts) => parts.isSticky[name]);
    }

    toggleSticky(name) {
      const isSticky = !this.isStickyShown(name);
      for (const parts of this.stickyParts) {
        parts.set(name, isSticky);
      }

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

    /* The box got another size: show the start again, or keep the center. An automatic box is left out, if its content
       fits again. */
    resize() {
      if (this.width === 0) {
        if (this.content.offsetWidth !== 0) {
          this.initialize();
        }
        return;
      } else if (this.isAutomatic && !this.isFullSize() && this.isFitting(RELEASE_MARGIN)) {
        this.release();
        this.initialize();
        return;
      }

      this.setHeight();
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

    /* The first and the last visible pixel row of the view: a whole table can be higher than the window. */
    visibleRows() {
      if (!this.isWhole || this.isFullSize()) {
        return [0, this.viewHeight];
      }

      const {top} = this.view.getBoundingClientRect();
      const first = limit(this.tools.getBoundingClientRect().bottom - top, 0, this.viewHeight);
      const bottom = window.innerHeight - (this.legend?.offsetHeight ?? 0);
      return [first, limit(bottom - top, first, this.viewHeight)];
    }

    show() {
      if (this.isWhole && !this.isFullSize()) {
        this.setHeight();
        this.viewHeight = this.view.clientHeight;
      }

      this.x = this.limitPosition(this.x, this.width * this.scale, this.viewWidth);
      this.y = this.limitPosition(this.y, this.height * this.scale, this.viewHeight);
      this.content.style.transform = `translate(${this.x}px, ${this.y}px) scale(${this.scale})`;
      this.scaleLabel.textContent =  `${Math.round(this.scale * 100)} %`;
      const [first, last] = this.visibleRows();
      for (const parts of this.stickyParts) {
        parts.show(
          -this.x / this.scale, (first - this.y) / this.scale, this.viewWidth / this.scale, (last - first) / this.scale
        );
      }

      for (const [name] of STICKY_BUTTONS) {
        this.buttons[name]?.setAttribute("aria-pressed", this.isStickyShown(name));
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
      const above =   this.isLimited ? 0 : 2 * OVERVIEW_MARGIN + this.bar.offsetHeight;  /* Buttons above the view. */
      const room =    this.viewHeight - above - OVERVIEW_MARGIN - this.title.offsetHeight;
      const largest = Math.min(this.viewWidth * OVERVIEW_PART, this.viewHeight * OVERVIEW_PART / ratio, room / ratio);
      const wished =  this.overviewWidth ?? Math.min(OVERVIEW_WIDTH, OVERVIEW_HEIGHT / ratio);
      const width =   Math.min(Math.max(wished, OVERVIEW_MINIMUM_WIDTH), largest);

      this.mapScale =             width / this.width;
      this.map.style.width =      `${width}px`;
      this.map.style.height =     `${width * ratio}px`;
      this.copy.style.transform = `scale(${this.mapScale})`;

      /* While the lower edge of the box is below the window, the overview is at the window's edge. */
      const lowerEdge = this.element.getBoundingClientRect().bottom - OVERVIEW_MARGIN;
      const raised =    Math.max(0, lowerEdge - this.overview.getBoundingClientRect().bottom + this.shownOverviewY);

      /* It stays in the view, when the reader moves it. */
      const highestX = this.viewWidth - this.overview.offsetWidth - 2 * OVERVIEW_MARGIN;
      const highestY = this.viewHeight - this.overview.offsetHeight - 2 * OVERVIEW_MARGIN - raised;
      this.overviewX = limit(this.overviewX, -Math.max(highestX, 0), 0);
      this.overviewY = limit(this.overviewY, -Math.max(highestY, 0), 0);
      this.overview.style.transform = `translate(${this.overviewX}px, ${this.overviewY}px)`;
      this.shownOverviewY = this.overviewY;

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
