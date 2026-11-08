// Push-to-talk for the chat page.
// Hold the button (or the space bar outside the text box), speak, release.
// The clip goes to POST /api/turn; the reply text is shown and its audio played.
(() => {
  const chat = document.querySelector(".chat");
  const btn = document.getElementById("ptt");
  const status = document.getElementById("voice-status");
  const turns = document.getElementById("turns");
  if (!chat || !btn || !window.laoshiAudio) return;

  const say = (msg) => { status.textContent = msg; };
  if (chat.dataset.voice !== "1") return;
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    say("Voice needs HTTPS (or localhost) and a browser with MediaRecorder.");
    return;
  }
  btn.hidden = false;

  const MIN_MS = 350;
  const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"]
    .find((t) => MediaRecorder.isTypeSupported(t)) || "";
  let stream = null, rec = null, chunks = [], startedAt = 0, busy = false, holding = false;

  async function getStream() {
    if (stream && stream.getTracks().every((t) => t.readyState === "live")) return stream;
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    });
    return stream;
  }

  async function start() {
    if (busy || holding) return;
    holding = true;
    window.laoshiAudio.unlock();
    window.laoshiAudio.stop();
    try {
      const s = await getStream();
      if (!holding) return; // released while the permission prompt was open
      chunks = [];
      rec = new MediaRecorder(s, mime ? { mimeType: mime } : undefined);
      rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      rec.start();
      startedAt = performance.now();
      btn.classList.add("recording");
      say("Listening… release to send");
    } catch (err) {
      holding = false;
      say("Microphone not available: " + (err.message || err.name));
    }
  }

  function stop() {
    if (!holding) return;
    holding = false;
    btn.classList.remove("recording");
    if (!rec || rec.state !== "recording") return;
    const heldMs = performance.now() - startedAt;
    rec.onstop = () => {
      if (heldMs < MIN_MS) { say("Hold the button while you speak."); return; }
      send(new Blob(chunks, { type: rec.mimeType || mime || "audio/webm" }));
    };
    rec.stop();
  }

  async function send(blob) {
    busy = true;
    btn.disabled = true;
    const released = performance.now();
    say("老师 is listening…");
    const ext = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
    const form = new FormData();
    form.append("session_id", chat.dataset.session);
    form.append("audio", blob, `clip.${ext}`);
    try {
      const r = await fetch("/api/turn", { method: "POST", body: form });
      const data = await r.json().catch(() => ({ error: `Server error (${r.status})` }));
      if (!r.ok) {
        say((data.transcript ? `Heard: ${data.transcript} — ` : "") + (data.error || "Something went wrong."));
        return;
      }
      turns.insertAdjacentHTML("beforeend", data.html);
      document.dispatchEvent(new CustomEvent("laoshi:turns-added"));
      const textMs = performance.now() - released;
      say(`Text in ${(textMs / 1000).toFixed(1)}s…`);
      await window.laoshiAudio.play(data.audio_url);
      const audioMs = performance.now() - released;
      say(`Audio started ${(audioMs / 1000).toFixed(1)}s after release ` +
          `(stt ${data.timings_ms.stt}ms, llm ${data.timings_ms.llm}ms).`);
      console.info("laoshi voice turn", { textMs, audioMs, server: data.timings_ms });
    } catch (err) {
      say("Network error: " + err.message);
    } finally {
      busy = false;
      btn.disabled = false;
    }
  }

  btn.addEventListener("pointerdown", (e) => { e.preventDefault(); btn.setPointerCapture?.(e.pointerId); start(); });
  btn.addEventListener("pointerup", stop);
  btn.addEventListener("pointercancel", stop);
  btn.addEventListener("contextmenu", (e) => e.preventDefault()); // long-press menu on mobile

  // Laptop: hold the space bar when the text box is not focused.
  document.addEventListener("keydown", (e) => {
    if (e.code !== "Space" || e.repeat || e.target.matches?.("textarea, input, select, button")) return;
    e.preventDefault();
    start();
  });
  document.addEventListener("keyup", (e) => {
    if (e.code === "Space" && holding) { e.preventDefault(); stop(); }
  });
})();
