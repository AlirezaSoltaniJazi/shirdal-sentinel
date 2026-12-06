// Screen captures this browser takes: a picture or a recording of the screen,
// a window or a tab the person picks in the browser's own dialog. The file goes
// to the web app, which saves it in the format and the folder the settings name.
(() => {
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

  async function share(audio) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
      throw new Error("unsupported");
    }
    return navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio });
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
      const blob = await new Promise((done) => canvas.toBlob(done, "image/png"));
      return await send(blob, "image");
    } catch (error) {
      return { name: "", error: reason(error) };
    } finally {
      stream.getTracks().forEach((track) => track.stop());
    }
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

  window.sentinelCapture = { picture, start, stop };
})();
