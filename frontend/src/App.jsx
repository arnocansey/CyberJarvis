import React, { useEffect, useMemo, useRef, useState } from "react";
import { useJarvis } from "./useJarvis.js";
import { createMicRecorder, createWakeWordListener, speechSupported, stopSpeaking } from "./voice.js";

const SUGGESTIONS = [
  "Run morning briefing playbook",
  "Check my security status",
  "Scan persistence and startup entries",
  "Search my documents for firewall",
  "Open Notepad",
  "Git status for this project",
  "Capture screenshot and describe",
  "Add reminder: patch server at 5pm",
];

export default function App() {
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const j = useJarvis({ voiceEnabled });
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [booting, setBooting] = useState(true);
  const compact = typeof window !== "undefined" && new URLSearchParams(window.location.search).get("compact") === "1";
  const recRef = useRef(null);
  const wakeRef = useRef(null);
  const scrollRef = useRef(null);

  useEffect(() => {
    const t = setTimeout(() => setBooting(false), 2900);
    return () => clearTimeout(t);
  }, []);

  useEffect(() => {
    const onSpeak = (e) => setSpeaking(!!e.detail?.speaking);
    window.addEventListener("cj-speak", onSpeak);
    return () => window.removeEventListener("cj-speak", onSpeak);
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [j.transcript, j.thinking]);

  const alerts = useMemo(() => {
    const highProcs = j.findings.processes.filter((p) => p.band === "high" || p.band === "medium").length;
    const badConns = j.findings.connections.filter((c) => c.suspicious_port).length;
    const fails = j.findings.events?.failed_logins || 0;
    return highProcs + badConns + (fails > 0 ? 1 : 0);
  }, [j.findings]);

  const orbState = listening
    ? "listening"
    : transcribing || j.thinking
      ? "thinking"
      : speaking
        ? "speaking"
        : "idle";

  const submit = (text) => {
    const t = (text ?? input).trim();
    if (!t) return;
    j.sendMessage(t, "text");
    setInput("");
  };

  const startListening = async () => {
    if (speaking || j.thinking) {
      stopSpeaking();
      j.cancelTurn?.();
    }
    if (listening) {
      setListening(false);
      setTranscribing(true);
      try {
        const text = await recRef.current?.stopAndTranscribe();
        if (text) j.sendMessage(text, "voice");
      } catch (e) {
        j.addSystem?.(`Voice input failed: ${e.message || e}`);
      } finally {
        setTranscribing(false);
        recRef.current = null;
      }
      return;
    }
    if (!speechSupported()) {
      submit("Check my security status");
      return;
    }
    try {
      const rec = createMicRecorder();
      await rec.start();
      recRef.current = rec;
      setListening(true);
    } catch (e) {
      setListening(false);
      recRef.current = null;
    }
  };

  useEffect(() => {
    if (!j.settings?.wake_word || !j.health?.wakeword?.available) {
      wakeRef.current?.stop();
      wakeRef.current = null;
      return;
    }
    const listener = createWakeWordListener({
      onWake: () => {
        if (!listening && !transcribing && !j.thinking) startListening();
      },
    });
    wakeRef.current = listener;
    listener.start().catch(() => {});
    return () => listener.stop();
  }, [j.settings?.wake_word, j.health?.wakeword?.available, listening, transcribing, j.thinking]);

  const micLabel = listening ? "STOP" : transcribing ? "..." : "ACTIVATE";

  return (
    <div className={`app ${j.settings?.incident_mode ? "incident" : ""} ${compact ? "compact" : ""}`}>
      <div className="bg-grid" />
      <div className="bg-scan" />
      <div className="bg-vignette" />
      {booting && <BootSequence />}

      <header className="topbar">
        <div className="brand">
          <ArcReactor size={42} state={orbState} />
          <div>
            <h1>CYBER<span>JARVIS</span></h1>
            <p className="tagline">Local AI Security Copilot</p>
          </div>
        </div>
        <div className="top-actions">
          {j.health?.provider && (
            <span className={`pill ${j.health.provider.active === "ollama" ? "ok" : "neutral"}`} title={j.health.provider.reason || ""}>
              <i className="dot" />
              {j.health.provider.active === "ollama" ? `OLLAMA - ${j.health.provider.model}` : "DEMO BRAIN"}
            </span>
          )}
          <span className={`pill ${j.connected ? "ok" : "bad"}`}><i className="dot" />{j.connected ? "ONLINE" : "OFFLINE"}</span>
          <button
            className={`ghost ${j.settings?.offline_mode ? "on warn" : ""}`}
            onClick={() => j.updateSettings({ offline_mode: !j.settings?.offline_mode })}
            title="Blocks VirusTotal, external scans, and cloud lookups"
          >
            {j.settings?.offline_mode ? "OFFLINE" : "ONLINE MODE"}
          </button>
          <button
            className={`ghost ${j.settings?.background_monitor ? "on" : ""}`}
            onClick={() => j.updateSettings({ background_monitor: !j.settings?.background_monitor })}
            title="Background threat radar scans every ~90s (15s in incident mode)"
          >
            {j.settings?.background_monitor ? "MONITOR ON" : "MONITOR OFF"}
          </button>
          <button
            className={`ghost ${j.settings?.incident_mode ? "on warn" : ""}`}
            onClick={() => j.updateSettings({ incident_mode: !j.settings?.incident_mode, background_monitor: true })}
            title="Red alert theme + faster monitor scans"
          >
            {j.settings?.incident_mode ? "INCIDENT" : "NORMAL"}
          </button>
          <button
            className={`ghost ${j.settings?.wake_word ? "on" : ""}`}
            onClick={() => j.updateSettings({ wake_word: !j.settings?.wake_word })}
            title={j.health?.wakeword?.available ? "Say Jarvis to activate" : "Set PICOVOICE_ACCESS_KEY in backend .env"}
            disabled={!j.health?.wakeword?.has_access_key}
          >
            {j.settings?.wake_word ? "HEY JARVIS" : "WAKE OFF"}
          </button>
          <button
            className={`ghost ${j.settings?.confirm_launch ? "on" : ""}`}
            onClick={() => j.updateSettings({ confirm_launch: !j.settings?.confirm_launch })}
            title="When on, opening apps, URLs, and files requires approval"
          >
            {j.settings?.confirm_launch ? "CONFIRM LAUNCH" : "AUTO LAUNCH"}
          </button>
          <button className="ghost" onClick={() => j.exportReport("md")} title="Export conversation report">
            EXPORT
          </button>
          <button className={`ghost ${voiceEnabled ? "on" : ""}`} onClick={() => setVoiceEnabled((v) => !v)}>
            {voiceEnabled ? "VOICE ON" : "VOICE OFF"}
          </button>
        </div>
      </header>

      <main className={`grid ${compact ? "grid-compact" : ""}`}>
        {!compact && (
        <section className="col left">
          <Card title="System Telemetry">
            <div className="gauges">
              <Gauge label="CPU" value={j.status.cpu} />
              <Gauge label="MEM" value={j.status.mem} />
            </div>
          </Card>

          <Card title="Threat Radar">
            <div className={`radar ${alerts > 0 ? "alert" : ""}`}>
              <div className="radar-rings" />
              <div className="radar-sweep" />
              <div className="radar-core">
                <div className="radar-count">{alerts}</div>
                <div className="radar-label">{alerts > 0 ? "ANOMALIES" : "ALL CLEAR"}</div>
              </div>
            </div>
          </Card>

          <Card title="Agent Activity" grow>
            {j.activity.length === 0 && !j.thinking && <p className="muted">Idle. Awaiting command.</p>}
            <ul className="activity">
              {j.activity.map((a, i) => (
                <li key={i} className={a.state}>
                  <span className="adot" /> {a.tool} <em>{a.state}</em>
                </li>
              ))}
              {j.thinking && <li className="running"><span className="adot" /> reasoning <em>...</em></li>}
            </ul>
          </Card>
        </section>
        )}

        <section className={`col center ${compact ? "center-full" : ""}`}>
          <Card title="Conversation" grow>
            <div className="transcript" ref={scrollRef}>
              {j.transcript.length === 0 && (
                <div className="empty">
                  <ArcReactor size={120} state={orbState} />
                  <p>Press <strong>ACTIVATE</strong> or type a command.</p>
                </div>
              )}
              {j.transcript.map((m, i) => (
                <Bubble key={m.ts + "_" + i} m={m} isLast={i === j.transcript.length - 1} />
              ))}
              {j.thinking && j.streamingText && (
                <div className="bubble jarvis thinking">
                  <span className="who">JARVIS</span>
                  <p>{j.streamingText}<span className="caret" /></p>
                </div>
              )}
              {j.thinking && !j.streamingText && (
                <div className="bubble jarvis thinking">
                  <span className="who">JARVIS</span>
                  <p>analyzing<span className="ellipsis" /></p>
                </div>
              )}
            </div>

            <div className="voicebar">
              <VoiceOrb state={orbState} />
              <div className="voicebar-state">{orbState.toUpperCase()}</div>
            </div>

            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => submit(s)}>{s}</button>
              ))}
            </div>

            <div className="composer">
              <button
                className={`mic ${listening ? "live" : ""}`}
                onClick={startListening}
                disabled={transcribing}
                title="Activate Jarvis (click to talk, click again to send)"
              >
                {micLabel}
              </button>
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submit()}
                placeholder="Type a command for Jarvis..."
              />
              <button className="send" onClick={() => submit()}>SEND</button>
            </div>
          </Card>
        </section>

        {!compact && (
        <section className="col right">
          <Card title="Security Timeline" grow>
            {j.timeline.length === 0 && <p className="muted">No events yet.</p>}
            <ul className="timeline">
              {j.timeline.slice(0, 25).map((e, i) => (
                <li key={i} className={`tl-${e.severity || "info"}`}>
                  <span className="tl-kind">{e.kind}</span>
                  <span className="tl-title">{e.title}</span>
                  <span className="tl-ts">{e.ts?.replace("T", " ").replace("Z", "")}</span>
                </li>
              ))}
            </ul>
          </Card>

          <Card title="Findings" grow>
            {j.findings.processes.length === 0 && j.findings.connections.length === 0 && !j.findings.file && (
              <p className="muted">No scan run yet.</p>
            )}
            {j.findings.processes.map((p) => (
              <div key={p.pid} className="finding">
                <div className="finding-head">
                  <span className="fname">{p.name}</span>
                  <span className={`badge ${p.band}`}>{p.score}/100</span>
                </div>
                <div className="scorebar"><div className={`fill ${p.band}`} style={{ width: `${p.score}%` }} /></div>
                <div className="factors">{(p.factors || []).join(" - ")}</div>
              </div>
            ))}
            {j.findings.connections.filter((c) => c.suspicious_port).map((c, i) => (
              <div key={i} className="finding conn">
                <span className="fname">{c.process}</span>
                <span className="arrow">{"\u2192"}</span>
                <span className="ip">{c.raddr}</span>
                <span className="badge high">SUSPICIOUS</span>
              </div>
            ))}
            {j.findings.events?.failed_logins > 0 && (
              <div className="finding conn">
                <span className="fname">Failed logins</span>
                <span className="badge medium">{j.findings.events.failed_logins}</span>
              </div>
            )}
            {j.findings.events?.source && (
              <div className="source-note">events source: {j.findings.events.source}</div>
            )}
            {j.findings.file && <FileFinding file={j.findings.file} />}
          </Card>

          <Card title="Audit Log">
            {j.audit.length === 0 && <p className="muted">No actions taken.</p>}
            <ul className="audit">
              {j.audit.map((e, i) => (
                <li key={i}>
                  <span className="audit-action">{e.action}</span>
                  <span className="audit-res">{e.result}</span>
                  <span className="audit-ts">{e.ts.replace("T", " ").replace("Z", "")}</span>
                </li>
              ))}
            </ul>
          </Card>
        </section>
        )}
      </main>

      {j.pendingConfirm && (
        <div className="modal-overlay">
          <div className="modal">
            <div className="modal-scan" />
            <h3>// CONFIRM ACTION</h3>
            <p className="modal-action">{j.pendingConfirm.action}<code>{JSON.stringify(j.pendingConfirm.args)}</code></p>
            <p className="modal-reason">{j.pendingConfirm.reason}</p>
            <div className="modal-actions">
              <button className="deny" onClick={() => j.respondConfirm(false)}>DENY</button>
              <button className="approve" onClick={() => j.respondConfirm(true)}>APPROVE</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Bubble({ m, isLast }) {
  const who = m.role === "jarvis" ? "JARVIS" : m.role === "user" ? "YOU" : "SYS";
  return (
    <div className={`bubble ${m.role}`}>
      <span className="who">{who}</span>
      {m.role === "jarvis" && isLast ? <Typewriter text={m.text} /> : <p>{m.text}</p>}
    </div>
  );
}

function Typewriter({ text }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    setN(0);
    let i = 0;
    const id = setInterval(() => {
      i += 2;
      setN(i);
      if (i >= text.length) clearInterval(id);
    }, 18);
    return () => clearInterval(id);
  }, [text]);
  return <p>{text.slice(0, n)}{n < text.length && <span className="caret" />}</p>;
}

function Card({ title, children, grow }) {
  return (
    <div className={`card ${grow ? "grow" : ""}`}>
      <span className="corner tl" /><span className="corner tr" />
      <span className="corner bl" /><span className="corner br" />
      <div className="card-title">{title}</div>
      <div className="card-scanline" />
      <div className="card-body">{children}</div>
    </div>
  );
}

function ArcReactor({ size = 60, state = "idle" }) {
  return (
    <div className={`arc ${state}`} style={{ width: size, height: size }}>
      <div className="arc-ring r1" />
      <div className="arc-ring r2" />
      <div className="arc-ring r3" />
      <div className="arc-core" />
    </div>
  );
}

function VoiceOrb({ state }) {
  return (
    <div className={`orb ${state}`}>
      <div className="orb-ripple" />
      <div className="orb-ripple d2" />
      <div className="orb-core">
        <div className="orb-bars">
          {Array.from({ length: 5 }).map((_, i) => <span key={i} style={{ animationDelay: `${i * 0.12}s` }} />)}
        </div>
      </div>
    </div>
  );
}

function FileFinding({ file }) {
  const name = (file.path || "").split(/[\\/]/).pop() || file.path;
  const vt = file.virustotal || {};
  let vtLabel = "VT: offline/disabled";
  let vtTone = "low";
  if (vt.available && vt.found) {
    const mal = (vt.malicious || 0) + (vt.suspicious || 0);
    vtLabel = mal > 0 ? `VT: ${mal} flagged` : "VT: clean";
    vtTone = mal > 0 ? "high" : "low";
  } else if (vt.available && vt.found === false) {
    vtLabel = "VT: not seen";
    vtTone = "medium";
  } else if (vt.reason === "no_api_key") {
    vtLabel = "VT: no API key";
    vtTone = "medium";
  }
  return (
    <div className="finding file">
      <div className="finding-head">
        <span className="fname">{name}</span>
        <span className={`badge ${file.packing_suspected ? "high" : "low"}`}>entropy {file.entropy}</span>
      </div>
      <div className="factors">sha256 {String(file.sha256).slice(0, 16)}...</div>
      <div className="filemeta">
        {file.packing_suspected && <span className="badge high">packing suspected</span>}
        <span className={`badge ${vtTone}`}>{vtLabel}</span>
      </div>
    </div>
  );
}

function Gauge({ label, value }) {
  const v = Math.max(0, Math.min(100, value || 0));
  const tone = v > 85 ? "high" : v > 60 ? "medium" : "ok";
  return (
    <div className="gauge">
      <div className={`ring ${tone}`} style={{ "--val": `${v * 3.6}deg` }}>
        <span>{Math.round(v)}%</span>
      </div>
      <div className="gauge-label">{label}</div>
    </div>
  );
}

function BootSequence() {
  const lines = [
    "INITIALIZING CYBERJARVIS CORE...",
    "LOADING TOOL REGISTRY... OK",
    "CONNECTING TO LOCAL BRAIN... OK",
    "ARMING THREAT RADAR... OK",
    "SYSTEMS ONLINE.",
  ];
  return (
    <div className="boot">
      <ArcReactor size={160} state="thinking" />
      <div className="boot-title">CYBER<span>JARVIS</span></div>
      <div className="boot-lines">
        {lines.map((l, i) => (
          <div key={i} className="boot-line" style={{ animationDelay: `${0.3 + i * 0.42}s` }}>{l}</div>
        ))}
      </div>
      <div className="boot-bar"><div className="boot-bar-fill" /></div>
    </div>
  );
}
