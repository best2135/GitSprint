import { useState, useEffect } from "react";
import {
  GitBranch,
  Trash2,
  CheckSquare,
  Plus,
  ExternalLink,
  Save,
} from "lucide-react";
import { Issue, IssuePriority, WorkflowColumn, IssueSubtask } from "@/types";
import { Dialog, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/Dialog";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { useUpdateIssue, useDeleteIssue } from "@/hooks/useBoardState";
import { api } from "@/lib/api";

interface IssueDetailModalProps {
  issue: Issue | null;
  columns: WorkflowColumn[];
  projectId: string;
  onClose: () => void;
}

export function IssueDetailModal({
  issue,
  columns,
  projectId,
  onClose,
}: IssueDetailModalProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<IssuePriority>("MEDIUM");
  const [columnId, setColumnId] = useState("");
  const [storyPoints, setStoryPoints] = useState<number | undefined>(undefined);
  const [linkedBranch, setLinkedBranch] = useState("");

  const [subtasks, setSubtasks] = useState<IssueSubtask[]>([]);
  const [newSubtaskTitle, setNewSubtaskTitle] = useState("");

  const updateIssueMutation = useUpdateIssue(projectId);
  const deleteIssueMutation = useDeleteIssue(projectId);

  useEffect(() => {
    if (issue) {
      setTitle(issue.title);
      setDescription(issue.description || "");
      setPriority(issue.priority);
      setColumnId(issue.column_id);
      setStoryPoints(issue.story_points);
      setLinkedBranch(issue.linked_branch_name || "");

      // Fetch latest subtasks for this issue
      api.get<IssueSubtask[]>(`/issues/${issue.id}/subtasks`)
        .then(setSubtasks)
        .catch(() => setSubtasks([]));
    }
  }, [issue]);

  if (!issue) return null;

  const handleSave = async () => {
    await updateIssueMutation.mutateAsync({
      issueId: issue.id,
      title,
      description,
      priority: priority.toLowerCase() as IssuePriority,
      column_id: columnId,
      story_points: storyPoints ? Number(storyPoints) : undefined,
      linked_branch_name: linkedBranch || undefined,
    });
    onClose();
  };

  const handleDelete = async () => {
    if (window.confirm("Are you sure you want to delete this issue?")) {
      await deleteIssueMutation.mutateAsync(issue.id);
      onClose();
    }
  };

  const handleToggleSubtask = async (subtask: IssueSubtask) => {
    const updated = await api.patch<IssueSubtask>(
      `/issues/subtasks/${subtask.id}`,
      { is_completed: !subtask.is_completed }
    );
    setSubtasks((prev) =>
      prev.map((s) => (s.id === subtask.id ? updated : s))
    );
  };

  const handleAddSubtask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubtaskTitle.trim()) return;

    const created = await api.post<IssueSubtask>(
      `/issues/${issue.id}/subtasks`,
      { title: newSubtaskTitle.trim() }
    );
    setSubtasks((prev) => [...prev, created]);
    setNewSubtaskTitle("");
  };

  return (
    <Dialog open={Boolean(issue)} onOpenChange={(open) => !open && onClose()} className="max-w-2xl">
      <DialogHeader>
        <div className="flex items-center justify-between pr-6">
          <div className="flex items-center gap-2">
            <span className="font-mono text-sm font-bold text-indigo-400">
              {issue.identifier}
            </span>
            <Badge variant="priority" priority={priority}>
              {priority}
            </Badge>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={handleDelete}
            className="text-slate-400 hover:text-red-400 hover:bg-red-950/40"
            title="Delete Issue"
          >
            <Trash2 className="h-4 w-4" />
          </Button>
        </div>
        <DialogTitle className="mt-2">
          <Input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="text-base font-semibold bg-transparent border-slate-700/60 focus:border-indigo-500"
            placeholder="Issue title"
          />
        </DialogTitle>
      </DialogHeader>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 my-4">
        {/* Left 2 cols: Description & Subtasks */}
        <div className="md:col-span-2 space-y-4">
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={4}
              placeholder="Add details, markdown, or reproduction steps..."
              className="w-full rounded-lg border border-slate-700 bg-slate-900/90 p-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </div>

          {/* Subtasks Checklist */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <CheckSquare className="h-3.5 w-3.5 text-slate-400" />
                Subtasks ({subtasks.filter((s) => s.is_completed).length}/{subtasks.length})
              </label>
            </div>

            <div className="space-y-1.5 max-h-40 overflow-y-auto pr-1">
              {subtasks.map((subtask) => (
                <div
                  key={subtask.id}
                  onClick={() => handleToggleSubtask(subtask)}
                  className="flex items-center gap-2.5 rounded-lg border border-slate-800 bg-slate-900/60 p-2 text-sm cursor-pointer hover:bg-slate-850 hover:border-slate-700 transition-colors"
                >
                  <input
                    type="checkbox"
                    checked={subtask.is_completed}
                    onChange={() => {}} // Handled by container click
                    className="h-4 w-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-800 cursor-pointer"
                  />
                  <span
                    className={
                      subtask.is_completed
                        ? "line-through text-slate-500"
                        : "text-slate-200"
                    }
                  >
                    {subtask.title}
                  </span>
                </div>
              ))}
            </div>

            <form onSubmit={handleAddSubtask} className="flex gap-2 mt-2">
              <Input
                value={newSubtaskTitle}
                onChange={(e) => setNewSubtaskTitle(e.target.value)}
                placeholder="Add subtask..."
                className="text-xs h-8"
              />
              <Button type="submit" size="sm" variant="secondary" className="h-8">
                <Plus className="h-3.5 w-3.5 mr-1" />
                Add
              </Button>
            </form>
          </div>
        </div>

        {/* Right col: Status, Priority, Points, GitHub Links */}
        <div className="space-y-4 border-l border-slate-800 pl-4">
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1 block">
              Status Column
            </label>
            <select
              value={columnId}
              onChange={(e) => setColumnId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100 focus:border-indigo-500 focus:outline-none"
            >
              {columns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1 block">
              Priority
            </label>
            <select
              value={priority.toLowerCase()}
              onChange={(e) => setPriority(e.target.value as IssuePriority)}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-100 focus:border-indigo-500 focus:outline-none"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1 block">
              Story Points
            </label>
            <Input
              type="number"
              value={storyPoints ?? ""}
              onChange={(e) =>
                setStoryPoints(e.target.value ? Number(e.target.value) : undefined)
              }
              placeholder="e.g. 5"
              className="h-8 text-xs"
            />
          </div>

          {/* GitHub Sync Section */}
          <div className="pt-2 border-t border-slate-800">
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 flex items-center gap-1 block">
              <GitBranch className="h-3.5 w-3.5 text-indigo-400" />
              GitHub Branch
            </label>
            <Input
              value={linkedBranch}
              onChange={(e) => setLinkedBranch(e.target.value)}
              placeholder="feat/SPRINT-42"
              className="h-8 text-xs font-mono"
            />

            {issue.github_issue_number && (
              <div className="mt-3 flex items-center justify-between text-xs text-slate-400 bg-slate-800/60 p-2 rounded border border-slate-700/60">
                <span>GitHub Issue #{issue.github_issue_number}</span>
                <ExternalLink className="h-3.5 w-3.5 text-indigo-400" />
              </div>
            )}
          </div>
        </div>
      </div>

      <DialogFooter>
        <Button variant="ghost" onClick={onClose}>
          Cancel
        </Button>
        <Button onClick={handleSave} isLoading={updateIssueMutation.isPending}>
          <Save className="h-4 w-4 mr-1.5" />
          Save Changes
        </Button>
      </DialogFooter>
    </Dialog>
  );
}
