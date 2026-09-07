import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  GitCommit,
  ProjectFeature,
  RepoInsightsSummary,
} from "@/types";
import { api } from "@/lib/api";

interface CommitsResponse {
  data: GitCommit[];
  count: number;
}

interface FeaturesResponse {
  data: ProjectFeature[];
  count: number;
}

export interface CommitFilterParams {
  skip?: number;
  limit?: number;
  category?: string;
  scope?: string;
  search?: string;
}

export function useRepoCommits(
  projectId: string | undefined,
  params: CommitFilterParams = {}
) {
  const { skip = 0, limit = 50, category, scope, search } = params;

  return useQuery({
    queryKey: ["repo-commits", projectId, { skip, limit, category, scope, search }],
    queryFn: async () => {
      if (!projectId) throw new Error("Project ID is required");
      const searchParams = new URLSearchParams();
      searchParams.set("skip", String(skip));
      searchParams.set("limit", String(limit));
      if (category) searchParams.set("category", category);
      if (scope) searchParams.set("scope", scope);
      if (search) searchParams.set("search", search);

      return api.get<CommitsResponse>(
        `/projects/${projectId}/commits?${searchParams.toString()}`
      );
    },
    enabled: Boolean(projectId),
    staleTime: 1000 * 30,
  });
}

export function useRepoFeatures(projectId: string | undefined) {
  return useQuery({
    queryKey: ["repo-features", projectId],
    queryFn: async () => {
      if (!projectId) throw new Error("Project ID is required");
      return api.get<FeaturesResponse>(`/projects/${projectId}/features`);
    },
    enabled: Boolean(projectId),
    staleTime: 1000 * 60,
  });
}

export function useRepoFeatureDetail(
  projectId: string | undefined,
  featureId: string | undefined
) {
  return useQuery({
    queryKey: ["repo-feature", projectId, featureId],
    queryFn: async () => {
      if (!projectId || !featureId) throw new Error("Project ID and Feature ID are required");
      return api.get<ProjectFeature>(`/projects/${projectId}/features/${featureId}`);
    },
    enabled: Boolean(projectId && featureId),
    staleTime: 1000 * 60,
  });
}

export function useRepoInsights(projectId: string | undefined) {
  return useQuery({
    queryKey: ["repo-insights", projectId],
    queryFn: async () => {
      if (!projectId) throw new Error("Project ID is required");
      return api.get<RepoInsightsSummary>(`/projects/${projectId}/insights`);
    },
    enabled: Boolean(projectId),
    staleTime: 1000 * 60,
  });
}

export function useSyncCommits(projectId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      if (!projectId) throw new Error("Project ID is required");
      return api.post<{ status: string; task_id: string; message: string }>(
        `/projects/${projectId}/commits/sync`
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["repo-commits", projectId] });
      queryClient.invalidateQueries({ queryKey: ["repo-features", projectId] });
      queryClient.invalidateQueries({ queryKey: ["repo-insights", projectId] });
    },
  });
}
