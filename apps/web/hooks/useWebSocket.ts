"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import { sessionHeaders } from "@/lib/session";

export interface WSMessage { type: string; [key: string]: unknown }

export function useWebSocket(sessionId: string, token = "") {
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const generation = useRef(0);

  const connect = useCallback(() => {
    if (typeof window === "undefined" || !sessionId || !token) return;
    const mine = ++generation.current;
    const httpBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const wsBase = httpBase.replace(/^http/, "ws");
    void (async () => {
      const retry = () => {
        if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
        reconnectTimer.current = setTimeout(() => {
          if (mine === generation.current) connect();
        }, 3000);
      };
      let ticket = "";
      try {
        const response = await fetch(`${httpBase}/api/sessions/ws-ticket`, {
          method: "POST",
          headers: sessionHeaders(sessionId, token),
        });
        if (!response.ok) {
          if (response.status !== 401 && response.status !== 403) retry();
          return;
        }
        ticket = (await response.json()).ticket || "";
      } catch {
        if (mine === generation.current) retry();
        return;
      }
      if (!ticket || mine !== generation.current) return;
      const ws = new WebSocket(
        `${wsBase}/ws/alerts/${encodeURIComponent(sessionId)}?ticket=${encodeURIComponent(ticket)}`,
      );
      if (mine !== generation.current) {
        ws.close();
        return;
      }
      wsRef.current = ws;
      ws.onopen = () => {
        if (mine === generation.current) setConnected(true);
      };
      ws.onclose = (event) => {
        if (wsRef.current === ws) setConnected(false);
        if (event.code === 1008 || mine !== generation.current) return;
        reconnectTimer.current = setTimeout(() => {
          if (mine === generation.current) connect();
        }, 3000);
      };
      ws.onerror = () => { ws.close(); };
      ws.onmessage = (event) => {
        if (mine !== generation.current) return;
        try { setLastMessage(JSON.parse(event.data)); } catch { /* ignore malformed frames */ }
      };
    })();
  }, [sessionId, token]);

  const reconnect = useCallback(() => {
    connect();
    wsRef.current?.close();
  }, [connect]);

  useEffect(() => {
    const onOffline = () => {
      setConnected(false);
      wsRef.current?.close();
    };
    const onOnline = () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      reconnect();
    };
    window.addEventListener("offline", onOffline);
    window.addEventListener("online", onOnline);
    connect();
    return () => {
      generation.current += 1;
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("online", onOnline);
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, [connect, reconnect]);

  return { lastMessage, connected, reconnect };
}
