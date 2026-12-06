/* The video cutter of the Captures page. While the video plays, the parts cut
   out of it are skipped, so it plays as it will be saved; a paused video can
   be moved anywhere, to find where a cut starts or ends.

   The page says which parts are kept with sentinelCutter.keep(), and asks
   where the video is with sentinelCutter.now(). */
(function () {
  "use strict";

  const NEAR = 0.05; // seconds
  let kept = [];

  function player() {
    const found = document.getElementById("s-cut-video");
    if (!found) return null;
    return found.tagName === "VIDEO" ? found : found.querySelector("video");
  }

  function follow(event) {
    const video = event.target;
    if (video.paused || !kept.length) return;
    const now = video.currentTime;
    if (kept.some(([first, last]) => now >= first - NEAR && now < last)) return;
    const next = kept.find(([first]) => first > now);
    if (next) video.currentTime = next[0];
    else video.pause();
  }

  function begin(event) {
    const video = event.target;
    if (!kept.length) return;
    const now = video.currentTime;
    const end = kept[kept.length - 1][1];
    if (now >= end - NEAR || now < kept[0][0]) video.currentTime = kept[0][0];
  }

  window.sentinelCutter = {
    keep(parts) {
      kept = parts;
      const video = player();
      if (video && !video.dataset.cutter) {
        video.dataset.cutter = "1";
        video.addEventListener("timeupdate", follow);
        video.addEventListener("play", begin);
      }
    },

    now() {
      const video = player();
      return video ? video.currentTime : 0;
    },
  };
})();
