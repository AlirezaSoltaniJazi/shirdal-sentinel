// Screen captures this browser takes: a picture or a recording of the screen,
// a window or a tab the person picks in the browser's own dialog. The file goes
// to the web app, which saves it in the format and the folder the settings name.
// A shortcut, chosen under Settings, takes a picture from any page: the area to
// keep is then dragged on it, or the whole picture is kept.
(() => {
  // The page loads this once; a second copy would hear every key twice.
  if (window.sentinelCapture) return;

  // The first the browser can record: MP4 plays everywhere, WebM is converted.
  const VIDEO_TYPES = [
    "video/mp4;codecs=avc1,mp4a.40.2",
    "video/mp4;codecs=avc1",
    "video/mp4",
    "video/webm;codecs=vp9,opus",
    "video/webm;codecs=vp9",
    "video/webm",
  ];
  let recorder = null;

  function reason(error) {
    if (error && error.name === "NotAllowedError") return "cancelled";
    return (error && error.message) || String(error);
  }

  // With `stay`, the browser's dialog opens on the screens, and the window or
  // the tab that is picked is not brought to the front: the area is chosen here.
  async function share(audio, stay = false) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
      throw new Error("unsupported");
    }
    const wanted = { video: { frameRate: 30 }, audio };
    if (!stay) return navigator.mediaDevices.getDisplayMedia(wanted);
    wanted.video.displaySurface = "monitor";
    if (window.CaptureController) wanted.controller = new CaptureController();
    const stream = await navigator.mediaDevices.getDisplayMedia(wanted);
    try {
      if (wanted.controller) wanted.controller.setFocusBehavior("no-focus-change");
    } catch (error) {
      // A screen has no focus to keep, and an old browser cannot keep it.
    }
    return stream;
  }

  async function send(blob, kind) {
    const response = await fetch(`/captures/upload?kind=${kind}`, {
      method: "POST",
      headers: { "Content-Type": blob.type || "application/octet-stream" },
      body: blob,
    });
    if (!response.ok) return { name: "", error: `HTTP ${response.status}` };
    return response.json();
  }

  function nextFrame(video) {
    return new Promise((done) => {
      if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(() => done());
      else requestAnimationFrame(() => requestAnimationFrame(done));
    });
  }

  async function picture() {
    let stream;
    try {
      stream = await share(false);
    } catch (error) {
      return { name: "", error: reason(error) };
    }
    try {
      return await keep(await still(stream));
    } catch (error) {
      return { name: "", error: reason(error) };
    } finally {
      stream.getTracks().forEach((track) => track.stop());
    }
  }

  // What is being shared, as it looks now.
  async function still(stream) {
    const video = document.createElement("video");
    video.muted = true;
    video.srcObject = stream;
    await video.play();
    // The browser's dialog has closed by the second frame.
    await nextFrame(video);
    await nextFrame(video);
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    return canvas;
  }

  async function keep(canvas) {
    const blob = await new Promise((done) => canvas.toBlob(done, "image/png"));
    return send(blob, "image");
  }

  async function start(audio) {
    if (recorder) return "";
    let stream;
    try {
      stream = await share(audio);
    } catch (error) {
      return reason(error);
    }
    const type = VIDEO_TYPES.find((each) => MediaRecorder.isTypeSupported(each)) || "";
    const chunks = [];
    const made = new MediaRecorder(stream, type ? { mimeType: type } : {});
    made.ondataavailable = (event) => {
      if (event.data.size) chunks.push(event.data);
    };
    made.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      recorder = null;
      emitEvent("sentinel-capture", { state: "saving" });
      const blob = new Blob(chunks, { type: type.split(";")[0] || "video/webm" });
      let saved;
      try {
        saved = await send(blob, "video");
      } catch (error) {
        saved = { name: "", error: reason(error) };
      }
      emitEvent("sentinel-capture", { state: "saved", ...saved });
    };
    // Ending the sharing in the browser's own bar ends the recording too.
    stream.getVideoTracks()[0].addEventListener("ended", stop);
    recorder = made;
    made.start(1000);
    return "";
  }

  function stop() {
    if (recorder && recorder.state !== "inactive") recorder.stop();
  }

  // ── the shortcut, and the area to keep ─────────────────────────────────

  const HELD = ["Shift", "Control", "Alt", "Meta"];
  let shortcut = ""; // the keys that take a screenshot; empty when there are none
  let words = {}; // what the page says while the area is chosen
  let taking = false; // a screenshot is being taken, or its area chosen
  let recording = false; // the keyboard is in the box where the shortcut is set

  // The keys held, in a fixed order, then the key's place on the keyboard:
  // "Ctrl+Shift+KeyS". The place, since Option with S types another letter.
  function keysOf(event) {
    const held = [];
    if (event.ctrlKey) held.push("Ctrl");
    if (event.altKey) held.push("Alt");
    if (event.shiftKey) held.push("Shift");
    if (event.metaKey) held.push("Meta");
    return [...held, event.code].join("+");
  }

  function listen(keys, said) {
    shortcut = keys || "";
    if (said) words = said;
  }

  // The box under Settings where the shortcut is set: while the keyboard is
  // in it, the keys held are told to the page as they go down and come up,
  // and the first other key pressed with them is the shortcut. Tab leaves the
  // box, as it leaves any other, and Esc leaves the shortcut as it is.
  function setting(on) {
    recording = on;
    emitEvent("sentinel-keys", { state: on ? "start" : "end" });
  }

  function held(event) {
    const names = keysOf(event).split("+").slice(0, -1).join("+");
    emitEvent("sentinel-keys", { state: "held", held: names });
  }

  function pressed(event) {
    if (HELD.includes(event.key)) return held(event);
    const keys = keysOf(event);
    if (keys === "Tab" || keys === "Shift+Tab") return undefined;
    event.preventDefault();
    event.stopPropagation();
    if (keys === "Escape") return emitEvent("sentinel-keys", { state: "held", held: "" });
    return emitEvent("sentinel-keys", { state: "keys", keys });
  }

  function released(event) {
    if (HELD.includes(event.key)) held(event);
  }

  function button(text, main) {
    const made = document.createElement("button");
    made.type = "button";
    made.textContent = text;
    made.style.cssText =
      "padding: 8px 16px; border-radius: 6px; font: inherit; font-size: 14px;" +
      "cursor: pointer; border: 1px solid #fff;" +
      (main ? "background: #fff; color: #0f172a;" : "background: transparent; color: #fff;");
    return made;
  }

  // Show a picture over the page, to drag an area on. Gives the area as a
  // picture of its own, the whole picture, or nothing when the person leaves.
  function choose(picture) {
    return new Promise((done) => {
      const before = document.activeElement;
      const veil = document.createElement("div");
      veil.setAttribute("role", "dialog");
      veil.setAttribute("aria-modal", "true");
      veil.setAttribute("aria-label", words.title || "");
      veil.style.cssText =
        "position: fixed; inset: 0; z-index: 9999; display: flex; gap: 12px;" +
        "flex-direction: column; padding: 16px; background: #0f172a; color: #fff;";
      const bar = document.createElement("div");
      bar.style.cssText = "display: flex; align-items: center; gap: 12px; flex-wrap: wrap;";
      const hint = document.createElement("p");
      hint.textContent = words.hint || "";
      hint.style.cssText = "flex: 1 1 320px; margin: 0; font-size: 14px;";
      const whole = button(words.whole || "", true);
      const cancel = button(words.cancel || "", false);
      bar.append(hint, whole, cancel);
      const stage = document.createElement("div");
      stage.style.cssText =
        "flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center;";
      const frame = document.createElement("div");
      frame.style.cssText =
        "position: relative; overflow: hidden; cursor: crosshair; touch-action: none;" +
        "outline: 1px solid rgb(255 255 255 / 0.4);";
      picture.style.cssText = "display: block; width: 100%; height: 100%;";
      const box = document.createElement("div");
      box.style.cssText =
        "position: absolute; display: none; pointer-events: none;" +
        "outline: 1px solid #fff; box-shadow: 0 0 0 9999px rgb(0 0 0 / 0.55);";
      frame.append(picture, box);
      stage.append(frame);
      veil.append(bar, stage);
      document.body.append(veil);

      // The picture as large as there is room for, and no larger than it is.
      function fit() {
        const room = stage.getBoundingClientRect();
        const scale = Math.min(room.width / picture.width, room.height / picture.height, 1);
        frame.style.width = `${Math.max(1, Math.floor(picture.width * scale))}px`;
        frame.style.height = `${Math.max(1, Math.floor(picture.height * scale))}px`;
        box.style.display = "none";
      }

      function close(kept) {
        document.removeEventListener("keydown", keys, true);
        window.removeEventListener("resize", fit);
        veil.remove();
        if (before && before.focus) before.focus();
        done(kept);
      }

      let from = null; // where the drag began, on the picture as it is shown
      function point(event) {
        const edge = frame.getBoundingClientRect();
        return {
          x: Math.min(Math.max(event.clientX - edge.left, 0), edge.width),
          y: Math.min(Math.max(event.clientY - edge.top, 0), edge.height),
        };
      }
      function drawn(to) {
        const area = {
          left: Math.min(from.x, to.x),
          top: Math.min(from.y, to.y),
          width: Math.abs(to.x - from.x),
          height: Math.abs(to.y - from.y),
        };
        box.style.left = `${area.left}px`;
        box.style.top = `${area.top}px`;
        box.style.width = `${area.width}px`;
        box.style.height = `${area.height}px`;
        box.style.display = "block";
        return area;
      }
      // The area as a picture of its own, in the picture's own points.
      function cut(area) {
        const scale = picture.width / frame.getBoundingClientRect().width;
        const left = Math.min(Math.round(area.left * scale), picture.width - 1);
        const top = Math.min(Math.round(area.top * scale), picture.height - 1);
        const part = document.createElement("canvas");
        part.width = Math.max(1, Math.min(Math.round(area.width * scale), picture.width - left));
        part.height = Math.max(1, Math.min(Math.round(area.height * scale), picture.height - top));
        part
          .getContext("2d")
          .drawImage(picture, left, top, part.width, part.height, 0, 0, part.width, part.height);
        return part;
      }
      frame.addEventListener("pointerdown", (event) => {
        if (event.button) return;
        event.preventDefault();
        frame.setPointerCapture(event.pointerId);
        from = point(event);
        drawn(from);
      });
      frame.addEventListener("pointermove", (event) => {
        if (from) drawn(point(event));
      });
      frame.addEventListener("pointerup", (event) => {
        if (!from) return;
        const area = drawn(point(event));
        from = null;
        // A click, or a slip of the hand, chooses nothing.
        if (area.width < 4 || area.height < 4) box.style.display = "none";
        else close(cut(area));
      });
      frame.addEventListener("pointercancel", () => {
        from = null;
        box.style.display = "none";
      });

      function keys(event) {
        if (event.key === "Escape") close(null);
        else if (event.key === "Enter" && event.target !== cancel) close(picture);
        // The Tab key stays on the two buttons: the page behind is not used.
        else if (event.key === "Tab") (document.activeElement === whole ? cancel : whole).focus();
        else return;
        event.preventDefault();
        event.stopPropagation();
      }
      whole.addEventListener("click", () => close(picture));
      cancel.addEventListener("click", () => close(null));
      document.addEventListener("keydown", keys, true);
      window.addEventListener("resize", fit);
      fit();
      whole.focus();
    });
  }

  // Take a picture of what the person picks, and keep the area they choose.
  async function area() {
    let stream;
    try {
      stream = await share(false, true);
    } catch (error) {
      return { name: "", error: reason(error) };
    }
    try {
      let picture;
      try {
        picture = await still(stream);
      } finally {
        stream.getTracks().forEach((track) => track.stop());
      }
      const kept = await choose(picture);
      return kept ? await keep(kept) : { name: "", error: "cancelled" };
    } catch (error) {
      return { name: "", error: reason(error) };
    }
  }

  document.addEventListener(
    "keydown",
    async (event) => {
      if (!shortcut || recording || event.repeat || keysOf(event) !== shortcut) return;
      event.preventDefault();
      if (taking) return;
      taking = true;
      try {
        emitEvent("sentinel-shot", await area());
      } finally {
        taking = false;
      }
    },
    true,
  );

  window.sentinelCapture = { picture, start, stop, listen, setting, pressed, released };
})();
