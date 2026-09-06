import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BoardData, Issue, IssuePriority } from "@/types";
import { api } from "@/lib/api";

export function useBoard(projectId: string | undefined) {
  return useQuery({
    queryKey: ["board", projectId],
    queryFn: async () => {
      if (!projectId) throw new Error("Project ID is required");
      return api.get<BoardData>(`/projects/${projectId}/board`);
    },
    enabled: Boolean(projectId),
    staleTime: 1000 * 30, // 30s cache TTL
  });
}

interface MoveIssueVariables {
  issueId: string;
  columnId: string;
  position: number;
  sourceColumnId: string;
  targetColumnId: string;
  targetIndex: number;
}

export function useMoveIssue(projectId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      issueId,
      columnId,
      position,
    }: MoveIssueVariables) => {
      return api.patch<Issue>(`/issues/${issueId}/move`, {
        column_id: columnId,
        position,
      });
    },

    onMutate: async ({
      issueId,
      sourceColumnId,
      targetColumnId,
      targetIndex,
    }: MoveIssueVariables) => {
      if (!projectId) return;

      // Cancel outgoing refetches
      await queryClient.cancelQueries({ queryKey: ["board", projectId] });

      // Snapshot previous board state
      const previousBoard = queryClient.getQueryData<BoardData>(["board", projectId]);

      if (previousBoard) {
        const newColumns = previousBoard.columns.map((colData) => ({
          ...colData,
          issues: [...colData.issues],
        }));

        const sourceCol = newColumns.find((c) => c.column.id === sourceColumnId);
        const targetCol = newColumns.find((c) => c.column.id === targetColumnId);

        if (sourceCol && targetCol) {
          const issueIndex = sourceCol.issues.findIndex((i) => i.id === issueId);
          if (issueIndex !== -1) {
            const [movedIssue] = sourceCol.issues.splice(issueIndex, 1);
            const updatedIssue: Issue = {
              ...movedIssue,
              column_id: targetColumnId,
            };

            targetCol.issues.splice(targetIndex, 0, updatedIssue);

            queryClient.setQueryData<BoardData>(["board", projectId], {
              ...previousBoard,
              columns: newColumns,
            });
          }
        }
      }

      return { previousBoard };
    },

    onError: (_err, _variables, context) => {
      if (context?.previousBoard && projectId) {
        queryClient.setQueryData(["board", projectId], context.previousBoard);
      }
    },

    onSettled: () => {
      if (projectId) {
        queryClient.invalidateQueries({ queryKey: ["board", projectId] });
      }
    },
  });
}

export function useCreateIssue(projectId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (payload: {
      title: string;
      description?: string;
      column_id: string;
      priority?: IssuePriority;
      story_points?: number;
      sprint_id?: string;
      assignee_id?: string;
    }) => {
      if (!projectId) throw new Error("Project ID is required");
      return api.post<Issue>("/issues/", {
        ...payload,
        project_id: projectId,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
    },
  });
}

export function useUpdateIssue(projectId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      issueId,
      ...updates
    }: {
      issueId: string;
      title?: string;
      description?: string;
      priority?: IssuePriority;
      story_points?: number;
      column_id?: string;
      sprint_id?: string;
      assignee_id?: string;
      linked_branch_name?: string;
    }) => {
      return api.patch<Issue>(`/issues/${issueId}`, updates);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
    },
  });
}

export function useDeleteIssue(projectId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (issueId: string) => {
      return api.delete(`/issues/${issueId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["board", projectId] });
    },
  });
}
