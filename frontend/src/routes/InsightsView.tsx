import {
  Activity,
  GitCommit,
  Sparkles,
  Flame,
  Users,
  Plus,
  Minus,
  RefreshCw,
  FileCode,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { useRepoInsights, useSyncCommits } from "@/hooks/useRepoInsights";
import { Button } from "@/components/ui/Button";

interface InsightsViewProps {
  currentProjectId?: string;
}

export function InsightsView({ currentProjectId }: InsightsViewProps) {
  const { data: insights, isLoading, refetch } = useRepoInsights(currentProjectId);
  const syncCommits = useSyncCommits(currentProjectId);

  const handleSync = async () => {
    try {
      await syncCommits.mutateAsync();
      refetch();
    } catch {
      // Handled by react-query
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
          <span className="text-xs text-slate-400">Aggregating repository intelligence & code hotspots...</span>
        </div>
      </div>
    );
  }

  const velocityData = insights?.velocity || [];
  const hotspots = insights?.hotspots || [];
  const contributors = insights?.contributors || [];

  const maxFileChanges = hotspots.length > 0 ? Math.max(...hotspots.map((h) => h.changes_count), 1) : 1;

  return (
    <div className="flex h-full w-full flex-col overflow-y-auto bg-slate-950 text-slate-100 p-6 space-y-6">
      {/* Header bar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-2 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600/20 text-indigo-400 border border-indigo-500/30">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
              Repository Intelligence & Engineering Metrics
            </h1>
            <p className="text-xs text-slate-400">
              Real-time commit velocity, code hotspots, churn dynamics, and team impact analytics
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
          Sync Repository Insights
        </Button>
      </div>

      {/* KPI Counters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Commits */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-medium">Scanned Commits</span>
            <GitCommit className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold text-white tracking-tight">
            {insights?.total_commits || 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Ingested via GitHub REST & Webhooks</p>
        </div>

        {/* Clustered Features */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-medium">Discovered Features</span>
            <Sparkles className="h-4 w-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-white tracking-tight">
            {insights?.total_features || 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Grouped by conventional scopes</p>
        </div>

        {/* Code Churn */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-medium">Code Volume</span>
            <Flame className="h-4 w-4 text-amber-400" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-sm font-bold text-emerald-400 flex items-center">
              <Plus className="h-3 w-3" />
              {insights?.total_additions?.toLocaleString() || 0}
            </span>
            <span className="text-sm font-bold text-rose-400 flex items-center">
              <Minus className="h-3 w-3" />
              {insights?.total_deletions?.toLocaleString() || 0}
            </span>
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Lines of code touched</p>
        </div>

        {/* Active Contributors */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-medium">Active Contributors</span>
            <Users className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-white tracking-tight">
            {insights?.active_contributors_count || 0}
          </div>
          <p className="text-[11px] text-slate-500 mt-1">Authors active across commits</p>
        </div>
      </div>

      {/* Velocity & Code Activity Chart */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-sm font-semibold text-slate-200">Commit Velocity & Code Churn</h3>
            <p className="text-xs text-slate-400">
              Daily engineering output and commit frequency over time
            </p>
          </div>
        </div>

        {velocityData.length === 0 ? (
          <div className="flex h-56 items-center justify-center text-xs text-slate-500">
            No commit timeline data recorded yet. Sync your repository to view velocity trends.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={velocityData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="date"
                  stroke="#64748b"
                  fontSize={11}
                  tickLine={false}
                  axisLine={{ stroke: "#334155" }}
                />
                <YAxis
                  stroke="#64748b"
                  fontSize={11}
                  tickLine={false}
                  axisLine={{ stroke: "#334155" }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "0.5rem",
                    fontSize: "0.75rem",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "0.75rem", paddingTop: "8px" }} />
                <Bar dataKey="commits" name="Commits" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="additions" name="Additions (+)" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="deletions" name="Deletions (-)" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Two Column Section: Code Hotspots & Contributor Leaderboard */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Code Hotspots (High Churn Files) */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <Flame className="h-4 w-4 text-amber-400" />
                Code Hotspots (High-Churn Files)
              </h3>
              <p className="text-xs text-slate-400">
                Files undergoing the most frequent changes and risk of regression
              </p>
            </div>
          </div>

          {hotspots.length === 0 ? (
            <div className="flex flex-1 items-center justify-center text-xs text-slate-500 py-12">
              No file change metrics recorded. Run a commit scan to analyze hotspots.
            </div>
          ) : (
            <div className="space-y-3 overflow-y-auto max-h-96 pr-1">
              {hotspots.map((hotspot) => {
                const percentage = Math.round((hotspot.changes_count / maxFileChanges) * 100);
                const isHighRisk = hotspot.changes_count >= 5;

                return (
                  <div
                    key={hotspot.filename}
                    className="rounded-lg border border-slate-800/80 bg-slate-950/60 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <div className="flex items-center gap-2 min-w-0 pr-2">
                        <FileCode className="h-3.5 w-3.5 text-indigo-400 shrink-0" />
                        <span className="font-mono text-slate-200 truncate" title={hotspot.filename}>
                          {hotspot.filename}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {isHighRisk && (
                          <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-950/70 text-amber-400 border border-amber-800/60">
                            High Churn
                          </span>
                        )}
                        <span className="font-semibold text-slate-300">
                          {hotspot.changes_count} {hotspot.changes_count === 1 ? "change" : "changes"}
                        </span>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="w-full bg-slate-800/60 rounded-full h-1.5 mb-2 overflow-hidden">
                      <div
                        className={`h-1.5 rounded-full transition-all duration-500 ${
                          isHighRisk ? "bg-amber-400" : "bg-indigo-500"
                        }`}
                        style={{ width: `${percentage}%` }}
                      />
                    </div>

                    <div className="flex items-center justify-between text-[11px] text-slate-500">
                      <div className="flex items-center gap-2">
                        <span className="text-emerald-400 flex items-center">
                          +{hotspot.additions}
                        </span>
                        <span className="text-rose-400 flex items-center">
                          -{hotspot.deletions}
                        </span>
                      </div>
                      <span className="text-slate-500">{percentage}% frequency</span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Contributor Leaderboard */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
                <Users className="h-4 w-4 text-emerald-400" />
                Contributor Activity Leaderboard
              </h3>
              <p className="text-xs text-slate-400">
                Top team members driving commit velocity and code contributions
              </p>
            </div>
          </div>

          {contributors.length === 0 ? (
            <div className="flex flex-1 items-center justify-center text-xs text-slate-500 py-12">
              No contributor data available. Sync commits to generate contributor metrics.
            </div>
          ) : (
            <div className="space-y-3 overflow-y-auto max-h-96 pr-1">
              {contributors.map((c, idx) => (
                <div
                  key={c.email}
                  className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-slate-950/60 p-3 text-xs"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="text-xs font-bold text-slate-500 w-4">{idx + 1}</span>
                    <div className="h-8 w-8 rounded-full bg-slate-800 ring-1 ring-slate-700 text-slate-200 flex items-center justify-center font-bold text-xs overflow-hidden shrink-0">
                      {c.avatar_url ? (
                        <img src={c.avatar_url} alt={c.name} className="h-full w-full object-cover" />
                      ) : (
                        (c.name || "U")[0].toUpperCase()
                      )}
                    </div>
                    <div className="min-w-0">
                      <p className="font-semibold text-slate-200 truncate">{c.name}</p>
                      <p className="text-[11px] text-slate-500 truncate">{c.email}</p>
                    </div>
                  </div>

                  <div className="text-right shrink-0">
                    <span className="text-xs font-bold text-indigo-400">
                      {c.commits_count} {c.commits_count === 1 ? "commit" : "commits"}
                    </span>
                    <div className="flex items-center justify-end gap-1.5 text-[10px] text-slate-400 mt-0.5">
                      <span className="text-emerald-400">+{c.additions}</span>
                      <span className="text-rose-400">-{c.deletions}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
