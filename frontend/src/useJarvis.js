import { useCallback, useEffect, useRef, useState } from "react";
import { speak, stopSpeaking } from "./voice.js";

const HTTP_BASE = "http://127.0.0.1:8765";
const WS_URL = "ws://127.0.0.1:8765/ws";

let msgCounter = 0;
const nextId = () => `u_${Date.now()}_${msgCounter++}`;

export function useJarvis({ voiceEnabled }) {
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState({ cpu: 0, mem: 0 });
  const [transcript, setTranscript] = useState([]);
  const [activity, setActivity] = useState([]);
  const [findings, setFindings] = useState({ processes: [], connections: [], events: null, file: null });
  const [pendingConfirm, setPendingConfirm] = useState(null);
  const [audit, setAudit] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [thinking, setThinking] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [health, setHealth] = useState(null);
  const [settings, setSettings] = useState({ confirm_launch: false, incident_mode: false, compact_mode: false });
  const wsRef = useRef(null);
  const voiceRef = useRef(voiceEnabled);
  const streamBufRef = useRef("");
  voiceRef.current = voiceEnabled;

  const addLine = useCallback((role, text) => {
    setTranscript((t) => [...t, { role, text, ts: Date.now() }]);
  }, []);

  const addSystem = useCallback((text) => addLine("system", text), [addLine]);

  const fetchAudit = useCallback(async () => {
    try {
      const r = await fetch(`${HTTP_BASE}/api/audit?limit=25`);
      const data = await r.json();
      setAudit(data.entries || []);
    } catch (e) {
      /* offline */
    }
  }, []);

  const fetchTimeline = useCallback(async () => {
    try {
      const r = await fetch(`${HTTP_BASE}/api/timeline?limit=60`);
      const data = await r.json();
      setTimeline(data.events || []);
    } catch (e) {
      /* offline */
    }
  }, []);

  const fetchHealth = useCallback(async () => {
    try {
      const r = await fetch(`${HTTP_BASE}/api/health`);
      const data = await r.json();
      setHealth(data);
      if (data.settings) setSettings(data.settings);
    } catch (e) {
      /* offline */
    }
  }, []);

  const updateSettings = useCallback(async (patch) => {
    try {
      const r = await fetch(`${HTTP_BASE}/api/settings`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch),
      });
      const data = await r.json();
      setSettings(data);
      setHealth((h) => (h ? { ...h, settings: data } : h));
      if ("incident_mode" in patch || "background_monitor" in patch) fetchTimeline();
    } catch (e) {
      /* offline */
    }
  }, [fetchTimeline]);

  const cancelTurn = useCallback(() => {
    stopSpeaking();
    setStreamingText("");
    streamBufRef.current = "";
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "cancel_turn", id: nextId() }));
    }
    setThinking(false);
  }, []);

  useEffect(() => {
    let alive = true;
    let retry;

    const connect = () => {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!alive) return;
        setConnected(true);
        fetchAudit();
        fetchHealth();
        fetchTimeline();
      };

      ws.onclose = () => {
        if (!alive) return;
        setConnected(false);
        retry = setTimeout(connect, 1500);
      };

      ws.onerror = () => ws.close();

      ws.onmessage = (ev) => {
        const m = JSON.parse(ev.data);
        switch (m.type) {
          case "status_update":
            setStatus({ cpu: m.cpu, mem: m.mem });
            break;
          case "tool_started":
            setThinking(true);
            setActivity((a) => [...a, { tool: m.tool, state: "running" }]);
            fetchTimeline();
            break;
          case "tool_result": {
            setActivity((a) =>
              a.map((x, i) => (i === a.length - 1 && x.tool === m.tool ? { ...x, state: m.result?.ok ? "done" : "error" } : x))
            );
            const res = m.result?.result;
            if (res) {
              if (m.tool === "analyze_processes") setFindings((f) => ({ ...f, processes: res.processes || [] }));
              if (m.tool === "network_connections") setFindings((f) => ({ ...f, connections: res.connections || [] }));
              if (m.tool === "recent_security_events") setFindings((f) => ({ ...f, events: res }));
              if (m.tool === "analyze_file") setFindings((f) => ({ ...f, file: res }));
              if (m.tool === "check_persistence") setFindings((f) => ({ ...f, persistence: res }));
              if (m.tool === "defender_status") setFindings((f) => ({ ...f, defender: res }));
            }
            fetchTimeline();
            break;
          }
          case "confirm_request":
            setPendingConfirm({ id: m.id, action: m.action, args: m.args, reason: m.reason });
            break;
          case "proactive_alert":
            addLine("jarvis", m.text || "Proactive alert");
            if (voiceRef.current && m.text) speak(m.text);
            fetchTimeline();
            break;
          case "agent_route":
            setActivity((a) => [...a, { tool: `route:${m.route}`, state: "done" }]);
            break;
          case "assistant_token":
            streamBufRef.current += m.token || "";
            setStreamingText(streamBufRef.current);
            setThinking(true);
            break;
          case "assistant_final":
            setThinking(false);
            setStreamingText("");
            streamBufRef.current = "";
            if (m.id !== "boot" || m.text) addLine("jarvis", m.text);
            if (m.speak && voiceRef.current) speak(m.text);
            fetchAudit();
            fetchTimeline();
            break;
          case "turn_cancelled":
            setThinking(false);
            setStreamingText("");
            streamBufRef.current = "";
            break;
          case "error":
            setThinking(false);
            setStreamingText("");
            addLine("system", `Error: ${m.message}`);
            break;
          default:
            break;
        }
      };
    };

    connect();
    const poll = setInterval(fetchTimeline, 8000);
    return () => {
      alive = false;
      clearTimeout(retry);
      clearInterval(poll);
      wsRef.current?.close();
    };
  }, [addLine, fetchAudit, fetchHealth, fetchTimeline]);

  const sendMessage = useCallback(
    (text, mode = "text") => {
      const ws = wsRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN || !text.trim()) return;
      addLine("user", text);
      setActivity([]);
      setStreamingText("");
      streamBufRef.current = "";
      setThinking(true);
      ws.send(JSON.stringify({ type: "user_message", id: nextId(), mode, text }));
    },
    [addLine]
  );

  const respondConfirm = useCallback((approved) => {
    const ws = wsRef.current;
    if (pendingConfirm && ws) {
      ws.send(JSON.stringify({ type: "confirm_response", id: pendingConfirm.id, approved }));
    }
    setPendingConfirm(null);
  }, [pendingConfirm]);

  const exportReport = useCallback(async (format = "md") => {
    try {
      const url = `${HTTP_BASE}/api/export/report.${format}`;
      window.open(url, "_blank");
    } catch (e) {
      /* offline */
    }
  }, []);

  return {
    connected, status, transcript, activity, findings, pendingConfirm, audit, timeline, thinking,
    streamingText, health, settings, sendMessage, respondConfirm, addSystem, updateSettings,
    exportReport, cancelTurn, fetchTimeline,
  };
}
