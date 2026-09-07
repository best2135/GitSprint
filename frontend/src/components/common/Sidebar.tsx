import { Link, useLocation } from "react-router-dom";
import {
  Kanban,
  TrendingUp,
  FolderGit2,
  Settings,
  Layers,
  Sparkles,
  Boxes,
  Activity,
  GitCommit,
} from "lucide-react";
import { Project, Workspace } from "@/types";
import { cn } from "@/lib/utils";

interface SidebarProps {
  workspaces: Workspace[];
  currentWorkspace: Workspace | null;
  projects: Project[];
  currentProject: Project | null;
  onSelectProject: (project: Project) => void;
  onOpenSettings: () => void;
}

export function Sidebar({
  projects,
  currentProject,
  onSelectProject,
  onOpenSettings,
}: SidebarProps) {
  const location = useLocation();

  const navItems = [
    {
      name: "Kanban Board",
      path: currentProject ? `/projects/${currentProject.id}/board` : "#",
      icon: Kanban,
    },
    {
      name: "Sprints & Burndown",
      path: currentProject ? `/projects/${currentProject.id}/sprints` : "#",
      icon: TrendingUp,
    },
    {
      name: "Features & Releases",
      path: currentProject ? `/projects/${currentProject.id}/features` : "#",
      icon: Boxes,
    },
    {
      name: "Repo Insights",
      path: currentProject ? `/projects/${currentProject.id}/insights` : "#",
      icon: Activity,
    },
    {
      name: "Commits Explorer",
      path: currentProject ? `/projects/${currentProject.id}/commits` : "#",
      icon: GitCommit,
    },
  ];

  return (
    <aside className="flex h-screen w-64 flex-col border-r border-slate-800 bg-slate-950/90 text-slate-300">
      {/* Brand Header */}
      <div className="flex h-14 items-center gap-2.5 border-b border-slate-800 px-4">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-sm shadow-indigo-600/30">
          <Sparkles className="h-4 w-4" />
        </div>
        <div>
          <span className="text-sm font-bold text-white tracking-tight">GitSprint</span>
          <span className="block text-[10px] text-indigo-400 font-mono">v0.1.0-alpha</span>
        </div>
      </div>

      {/* Project Selector */}
      <div className="p-3 border-b border-slate-800/80">
        <label className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1 block px-2">
          Active Project
        </label>
        <div className="space-y-1">
          {projects.map((proj) => {
            const isSelected = currentProject?.id === proj.id;
            return (
              <button
                key={proj.id}
                onClick={() => onSelectProject(proj)}
                className={cn(
                  "flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors text-left",
                  isSelected
                    ? "bg-indigo-950/60 text-indigo-300 border border-indigo-800/60 shadow-sm"
                    : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                )}
              >
                <Layers className="h-3.5 w-3.5 text-indigo-400 shrink-0" />
                <span className="truncate">{proj.name}</span>
                <span className="ml-auto font-mono text-[10px] text-slate-500">
                  {proj.key}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 space-y-1 p-3">
        <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 px-2 mb-1">
          Views
        </div>
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <Link
              key={item.name}
              to={item.path}
              className={cn(
                "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-medium transition-colors",
                isActive
                  ? "bg-slate-800/80 text-white font-semibold"
                  : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
              )}
            >
              <item.icon className="h-4 w-4 shrink-0 text-slate-400" />
              <span>{item.name}</span>
            </Link>
          );
        })}

        <button
          onClick={onOpenSettings}
          className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs font-medium text-slate-400 hover:bg-slate-900 hover:text-slate-200 transition-colors"
        >
          <Settings className="h-4 w-4 shrink-0 text-slate-400" />
          <span>Project Settings</span>
        </button>
      </nav>

      {/* GitHub Sync Status Card in Footer */}
      <div className="p-3 border-t border-slate-800">
        <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/60 p-2.5 text-xs">
          <FolderGit2 className="h-4 w-4 text-indigo-400 shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="text-[11px] font-medium text-slate-300 truncate">
              {currentProject?.github_repo_full_name || "best2135/GitSprint"}
            </p>
            <p className="text-[10px] text-emerald-400 flex items-center gap-1">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-ping inline-block" />
              Two-way sync active
            </p>
          </div>
          <button
            onClick={onOpenSettings}
            title="Open Project & Webhook Settings"
            className="p-1 hover:bg-slate-800 rounded text-slate-400 hover:text-slate-200 transition-colors shrink-0"
          >
            <Settings className="h-3.5 w-3.5 cursor-pointer" />
          </button>
        </div>
      </div>
    </aside>
  );
}
