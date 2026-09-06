import { useState, useMemo } from "react";
import { useParams } from "react-router-dom";
import { Issue, IssuePriority, WorkflowColumn } from "@/types";
import { useBoard } from "@/hooks/useBoardState";
import { useProjectSSE } from "@/hooks/useSSE";
import { KanbanBoard } from "@/components/board/KanbanBoard";
import { IssueDetailModal } from "@/components/board/IssueDetailModal";
import { NewIssueModal } from "@/components/board/NewIssueModal";
import { Header } from "@/components/common/Header";

interface BoardViewProps {
  currentProjectId?: string;
}

export function BoardView({ currentProjectId }: BoardViewProps) {
  const { projectId: routeProjectId } = useParams<{ projectId: string }>();
  const projectId = routeProjectId || currentProjectId;

  const { data: board, isLoading, error } = useBoard(projectId);
  const { status: sseStatus } = useProjectSSE(projectId);

  const [selectedIssue, setSelectedIssue] = useState<Issue | null>(null);
  const [newIssueColumnId, setNewIssueColumnId] = useState<string | undefined>();
  const [isNewIssueOpen, setIsNewIssueOpen] = useState(false);

  // Search & Filter state
  const [searchQuery, setSearchQuery] = useState("");
  const [priorityFilter, setPriorityFilter] = useState<IssuePriority | "ALL">("ALL");

  // Filter columns and cards
  const filteredBoard = useMemo(() => {
    if (!board) return null;

    const filteredColumns = board.columns.map((colData) => ({
      ...colData,
      issues: colData.issues.filter((issue) => {
        const matchesSearch =
          !searchQuery.trim() ||
          issue.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
          issue.identifier.toLowerCase().includes(searchQuery.toLowerCase()) ||
          (issue.description &&
            issue.description.toLowerCase().includes(searchQuery.toLowerCase()));

        const matchesPriority =
          priorityFilter === "ALL" ||
          issue.priority?.toLowerCase() === priorityFilter.toLowerCase();

        return matchesSearch && matchesPriority;
      }),
    }));

    return {
      ...board,
      columns: filteredColumns,
    };
  }, [board, searchQuery, priorityFilter]);

  const allColumns: WorkflowColumn[] = useMemo(() => {
    return board ? board.columns.map((c) => c.column) : [];
  }, [board]);

  const handleOpenAddIssue = (columnId?: string) => {
    setNewIssueColumnId(columnId || allColumns[0]?.id);
    setIsNewIssueOpen(true);
  };

  return (
    <div className="flex flex-1 flex-col h-screen overflow-hidden bg-slate-950">
      <Header
        project={board?.project || null}
        sseStatus={sseStatus}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        priorityFilter={priorityFilter}
        onPriorityFilterChange={setPriorityFilter}
        onNewIssueClick={() => handleOpenAddIssue()}
      />

      <main className="flex-1 overflow-hidden p-6">
        {isLoading && (
          <div className="flex h-64 items-center justify-center">
            <div className="flex flex-col items-center gap-2">
              <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
              <span className="text-xs text-slate-400">Loading board...</span>
            </div>
          </div>
        )}

        {error && (
          <div className="flex h-64 items-center justify-center">
            <div className="rounded-xl border border-red-900/60 bg-red-950/20 p-6 text-center">
              <p className="text-sm font-semibold text-red-400">Failed to load board</p>
              <p className="text-xs text-slate-400 mt-1">
                {(error as Error).message || "Please check backend connection"}
              </p>
            </div>
          </div>
        )}

        {filteredBoard && (
          <KanbanBoard
            board={filteredBoard}
            onIssueClick={(issue) => setSelectedIssue(issue)}
            onAddIssueClick={(columnId) => handleOpenAddIssue(columnId)}
          />
        )}
      </main>

      {/* Modals */}
      {projectId && (
        <>
          <IssueDetailModal
            issue={selectedIssue}
            columns={allColumns}
            projectId={projectId}
            onClose={() => setSelectedIssue(null)}
          />
          <NewIssueModal
            open={isNewIssueOpen}
            columns={allColumns}
            defaultColumnId={newIssueColumnId}
            projectId={projectId}
            onClose={() => setIsNewIssueOpen(false)}
          />
        </>
      )}
    </div>
  );
}
