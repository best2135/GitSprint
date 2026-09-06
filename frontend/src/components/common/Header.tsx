import { Search, Plus, LogOut, Radio } from "lucide-react";
import { Project, IssuePriority } from "@/types";
import { SSEConnectionStatus } from "@/hooks/useSSE";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";

interface HeaderProps {
  project: Project | null;
  sseStatus: SSEConnectionStatus;
  searchQuery: string;
  onSearchChange: (query: string) => void;
  priorityFilter: IssuePriority | "ALL";
  onPriorityFilterChange: (p: IssuePriority | "ALL") => void;
  onNewIssueClick: () => void;
}

export function Header({
  project,
  sseStatus,
  searchQuery,
  onSearchChange,
  priorityFilter,
  onPriorityFilterChange,
  onNewIssueClick,
}: HeaderProps) {
  const { user, logout } = useAuth();

  return (
    <header className="flex h-14 w-full items-center justify-between border-b border-slate-800 bg-slate-950/80 backdrop-blur px-6">
      {/* Left: Project info & SSE Status */}
      <div className="flex items-center gap-4">
        <div>
          <h1 className="text-sm font-semibold text-white tracking-tight">
            {project?.name || "GitSprint"}
          </h1>
          <span className="font-mono text-[10px] text-slate-400">
            {project?.key || "GS"}
          </span>
        </div>

        {/* Live SSE Status Pill */}
        <div className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900/90 px-2.5 py-0.5 text-[11px]">
          <span
            className={
              sseStatus === "connected"
                ? "h-2 w-2 rounded-full bg-emerald-400 animate-pulse"
                : sseStatus === "connecting"
                ? "h-2 w-2 rounded-full bg-amber-400 animate-ping"
                : "h-2 w-2 rounded-full bg-slate-600"
            }
          />
          <span className="text-slate-300 font-medium">
            {sseStatus === "connected"
              ? "Live"
              : sseStatus === "connecting"
              ? "Syncing"
              : "Offline"}
          </span>
          <Radio className="h-2.5 w-2.5 text-slate-500" />
        </div>
      </div>

      {/* Center: Search & Filter controls */}
      <div className="flex items-center gap-3">
        <div className="relative w-64">
          <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-500" />
          <Input
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search issues, tags, keys..."
            className="h-8 pl-8 text-xs bg-slate-900/60"
          />
        </div>

        <select
          value={priorityFilter}
          onChange={(e) =>
            onPriorityFilterChange(e.target.value as IssuePriority | "ALL")
          }
          className="h-8 rounded-lg border border-slate-700 bg-slate-900 px-2 text-xs text-slate-300 focus:border-indigo-500 focus:outline-none"
        >
          <option value="ALL">All Priorities</option>
          <option value="URGENT">Urgent</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>

        <Button size="sm" onClick={onNewIssueClick} className="h-8 gap-1">
          <Plus className="h-3.5 w-3.5" />
          <span>New Issue</span>
        </Button>
      </div>

      {/* Right: User menu */}
      <div className="flex items-center gap-3">
        {user ? (
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-full bg-indigo-600 text-xs font-bold text-white">
              {user.email.charAt(0).toUpperCase()}
            </div>
            <span className="text-xs text-slate-300 max-w-[120px] truncate hidden sm:inline">
              {user.full_name || user.email.split("@")[0]}
            </span>
            <Button
              variant="ghost"
              size="icon"
              onClick={logout}
              className="h-7 w-7 text-slate-400 hover:text-red-400"
              title="Log out"
            >
              <LogOut className="h-3.5 w-3.5" />
            </Button>
          </div>
        ) : (
          <span className="text-xs text-slate-400">Demo User</span>
        )}
      </div>
    </header>
  );
}
