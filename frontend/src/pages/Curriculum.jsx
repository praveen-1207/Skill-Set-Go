import { useState } from "react";
import { apiRequest } from "../lib/apiClient";
import { supabase } from "../lib/supabaseClient";

export default function Curriculum() {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [gap, setGap] = useState(null);
  const [error, setError] = useState("");

  async function handleUpload(e) {
    e.preventDefault();
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      const { data } = await supabase.auth.getSession();
      const token = data?.session?.access_token;
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/curriculum/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json?.error?.message || "Upload failed");
      setUploadResult(json);
      localStorage.setItem("skillgap_curriculum_id", json.curriculum_id);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleCompare() {
    if (!uploadResult) return;
    setError("");
    try {
      const profile = await apiRequest("/profiles/me");
      const res = await apiRequest(
        `/curriculum/${uploadResult.curriculum_id}/gap?target_role=${encodeURIComponent(profile.target_role)}`
      );
      setGap(res);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10">
      <div className="max-w-2xl mx-auto bg-white rounded-xl shadow-sm p-8">
        <h1 className="text-2xl font-semibold mb-2">Upload Your Syllabus</h1>
        <p className="text-slate-500 text-sm mb-6">
          Upload a PDF syllabus so we can see how well your curriculum covers what industry expects.
        </p>

        {error && <p className="text-critical text-sm mb-4">{error}</p>}

        <form onSubmit={handleUpload} className="mb-8">
          <input
            type="file"
            accept="application/pdf"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="block mb-4 text-sm"
          />
          <button
            type="submit"
            disabled={!file || uploading}
            className="bg-info text-white rounded-lg px-5 py-2 font-medium disabled:opacity-50"
          >
            {uploading ? "Uploading & Parsing..." : "Upload Syllabus"}
          </button>
        </form>

        {uploadResult && (
          <div className="mb-8">
            <h2 className="font-semibold text-slate-800 mb-2">Subjects Found</h2>
            <ul className="space-y-2 mb-4">
              {uploadResult.subjects.map((s, i) => (
                <li key={i} className="text-sm text-slate-600">
                  <span className="font-medium">{s.subject_name}</span>
                  {s.skills.length > 0 && (
                    <span className="text-slate-400"> → {s.skills.map((sk) => sk.skill_name).join(", ")}</span>
                  )}
                </li>
              ))}
            </ul>
            <button onClick={handleCompare} className="bg-strong text-white rounded-lg px-5 py-2 font-medium">
              Compare with Industry Requirements
            </button>
          </div>
        )}

        {gap && (
          <div className="border-t pt-6">
            <h2 className="font-semibold text-slate-800 mb-2">
              Curriculum Alignment: <span className="text-info">{gap.alignment_percent}%</span> for {gap.job_role}
            </h2>
            <SkillList label="Covered" skills={gap.covered_skills} color="text-strong" />
            <SkillList label="Missing" skills={gap.missing_skills} color="text-critical" />
          </div>
        )}
      </div>
    </div>
  );
}

function SkillList({ label, skills, color }) {
  if (!skills.length) return null;
  return (
    <div className="mb-3">
      <p className={`text-sm font-medium ${color}`}>{label}</p>
      <p className="text-sm text-slate-600">{skills.join(", ")}</p>
    </div>
  );
}
