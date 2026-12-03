import { useState } from "react";
import { KeyRound, Loader2, Save, ServerCog } from "lucide-react";
import AppLayout from "../layouts/AppLayout";
import { useAuth } from "../context/AuthContext";
import { authService } from "../services/authService";
import { extractApiError } from "../services/api";

export default function SettingsPage() {
  const { user, updateUser } = useAuth();
  const [profile, setProfile] = useState({
    full_name: user?.full_name || "",
    organization: user?.organization || "",
    job_title: user?.job_title || "",
    theme_preference: user?.theme_preference || "dark",
    preferred_llm_provider: user?.preferred_llm_provider || "openai",
  });
  const [passwords, setPasswords] = useState({
    current_password: "",
    new_password: "",
    confirm_new_password: "",
  });
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPwd, setSavingPwd] = useState(false);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      const updated = await authService.updateProfile(profile);
      updateUser(updated);
      setStatusMsg("Profile and preferences updated.");
    } catch (err) {
      setErrorMsg(extractApiError(err, "Failed to update profile."));
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setSavingPwd(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      await authService.changePassword(passwords);
      setPasswords({ current_password: "", new_password: "", confirm_new_password: "" });
      setStatusMsg("Password updated successfully.");
    } catch (err) {
      setErrorMsg(extractApiError(err, "Failed to update password."));
    } finally {
      setSavingPwd(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6 max-w-4xl">
        <div>
          <h1 className="text-2xl font-bold text-white">Settings</h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage your profile, AI provider preference, account security, and backend API setup.
          </p>
        </div>

        {statusMsg && (
          <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/40 text-sm text-emerald-300">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/40 text-sm text-rose-300">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSaveProfile} className="glass-card p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Profile & Preferences</h2>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Full Name</label>
              <input
                required
                className="input-field"
                value={profile.full_name}
                onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Email Address</label>
              <input disabled className="input-field opacity-60" value={user?.email || ""} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Organization</label>
              <input
                className="input-field"
                value={profile.organization}
                onChange={(e) => setProfile({ ...profile, organization: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Role / Job Title</label>
              <input
                className="input-field"
                value={profile.job_title}
                onChange={(e) => setProfile({ ...profile, job_title: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Preferred LLM Provider</label>
              <select
                className="input-field"
                value={profile.preferred_llm_provider}
                onChange={(e) =>
                  setProfile({ ...profile, preferred_llm_provider: e.target.value })
                }
              >
                <option value="openai">OpenAI (GPT-4o-mini / GPT-4o)</option>
                <option value="gemini">Google Gemini (Gemini 2.0 Flash)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1.5">Theme Preference</label>
              <select
                className="input-field"
                value={profile.theme_preference}
                onChange={(e) =>
                  setProfile({ ...profile, theme_preference: e.target.value })
                }
              >
                <option value="dark">Dark Navy (Default)</option>
                <option value="midnight">Midnight Blue</option>
                <option value="light">Light Slate</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={savingProfile}
            className="gradient-btn px-5 py-2.5 rounded-xl text-sm inline-flex items-center gap-2"
          >
            {savingProfile ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Preferences
          </button>
        </form>

        <form onSubmit={handleChangePassword} className="glass-card p-6 space-y-4">
          <h2 className="text-base font-semibold text-white">Change Password</h2>
          <div className="grid sm:grid-cols-3 gap-4">
            <input
              type="password"
              required
              placeholder="Current password"
              className="input-field"
              value={passwords.current_password}
              onChange={(e) =>
                setPasswords({ ...passwords, current_password: e.target.value })
              }
            />
            <input
              type="password"
              required
              minLength={8}
              placeholder="New password"
              className="input-field"
              value={passwords.new_password}
              onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
            />
            <input
              type="password"
              required
              minLength={8}
              placeholder="Confirm new password"
              className="input-field"
              value={passwords.confirm_new_password}
              onChange={(e) =>
                setPasswords({ ...passwords, confirm_new_password: e.target.value })
              }
            />
          </div>
          <button
            type="submit"
            disabled={savingPwd}
            className="px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-sm font-semibold inline-flex items-center gap-2"
          >
            {savingPwd ? <Loader2 className="h-4 w-4 animate-spin" /> : <KeyRound className="h-4 w-4" />}
            Update Password
          </button>
        </form>

        <div className="glass-card p-6 space-y-3">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <ServerCog className="h-5 w-5 text-cyan-400" />
            Backend API Key Configuration Guide
          </h2>
          <p className="text-sm text-slate-300">
            For security, LLM and search API keys are configured exclusively on the Django backend via{" "}
            <code className="text-cyan-300">backend/.env</code> and never exposed to the browser:
          </p>
          <pre className="p-4 rounded-xl bg-navy-950 border border-slate-800 text-xs text-slate-300 overflow-x-auto">
{`LLM_PROVIDER=openai          # or gemini (Deploy / OpenAI-compatible endpoints use openai)
OPENAI_API_KEY=sk-...        # your OpenAI or Deploy Service API Key
OPENAI_BASE_URL=             # optional, e.g. https://portal.deploy.com/v1
OPENAI_MODEL=gpt-4o-mini     # or your Deploy catalog model ID
GOOGLE_API_KEY=AIza...       # required when LLM_PROVIDER=gemini
TAVILY_API_KEY=tvly-...      # required for Research Agent live web search`}
          </pre>
        </div>
      </div>
    </AppLayout>
  );
}
