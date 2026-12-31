"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Mic, MicOff, Waves, User, MapPin, AlertTriangle } from "lucide-react";
import { streamChat } from "@/lib/api";
import { apiBase, authorizedSession, sessionHeaders } from "@/lib/session";
import AgentCrew from "./AgentCrew";
import { useWebSocket } from "@/hooks/useWebSocket";

interface Thought {
  type: string;
  tool?: string;
  input?: string;
  agent?: string;
  content?: string;
  status?: string;
  summary?: string;
}

interface Message {
  role: "user" | "assistant";
  content: string;
  thoughts?: Thought[];
}

const QUICK_PROMPTS = [
  { label: "Kudle swim hours", text: "Is Kudle Beach suitable for a swim in the next few hours?" },
  { label: "Marina wind and waves", text: "What does the marine forecast say for wind and waves at Marina Beach today?" },
  { label: "Family plan, Gokarna", text: "Plan 3 days around Kudle Beach for a family. Do not change a saved itinerary unless I accept it." },
  { label: "Compare two beaches", text: "Compare the swim forecast for Kudle Beach and Marina Beach." },
];

function TypingDots() {
  return (
    <div className="flex items-center gap-1 px-4 py-3 rounded-2xl w-fit"
      style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
      {[0, 1, 2].map((i) => (
        <div key={i} className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-bounce"
          style={{ animationDelay: `${i * 0.15}s` }} />
      ))}
    </div>
  );
}

function MessageBubble({ msg, loading, isLast }: { msg: Message; loading: boolean; isLast: boolean }) {
  const isUser = msg.role === "user";
  return (
    <div className={`flex gap-2.5 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <div className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-0.5"
          style={{ background: "linear-gradient(135deg,#FBBF24,#06B6D4)" }}>
          <Waves className="w-3.5 h-3.5 text-white" />
        </div>
      )}
      <div className={`max-w-[82%] flex flex-col ${isUser ? "items-end" : "items-start"} gap-1`}>
        {!isUser && (msg.thoughts?.length || (loading && isLast)) ? (
          <AgentCrew thoughts={msg.thoughts || []} active={loading && isLast} />
        ) : null}
        {loading && isLast && !isUser && !msg.content ? (
          <TypingDots />
        ) : msg.content ? (
          <div className="px-4 py-3 rounded-2xl text-sm whitespace-pre-wrap leading-relaxed font-medium"
            style={isUser
              ? { background: "#FBBF24", color: "#0F172A", borderRadius: "1rem 1rem 0.25rem 1rem" }
              : { background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-text)", borderRadius: "1rem 1rem 1rem 0.25rem" }
            }>
            {msg.content.replace(/\*\*/g, "")}
            {loading && isLast && !isUser && (
              <span className="inline-block w-0.5 h-4 bg-amber-400 animate-pulse ml-1 align-middle" />
            )}
          </div>
        ) : null}
      </div>
      {isUser && (
        <div className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-0.5"
          style={{ background: "var(--c-hover)", border: "1px solid var(--c-border)" }}>
          <User className="w-3.5 h-3.5" style={{ color: "var(--c-muted)" }} />
        </div>
      )}
    </div>
  );
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([{
    role: "assistant",
    content:
      "Shorecast crew is on duty: Dispatcher, Hydrographer, Naturalist, Concierge, Warden, and Navigator.\n\n" +
      "Ask about a beach and they will score the next hours from live marine data, then keep watching that beach.\n\n" +
      "Try: Is Kudle Beach safe for a swim? or Plan 3 days in Gokarna.",
  }]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [noApi, setNoApi] = useState(false);
  const [failedText, setFailedText] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [sessionToken, setSessionToken] = useState("");
  const [liveLine, setLiveLine] = useState("Crew idle");
  const spoken = useRef<string>("");
  const { lastMessage, connected } = useWebSocket(sessionId, sessionToken);
  const bottomRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<unknown>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  useEffect(() => {
    let cancel = false;
    authorizedSession()
      .then(async (session) => {
        if (cancel) return;
        setSessionId(session.sessionId);
        setSessionToken(session.token);
        const response = await fetch(`${apiBase()}/api/sessions/history`, {
          headers: sessionHeaders(session.sessionId, session.token),
        });
        if (!response.ok || cancel) return;
        const data = await response.json();
        const restored = (data.messages || [])
          .filter((turn: { role?: string; content?: string }) => turn.role === "user" || turn.role === "assistant")
          .map((turn: { role: "user" | "assistant"; content: string }) => ({ role: turn.role, content: turn.content }));
        if (restored.length) {
          setMessages(restored);
          setLiveLine("Conversation restored");
        }
      })
      .catch(() => {
        if (!cancel) setNoApi(true);
      });
    return () => { cancel = true; };
  }, []);

  useEffect(() => {
    if (!lastMessage) return;
    if (lastMessage.type === "conditions" && lastMessage.message) {
      setLiveLine(String(lastMessage.message));
    }
    if ((lastMessage.type === "marine_alert" || lastMessage.type === "itinerary_mutated" || lastMessage.type === "itinerary_proposal") && lastMessage.message) {
      const text = String(lastMessage.message);
      if (spoken.current === text) return;
      spoken.current = text;
      setMessages((prev) => [...prev, {
        role: "assistant",
        content: text,
        thoughts: [{ type: "agent", agent: String(lastMessage.agent || "Warden"), status: "done", summary: "Live update" }],
      }]);
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(text));
      }
    }
  }, [lastMessage]);

  const startVoice = () => {
    if (typeof window === "undefined") return;
    const SR =
      (window as unknown as { SpeechRecognition?: unknown }).SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: unknown }).webkitSpeechRecognition;
    if (!SR) { alert("Voice input not supported."); return; }
    const rec = new (SR as new () => {
      lang: string; continuous: boolean; interimResults: boolean;
      onresult: (e: { results: { transcript: string }[][] }) => void;
      onend: () => void; start: () => void; stop: () => void;
    })();
    rec.lang = "en-IN"; rec.continuous = false; rec.interimResults = false;
    rec.onresult = (e) => { setInput(e.results[0][0].transcript); setListening(false); };
    rec.onend = () => setListening(false);
    rec.start(); recognitionRef.current = rec; setListening(true);
  };

  const stopVoice = () => {
    (recognitionRef.current as { stop: () => void } | null)?.stop();
    setListening(false);
  };

  const sendMessage = async (text?: string) => {
    const userMsg = (text || input).trim();
    if (!userMsg || loading || !sessionId || !sessionToken) return;
    setInput(""); setLoading(true); setNoApi(false); setFailedText("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    const assistantMsg: Message = { role: "assistant", content: "", thoughts: [] };
    setMessages((prev) => [...prev, assistantMsg]);

    try {
      for await (const event of streamChat(
        { message: userMsg, session_id: sessionId, agent_mode: "crew" },
        sessionHeaders(sessionId, sessionToken),
      )) {
        if (event.type === "token") {
          setMessages((prev) => {
            const last = prev[prev.length - 1];
            return [...prev.slice(0, -1), { ...last, content: last.content + (event.content || "") }];
          });
        } else if (event.type === "agent" || event.type === "start") {
          setMessages((prev) => {
            const last = prev[prev.length - 1];
            const thoughts = [...(last.thoughts || [])];
            const idx = thoughts.findIndex((t) => t.type === "agent" && t.agent === event.agent && t.status === "start");
            if (event.status === "done" && idx >= 0) thoughts[idx] = event as Thought;
            else thoughts.push(event as Thought);
            return [...prev.slice(0, -1), { ...last, thoughts }];
          });
        } else if (event.type === "itinerary") {
          const titled = event as { title?: string; destination?: string };
          setLiveLine(`Watching ${titled.destination || titled.title || "the new plan"}`);
        }
      }
    } catch {
      setNoApi(true);
      setFailedText(userMsg);
      setMessages((prev) => [...prev.slice(0, -1), {
        role: "assistant",
        content:
          "The crew API is not reachable, or this browser session is not signed in.\n\n" +
          "Start the backend from apps/api:\nvenv\\Scripts\\python.exe -m uvicorn main:app --port 8000\n\n" +
          "A Groq key is optional. Without it, Navigator still writes the forecast brief.",
      }]);
    }
    setLoading(false); inputRef.current?.focus();
  };

  return (
    <div className="flex flex-col h-full" style={{ background: "var(--c-bg)" }}>
      <div className="px-4 pt-3">
        <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wider"
          style={{ color: "var(--c-muted)" }}>
          <span className="w-1.5 h-1.5 rounded-full" style={{ background: connected ? "#22C55E" : "#F59E0B" }} />
          {connected ? "Live" : "Connecting"} · {liveLine}
        </div>
      </div>
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} loading={loading} isLast={i === messages.length - 1} />
        ))}
        <div ref={bottomRef} />
      </div>

      {noApi && (
        <div className="mx-4 mb-2 flex items-start gap-2 px-3 py-2.5 rounded-xl text-xs font-medium"
          style={{ background: "rgba(249,115,22,0.1)", border: "1px solid rgba(249,115,22,0.25)", color: "#EA580C" }}>
          <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
          <span>The crew could not answer. Check that the API on port 8000 is running.</span>
          {failedText && (
            <button type="button" onClick={() => sendMessage(failedText)} className="shrink-0 underline font-semibold">
              Retry
            </button>
          )}
        </div>
      )}

      {!loading && (
        <div className="px-4 pb-2">
          <p className="text-[10px] font-semibold uppercase tracking-wider mb-2" style={{ color: "var(--c-muted)" }}>Suggested questions</p>
          <div className="flex flex-wrap gap-2">
            {QUICK_PROMPTS.map((p) => (
              <button key={p.label} onClick={() => sendMessage(p.text)}
                className="text-xs font-semibold px-3 py-1.5 rounded-full transition-all hover:scale-105 active:scale-95"
                style={{ background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-text)" }}>
                {p.label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="pl-4 pr-4 pb-4 pt-2 shrink-0 md:pr-24" style={{ borderTop: "1px solid var(--c-border)", background: "var(--c-card)" }}>
        <div className="flex gap-2 items-center pr-16 md:pr-0">
          <button type="button" onClick={listening ? stopVoice : startVoice} aria-label={listening ? "Stop voice" : "Voice input"}
            className="w-10 h-10 flex items-center justify-center rounded-xl shrink-0 transition-all"
            style={listening
              ? { background: "#DC2626", color: "white" }
              : { background: "var(--c-hover)", border: "1px solid var(--c-border)", color: "var(--c-muted)" }}>
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
          <div className="flex-1 relative">
            <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5" style={{ color: "var(--c-subtle)" }} />
            <input ref={inputRef} type="text" value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && sendMessage()}
              aria-label="Message the coastal crew"
              placeholder={listening ? "Listening..." : "Ask about any Indian beach..."}
              disabled={loading}
              className="w-full pl-9 pr-4 py-2.5 rounded-2xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-amber-400 transition-all"
              style={{ background: "var(--c-input)", border: "1px solid var(--c-border)", color: "var(--c-text)" }} />
          </div>
          <button type="button" onClick={() => sendMessage()} disabled={!input.trim() || loading} aria-label="Send"
            className="w-10 h-10 flex items-center justify-center rounded-xl shrink-0 transition-all active:scale-95"
            style={input.trim() && !loading
              ? { background: "#FBBF24", color: "#0F172A" }
              : { background: "var(--c-hover)", color: "var(--c-subtle)", opacity: 0.5 }}>
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-[10px] text-center mt-2 font-medium" style={{ color: "var(--c-subtle)" }}>
          Coastal crew · Open-Meteo · OpenStreetMap · Groq when a key is set
        </p>
      </div>
    </div>
  );
}
