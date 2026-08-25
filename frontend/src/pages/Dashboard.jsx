import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { apiRequest } from "../lib/apiClient";
import { supabase } from "../lib/supabaseClient";

export default function Dashboard() {
  const [profile, setProfile] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [gap, setGap] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    async function load() {
      try {
        const profileData = await apiRequest("/profiles/me");
        if (!profileData.onboarding_complete) {
          navigate("/onboarding");
          return;
        }
        setProfile(profileData);

        const roadmapId = localStorage.getItem("skillgap_roadmap_id");
        const readinessQuery = roadmapId ? `?roadmap_id=${roadmapId}` : "";

        const [readinessData, gapData] = await Promise.all([
          apiRequest(`/gap-analysis/readiness${readinessQuery}`).catch(() => null),
          apiRequest("/gap-analysis/agents/skill-gap").catch(() => null),
        ]);
        setReadiness(readinessData);
        setGap(gapData);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [navigate]);

  async function handleLogout() {
    await supabase.auth.signOut();
    navigate("/login");
  }

  if (loading) {
    return <div className="min-h-screen flex items-center justify-center text-slate-500">Loading dashboard...</div>;
  }

  if (error) {
    return <div className="min-h-screen flex items-center justify-center text-critical">{error}</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10">
      <div className="max-w-5xl mx-auto">
        <header className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-2xl font-semibold text-slate-900">Welcome back, {profile.full_name}</h1>
            <p className="text-slate-500 text-sm">
              {profile.college_name} · {profile.department} · {profile.current_year} Year
            </p>
          </div>
          <button onClick={handleLogout} className="text-sm text-slate-500 border border-slate-300 rounded-lg px-4 py-2">
            Log Out
          </button>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <SummaryCard label="Target Role" value={profile.target_role} accent="info" />
          <SummaryCard label="Roadmap Horizon" value={`${profile.roadmap_horizon_yrs} year(s)`} accent="info" />
          <SummaryCard
            label="Job Readiness"
            value={readiness ? `${readiness.score}%` : "Generate a roadmap first"}
            accent={readiness ? readinessAccent(readiness.score) : "improve"}
            placeholder={!readiness}
          />
        </div>

        {readiness && (
          <div className="bg-white rounded-xl shadow-sm p-5 mb-8">
            <p className="text-xs text-slate-400 mb-3">{readiness.note}</p>
            <div className="grid grid-cols-3 gap-4">
              <SkillTagGroup label="Strong" skills={readiness.strong_skills} color="text-strong" />
              <SkillTagGroup label="Needs Improvement" skills={readiness.needs_improvement_skills} color="text-improve" />
              <SkillTagGroup label="Missing" skills={readiness.missing_skills} color="text-critical" />
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl shadow-sm p-5">
            <h3 className="font-semibold text-slate-800 mb-1">Skill Gap</h3>
            {gap ? (
              <>
                <p className="text-sm text-slate-500 mb-2">{gap.note}</p>
                <p className="text-sm text-slate-600">
                  <span className="text-critical font-medium">{gap.missing_skills.length}</span> missing ·{" "}
                  <span className="text-improve font-medium">{gap.partial_skills.length}</span> partial ·{" "}
                  <span className="text-strong font-medium">{gap.matched_skills.length}</span> matched
                </p>
              </>
            ) : (
              <p className="text-sm text-slate-500">Complete onboarding to see your skill gap.</p>
            )}
          </div>

          <div className="bg-white rounded-xl shadow-sm p-5">
            <h3 className="font-semibold text-slate-800 mb-1">Curriculum Alignment</h3>
            <p className="text-sm text-slate-500 mb-3">
              Upload your syllabus to see how it stacks up against industry requirements.
            </p>
            <Link to="/curriculum" className="text-sm text-info font-medium">
              Upload Syllabus →
            </Link>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-5">
            <h3 className="font-semibold text-slate-800 mb-1">Your Roadmap</h3>
            <p className="text-sm text-slate-500 mb-3">
              Generate a personalized multi-year roadmap with daily tasks.
            </p>
            <Link to="/roadmap" className="text-sm text-info font-medium">
              View Roadmap →
            </Link>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-5">
            <h3 className="font-semibold text-slate-800 mb-1">Resume Status</h3>
            <p className="text-sm text-slate-500 mb-3">
              Upload your resume for evidence-verified skill proficiency (replaces curriculum-based estimates).
            </p>
            <Link to="/resume" className="text-sm text-info font-medium">
              Upload Resume →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function readinessAccent(score) {
  if (score >= 70) return "strong";
  if (score >= 40) return "improve";
  return "critical";
}

function SummaryCard({ label, value, accent, placeholder }) {
  const accentClass = { info: "text-info", improve: "text-improve", strong: "text-strong", critical: "text-critical" }[accent] || "text-slate-700";
  return (
    <div className="bg-white rounded-xl shadow-sm p-5">
      <p className="text-xs uppercase tracking-wide text-slate-400 mb-1">{label}</p>
      <p className={`text-lg font-semibold ${placeholder ? "text-slate-400 italic" : accentClass}`}>{value}</p>
    </div>
  );
}

function SkillTagGroup({ label, skills, color }) {
  return (
    <div>
      <p className={`text-xs font-medium ${color} mb-1`}>{label} ({skills.length})</p>
      <p className="text-xs text-slate-500 leading-relaxed">{skills.slice(0, 6).join(", ") || "—"}</p>
    </div>
  );
}
