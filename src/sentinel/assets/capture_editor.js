/* The picture editor of the Captures page: arrows, boxes, circles, a pen, a
   marker, notes, numbered steps and icons drawn on a screenshot, with Fabric.js.

   The page's buttons call sentinelEditor.tool(), .colour(), .width(), .undo(),
   .redo(), .remove() and .save(). The picture to draw on and any shapes drawn
   on it before come from /captures/edits/<name>; saving sends the picture, at
   its own size, and the shapes back there. */
(function () {
  "use strict";

  const WIDTHS = { thin: 1, medium: 2, thick: 4 };
  const KEEP = ["sentinelKind", "sentinelNumber"];
  const FONT = "Roboto, 'Helvetica Neue', Arial, sans-serif";
  const STAMPS = { number: "", tick: "✓", cross: "✕", warning: "!", question: "?" };
  const LIGHT = ["#fdd835", "#ffffff"];

  let canvas = null;
  let stage = null;
  let picture = null;
  let name = "";
  let unit = 2;
  let tool = "select";
  let colour = "#e53935";
  let width = "medium";
  let steps = [];
  let at = -1;
  let restoring = false;
  let dirty = false;
  let start = null;
  let drawing = null;

  const lineWidth = () => WIDTHS[width] * unit;
  const isLight = (value) => LIGHT.includes(value);
  const backdrop = (value) => (isLight(value) ? "rgba(33, 33, 33, 0.75)" : "rgba(255, 255, 255, 0.85)");

  function translucent(value) {
    const hex = value.replace("#", "");
    const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
    return `rgba(${r}, ${g}, ${b}, 0.35)`;
  }

  // ── what is drawn, and going back through it ──────────────────────────

  function shapes() {
    const data = canvas.toObject(KEEP);
    delete data.backgroundImage;
    return data;
  }

  function remember() {
    if (restoring || !canvas) return;
    const now = JSON.stringify(shapes());
    if (steps[at] === now) return;
    steps = steps.slice(0, at + 1);
    steps.push(now);
    at = steps.length - 1;
    dirty = at > 0 || dirty;
  }

  async function restore(json) {
    restoring = true;
    try {
      await canvas.loadFromJSON(JSON.parse(json));
      canvas.backgroundImage = picture;
      canvas.requestRenderAll();
    } finally {
      restoring = false;
    }
    dirty = true;
  }

  // ── shapes ────────────────────────────────────────────────────────────

  function boxFrom(a, b) {
    return {
      left: Math.min(a.x, b.x),
      top: Math.min(a.y, b.y),
      width: Math.abs(b.x - a.x),
      height: Math.abs(b.y - a.y),
    };
  }

  function arrow(a, b) {
    const angle = Math.atan2(b.y - a.y, b.x - a.x);
    const head = Math.max(lineWidth() * 3.5, 10 * unit);
    const wing = (turn) => ({
      x: b.x - head * Math.cos(angle + turn),
      y: b.y - head * Math.sin(angle + turn),
    });
    const [left, right] = [wing(-Math.PI / 7), wing(Math.PI / 7)];
    return new fabric.Path(
      `M ${a.x} ${a.y} L ${b.x} ${b.y} M ${left.x} ${left.y} L ${b.x} ${b.y} L ${right.x} ${right.y}`,
      {
        stroke: colour,
        strokeWidth: lineWidth(),
        fill: "",
        strokeLineCap: "round",
        strokeLineJoin: "round",
        sentinelKind: "arrow",
      },
    );
  }

  function shapeAt(point) {
    const outline = { stroke: colour, strokeWidth: lineWidth(), fill: "", strokeUniform: true };
    const box = { left: point.x, top: point.y, width: 0, height: 0 };
    switch (tool) {
      case "box":
        return new fabric.Rect({ ...box, ...outline, rx: 2 * unit, ry: 2 * unit, sentinelKind: "box" });
      case "circle":
        return new fabric.Ellipse({ left: point.x, top: point.y, rx: 0, ry: 0, ...outline, sentinelKind: "circle" });
      case "highlight":
        return new fabric.Rect({ ...box, fill: translucent(colour), strokeWidth: 0, sentinelKind: "highlight" });
      case "hide":
        return new fabric.Rect({ ...box, fill: "#000000", strokeWidth: 0, sentinelKind: "hide" });
      case "arrow":
        return arrow(point, point);
      default:
        return null;
    }
  }

  function stretch(shape, a, b) {
    const box = boxFrom(a, b);
    if (shape.sentinelKind === "circle") {
      shape.set({ left: box.left, top: box.top, rx: box.width / 2, ry: box.height / 2 });
    } else {
      shape.set(box);
    }
    shape.setCoords();
  }

  function nextNumber() {
    const numbers = canvas.getObjects().map((shape) => shape.sentinelNumber || 0);
    return Math.max(0, ...numbers) + 1;
  }

  function addStamp(point) {
    const radius = 14 * unit;
    const number = tool === "number" ? nextNumber() : 0;
    const centred = { left: point.x, top: point.y, originX: "center", originY: "center" };
    const disc = new fabric.Circle({
      ...centred,
      radius,
      fill: colour,
      stroke: isLight(colour) ? "#212121" : "#ffffff",
      strokeWidth: 1.5 * unit,
    });
    const mark = new fabric.FabricText(number ? String(number) : STAMPS[tool], {
      ...centred,
      fontFamily: FONT,
      fontWeight: "bold",
      fontSize: radius * 1.15,
      lineHeight: 1,
      fill: isLight(colour) ? "#212121" : "#ffffff",
    });
    const stamp = new fabric.Group([disc, mark], { sentinelKind: tool, sentinelNumber: number });
    canvas.add(stamp);
    remember();
  }

  function addText(point) {
    const note = new fabric.IText("", {
      left: point.x,
      top: point.y,
      fontFamily: FONT,
      fontSize: 18 * unit,
      fill: colour,
      backgroundColor: backdrop(colour),
      padding: 4 * unit,
      sentinelKind: "text",
    });
    canvas.add(note);
    canvas.setActiveObject(note);
    note.enterEditing();
  }

  // The colour and the width of a shape already drawn, when they change.
  function paint(shape) {
    switch (shape.sentinelKind) {
      case "text":
        shape.set({ fill: colour, backgroundColor: backdrop(colour) });
        break;
      case "highlight":
        shape.set({ fill: translucent(colour) });
        break;
      case "hide":
        break;
      case "number":
      case "tick":
      case "cross":
      case "warning":
      case "question": {
        const [disc, mark] = shape.getObjects();
        disc.set({ fill: colour, stroke: isLight(colour) ? "#212121" : "#ffffff" });
        mark.set({ fill: isLight(colour) ? "#212121" : "#ffffff" });
        shape.set({ dirty: true });
        break;
      }
      default:
        shape.set({ stroke: colour, strokeWidth: lineWidth() });
    }
  }

  // ── the canvas ────────────────────────────────────────────────────────

  function fit() {
    if (!canvas || !picture) return;
    const room = Math.max(240, stage.clientWidth);
    const tall = Math.max(320, window.innerHeight * 0.72);
    const zoom = Math.min(1, room / picture.width, tall / picture.height);
    canvas.setDimensions({
      width: Math.round(picture.width * zoom),
      height: Math.round(picture.height * zoom),
    });
    canvas.setZoom(zoom);
    canvas.requestRenderAll();
  }

  function brush() {
    const pen = new fabric.PencilBrush(canvas);
    pen.color = colour;
    pen.width = lineWidth();
    canvas.freeDrawingBrush = pen;
  }

  function listen() {
    canvas.on("mouse:down", (event) => {
      if (tool === "select" || tool === "pen") return;
      const point = event.scenePoint;
      if (tool === "text") {
        addText(point);
      } else if (tool in STAMPS) {
        addStamp(point);
      } else {
        start = point;
        drawing = shapeAt(point);
        if (drawing) canvas.add(drawing);
      }
    });
    canvas.on("mouse:move", (event) => {
      if (!drawing) return;
      const point = event.scenePoint;
      if (tool === "arrow") {
        canvas.remove(drawing);
        drawing = arrow(start, point);
        canvas.add(drawing);
      } else {
        stretch(drawing, start, point);
      }
      canvas.requestRenderAll();
    });
    canvas.on("mouse:up", () => {
      if (!drawing) return;
      const bounds = drawing.getBoundingRect();
      if (Math.max(bounds.width, bounds.height) < 4 * unit) {
        canvas.remove(drawing);
      } else {
        remember();
      }
      drawing = null;
      start = null;
    });
    canvas.on("path:created", (event) => {
      event.path.set({ sentinelKind: "pen" });
      remember();
    });
    canvas.on("object:modified", remember);
    canvas.on("text:editing:exited", (event) => {
      if (!event.target.text.trim()) canvas.remove(event.target);
      remember();
    });
  }

  function editingText() {
    const active = canvas && canvas.getActiveObject();
    return Boolean(active && active.isEditing);
  }

  document.addEventListener("keydown", (event) => {
    if (!canvas || editingText()) return;
    const typing = event.target.closest && event.target.closest("input, textarea, select, [contenteditable]");
    if (typing) return;
    const command = event.ctrlKey || event.metaKey;
    if ((event.key === "Delete" || event.key === "Backspace") && canvas.getActiveObjects().length) {
      event.preventDefault();
      sentinelEditor.remove();
    } else if (command && event.key.toLowerCase() === "z") {
      event.preventDefault();
      if (event.shiftKey) sentinelEditor.redo();
      else sentinelEditor.undo();
    } else if (command && event.key.toLowerCase() === "y") {
      event.preventDefault();
      sentinelEditor.redo();
    }
  });

  window.addEventListener("resize", fit);
  window.addEventListener("beforeunload", (event) => {
    if (dirty) event.preventDefault();
  });

  window.sentinelEditor = {
    /* Open the picture `opened` in the element with the id `stageId`.
       Returns "" when it is open, else why not. */
    async open(opened, stageId) {
      name = opened;
      stage = document.getElementById(stageId);
      const answer = await fetch(`/captures/edits/${encodeURIComponent(name)}`);
      if (!answer.ok) return "missing";
      const about = await answer.json();
      fabric.FabricObject.ownDefaults.originX = "left";
      fabric.FabricObject.ownDefaults.originY = "top";
      picture = await fabric.FabricImage.fromURL(
        `/captures/file/${encodeURIComponent(about.source)}?v=${about.version}`,
      );
      picture.set({ left: 0, top: 0, selectable: false, evented: false });
      unit = Math.max(1, Math.round(Math.max(picture.width, picture.height) / 400));
      const element = document.createElement("canvas");
      element.setAttribute("aria-hidden", "true");
      stage.replaceChildren(element);
      canvas = new fabric.Canvas(element, { preserveObjectStacking: true });
      if (about.shapes) await canvas.loadFromJSON(about.shapes);
      canvas.backgroundImage = picture;
      fit();
      listen();
      steps = [];
      at = -1;
      remember();
      dirty = false;
      this.tool(tool);
      return "";
    },

    tool(chosen) {
      tool = chosen;
      if (!canvas) return;
      canvas.isDrawingMode = chosen === "pen";
      if (canvas.isDrawingMode) brush();
      const selecting = chosen === "select";
      canvas.selection = selecting;
      canvas.skipTargetFind = !selecting;
      canvas.defaultCursor = selecting ? "default" : "crosshair";
      if (!selecting) canvas.discardActiveObject();
      canvas.requestRenderAll();
    },

    colour(chosen) {
      colour = chosen;
      if (!canvas) return;
      if (canvas.isDrawingMode) brush();
      const chosenShapes = canvas.getActiveObjects();
      chosenShapes.forEach(paint);
      canvas.requestRenderAll();
      if (chosenShapes.length) remember();
    },

    width(chosen) {
      width = chosen;
      if (!canvas) return;
      if (canvas.isDrawingMode) brush();
      const chosenShapes = canvas.getActiveObjects().filter((shape) =>
        ["box", "circle", "arrow", "pen"].includes(shape.sentinelKind),
      );
      chosenShapes.forEach(paint);
      canvas.requestRenderAll();
      if (chosenShapes.length) remember();
    },

    async undo() {
      if (at <= 0) return;
      at -= 1;
      await restore(steps[at]);
    },

    async redo() {
      if (at >= steps.length - 1) return;
      at += 1;
      await restore(steps[at]);
    },

    remove() {
      if (!canvas) return;
      const chosenShapes = canvas.getActiveObjects();
      if (!chosenShapes.length) return;
      canvas.discardActiveObject();
      chosenShapes.forEach((shape) => canvas.remove(shape));
      canvas.requestRenderAll();
      remember();
    },

    /* How many shapes are drawn: for the tests. */
    count() {
      return canvas ? canvas.getObjects().length : 0;
    },

    /* Keep the picture as drawn. Returns {name, error}. */
    async save() {
      if (!canvas) return { name: "", error: "The picture is not open." };
      const active = canvas.getActiveObject();
      if (active && active.isEditing) active.exitEditing();
      canvas.discardActiveObject();
      canvas.renderAll();
      const url = canvas.toDataURL({ format: "png", multiplier: picture.width / canvas.getWidth() });
      const form = new FormData();
      form.append("picture", await (await fetch(url)).blob(), "picture.png");
      form.append(
        "shapes",
        new Blob([JSON.stringify(shapes())], { type: "application/json" }),
        "shapes.json",
      );
      const answer = await fetch(`/captures/edits/${encodeURIComponent(name)}`, {
        method: "POST",
        body: form,
      });
      let said;
      try {
        said = await answer.json();
      } catch (error) {
        said = { name: "", error: `HTTP ${answer.status}` };
      }
      if (said.name) {
        name = said.name;
        dirty = false;
        window.history.replaceState(null, "", `/captures/edit/${encodeURIComponent(name)}`);
      }
      return said;
    },
  };
})();
