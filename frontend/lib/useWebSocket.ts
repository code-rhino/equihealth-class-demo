"use client";

// ──────────────────────────────────────────────────────────────
//  WEBSOCKET HOOK
//  Opens a persistent WebSocket connection to the FastAPI server.
//  Unlike fetch() (request → response → done), WebSockets stay
//  open so the server can push messages at any time.
//
//  This hook handles:
//  - Connecting on mount, disconnecting on unmount
//  - Auto-reconnecting if the connection drops
//  - Parsing JSON messages and calling your onMessage callback
// ──────────────────────────────────────────────────────────────

import { useEffect, useRef } from "react";

const WS_URL = "ws://localhost:8000/ws";

interface UseWebSocketOptions {
  onMessage: (data: Record<string, unknown>) => void;
}

export function useWebSocket({ onMessage }: UseWebSocketOptions) {
  // useRef keeps the callback reference stable across re-renders
  // (without this, the effect would reconnect every time onMessage changes)
  const onMessageRef = useRef(onMessage);
  onMessageRef.current = onMessage;

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimeout: ReturnType<typeof setTimeout>;
    let unmounted = false;

    function connect() {
      if (unmounted) return;

      console.log("[WEBSOCKET] Connecting to", WS_URL);
      ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        console.log("[WEBSOCKET] Connected — server can now push real-time updates");
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log("[WEBSOCKET] Received message:", data.type);
          onMessageRef.current(data);
        } catch {
          console.log("[WEBSOCKET] Failed to parse message:", event.data);
        }
      };

      ws.onclose = () => {
        console.log("[WEBSOCKET] Connection closed — reconnecting in 3s");
        if (!unmounted) {
          reconnectTimeout = setTimeout(connect, 3000);
        }
      };

      ws.onerror = () => {
        console.log("[WEBSOCKET] Connection error — will reconnect on close");
      };
    }

    connect();

    // Cleanup: close WebSocket and cancel reconnect when component unmounts
    return () => {
      unmounted = true;
      clearTimeout(reconnectTimeout);
      if (ws) {
        ws.close();
        console.log("[WEBSOCKET] Disconnected (component unmounted)");
      }
    };
  }, []);
}
