import { useState } from "react";
import { supabase } from "../lib/supabaseClient";

export default function Resume() {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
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

      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/resumes/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json?.error?.message || "Upload failed");
      setResult(json);

      const roadmapId = localStorage.getItem("skillgap_roadmap_id");
      if (roadmapId) {
        try {
          await fetch(`${import.meta.env.VITE_API_BASE_URL}/roadmap/${roadmapId}/update-from-gap`, {
            method: "POST",
            headers: { Authorization: `Bearer ${token}` },
          });
        } catch {
          // Non-fatal: roadmap update is a nice-to-have, resume analysis already succeeded.
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10">
      <div className="max-w-2xl mx-auto bg-white rounded-xl shadow-sm p-8">
        <h1 className="text-2xl font-semibold mb-2">Upload Your Resume</h1>
        <p className="text-slate-500 text-sm mb-6">
          We'll check whether your resume actually backs up the skills you list — not just keyword-match them.
        </p>

        {error && <p className="text-critical text-sm mb-4">{error}</p>}

        <form onSubmit={handleUpload} className="mb-8">
          <input
            type="file"
            accept="application/pdf,.docx"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="block mb-4 text-sm"
          />
          <button
            type="submit"
            disabled={!file || uploading}
            className="bg-info text-white rounded-lg px-5 py-2 font-medium disabled:opacity-50"
          >
            {uploading ? "Uploading & Analyzing..." : "Upload Resume"}
          </button>
        </form>

        {result && (
          <div className="space-y-6">
            <div className="bg-strong/10 border border-strong/30 rounded-lg p-3 text-sm text-slate-700">
              ✅ If you have an active roadmap, we've automatically marked upcoming tasks as skipped for skills you've now demonstrated evidence for.
            </div>

            {result.unsupported_claims.length > 0 && (
              <div className="bg-yellow-50 border border-improve/30 rounded-lg p-4">
                <p className="text-sm font-medium text-improve mb-2">Evidence Gaps Found</p>
                <ul className="text-sm text-slate-700 space-y-1">
                  {result.unsupported_claims.map((msg, i) => (
                    <li key={i}>⚠️ {msg}</li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <h2 className="font-semibold text-slate-800 mb-2">Skills Found ({result.skills.length})</h2>
              <div className="flex flex-wrap gap-2">
                {result.skills.map((s, i) => (
                  <span key={i} className="text-xs bg-slate-100 text-slate-700 rounded-full px-3 py-1">
                    {s.name}
                  </span>
                ))}
              </div>
            </div>

            {result.projects.length > 0 && (
              <div>
                <h2 className="font-semibold text-slate-800 mb-2">Projects</h2>
                {result.projects.map((p, i) => (
                  <div key={i} className="text-sm text-slate-600 mb-2">
                    <span className="font-medium">{p.name}</span>
                    {p.technologies.length > 0 && <span className="text-slate-400"> — {p.technologies.join(", ")}</span>}
                  </div>
                ))}
              </div>
            )}

            {result.certifications.length > 0 && (
              <div>
                <h2 className="font-semibold text-slate-800 mb-2">Certifications</h2>
                {result.certifications.map((c, i) => (
                  <p key={i} className="text-sm text-slate-600">
                    {c.name} {c.provider && <span className="text-slate-400">({c.provider})</span>}
                  </p>
                ))}
              </div>
            )}

            {result.experience.length > 0 && (
              <div>
                <h2 className="font-semibold text-slate-800 mb-2">Experience</h2>
                {result.experience.map((e, i) => (
                  <p key={i} className="text-sm text-slate-600">
                    {e.role} {e.organization && <span className="text-slate-400">at {e.organization}</span>}
                  </p>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
