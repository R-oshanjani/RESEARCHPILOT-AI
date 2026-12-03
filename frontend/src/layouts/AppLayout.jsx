import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  FlaskConical,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import Logo from "../components/Logo";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/workspace", label: "Research Workspace", icon: FlaskConical },
  { to: "/history", label: "Research History", icon: History },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function AppLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const renderLinks = (onClick) =>
    NAV_ITEMS.map(({ to, label, icon: Icon }) => (
      <NavLink
        key={to}
        to={to}
        onClick={onClick}
        className={({ isActive }) =>
          `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${
            isActive
              ? "bg-gradient-to-r from-blue-600/25 to-indigo-600/20 text-white border border-blue-500/40 shadow-sm"
              : "text-slate-400 hover:text-white hover:bg-slate-800/50"
          }`
        }
      >
        <Icon className="h-4 w-4" />
        {label}
      </NavLink>
    ));

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 border-r border-slate-800/80 bg-navy-900/60 backdrop-blur-xl p-5 justify-between fixed inset-y-0 left-0 z-30">
        <div className="space-y-8">
          <Link to="/dashboard" className="block px-1">
            <Logo />
          </Link>
          <nav className="space-y-1.5">{renderLinks()}</nav>
        </div>

        <div className="space-y-3 pt-4 border-t border-slate-800/80">
          <div className="px-3 py-2 rounded-xl bg-navy-950/70 border border-slate-800">
            <p className="text-xs font-semibold text-white truncate">
              {user?.full_name || "Researcher"}
            </p>
            <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 px-4 py-2 rounded-xl text-sm text-rose-300 hover:bg-rose-500/10 border border-transparent hover:border-rose-500/30 transition"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Header + Drawer */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-navy-900/90 backdrop-blur-md border-b border-slate-800">
          <Link to="/dashboard">
            <Logo />
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="p-2 rounded-lg bg-slate-800/70 text-slate-200"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {mobileOpen && (
          <div className="lg:hidden fixed inset-0 top-14 z-40 bg-navy-950/95 p-4 flex flex-col justify-between">
            <nav className="space-y-2">{renderLinks(() => setMobileOpen(false))}</nav>
            <button
              type="button"
              onClick={handleLogout}
              className="flex items-center gap-2 px-4 py-3 rounded-xl text-rose-300 bg-rose-500/10 border border-rose-500/30"
            >
              <LogOut className="h-4 w-4" />
              Sign Out
            </button>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
