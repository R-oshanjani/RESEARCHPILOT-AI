import { useCallback, useEffect, useRef, useState } from "react";
import { API_BASE_URL } from "../services/api";
import { researchService } from "../services/researchService";

/**
 * Connects to Django SSE (/api/research/{id}/stream/) using fetch ReadableStream
 * with JWT Authorization header, automatic reconnection, and polling fallback.
 */
export function useResearchStream(researchId, active = false) {
  const [statusData, setStatusData] = useState(null);
  const [executions, setExecutions] = useState([]);
  const [sources, setSources] = useState([]);
  const [connected, setConnected] = useState(false);
  const [streamError, setStreamError] = useState("");
  const abortRef = useRef(null);

  const fetchSnapshot = useCallback(async () => {
    if (!researchId) return;
    try {
      const [statusRes, agentsRes, sourcesRes] = await Promise.all([
        researchService.getStatus(researchId),
        researchService.getAgents(researchId),
        researchService.getSources(researchId),
      ]);
      setStatusData(statusRes);
      setExecutions(agentsRes.executions || []);
      setSources(sourcesRes.results || sourcesRes || []);
      setStreamError("");
    } catch (err) {
      setStreamError(err?.message || "Failed to retrieve research status.");
    }
  }, [researchId]);

  useEffect(() => {
    if (!researchId) return;
    fetchSnapshot();
  }, [researchId, fetchSnapshot]);

  useEffect(() => {
    if (!researchId || !active) return;

    let cancelled = false;
    let reconnectTimer = null;

    const connectSSE = async () => {
      const token = localStorage.getItem("rp_access_token");
      if (!token) return;

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const res = await fetch(`${API_BASE_URL}/research/${researchId}/stream/`, {
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: "text/event-stream",
          },
          signal: controller.signal,
        });

        if (!res.ok || !res.body) {
          throw new Error(`Stream connection failed (${res.status})`);
        }

        setConnected(true);
        setStreamError("");
        const reader = res.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        while (!cancelled) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const blocks = buffer.split("\n\n");
          buffer = blocks.pop() || "";

          for (const block of blocks) {
            const lines = block.split("\n");
            let eventName = "message";
            let dataStr = "";

            for (const line of lines) {
              if (line.startsWith("event:")) {
                eventName = line.slice(6).trim();
              } else if (line.startsWith("data:")) {
                dataStr += line.slice(5).trim();
              }
            }

            if (eventName === "status" && dataStr) {
              try {
                const payload = JSON.parse(dataStr);
                setStatusData((prev) => ({ ...(prev || {}), ...payload }));
                if (payload.executions) {
                  setExecutions(payload.executions);
                }
                if (payload.sources_count > 0) {
                  researchService
                    .getSources(researchId)
                    .then((sr) => setSources(sr.results || sr || []))
                    .catch(() => {});
                }
              } catch {
                // Ignore malformed partial chunk
              }
            } else if (eventName === "done") {
              setConnected(false);
              await fetchSnapshot();
              return;
            }
          }
        }
      } catch (err) {
        if (!cancelled && err.name !== "AbortError") {
          setConnected(false);
          setStreamError("Reconnecting live stream...");
          reconnectTimer = setTimeout(() => {
            if (!cancelled) connectSSE();
          }, 2500);
        }
      }
    };

    connectSSE();

    return () => {
      cancelled = true;
      setConnected(false);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (abortRef.current) abortRef.current.abort();
    };
  }, [researchId, active, fetchSnapshot]);

  return {
    statusData,
    executions,
    sources,
    connected,
    streamError,
    refreshSnapshot: fetchSnapshot,
  };
}
