import { useState, useEffect } from "react";
import {
  Settings,
  FolderGit2,
  Copy,
  Check,
  Save,
  LogOut,
  Building,
  ExternalLink,
} from "lucide-react";
import { Project, Workspace } from "@/types";
import { Dialog, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/Dialog";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { useQueryClient } from "@tanstack/react-query";

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  project: Project | null;
  workspace: Workspace | null;
}

export function SettingsModal({
  open,
  onClose,
  project,
  workspace,
}: SettingsModalProps) {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<"project" | "webhooks" | "workspace" | "account">("project");

  // Project form state
  const [projectName, setProjectName] = useState("");
  const [repoOwner, setRepoOwner] = useState("");
  const [repoName, setRepoName] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Copy states
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [copiedSecret, setCopiedSecret] = useState(false);

  useEffect(() => {
    if (project) {
      setProjectName(project.name || "");
      setProjectDescription(project.description || "");
      if (project.github_repo_full_name && project.github_repo_full_name.includes("/")) {
        const [owner, name] = project.github_repo_full_name.split("/");
        setRepoOwner(owner);
        setRepoName(name);
      } else {
        setRepoOwner("best2135");
        setRepoName("GitSprint");
      }
    }
  }, [project, open]);

  const handleSaveProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!project) return;

    setIsSaving(true);
    setSaveSuccess(false);
    setSaveError(null);

    try {
      await api.patch(`/projects/${project.id}`, {
        name: projectName.trim(),
        description: projectDescription.trim() || undefined,
        repo_owner: repoOwner.trim(),
        repo_name: repoName.trim(),
      });
      setSaveSuccess(true);
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["board", project.id] });
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err: any) {
      setSaveError(err.message || "Failed to update project settings");
    } finally {
      setIsSaving(false);
    }
  };

  const webhookUrl = `${window.location.protocol}//${window.location.hostname}:8000/api/v1/webhooks/github`;
  const webhookSecret = "development-github-webhook-secret";

  const copyToClipboard = (text: string, setCopied: (v: boolean) => void) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Dialog open={open} onOpenChange={(val) => !val && onClose()} className="max-w-2xl">
      <DialogHeader>
        <DialogTitle className="flex items-center gap-2">
          <Settings className="h-5 w-5 text-indigo-400" />
          <span>GitSprint Settings</span>
        </DialogTitle>
        <DialogDescription>
          Configure repository links, webhook automation, and workspace preferences.
        </DialogDescription>
      </DialogHeader>

      {/* Tabs */}
      <div className="flex border-b border-slate-800 mb-6 gap-1">
        <button
          onClick={() => setActiveTab("project")}
          className={`px-3.5 py-2 text-xs font-medium rounded-t-lg transition-colors border-b-2 ${
            activeTab === "project"
              ? "border-indigo-500 text-indigo-400 bg-slate-850"
              : "border-transparent text-slate-400 hover:text-slate-200"
          }`}
        >
          Project & Repo
        </button>
        <button
          onClick={() => setActiveTab("webhooks")}
          className={`px-3.5 py-2 text-xs font-medium rounded-t-lg transition-colors border-b-2 ${
            activeTab === "webhooks"
              ? "border-indigo-500 text-indigo-400 bg-slate-850"
              : "border-transparent text-slate-400 hover:text-slate-200"
          }`}
        >
          GitHub Webhook
        </button>
        <button
          onClick={() => setActiveTab("workspace")}
          className={`px-3.5 py-2 text-xs font-medium rounded-t-lg transition-colors border-b-2 ${
            activeTab === "workspace"
              ? "border-indigo-500 text-indigo-400 bg-slate-850"
              : "border-transparent text-slate-400 hover:text-slate-200"
          }`}
        >
          Workspace
        </button>
        <button
          onClick={() => setActiveTab("account")}
          className={`px-3.5 py-2 text-xs font-medium rounded-t-lg transition-colors border-b-2 ${
            activeTab === "account"
              ? "border-indigo-500 text-indigo-400 bg-slate-850"
              : "border-transparent text-slate-400 hover:text-slate-200"
          }`}
        >
          Account
        </button>
      </div>

      {/* Tab 1: Project Settings */}
      {activeTab === "project" && (
        <form onSubmit={handleSaveProject} className="space-y-4">
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Project Name
            </label>
            <Input
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              placeholder="e.g. GitSprint Core"
              required
            />
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Project Identifier Key
            </label>
            <Input
              value={project?.key || "SPRINT"}
              disabled
              className="bg-slate-950 font-mono text-slate-500 cursor-not-allowed"
            />
            <p className="text-[11px] text-slate-500 mt-1">
              Issue keys (e.g. {project?.key || "SPRINT"}-1) are immutable once created.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
                GitHub Repo Owner
              </label>
              <Input
                value={repoOwner}
                onChange={(e) => setRepoOwner(e.target.value)}
                placeholder="e.g. best2135"
                required
              />
            </div>
            <div>
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
                GitHub Repo Name
              </label>
              <Input
                value={repoName}
                onChange={(e) => setRepoName(e.target.value)}
                placeholder="e.g. GitSprint"
                required
              />
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Description
            </label>
            <textarea
              value={projectDescription}
              onChange={(e) => setProjectDescription(e.target.value)}
              rows={2}
              placeholder="Short description of this project..."
              className="w-full rounded-lg border border-slate-700 bg-slate-900/90 p-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          {saveSuccess && (
            <div className="rounded-lg bg-emerald-950/60 border border-emerald-800 p-2.5 text-xs text-emerald-300">
              Project settings saved successfully!
            </div>
          )}

          {saveError && (
            <div className="rounded-lg bg-rose-950/60 border border-rose-800 p-2.5 text-xs text-rose-300">
              {saveError}
            </div>
          )}

          <div className="flex justify-end pt-2">
            <Button type="submit" isLoading={isSaving} className="gap-1.5">
              <Save className="h-4 w-4" />
              <span>Save Changes</span>
            </Button>
          </div>
        </form>
      )}

      {/* Tab 2: GitHub Webhooks */}
      {activeTab === "webhooks" && (
        <div className="space-y-4 text-xs text-slate-300">
          <div className="rounded-xl border border-indigo-900/40 bg-indigo-950/20 p-4 space-y-2">
            <div className="flex items-center gap-2 text-indigo-300 font-semibold text-sm">
              <FolderGit2 className="h-4 w-4" />
              <span>Automate Kanban Moves with GitHub Webhooks</span>
            </div>
            <p className="text-slate-400 text-[11px] leading-relaxed">
              When developers open, link, or merge Pull Requests on GitHub, GitSprint will automatically move your Kanban cards to <strong>In Review</strong> and <strong>Done</strong>.
            </p>
          </div>

          <div className="space-y-3">
            <div>
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1 block">
                1. Webhook Payload URL
              </label>
              <div className="flex items-center gap-2">
                <Input
                  value={webhookUrl}
                  readOnly
                  className="font-mono text-[11px] bg-slate-950 text-indigo-300"
                />
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => copyToClipboard(webhookUrl, setCopiedUrl)}
                  className="shrink-0 gap-1"
                >
                  {copiedUrl ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                  <span>{copiedUrl ? "Copied" : "Copy"}</span>
                </Button>
              </div>
            </div>

            <div>
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1 block">
                2. Webhook Secret
              </label>
              <div className="flex items-center gap-2">
                <Input
                  value={webhookSecret}
                  readOnly
                  className="font-mono text-[11px] bg-slate-950 text-slate-400"
                />
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => copyToClipboard(webhookSecret, setCopiedSecret)}
                  className="shrink-0 gap-1"
                >
                  {copiedSecret ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                  <span>{copiedSecret ? "Copied" : "Copy"}</span>
                </Button>
              </div>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3 space-y-1.5 text-[11px] text-slate-400">
              <p className="font-semibold text-slate-200">How to configure in GitHub:</p>
              <ol className="list-decimal list-inside space-y-1 pl-1">
                <li>Go to GitHub repository <a href={`https://github.com/${repoOwner}/${repoName}/settings/hooks`} target="_blank" rel="noreferrer" className="text-indigo-400 hover:underline inline-flex items-center gap-0.5">Settings &gt; Webhooks <ExternalLink className="h-2.5 w-2.5" /></a></li>
                <li>Click <strong>Add webhook</strong> and paste the Payload URL and Secret above.</li>
                <li>Choose Content Type: <code>application/json</code>.</li>
                <li>Select events: <strong>Pull requests</strong> and <strong>Issues</strong>.</li>
                <li>Click <strong>Add webhook</strong> to activate live automation!</li>
              </ol>
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Workspace */}
      {activeTab === "workspace" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="flex items-center gap-2 text-white font-medium text-sm">
              <Building className="h-4 w-4 text-indigo-400" />
              <span>{workspace?.name || "Workspace"}</span>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-slate-500 block text-[10px] uppercase tracking-wider">Slug</span>
                <span className="font-mono text-slate-300">{workspace?.slug || "main-eng"}</span>
              </div>
              <div>
                <span className="text-slate-500 block text-[10px] uppercase tracking-wider">Description</span>
                <span className="text-slate-300">{workspace?.description || "Engineering Workspace"}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: Account */}
      {activeTab === "account" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-600 font-bold text-white">
                {user?.email ? user.email.charAt(0).toUpperCase() : "U"}
              </div>
              <div>
                <p className="text-sm font-semibold text-white">{user?.full_name || "GitSprint User"}</p>
                <p className="text-xs text-slate-400">{user?.email}</p>
              </div>
            </div>

            <div className="pt-3 border-t border-slate-800 flex justify-between items-center">
              <span className="text-xs text-slate-500">Sign out of this browser session</span>
              <Button
                variant="destructive"
                size="sm"
                onClick={() => {
                  logout();
                  onClose();
                }}
                className="gap-1.5 text-xs"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Sign Out</span>
              </Button>
            </div>
          </div>
        </div>
      )}
    </Dialog>
  );
}
