import { Link, useLocation } from "react-router-dom";

const LINKS = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/skill-gap", label: "Skill Gap" },
  { to: "/curriculum", label: "Curriculum" },
  { to: "/roadmap", label: "Roadmap" },
  { to: "/resume", label: "Resume" },
  { to: "/profile", label: "Profile" },
];

export default function NavBar() {
  const location = useLocation();
  return (
    <nav className="bg-white border-b border-slate-200 px-6">
      <div className="max-w-5xl mx-auto flex gap-6 overflow-x-auto">
        {LINKS.map((link) => {
          const active = location.pathname === link.to;
          return (
            <Link
              key={link.to}
              to={link.to}
              className={`py-3 text-sm font-medium whitespace-nowrap border-b-2 ${
                active ? "border-info text-info" : "border-transparent text-slate-500"
              }`}
            >
              {link.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
