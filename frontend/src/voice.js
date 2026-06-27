// Offline-first voice. Primary path: backend faster-whisper (STT) + pyttsx3 (TTS)
// over HTTP. Fallback: browser Web Speech API when the backend voice endpoints
// are unavailable.

const HTTP_BASE = "http://127.0.0.1:8765";

function emitSpeak(speaking) {
  try {
    window.dispatchEvent(new CustomEvent("cj-speak", { detail: { speaking } }));
  } catch (e) {
    /* no-op */
  }
}

let currentAudio = null;

function stopAudio() {
  try {
    if (currentAudio) {
      currentAudio.pause();
      currentAudio = null;
    }
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  } catch (e) {
    /* no-op */
  }
}

function browserSpeak(text) {
  try {
    if (!("speechSynthesis" in window) || !text) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.02;
    u.pitch = 0.9;
    const voices = window.speechSynthesis.getVoices();
    const preferred =
      voices.find((v) => /male|daniel|google uk english male|david/i.test(v.name)) ||
      voices.find((v) => /en-GB|en_GB/i.test(v.lang)) ||
      voices[0];
    if (preferred) u.voice = preferred;
    u.onstart = () => emitSpeak(true);
    u.onend = () => emitSpeak(false);
    u.onerror = () => emitSpeak(false);
    window.speechSynthesis.speak(u);
  } catch (e) {
    /* no-op */
  }
}

export function stopSpeaking() {
  stopAudio();
}

export async function speak(text) {
  if (!text) return;
  try {
    const res = await fetch(`${HTTP_BASE}/api/tts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (res.ok) {
      const blob = await res.blob();
      stopAudio();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      currentAudio = audio;
      audio.onplay = () => emitSpeak(true);
      audio.onended = () => {
        emitSpeak(false);
        URL.revokeObjectURL(url);
        if (currentAudio === audio) currentAudio = null;
      };
      audio.onerror = () => {
        emitSpeak(false);
        browserSpeak(text);
      };
      await audio.play();
      return;
    }
  } catch (e) {
    /* backend unavailable -> fall back */
  }
  browserSpeak(text);
}

// STT support requires mic capture + MediaRecorder (Chromium in Electron has it).
export function speechSupported() {
  return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder);
}

async function transcribeBlob(blob) {
  const res = await fetch(`${HTTP_BASE}/api/stt`, {
    method: "POST",
    headers: { "Content-Type": blob.type || "application/octet-stream" },
    body: blob,
  });
  const data = await res.json().catch(() => ({ ok: false }));
  if (!res.ok || !data.ok) throw new Error(data.error || "transcription failed");
  return (data.text || "").trim();
}

// Returns a controller: start(), stopAndTranscribe() -> text, cancel().
export function createMicRecorder() {
  let recorder = null;
  let stream = null;
  let chunks = [];

  return {
    async start() {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      recorder = new MediaRecorder(stream);
      chunks = [];
      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunks.push(e.data);
      };
      recorder.start();
    },
    stopAndTranscribe() {
      return new Promise((resolve, reject) => {
        if (!recorder) {
          resolve("");
          return;
        }
        recorder.onstop = async () => {
          try {
            const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
            stream?.getTracks().forEach((t) => t.stop());
            resolve(await transcribeBlob(blob));
          } catch (e) {
            reject(e);
          }
        };
        try {
          recorder.stop();
        } catch (e) {
          reject(e);
        }
      });
    },
    cancel() {
      try {
        if (recorder && recorder.state !== "inactive") recorder.stop();
        stream?.getTracks().forEach((t) => t.stop());
      } catch (e) {
        /* no-op */
      }
    },
  };
}

/** Listen for "Jarvis" via backend Porcupine; calls onWake when detected. */
export function createWakeWordListener({ onWake }) {
  let stream = null;
  let ctx = null;
  let processor = null;
  let buffer = [];
  let stopped = false;
  let busy = false;

  async function flush() {
    if (busy || buffer.length < 16000 || stopped) return;
    busy = true;
    const chunk = buffer.splice(0, 16000);
    const pcm = new Int16Array(chunk.length);
    for (let i = 0; i < chunk.length; i++) {
      pcm[i] = Math.max(-32768, Math.min(32767, Math.floor(chunk[i] * 32767)));
    }
    try {
      const res = await fetch(`${HTTP_BASE}/api/wakeword/detect`, {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream", "X-Sample-Rate": "16000" },
        body: pcm.buffer,
      });
      const data = await res.json();
      if (data.detected) onWake?.();
    } catch (e) {
      /* ignore */
    } finally {
      busy = false;
    }
  }

  return {
    async start() {
      stopped = false;
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      ctx = new AudioContext({ sampleRate: 16000 });
      const source = ctx.createMediaStreamSource(stream);
      processor = ctx.createScriptProcessor(4096, 1, 1);
      processor.onaudioprocess = (e) => {
        if (stopped) return;
        buffer.push(...e.inputBuffer.getChannelData(0));
        if (buffer.length >= 16000) flush();
      };
      source.connect(processor);
      processor.connect(ctx.destination);
    },
    stop() {
      stopped = true;
      try {
        processor?.disconnect();
        ctx?.close();
        stream?.getTracks().forEach((t) => t.stop());
      } catch (e) {
        /* no-op */
      }
      buffer = [];
    },
  };
}
