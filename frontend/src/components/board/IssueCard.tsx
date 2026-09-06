import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { GitBranch, CheckSquare, Sparkles } from "lucide-react";
import { Issue } from "@/types";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/utils";

interface IssueCardProps {
  issue: Issue;
  onClick?: () => void;
  isOverlay?: boolean;
}

export function IssueCard({ issue, onClick, isOverlay }: IssueCardProps) {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({
    id: issue.id,
    data: {
      type: "Issue",
      issue,
    },
  });

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
  };

  const completedSubtasks = issue.subtasks?.filter((s) => s.is_completed).length || 0;
  const totalSubtasks = issue.subtasks?.length || 0;

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...attributes}
      {...listeners}
      onClick={onClick}
      className={cn(
        "group relative flex flex-col gap-2 rounded-lg border border-slate-800 bg-slate-900/95 p-3.5 shadow-sm transition-all hover:border-slate-700 hover:bg-slate-850 hover:shadow-md cursor-grab active:cursor-grabbing",
        isDragging && "opacity-30 border-dashed border-indigo-500",
        isOverlay && "rotate-2 shadow-2xl border-indigo-500 scale-105 z-50 ring-2 ring-indigo-500/20"
      )}
    >
      {/* Top row: Key and Priority */}
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-xs font-semibold text-slate-400 group-hover:text-indigo-400 transition-colors">
          {issue.identifier}
        </span>
        <div className="flex items-center gap-1.5">
          {issue.story_points !== undefined && issue.story_points !== null && (
            <span className="flex items-center gap-0.5 rounded px-1.5 py-0.5 text-[10px] font-medium bg-slate-800 text-slate-300 border border-slate-700">
              <Sparkles className="h-2.5 w-2.5 text-amber-400" />
              {issue.story_points} pt
            </span>
          )}
          <Badge variant="priority" priority={issue.priority}>
            {issue.priority}
          </Badge>
        </div>
      </div>

      {/* Issue Title */}
      <p className="text-sm font-medium text-slate-200 line-clamp-2 leading-snug">
        {issue.title}
      </p>

      {/* Bottom metadata row */}
      <div className="flex items-center justify-between text-xs text-slate-400 pt-1 border-t border-slate-800/80">
        <div className="flex items-center gap-2">
          {issue.linked_branch_name && (
            <span
              className="flex items-center gap-1 text-[11px] text-slate-400 bg-slate-800/60 px-1.5 py-0.5 rounded border border-slate-700/60 max-w-[130px] truncate"
              title={issue.linked_branch_name}
            >
              <GitBranch className="h-3 w-3 text-indigo-400 shrink-0" />
              <span className="truncate">{issue.linked_branch_name}</span>
            </span>
          )}
          {totalSubtasks > 0 && (
            <span className="flex items-center gap-1 text-[11px] text-slate-400">
              <CheckSquare className="h-3 w-3 text-slate-400" />
              {completedSubtasks}/{totalSubtasks}
            </span>
          )}
        </div>

        {/* Reporter / Assignee initials pill */}
        <div className="flex items-center">
          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-indigo-950 text-[10px] font-semibold text-indigo-300 ring-1 ring-indigo-700/50">
            {issue.assignee_id ? "A" : "U"}
          </div>
        </div>
      </div>
    </div>
  );
}
