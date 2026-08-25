import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../lib/apiClient";

const YEARS = ["1st", "2nd", "3rd", "4th"];
const HORIZON_LABEL = { "1st": "~3-year roadmap", "2nd": "~2-year roadmap", "3rd": "~1-year roadmap", "4th": "Placement-readiness roadmap" };

export default function Onboarding() {
  const [roles, setRoles] = useState([]);
  const [form, setForm] = useState({
    full_name: "", college_name: "", department: "",
    current_year: "", graduation_year: "", target_role: "",
  });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    apiRequest("/roles").then((res) => setRoles(res.roles)).catch(() => {});
  }, []);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await apiRequest("/profiles/me", {
        method: "PUT",
        body: { ...form, graduation_year: Number(form.graduation_year) },
      });
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-12 flex justify-center">
      <form onSubmit={handleSubmit} className="w-full max-w-lg bg-white p-8 rounded-xl shadow-sm">
        <h2 className="text-2xl font-semibold mb-1">Tell us about yourself</h2>
        <p className="text-slate-500 text-sm mb-6">This shapes your personalized roadmap.</p>

        {error && <p className="text-critical text-sm mb-4">{error}</p>}

        <Field label="Full Name">
          <input required value={form.full_name} onChange={(e) => update("full_name", e.target.value)} className="input" />
        </Field>

        <Field label="College Name">
          <input required value={form.college_name} onChange={(e) => update("college_name", e.target.value)} className="input" />
        </Field>

        <Field label="Department">
          <input required value={form.department} onChange={(e) => update("department", e.target.value)} className="input" />
        </Field>

        <Field label="Current Academic Year">
          <select required value={form.current_year} onChange={(e) => update("current_year", e.target.value)} className="input">
            <option value="" disabled>Select year</option>
            {YEARS.map((y) => <option key={y} value={y}>{y} Year</option>)}
          </select>
          {form.current_year && (
            <p className="text-xs text-info mt-1">{HORIZON_LABEL[form.current_year]}</p>
          )}
        </Field>

        <Field label="Graduation Year">
          <input required type="number" value={form.graduation_year} onChange={(e) => update("graduation_year", e.target.value)} className="input" />
        </Field>

        <Field label="Target Domain / Job Role">
          <select required value={form.target_role} onChange={(e) => update("target_role", e.target.value)} className="input">
            <option value="" disabled>Select a target role</option>
            {roles.map((r) => <option key={r.id} value={r.name}>{r.name}</option>)}
            <option value="__custom">Other / Custom Role</option>
          </select>
        </Field>

        {form.target_role === "__custom" && (
          <Field label="Custom Role">
            <input onChange={(e) => update("target_role", e.target.value)} className="input" placeholder="e.g. Generative AI Engineer" />
          </Field>
        )}

        <button type="submit" disabled={saving} className="w-full bg-info text-white rounded-lg py-2 font-medium mt-2 disabled:opacity-50">
          {saving ? "Saving..." : "Continue to Dashboard"}
        </button>
      </form>

      {/* Tailwind input utility, kept local since it's only used on this form */}
      <style>{`.input { width: 100%; border: 1px solid #cbd5e1; border-radius: 0.5rem; padding: 0.5rem 0.75rem; margin-bottom: 1rem; }`}</style>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">{label}</label>
      {children}
    </div>
  );
}
