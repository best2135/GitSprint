export type IssuePriority =
  | "none"
  | "low"
  | "medium"
  | "high"
  | "urgent"
  | "NONE"
  | "LOW"
  | "MEDIUM"
  | "HIGH"
  | "URGENT";

export interface User {
  id: string;
  email: string;
  full_name?: string;
  is_active: boolean;
  is_superuser: boolean;
  github_username?: string;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  description?: string;
  owner_id: string;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  key: string;
  description?: string;
  workspace_id: string;
  github_repo_full_name?: string;
  created_at: string;
}

export interface WorkflowColumn {
  id: string;
  name: string;
  color?: string;
  position: number;
  wip_limit?: number;
  is_done_column: boolean;
  project_id: string;
}

export interface IssueSubtask {
  id: string;
  issue_id: string;
  title: string;
  is_completed: boolean;
  position: number;
}

export interface IssueComment {
  id: string;
  issue_id: string;
  user_id: string;
  content: string;
  created_at: string;
}

export interface Issue {
  id: string;
  identifier: string;
  title: string;
  description?: string;
  priority: IssuePriority;
  story_points?: number;
  position: number;
  project_id: string;
  column_id: string;
  sprint_id?: string;
  epic_id?: string;
  assignee_id?: string;
  reporter_id: string;
  github_issue_number?: number;
  linked_branch_name?: string;
  created_at: string;
  updated_at: string;
  subtasks?: IssueSubtask[];
}

export interface Sprint {
  id: string;
  project_id: string;
  name: string;
  goal?: string;
  start_date?: string;
  end_date?: string;
  is_active: boolean;
  is_completed: boolean;
  created_at: string;
}

export interface SprintSnapshot {
  id: string;
  sprint_id: string;
  snapshot_date: string;
  total_points: number;
  remaining_points: number;
  completed_points: number;
}

export interface BoardColumnData {
  column: WorkflowColumn;
  issues: Issue[];
}

export interface BoardData {
  project: Project;
  columns: BoardColumnData[];
}

export interface GitCommit {
  id: string;
  sha: string;
  message: string;
  author_name: string;
  author_email: string;
  author_avatar_url?: string;
  committed_at: string;
  additions: number;
  deletions: number;
  total_changes: number;
  files_changed_count: number;
  conventional_type?: string;
  conventional_scope?: string;
  html_url: string;
  project_id: string;
  feature_id?: string;
  created_at: string;
}

export interface FeatureContributor {
  name: string;
  email: string;
  avatar_url?: string;
}

export interface ProjectFeature {
  id: string;
  title: string;
  category: string;
  scope?: string;
  description?: string;
  status: string;
  first_commit_at: string;
  last_commit_at: string;
  total_commits: number;
  total_additions: number;
  total_deletions: number;
  contributors_json: string;
  project_id: string;
  created_at: string;
  updated_at: string;
  commits?: GitCommit[];
}

export interface CommitVelocityPoint {
  date: string;
  commits: number;
  additions: number;
  deletions: number;
}

export interface CodeHotspot {
  filename: string;
  changes_count: number;
  additions: number;
  deletions: number;
}

export interface ContributorStat {
  name: string;
  email: string;
  avatar_url?: string;
  commits_count: number;
  additions: number;
  deletions: number;
  first_seen: string;
  last_seen: string;
}

export interface RepoInsightsSummary {
  total_commits: number;
  total_features: number;
  total_additions: number;
  total_deletions: number;
  active_contributors_count: number;
  velocity: CommitVelocityPoint[];
  hotspots: CodeHotspot[];
  contributors: ContributorStat[];
}
