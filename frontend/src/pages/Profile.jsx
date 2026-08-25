import { useEffect, useState } from "react";
import { apiRequest } from "../lib/apiClient";

const YEARS = ["1st", "2nd", "3rd", "4th"];

export default function Profile() {
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/profiles/me")
      .then(setForm)
      .catch((err) => setError(err.message));
  }, []);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
    setSaved(false);
  }

  async function handleSave(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const updated = await apiRequest("/profiles/me", {
        method: "PUT",
        body: {
          full_name: form.full_name,
          college_name: form.college_name,
          department: form.department,
          current_year: form.current_year,
          graduation_year: Number(form.graduation_year),
          target_role: form.target_role,
        },
      });
      setForm(updated);
      setSaved(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (!form) {
    return <div className="min-h-screen flex items-center justify-center text-slate-500">{error || "Loading profile..."}</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10 flex justify-center">
      <form onSubmit={handleSave} className="w-full max-w-lg bg-white p-8 rounded-xl shadow-sm">
        <h1 className="text-2xl font-semibold mb-6">Your Profile</h1>

        {error && <p className="text-critical text-sm mb-4">{error}</p>}
        {saved && <p className="text-strong text-sm mb-4">Saved!</p>}

        <Field label="Full Name">
          <input value={form.full_name || ""} onChange={(e) => update("full_name", e.target.value)} className="input" />
        </Field>
        <Field label="College Name">
          <input value={form.college_name || ""} onChange={(e) => update("college_name", e.target.value)} className="input" />
        </Field>
        <Field label="Department">
          <input value={form.department || ""} onChange={(e) => update("department", e.target.value)} className="input" />
        </Field>
        <Field label="Current Academic Year">
          <select value={form.current_year || ""} onChange={(e) => update("current_year", e.target.value)} className="input">
            {YEARS.map((y) => <option key={y} value={y}>{y} Year</option>)}
          </select>
        </Field>
        <Field label="Graduation Year">
          <input type="number" value={form.graduation_year || ""} onChange={(e) => update("graduation_year", e.target.value)} className="input" />
        </Field>
        <Field label="Target Role">
          <input value={form.target_role || ""} onChange={(e) => update("target_role", e.target.value)} className="input" />
        </Field>

        <button type="submit" disabled={saving} className="w-full bg-info text-white rounded-lg py-2 font-medium disabled:opacity-50">
          {saving ? "Saving..." : "Save Changes"}
        </button>

        <style>{`.input { width: 100%; border: 1px solid #cbd5e1; border-radius: 0.5rem; padding: 0.5rem 0.75rem; margin-bottom: 1rem; }`}</style>
      </form>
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
