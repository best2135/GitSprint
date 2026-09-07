import { useState, useMemo } from "react";
import {
  Sparkles,
  RefreshCw,
  Search,
  GitCommit as GitCommitIcon,
  Plus,
  Minus,
  Calendar,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Users,
  CheckCircle2,
} from "lucide-react";
import { useRepoFeatures, useSyncCommits } from "@/hooks/useRepoInsights";
import { FeatureContributor } from "@/types";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";

interface FeaturesViewProps {
  currentProjectId?: string;
}

const CATEGORY_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  Feature: { bg: "bg-purple-950/60", text: "text-purple-300", border: "border-purple-800/50" },
  Bugfix: { bg: "bg-amber-950/60", text: "text-amber-300", border: "border-amber-800/50" },
  Performance: { bg: "bg-emerald-950/60", text: "text-emerald-300", border: "border-emerald-800/50" },
  Documentation: { bg: "bg-sky-950/60", text: "text-sky-300", border: "border-sky-800/50" },
  Refactor: { bg: "bg-indigo-950/60", text: "text-indigo-300", border: "border-indigo-800/50" },
  Infrastructure: { bg: "bg-slate-800/60", text: "text-slate-300", border: "border-slate-700/50" },
  Quality: { bg: "bg-teal-950/60", text: "text-teal-300", border: "border-teal-800/50" },
};

export function FeaturesView({ currentProjectId }: FeaturesViewProps) {
  const { data, isLoading, refetch } = useRepoFeatures(currentProjectId);
  const syncCommits = useSyncCommits(currentProjectId);

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [expandedFeatureIds, setExpandedFeatureIds] = useState<Record<string, boolean>>({});

  const features = useMemo(() => data?.data || [], [data]);

  const categories = useMemo(() => {
    const cats = new Set<string>();
    features.forEach((f) => {
      if (f.category) cats.add(f.category);
    });
    return ["All", ...Array.from(cats)];
  }, [features]);

  const filteredFeatures = useMemo(() => {
    return features.filter((f) => {
      const matchesCategory =
        selectedCategory === "All" || f.category.toLowerCase() === selectedCategory.toLowerCase();
      const matchesSearch =
        !searchQuery ||
        f.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (f.scope && f.scope.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (f.description && f.description.toLowerCase().includes(searchQuery.toLowerCase()));
      return matchesCategory && matchesSearch;
    });
  }, [features, selectedCategory, searchQuery]);

  const toggleExpand = (id: string) => {
    setExpandedFeatureIds((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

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
          <span className="text-xs text-slate-400">Discovering features from repository commits...</span>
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
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-600/20 text-purple-400 border border-purple-500/30">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
                Feature & Release Catalog
                <span className="text-xs font-mono font-normal px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
                  {features.length} Discovered
                </span>
              </h1>
              <p className="text-xs text-slate-400">
                Automated capability clustering derived from Conventional Commits and Pull Requests
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleSync}
              isLoading={syncCommits.isPending}
              className="border-slate-700 text-slate-200 hover:bg-slate-800"
            >
              <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
              Scan & Cluster Commits
            </Button>
          </div>
        </div>

        {/* Search & Category Filter Pills */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex flex-wrap items-center gap-1.5">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`px-3 py-1 text-xs font-medium rounded-lg transition-colors ${
                  selectedCategory === cat
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "bg-slate-900 text-slate-400 hover:bg-slate-800 hover:text-slate-200 border border-slate-800"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="w-64">
            <Input
              type="text"
              placeholder="Search features, scopes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="h-8 text-xs bg-slate-900/80 border-slate-800 text-slate-200"
            />
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto p-6">
        {filteredFeatures.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-80 rounded-2xl border border-dashed border-slate-800 bg-slate-900/20 text-center p-8">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-slate-800/80 text-slate-400 mb-4">
              <Search className="h-6 w-6" />
            </div>
            <h3 className="text-sm font-semibold text-slate-200 mb-1">
              {features.length === 0 ? "No Features Detected Yet" : "No Matching Features"}
            </h3>
            <p className="text-xs text-slate-400 max-w-sm mb-5">
              {features.length === 0
                ? "GitSprint inspects conventional commits (feat:, fix:) to catalog and cluster features automatically. Trigger commit scanning to populate this catalog."
                : "No feature matches your search query or selected category filter."}
            </p>
            {features.length === 0 && (
              <Button
                variant="default"
                size="sm"
                onClick={handleSync}
                isLoading={syncCommits.isPending}
              >
                <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
                Scan Commits Now
              </Button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredFeatures.map((feature) => {
              const isExpanded = Boolean(expandedFeatureIds[feature.id]);
              const catStyle = CATEGORY_COLORS[feature.category] || CATEGORY_COLORS.Feature;
              let contributors: FeatureContributor[] = [];
              try {
                contributors = JSON.parse(feature.contributors_json || "[]");
              } catch {
                contributors = [];
              }

              return (
                <div
                  key={feature.id}
                  className="flex flex-col rounded-xl border border-slate-800/80 bg-slate-900/50 p-5 shadow-sm hover:border-slate-700/80 transition-all duration-200"
                >
                  {/* Top Badges */}
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${catStyle.bg} ${catStyle.text} ${catStyle.border}`}
                      >
                        {feature.category}
                      </span>
                      {feature.scope && (
                        <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                          {feature.scope}
                        </span>
                      )}
                    </div>
                    <span className="flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
                      <CheckCircle2 className="h-3 w-3" />
                      Shipped
                    </span>
                  </div>

                  {/* Title & Description */}
                  <h3 className="text-sm font-semibold text-slate-100 mb-1 leading-snug">
                    {feature.title}
                  </h3>
                  <p className="text-xs text-slate-400 line-clamp-2 mb-4">
                    {feature.description}
                  </p>

                  {/* Stats Row */}
                  <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-950/60 p-2.5 text-center mb-4 border border-slate-800/50">
                    <div>
                      <span className="block text-[10px] text-slate-500 font-medium">Commits</span>
                      <span className="text-xs font-bold text-slate-200">
                        {feature.total_commits}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[10px] text-slate-500 font-medium">Additions</span>
                      <span className="text-xs font-bold text-emerald-400 flex items-center justify-center gap-0.5">
                        <Plus className="h-2.5 w-2.5" />
                        {feature.total_additions}
                      </span>
                    </div>
                    <div>
                      <span className="block text-[10px] text-slate-500 font-medium">Deletions</span>
                      <span className="text-xs font-bold text-rose-400 flex items-center justify-center gap-0.5">
                        <Minus className="h-2.5 w-2.5" />
                        {feature.total_deletions}
                      </span>
                    </div>
                  </div>

                  {/* Contributor Avatars & Timeline */}
                  <div className="flex items-center justify-between text-xs text-slate-400 border-t border-slate-800/60 pt-3 mt-auto">
                    <div className="flex items-center gap-1">
                      <Users className="h-3.5 w-3.5 text-slate-500 mr-0.5" />
                      <div className="flex -space-x-1.5 overflow-hidden">
                        {contributors.slice(0, 3).map((contrib, idx) => (
                          <div
                            key={idx}
                            title={`${contrib.name} (${contrib.email})`}
                            className="h-6 w-6 rounded-full ring-2 ring-slate-900 bg-slate-800 text-slate-300 flex items-center justify-center text-[10px] font-bold overflow-hidden"
                          >
                            {contrib.avatar_url ? (
                              <img src={contrib.avatar_url} alt={contrib.name} className="h-full w-full object-cover" />
                            ) : (
                              (contrib.name || "U")[0].toUpperCase()
                            )}
                          </div>
                        ))}
                      </div>
                      {contributors.length > 3 && (
                        <span className="text-[10px] text-slate-500 ml-1">+{contributors.length - 3}</span>
                      )}
                    </div>

                    <div className="flex items-center gap-1 text-[11px] text-slate-500">
                      <Calendar className="h-3 w-3" />
                      <span>{new Date(feature.last_commit_at).toLocaleDateString()}</span>
                    </div>
                  </div>

                  {/* Commit Drawer Toggle */}
                  {feature.commits && feature.commits.length > 0 && (
                    <div className="mt-3 border-t border-slate-800/40 pt-2">
                      <button
                        onClick={() => toggleExpand(feature.id)}
                        className="flex w-full items-center justify-between text-[11px] text-indigo-400 hover:text-indigo-300 font-medium py-1"
                      >
                        <span className="flex items-center gap-1">
                          <GitCommitIcon className="h-3 w-3" />
                          {isExpanded ? "Hide commits" : `View ${feature.commits.length} commits`}
                        </span>
                        {isExpanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                      </button>

                      {isExpanded && (
                        <div className="mt-2 space-y-2 max-h-48 overflow-y-auto pr-1">
                          {feature.commits.map((c) => (
                            <div
                              key={c.id}
                              className="rounded border border-slate-800 bg-slate-950/70 p-2 text-xs"
                            >
                              <div className="flex items-center justify-between text-[10px] text-slate-500 mb-1">
                                <span className="font-mono text-indigo-400">
                                  {c.sha.substring(0, 7)}
                                </span>
                                <span>{new Date(c.committed_at).toLocaleDateString()}</span>
                              </div>
                              <p className="text-slate-300 line-clamp-2 text-[11px]">
                                {c.message}
                              </p>
                              {c.html_url && (
                                <a
                                  href={c.html_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="mt-1 inline-flex items-center gap-1 text-[10px] text-slate-400 hover:text-indigo-300"
                                >
                                  View on GitHub <ExternalLink className="h-2.5 w-2.5" />
                                </a>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
