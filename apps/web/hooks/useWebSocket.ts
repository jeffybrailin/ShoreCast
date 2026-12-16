"use client";
import { useEffect, useRef, useState, useCallback } from "react";

export interface WSMessage { type: string; [key: string]: unknown }

export function useWebSocket(sessionId: string, token = "") {
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const connect = useCallback(() => {
    if (typeof window === "undefined" || !sessionId || !token) return;
    try {
      const httpBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const wsBase = httpBase.replace(/^http/, "ws");
      const ws = new WebSocket(`${wsBase}/ws/alerts/${encodeURIComponent(sessionId)}?token=${encodeURIComponent(token)}`);
      wsRef.current = ws;
      ws.onopen = () => { setConnected(true); };
      ws.onclose = (event) => {
        setConnected(false);
        if (event.code === 1008) return;
        reconnectTimer.current = setTimeout(connect, 3000);
      };
      ws.onerror = () => { ws.close(); };
      ws.onmessage = (e) => {
        try { setLastMessage(JSON.parse(e.data)); } catch { /* ignore */ }
      };
    } catch { /* ignore */ }
  }, [sessionId, token]);

  const reconnect = useCallback(() => {
    wsRef.current?.close();
    connect();
  }, [connect]);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return { lastMessage, connected, reconnect };
}
