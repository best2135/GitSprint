import { useState, useEffect } from "react";
import { Plus } from "lucide-react";
import { WorkflowColumn, IssuePriority } from "@/types";
import {
  Dialog,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from "@/components/ui/Dialog";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useCreateIssue } from "@/hooks/useBoardState";

interface NewIssueModalProps {
  open: boolean;
  columns: WorkflowColumn[];
  defaultColumnId?: string;
  projectId: string;
  onClose: () => void;
}

export function NewIssueModal({
  open,
  columns,
  defaultColumnId,
  projectId,
  onClose,
}: NewIssueModalProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [columnId, setColumnId] = useState("");
  const [priority, setPriority] = useState<IssuePriority>("medium");
  const [storyPoints, setStoryPoints] = useState<number | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  const createIssueMutation = useCreateIssue(projectId);

  useEffect(() => {
    if (open) {
      setTitle("");
      setDescription("");
      setColumnId(defaultColumnId || columns[0]?.id || "");
      setPriority("medium");
      setStoryPoints(undefined);
      setError(null);
    }
  }, [open, defaultColumnId, columns]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !columnId) return;

    setError(null);
    try {
      await createIssueMutation.mutateAsync({
        title: title.trim(),
        description: description.trim() || undefined,
        column_id: columnId,
        priority: priority.toLowerCase() as IssuePriority,
        story_points: storyPoints !== undefined ? Number(storyPoints) : undefined,
      });
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to create issue. Please verify fields.");
    }
  };

  return (
    <Dialog open={open} onOpenChange={(val) => !val && onClose()}>
      <form onSubmit={handleSubmit}>
        <DialogHeader>
          <DialogTitle>Create New Issue</DialogTitle>
          <DialogDescription>
            Add a new card to the Kanban board with auto-generated project key.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 my-4">
          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Issue Title *
            </label>
            <Input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Implement GitHub OAuth login flow"
            />
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5 block">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="Provide background, requirements, or links..."
              className="w-full rounded-lg border border-slate-700 bg-slate-900/90 p-3 text-sm text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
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
                  setStoryPoints(
                    e.target.value ? Number(e.target.value) : undefined
                  )
                }
                placeholder="e.g. 3"
                className="h-8 text-xs"
              />
            </div>
          </div>

          {error && (
            <div className="rounded-lg bg-rose-950/60 border border-rose-800 p-2.5 text-xs text-rose-300">
              {error}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="ghost" type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" isLoading={createIssueMutation.isPending}>
            <Plus className="h-4 w-4 mr-1.5" />
            Create Issue
          </Button>
        </DialogFooter>
      </form>
    </Dialog>
  );
}
