import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { Plus, AlertCircle } from "lucide-react";
import { WorkflowColumn, Issue } from "@/types";
import { IssueCard } from "./IssueCard";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

interface BoardColumnProps {
  column: WorkflowColumn;
  issues: Issue[];
  onIssueClick?: (issue: Issue) => void;
  onAddIssueClick?: (columnId: string) => void;
}

export function BoardColumn({
  column,
  issues,
  onIssueClick,
  onAddIssueClick,
}: BoardColumnProps) {
  const { setNodeRef, isOver } = useDroppable({
    id: column.id,
    data: {
      type: "Column",
      column,
    },
  });

  const issueIds = issues.map((i) => i.id);
  const isOverWip = column.wip_limit ? issues.length > column.wip_limit : false;

  return (
    <div className="flex h-full w-80 shrink-0 flex-col rounded-xl border border-slate-800/90 bg-slate-950/70 backdrop-blur">
      {/* Column Header */}
      <div className="flex items-center justify-between border-b border-slate-800/80 p-3.5">
        <div className="flex items-center gap-2">
          {column.color && (
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: column.color }}
            />
          )}
          <h3 className="text-sm font-semibold tracking-wide text-slate-200 uppercase">
            {column.name}
          </h3>
          <span
            className={cn(
              "flex h-5 items-center justify-center rounded-full px-2 text-xs font-semibold",
              isOverWip
                ? "bg-red-950/80 text-red-400 border border-red-800/60 animate-pulse"
                : "bg-slate-800 text-slate-400"
            )}
          >
            {issues.length}
            {column.wip_limit ? ` / ${column.wip_limit}` : ""}
          </span>
          {isOverWip && (
            <span title="WIP limit exceeded!">
              <AlertCircle className="h-4 w-4 text-red-400" />
            </span>
          )}
        </div>

        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7 text-slate-400 hover:text-white"
          onClick={() => onAddIssueClick?.(column.id)}
        >
          <Plus className="h-4 w-4" />
        </Button>
      </div>

      {/* Cards List / Droppable area */}
      <div
        ref={setNodeRef}
        className={cn(
          "flex flex-1 flex-col gap-2.5 overflow-y-auto p-3 transition-colors duration-150",
          isOver && "bg-slate-900/50 rounded-b-xl ring-2 ring-indigo-500/20"
        )}
      >
        <SortableContext items={issueIds} strategy={verticalListSortingStrategy}>
          {issues.map((issue) => (
            <IssueCard
              key={issue.id}
              issue={issue}
              onClick={() => onIssueClick?.(issue)}
            />
          ))}
        </SortableContext>

        {issues.length === 0 && (
          <div className="flex flex-1 items-center justify-center rounded-lg border border-dashed border-slate-800/80 p-6 text-center text-xs text-slate-400">
            No issues in this column
          </div>
        )}
      </div>
    </div>
  );
}
