import { useState, useEffect } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useNavigate,
} from "react-router-dom";
import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { AuthProvider } from "@/context/AuthContext";
import { useAuth } from "@/hooks/useAuth";
import { Project, Workspace } from "@/types";
import { api } from "@/lib/api";
import { Sidebar } from "@/components/common/Sidebar";
import { SettingsModal } from "@/components/settings/SettingsModal";
import { BoardView } from "@/routes/BoardView";
import { SprintsView } from "@/routes/SprintsView";
import { FeaturesView } from "@/routes/FeaturesView";
import { InsightsView } from "@/routes/InsightsView";
import { CommitsView } from "@/routes/CommitsView";
import { LoginView } from "@/routes/LoginView";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function AppLayout() {
  const { token, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [currentProject, setCurrentProject] = useState<Project | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  // Fetch workspaces
  const { data: workspaces = [] } = useQuery({
    queryKey: ["workspaces"],
    queryFn: async () => {
      const res = await api.get<{ data: Workspace[] }>("/workspaces/");
      return res.data || [];
    },
    enabled: Boolean(token),
  });

  const currentWorkspace = workspaces[0] || null;

  // Fetch projects for current workspace
  const { data: projects = [], isLoading: projectsLoading } = useQuery({
    queryKey: ["projects", currentWorkspace?.id],
    queryFn: async () => {
      if (!currentWorkspace) return [];
      const res = await api.get<{ data: Project[] }>(
        `/projects/?workspace_id=${currentWorkspace.id}`
      );
      return res.data || [];
    },
    enabled: Boolean(currentWorkspace?.id),
  });

  // Seed default workspace and project if completely empty
  useEffect(() => {
    async function seedDefaults() {
      if (token && !authLoading && workspaces.length === 0) {
        try {
          const uniqueSlug = `eng-${Math.random().toString(36).substring(2, 8)}`;
          const ws = await api.post<Workspace>("/workspaces/", {
            name: "Main Engineering",
            slug: uniqueSlug,
            description: "Core Engineering Workspace",
          });
          const proj = await api.post<Project>("/projects/", {
            workspace_id: ws.id,
            name: "GitSprint Core",
            key: "SPRINT",
            description: "GitSprint Platform Development",
            github_repo_full_name: "best2135/GitSprint",
          });
          queryClient.invalidateQueries({ queryKey: ["workspaces"] });
          queryClient.invalidateQueries({ queryKey: ["projects"] });
          setCurrentProject(proj);
          navigate(`/projects/${proj.id}/board`);
        } catch {
          // Graceful fallback if backend offline
        }
      }
    }
    seedDefaults();
  }, [token, authLoading, workspaces.length, navigate]);

  useEffect(() => {
    if (projects.length > 0 && !currentProject) {
      setCurrentProject(projects[0]);
    }
  }, [projects, currentProject]);

  if (authLoading || (token && projectsLoading && projects.length === 0 && workspaces.length > 0)) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
          <span className="text-xs text-slate-400">Loading GitSprint...</span>
        </div>
      </div>
    );
  }

  if (!token) {
    return <LoginView />;
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 font-sans">
      <Sidebar
        workspaces={workspaces}
        currentWorkspace={currentWorkspace}
        projects={projects}
        currentProject={currentProject}
        onSelectProject={(p) => {
          setCurrentProject(p);
          navigate(`/projects/${p.id}/board`);
        }}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      <div className="flex flex-1 flex-col overflow-hidden">
        <Routes>
          <Route
            path="/projects/:projectId/board"
            element={<BoardView currentProjectId={currentProject?.id} />}
          />
          <Route
            path="/projects/:projectId/sprints"
            element={<SprintsView currentProjectId={currentProject?.id} />}
          />
          <Route
            path="/projects/:projectId/features"
            element={<FeaturesView currentProjectId={currentProject?.id} />}
          />
          <Route
            path="/projects/:projectId/insights"
            element={<InsightsView currentProjectId={currentProject?.id} />}
          />
          <Route
            path="/projects/:projectId/commits"
            element={<CommitsView currentProjectId={currentProject?.id} />}
          />
          <Route
            path="*"
            element={
              currentProject ? (
                <Navigate to={`/projects/${currentProject.id}/board`} replace />
              ) : (
                <div className="flex h-full items-center justify-center text-xs text-slate-500">
                  Select or create a project from the sidebar
                </div>
              )
            }
          />
        </Routes>
      </div>

      <SettingsModal
        open={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        project={currentProject}
        workspace={currentWorkspace}
      />
    </div>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <Router>
          <AppLayout />
        </Router>
      </AuthProvider>
    </QueryClientProvider>
  );
}
