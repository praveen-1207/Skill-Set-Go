import { Link } from "react-router-dom";

export default function Landing() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-6 text-center">
      <h1 className="text-4xl font-bold text-slate-900 mb-4">
        Your Career Journey, Made Personal
      </h1>
      <p className="text-slate-600 max-w-xl mb-8">
        Compare what you know, what your college teaches, and what industry
        expects — then follow a roadmap built just for you.
      </p>
      <div className="flex gap-4">
        <Link to="/register" className="px-6 py-3 rounded-lg bg-info text-white font-medium">
          Get Started
        </Link>
        <Link to="/login" className="px-6 py-3 rounded-lg border border-slate-300 text-slate-700 font-medium">
          Log In
        </Link>
      </div>
    </div>
  );
}
