import { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Sprint, SprintSnapshot } from "@/types";
import { useBoard } from "@/hooks/useBoardState";
import { useProjectSSE } from "@/hooks/useSSE";
import { api } from "@/lib/api";
import { Header } from "@/components/common/Header";
import { SprintHeader } from "@/components/sprints/SprintHeader";
import { BurndownChart } from "@/components/sprints/BurndownChart";
import { VelocityChart } from "@/components/sprints/VelocityChart";

interface SprintsViewProps {
  currentProjectId?: string;
}

export function SprintsView({ currentProjectId }: SprintsViewProps) {
  const { projectId: routeProjectId } = useParams<{ projectId: string }>();
  const projectId = routeProjectId || currentProjectId;

  const { data: board } = useBoard(projectId);
  const { status: sseStatus } = useProjectSSE(projectId);

  const [searchQuery, setSearchQuery] = useState("");

  // Fetch sprints
  const { data: sprints = [] } = useQuery({
    queryKey: ["sprints", projectId],
    queryFn: async () => {
      if (!projectId) return [];
      const res = await api.get<{ data: Sprint[] }>(`/sprints/?project_id=${projectId}`);
      return res.data || [];
    },
    enabled: Boolean(projectId),
  });

  const activeSprint = sprints.find((s) => s.is_active) || sprints[0] || null;

  // Fetch burndown snapshots for active sprint
  const { data: snapshots = [] } = useQuery({
    queryKey: ["sprint_burndown", activeSprint?.id],
    queryFn: async () => {
      if (!activeSprint?.id) return [];
      try {
        const res = await api.get<SprintSnapshot[]>(`/sprints/${activeSprint.id}/burndown`);
        return res || [];
      } catch {
        return [];
      }
    },
    enabled: Boolean(activeSprint?.id),
  });

  // Calculate story points from active sprint issues
  const allIssues = board ? board.columns.flatMap((c) => c.issues) : [];
  const sprintIssues = activeSprint
    ? allIssues.filter((i) => i.sprint_id === activeSprint.id)
    : allIssues;

  const doneColumn = board?.columns.find((c) => c.column.is_done_column);
  const totalPoints = sprintIssues.reduce((sum, i) => sum + (i.story_points || 0), 0);
  const completedPoints = sprintIssues
    .filter((i) => i.column_id === doneColumn?.column.id)
    .reduce((sum, i) => sum + (i.story_points || 0), 0);

  return (
    <div className="flex flex-1 flex-col h-screen overflow-hidden bg-slate-950">
      <Header
        project={board?.project || null}
        sseStatus={sseStatus}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        priorityFilter="ALL"
        onPriorityFilterChange={() => {}}
        onNewIssueClick={() => {}}
      />

      <main className="flex-1 overflow-y-auto p-6 space-y-6">
        <SprintHeader
          sprint={activeSprint}
          totalPoints={totalPoints}
          completedPoints={completedPoints}
        />

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <BurndownChart
            snapshots={snapshots}
            totalPoints={totalPoints > 0 ? totalPoints : 24}
          />
          <VelocityChart />
        </div>
      </main>
    </div>
  );
}
