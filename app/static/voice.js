// Push-to-talk on the chat page: the clip goes to POST /api/turn, the reply text is
// shown and its audio played. Shows how long the reply took after release.
(() => {
  const chat = document.querySelector(".chat");
  const btn = document.getElementById("ptt");
  const status = document.getElementById("voice-status");
  const turns = document.getElementById("turns");
  if (!chat || !btn || !window.laoshiAudio || !window.laoshiRecorder) return;

  const say = (msg) => { status.textContent = msg; };
  if (chat.dataset.voice !== "1") return;
  if (!window.laoshiRecorder.supported) {
    say("Voice needs HTTPS (or localhost) and a browser with MediaRecorder.");
    return;
  }
  btn.hidden = false;

  async function send(blob, released) {
    btn.disabled = true;
    say("老师 is listening…");
    const form = new FormData();
    form.append("session_id", chat.dataset.session);
    form.append("audio", blob, window.laoshiRecorder.fileName(blob));
    try {
      const r = await fetch("/api/turn", { method: "POST", body: form });
      const data = await r.json().catch(() => ({ error: `Server error (${r.status})` }));
      if (!r.ok) {
        say((data.transcript ? `Heard: ${data.transcript} — ` : "") + (data.error || "Something went wrong."));
        return;
      }
      turns.insertAdjacentHTML("beforeend", data.html);
      document.dispatchEvent(new CustomEvent("laoshi:turns-added"));
      say(`Text in ${((performance.now() - released) / 1000).toFixed(1)}s…`);
      await window.laoshiAudio.play(data.audio_url);
      const audioMs = performance.now() - released;
      say(`Audio started ${(audioMs / 1000).toFixed(1)}s after release ` +
          `(stt ${data.timings_ms.stt}ms, llm ${data.timings_ms.llm}ms).`);
      console.info("laoshi voice turn", { audioMs, server: data.timings_ms });
    } catch (err) {
      say("Network or audio error: " + err.message);
    } finally {
      btn.disabled = false;
    }
  }

  window.laoshiRecorder.attach(btn, { onClip: send, onStatus: say });
})();
