// Shared push-to-talk recorder. Hold a button (or the space bar outside text fields),
// speak, release. Calls onClip(blob, releasedAt) with the recording.
// Usage: laoshiRecorder.attach(button, { onClip, onStatus, minMs })
(() => {
  const supported = !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  const mime = supported
    ? ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"]
        .find((t) => MediaRecorder.isTypeSupported(t)) || ""
    : "";
  let stream = null;

  async function getStream() {
    if (stream && stream.getTracks().every((t) => t.readyState === "live")) return stream;
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
    return stream;
  }

  function attach(btn, { onClip, onStatus = () => {}, minMs = 350 }) {
    let rec = null, chunks = [], startedAt = 0, holding = false;
    const isBusy = () => btn.disabled;

    async function start() {
      if (isBusy() || holding) return;
      holding = true;
      window.laoshiAudio?.unlock();
      window.laoshiAudio?.stop();
      try {
        const s = await getStream();
        if (!holding) return; // released while the permission prompt was open
        chunks = [];
        rec = new MediaRecorder(s, mime ? { mimeType: mime } : undefined);
        rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
        rec.start();
        startedAt = performance.now();
        btn.classList.add("recording");
        onStatus("Listening… release to send");
      } catch (err) {
        holding = false;
        onStatus("Microphone not available: " + (err.message || err.name));
      }
    }

    function stop() {
      if (!holding) return;
      holding = false;
      btn.classList.remove("recording");
      if (!rec || rec.state !== "recording") return;
      const heldMs = performance.now() - startedAt;
      const r = rec;
      r.onstop = () => {
        if (heldMs < minMs) { onStatus("Hold the button while you speak."); return; }
        onClip(new Blob(chunks, { type: r.mimeType || mime || "audio/webm" }), performance.now());
      };
      r.stop();
    }

    btn.addEventListener("pointerdown", (e) => { e.preventDefault(); btn.setPointerCapture?.(e.pointerId); start(); });
    btn.addEventListener("pointerup", stop);
    btn.addEventListener("pointercancel", stop);
    btn.addEventListener("contextmenu", (e) => e.preventDefault());
    document.addEventListener("keydown", (e) => {
      if (e.code !== "Space" || e.repeat || !btn.isConnected || btn.hidden) return;
      if (e.target.matches?.("textarea, input, select, button")) return;
      e.preventDefault();
      start();
    });
    document.addEventListener("keyup", (e) => {
      if (e.code === "Space" && holding) { e.preventDefault(); stop(); }
    });
  }

  function fileName(blob) {
    const ext = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
    return `clip.${ext}`;
  }

  window.laoshiRecorder = { supported, attach, fileName };
})();
