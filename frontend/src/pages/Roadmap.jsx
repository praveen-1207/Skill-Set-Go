import { useEffect, useState } from "react";
import { apiRequest } from "../lib/apiClient";

const PRIORITY_COLOR = { critical: "text-critical", high: "text-improve", medium: "text-info", low: "text-slate-400" };

export default function Roadmap() {
  const [roadmap, setRoadmap] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [progress, setProgress] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const saved = localStorage.getItem("skillgap_roadmap_id");
    if (saved) loadExisting(saved);
  }, []);

  async function loadExisting(roadmapId) {
    try {
      const taskList = await apiRequest(`/roadmap/${roadmapId}/first-30-days`);
      const progressData = await apiRequest(`/roadmap/${roadmapId}/progress`);
      setRoadmap({ roadmap_id: roadmapId });
      setTasks(taskList);
      setProgress(progressData);
    } catch {
      localStorage.removeItem("skillgap_roadmap_id");
    }
  }

  async function handleGenerate() {
    setError("");
    setGenerating(true);
    try {
      const curriculumId = localStorage.getItem("skillgap_curriculum_id") || undefined;
      const res = await apiRequest("/roadmap/generate", {
        method: "POST",
        body: curriculumId ? { curriculum_id: curriculumId } : {},
      });
      localStorage.setItem("skillgap_roadmap_id", res.roadmap_id);
      setRoadmap(res);
      setTasks(res.first_30_days);
      const progressData = await apiRequest(`/roadmap/${res.roadmap_id}/progress`);
      setProgress(progressData);
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleStatusChange(taskId, status) {
    try {
      await apiRequest(`/roadmap/tasks/${taskId}`, { method: "PATCH", body: { status } });
      setTasks((prev) => prev.map((t) => (t.id === taskId ? { ...t, status } : t)));
      if (roadmap?.roadmap_id) {
        const progressData = await apiRequest(`/roadmap/${roadmap.roadmap_id}/progress`);
        setProgress(progressData);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10">
      <div className="max-w-3xl mx-auto">
        <div className="flex justify-between items-center mb-6">
          <h1 className="text-2xl font-semibold text-slate-900">Your 30-Day Roadmap</h1>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="bg-info text-white rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50"
          >
            {generating ? "Generating..." : roadmap ? "Regenerate" : "Generate Roadmap"}
          </button>
        </div>

        {error && <p className="text-critical text-sm mb-4">{error}</p>}

        {progress && (
          <div className="bg-white rounded-xl shadow-sm p-5 mb-6 flex gap-8">
            <Stat label="Completion" value={`${progress.completion_percent}%`} />
            <Stat label="Completed" value={`${progress.completed_tasks}/${progress.total_tasks}`} />
            {progress.days_behind > 0 && (
              <Stat label="Days Behind" value={progress.days_behind} accent="text-critical" />
            )}
          </div>
        )}

        {progress?.nudge_message && (
          <div className="bg-yellow-50 border border-improve/30 rounded-lg p-4 mb-6 text-sm text-slate-700">
            ⏰ {progress.nudge_message}
          </div>
        )}

        {!roadmap && !generating && (
          <p className="text-slate-500 text-sm">
            No roadmap yet. Upload your syllabus first (optional, improves accuracy), then generate your roadmap.
          </p>
        )}

        <div className="space-y-3">
          {tasks.map((task) => (
            <div key={task.id} className="bg-white rounded-lg shadow-sm p-4 flex justify-between items-start gap-4">
              <div>
                <p className="text-xs text-slate-400 mb-1">
                  Day {task.day_number} · Week {task.week_number} ·{" "}
                  <span className={PRIORITY_COLOR[task.priority] || "text-slate-500"}>{task.priority}</span>
                </p>
                <p className="font-medium text-slate-800">{task.topic}</p>
                {task.description && <p className="text-sm text-slate-500 mt-1">{task.description}</p>}
                {task.project_task && (
                  <p className="text-sm text-strong mt-1">📌 {task.project_task}</p>
                )}
              </div>
              <select
                value={task.status}
                onChange={(e) => handleStatusChange(task.id, e.target.value)}
                className="text-sm border border-slate-300 rounded-lg px-2 py-1 shrink-0"
              >
                <option value="pending">Pending</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
                <option value="skipped">Skipped</option>
              </select>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, accent }) {
  return (
    <div>
      <p className="text-xs uppercase tracking-wide text-slate-400">{label}</p>
      <p className={`text-lg font-semibold ${accent || "text-slate-800"}`}>{value}</p>
    </div>
  );
}
