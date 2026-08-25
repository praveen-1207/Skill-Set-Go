import { useEffect, useState } from "react";
import { apiRequest } from "../lib/apiClient";

const STATUS_LABEL = { matched: "Strong", partial: "Moderate", missing: "Missing" };
const STATUS_COLOR = { matched: "text-strong", partial: "text-improve", missing: "text-critical" };
const PRIORITY_COLOR = { critical: "bg-critical/10 text-critical", high: "bg-improve/10 text-improve", medium: "bg-info/10 text-info", low: "bg-slate-100 text-slate-500" };

export default function SkillGap() {
  const [gap, setGap] = useState(null);
  const [courses, setCourses] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const gapData = await apiRequest("/gap-analysis/agents/skill-gap");
        setGap(gapData);
        if (gapData.missing_skills.length > 0) {
          const courseData = await apiRequest(`/courses/recommendations?skills=${encodeURIComponent(gapData.missing_skills.join(","))}`);
          setCourses(courseData);
        }
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) return <div className="min-h-screen flex items-center justify-center text-slate-500">Loading skill gap...</div>;
  if (error) return <div className="min-h-screen flex items-center justify-center text-critical">{error}</div>;

  return (
    <div className="min-h-screen bg-slate-50 px-6 py-10">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-2xl font-semibold text-slate-900 mb-1">Skill Gap Analysis</h1>
        <p className="text-slate-500 text-sm mb-6">{gap.note}</p>

        <div className="space-y-3">
          {gap.items.map((item) => (
            <div key={item.name} className="bg-white rounded-lg shadow-sm p-4">
              <div className="flex justify-between items-center mb-2">
                <div>
                  <span className="font-medium text-slate-800">{item.name}</span>
                  <span className={`ml-2 text-xs font-medium ${STATUS_COLOR[item.status]}`}>{STATUS_LABEL[item.status]}</span>
                </div>
                <span className={`text-xs font-medium px-2 py-1 rounded-full ${PRIORITY_COLOR[item.priority]}`}>
                  {item.priority}
                </span>
              </div>
              <div className="text-xs text-slate-400 mb-2">
                Industry importance: {Math.round(item.industry_importance * 100)}% · Gap score: {item.gap_score}
              </div>
              {courses[item.name] && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {courses[item.name].map((c, i) => (
                    <a
                      key={i}
                      href={c.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-info underline"
                    >
                      {c.title} ({c.provider})
                    </a>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
