import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

export type SSEConnectionStatus = "connected" | "connecting" | "disconnected";

export function useProjectSSE(projectId: string | undefined): {
  status: SSEConnectionStatus;
  lastEventAt: Date | null;
} {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<SSEConnectionStatus>("disconnected");
  const [lastEventAt, setLastEventAt] = useState<Date | null>(null);

  useEffect(() => {
    if (!projectId) {
      setStatus("disconnected");
      return;
    }

    setStatus("connecting");
    const eventSource = new EventSource(`/api/v1/sse/subscribe?project_id=${projectId}`);

    eventSource.addEventListener("connected", () => {
      setStatus("connected");
    });

    eventSource.addEventListener("board_update", (_event) => {
      setLastEventAt(new Date());
      // Invalidate board cache immediately
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
      queryClient.invalidateQueries({ queryKey: ["sprints", projectId] });
    });

    eventSource.onerror = () => {
      setStatus("disconnected");
    };

    return () => {
      eventSource.close();
      setStatus("disconnected");
    };
  }, [projectId, queryClient]);

  return { status, lastEventAt };
}
