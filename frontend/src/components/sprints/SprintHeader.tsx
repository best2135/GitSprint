import { Play, CheckCircle2, Calendar, Target } from "lucide-react";
import { Sprint } from "@/types";
import { Button } from "@/components/ui/Button";

interface SprintHeaderProps {
  sprint: Sprint | null;
  totalPoints: number;
  completedPoints: number;
  onStartSprint?: (sprintId: string) => void;
  onCompleteSprint?: (sprintId: string) => void;
}

export function SprintHeader({
  sprint,
  totalPoints,
  completedPoints,
  onStartSprint,
  onCompleteSprint,
}: SprintHeaderProps) {
  if (!sprint) {
    return (
      <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-4 mb-6">
        <div>
          <h2 className="text-base font-semibold text-slate-200">No Active Sprint</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Create or start a sprint from the backlog to track burndown velocity.
          </p>
        </div>
      </div>
    );
  }

  const remainingPoints = Math.max(0, totalPoints - completedPoints);
  const percentComplete = totalPoints > 0 ? Math.round((completedPoints / totalPoints) * 100) : 0;

  return (
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/70 backdrop-blur p-5 mb-6 shadow-sm">
      <div className="space-y-1.5">
        <div className="flex items-center gap-3">
          <h2 className="text-lg font-bold text-white tracking-tight">{sprint.name}</h2>
          <span
            className={
              sprint.is_active
                ? "flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full bg-emerald-950/80 text-emerald-400 border border-emerald-800/60"
                : sprint.is_completed
                ? "flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700"
                : "flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-950/80 text-indigo-400 border border-indigo-800/60"
            }
          >
            {sprint.is_active ? "Active Sprint" : sprint.is_completed ? "Completed" : "Planning"}
          </span>
        </div>

        {sprint.goal && (
          <div className="flex items-center gap-1.5 text-xs text-slate-300">
            <Target className="h-3.5 w-3.5 text-indigo-400 shrink-0" />
            <span>{sprint.goal}</span>
          </div>
        )}

        {(sprint.start_date || sprint.end_date) && (
          <div className="flex items-center gap-1.5 text-xs text-slate-400">
            <Calendar className="h-3.5 w-3.5 text-slate-500 shrink-0" />
            <span>
              {sprint.start_date ? new Date(sprint.start_date).toLocaleDateString() : "Start"} —{" "}
              {sprint.end_date ? new Date(sprint.end_date).toLocaleDateString() : "End"}
            </span>
          </div>
        )}
      </div>

      {/* Points Summary & Progress Bar */}
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-4">
          <div className="text-center">
            <div className="text-xl font-bold text-slate-100">{totalPoints}</div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">Total</div>
          </div>
          <div className="text-center">
            <div className="text-xl font-bold text-emerald-400">{completedPoints}</div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">Done</div>
          </div>
          <div className="text-center">
            <div className="text-xl font-bold text-amber-400">{remainingPoints}</div>
            <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">Remaining</div>
          </div>
        </div>

        <div className="w-32 hidden sm:block">
          <div className="flex justify-between text-[11px] text-slate-400 mb-1">
            <span>Progress</span>
            <span>{percentComplete}%</span>
          </div>
          <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-emerald-500 transition-all duration-300"
              style={{ width: `${percentComplete}%` }}
            />
          </div>
        </div>

        {/* Sprint Controls */}
        <div className="flex items-center gap-2">
          {!sprint.is_active && !sprint.is_completed && onStartSprint && (
            <Button size="sm" onClick={() => onStartSprint(sprint.id)}>
              <Play className="h-3.5 w-3.5 mr-1" />
              Start Sprint
            </Button>
          )}
          {sprint.is_active && onCompleteSprint && (
            <Button
              size="sm"
              variant="secondary"
              className="hover:bg-emerald-950/40 hover:text-emerald-400 hover:border-emerald-800"
              onClick={() => onCompleteSprint(sprint.id)}
            >
              <CheckCircle2 className="h-3.5 w-3.5 mr-1" />
              Complete Sprint
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
