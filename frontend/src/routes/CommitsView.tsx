import { useState } from "react";
import {
  GitCommit,
  Search,
  RefreshCw,
  ExternalLink,
  FileCode,
  Calendar,
  Copy,
  Check,
} from "lucide-react";
import { useRepoCommits, useSyncCommits } from "@/hooks/useRepoInsights";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";

interface CommitsViewProps {
  currentProjectId?: string;
}

const TYPE_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  feat: { bg: "bg-purple-950/60", text: "text-purple-300", border: "border-purple-800/50" },
  fix: { bg: "bg-amber-950/60", text: "text-amber-300", border: "border-amber-800/50" },
  perf: { bg: "bg-emerald-950/60", text: "text-emerald-300", border: "border-emerald-800/50" },
  docs: { bg: "bg-sky-950/60", text: "text-sky-300", border: "border-sky-800/50" },
  refactor: { bg: "bg-indigo-950/60", text: "text-indigo-300", border: "border-indigo-800/50" },
  test: { bg: "bg-teal-950/60", text: "text-teal-300", border: "border-teal-800/50" },
  ci: { bg: "bg-cyan-950/60", text: "text-cyan-300", border: "border-cyan-800/50" },
  chore: { bg: "bg-slate-800/60", text: "text-slate-300", border: "border-slate-700/50" },
};

export function CommitsView({ currentProjectId }: CommitsViewProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedType, setSelectedType] = useState<string>("all");
  const [copiedSha, setCopiedSha] = useState<string | null>(null);

  const { data, isLoading, refetch } = useRepoCommits(currentProjectId, {
    category: selectedType === "all" ? undefined : selectedType,
    search: searchQuery || undefined,
    limit: 100,
  });

  const syncCommits = useSyncCommits(currentProjectId);

  const commits = data?.data || [];
  const totalCount = data?.count || 0;

  const handleCopySha = (sha: string) => {
    navigator.clipboard.writeText(sha);
    setCopiedSha(sha);
    setTimeout(() => setCopiedSha(null), 2000);
  };

  const handleSync = async () => {
    try {
      await syncCommits.mutateAsync();
      refetch();
    } catch {
      // Handled by react-query
    }
  };

  const filterTypes = ["all", "feat", "fix", "perf", "refactor", "docs", "test", "ci", "chore"];

  if (isLoading) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
          <span className="text-xs text-slate-400">Loading commit repository logs...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full w-full flex-col overflow-hidden bg-slate-950 text-slate-100">
      {/* Header bar */}
      <header className="flex flex-col gap-3 border-b border-slate-800 bg-slate-900/40 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30">
              <GitCommit className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
                Commits Explorer
                <span className="text-xs font-mono font-normal px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
                  {totalCount} Total
                </span>
              </h1>
              <p className="text-xs text-slate-400">
                Inspect scanned Git history, conventional tags, and file modification stats
              </p>
            </div>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={handleSync}
            isLoading={syncCommits.isPending}
            className="border-slate-700 text-slate-200 hover:bg-slate-800"
          >
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            Sync Commits
          </Button>
        </div>

        {/* Search & Filter pills */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex flex-wrap items-center gap-1.5">
            {filterTypes.map((t) => (
              <button
                key={t}
                onClick={() => setSelectedType(t)}
                className={`px-3 py-1 text-xs font-medium rounded-lg transition-colors capitalize ${
                  selectedType === t
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "bg-slate-900 text-slate-400 hover:bg-slate-800 hover:text-slate-200 border border-slate-800"
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          <div className="w-64">
            <Input
              type="text"
              placeholder="Search message, SHA, author..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="h-8 text-xs bg-slate-900/80 border-slate-800 text-slate-200"
            />
          </div>
        </div>
      </header>

      {/* Main commits list */}
      <main className="flex-1 overflow-y-auto p-6">
        {commits.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-80 rounded-2xl border border-dashed border-slate-800 bg-slate-900/20 text-center p-8">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-slate-800/80 text-slate-400 mb-4">
              <Search className="h-6 w-6" />
            </div>
            <h3 className="text-sm font-semibold text-slate-200 mb-1">No Commits Found</h3>
            <p className="text-xs text-slate-400 max-w-sm mb-5">
              No commit matches your search criteria or the repository has not been synced yet.
            </p>
            <Button
              variant="default"
              size="sm"
              onClick={handleSync}
              isLoading={syncCommits.isPending}
            >
              <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
              Sync Commits Now
            </Button>
          </div>
        ) : (
          <div className="space-y-2.5">
            {commits.map((c) => {
              const typeStyle = c.conventional_type
                ? TYPE_COLORS[c.conventional_type] || TYPE_COLORS.chore
                : null;

              return (
                <div
                  key={c.id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-900/40 p-3.5 hover:border-slate-700/80 hover:bg-slate-900/70 transition-all text-xs"
                >
                  <div className="flex items-start gap-3 min-w-0 flex-1">
                    {/* Author Avatar */}
                    <div
                      title={`${c.author_name} (${c.author_email})`}
                      className="h-8 w-8 rounded-full bg-slate-800 ring-1 ring-slate-700 text-slate-300 flex items-center justify-center text-xs font-bold overflow-hidden shrink-0 mt-0.5"
                    >
                      {c.author_avatar_url ? (
                        <img src={c.author_avatar_url} alt={c.author_name} className="h-full w-full object-cover" />
                      ) : (
                        (c.author_name || "U")[0].toUpperCase()
                      )}
                    </div>

                    <div className="min-w-0 flex-1">
                      {/* Message and conventional badges */}
                      <div className="flex items-baseline gap-2 flex-wrap mb-1">
                        {typeStyle && c.conventional_type && (
                          <span
                            className={`text-[10px] font-semibold px-2 py-0.2 rounded border uppercase font-mono ${typeStyle.bg} ${typeStyle.text} ${typeStyle.border}`}
                          >
                            {c.conventional_type}
                          </span>
                        )}
                        {c.conventional_scope && (
                          <span className="text-[10px] font-mono lowercase px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 border border-slate-700">
                            ({c.conventional_scope})
                          </span>
                        )}
                        <span className="font-semibold text-slate-200 truncate max-w-xl">
                          {c.message.split("\n")[0]}
                        </span>
                      </div>

                      {/* Author and Date metadata */}
                      <div className="flex items-center gap-3 text-[11px] text-slate-500">
                        <span className="text-slate-400">{c.author_name}</span>
                        <span>•</span>
                        <span className="flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {new Date(c.committed_at).toLocaleDateString()} {new Date(c.committed_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Right side stats & SHA links */}
                  <div className="flex items-center gap-4 shrink-0 self-end sm:self-center">
                    {/* Additions / Deletions / Files changed */}
                    <div className="flex items-center gap-2">
                      <span className="text-emerald-400 font-mono text-[11px] flex items-center">
                        +{c.additions}
                      </span>
                      <span className="text-rose-400 font-mono text-[11px] flex items-center">
                        -{c.deletions}
                      </span>
                      {c.files_changed_count > 0 && (
                        <span className="text-slate-500 font-mono text-[11px] flex items-center gap-1">
                          <FileCode className="h-3 w-3" />
                          {c.files_changed_count}
                        </span>
                      )}
                    </div>

                    {/* Short SHA + Copy & External Link */}
                    <div className="flex items-center gap-1 bg-slate-950/80 px-2 py-1 rounded border border-slate-800 font-mono text-[11px]">
                      <span className="text-indigo-400">{c.sha.substring(0, 7)}</span>
                      <button
                        onClick={() => handleCopySha(c.sha)}
                        title="Copy full SHA"
                        className="text-slate-500 hover:text-slate-300 p-0.5 ml-1"
                      >
                        {copiedSha === c.sha ? (
                          <Check className="h-3 w-3 text-emerald-400" />
                        ) : (
                          <Copy className="h-3 w-3" />
                        )}
                      </button>
                      {c.html_url && (
                        <a
                          href={c.html_url}
                          target="_blank"
                          rel="noreferrer"
                          title="Open commit on GitHub"
                          className="text-slate-500 hover:text-indigo-300 p-0.5"
                        >
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
