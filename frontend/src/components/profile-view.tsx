"use client";

import React, { useState } from "react";
import { KeyRound, X } from "lucide-react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";
import type { PlatformSummary, User } from "@/lib/types";

function ProfileForm({
  user,
  platform,
}: {
  user: User;
  platform: PlatformSummary;
}) {
  const { refreshAuth, notify } = useApp();
  const [firstName, setFirstName] = useState(user.first_name || "");
  const [lastName, setLastName] = useState(user.last_name || "");
  const [companyName, setCompanyName] = useState(user.company_name || "");
  const [phone, setPhone] = useState(user.phone || "");
  const [emailNotifications, setEmailNotifications] = useState(
    Boolean(user.email_notifications_enabled)
  );
  const [requireApproval, setRequireApproval] = useState(
    typeof platform.require_customer_approval === "boolean"
      ? platform.require_customer_approval
      : true
  );
  const [savingProfile, setSavingProfile] = useState(false);

  const [showPasswordBox, setShowPasswordBox] = useState(false);
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword1, setNewPassword1] = useState("");
  const [newPassword2, setNewPassword2] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const payload: Record<string, unknown> = {
        first_name: firstName,
        last_name: lastName,
        company_name: companyName,
        phone,
        email_notifications_enabled: emailNotifications,
      };
      if (user.role === "admin") {
        payload.require_customer_approval = requireApproval;
      }
      await apiRequest("/api/v1/auth/me/", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      await refreshAuth();
      notify("Profile settings saved.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to save profile.", "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPassword(true);
    try {
      await apiRequest("/api/v1/auth/password-change/", {
        method: "POST",
        body: JSON.stringify({
          old_password: oldPassword,
          new_password1: newPassword1,
          new_password2: newPassword2,
        }),
      });
      setOldPassword("");
      setNewPassword1("");
      setNewPassword2("");
      setShowPasswordBox(false);
      notify("Password updated successfully.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Password change failed.", "error");
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="space-y-6 w-full max-w-2xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Profile &amp; Security</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Manage your account information and security preferences.
          </p>
        </div>
        <span className="text-xs font-semibold px-3 py-1.5 rounded-full glass-panel">
          {user.role_display}
        </span>
      </div>

      <form onSubmit={handleProfileSave} className="glass-panel rounded-3xl p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-bold">Account Information</h2>
          <button
            type="button"
            onClick={() => setShowPasswordBox((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-full glass-subtle hover:bg-white/80 dark:hover:bg-white/15 px-4 py-2 text-xs font-semibold cursor-pointer"
          >
            <KeyRound className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            {showPasswordBox ? "Hide Password Form" : "Change Password"}
          </button>
        </div>

        <div className="glass-subtle rounded-2xl p-4 flex items-center justify-between">
          <div>
            <div className="text-sm font-semibold">{user.display_name}</div>
            <div className="text-xs text-slate-500 dark:text-slate-400">{user.email}</div>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">First name *</label>
            <input
              required
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Last name *</label>
            <input
              required
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Company</label>
            <input
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Phone</label>
            <input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>
        </div>

        <label className="flex items-center gap-2.5 text-sm cursor-pointer">
          <input
            type="checkbox"
            checked={emailNotifications}
            onChange={(e) => setEmailNotifications(e.target.checked)}
            className="rounded accent-blue-600"
          />
          Receive email notifications for ticket updates
        </label>

        {user.role === "admin" && (
          <div className="glass-subtle rounded-2xl p-4 space-y-1">
            <label className="flex items-center gap-2.5 text-sm font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={requireApproval}
                onChange={(e) => setRequireApproval(e.target.checked)}
                className="rounded accent-blue-600"
              />
              Require administrator approval for new customer registrations
            </label>
            <p className="text-xs text-slate-500 dark:text-slate-400 pl-6">
              When enabled, new self-registered customers cannot sign in until you approve them.
            </p>
          </div>
        )}

        <div className="pt-1">
          <button
            type="submit"
            disabled={savingProfile}
            className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold px-6 py-2.5 shadow-lg shadow-blue-600/20 cursor-pointer"
          >
            {savingProfile ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </form>

      {showPasswordBox && (
        <form onSubmit={handlePasswordChange} className="glass-panel rounded-3xl p-6 sm:p-8 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold">Change Password</h2>
            <button
              type="button"
              onClick={() => setShowPasswordBox(false)}
              className="p-1.5 rounded-full glass-subtle hover:bg-white/80 dark:hover:bg-white/15 cursor-pointer"
              aria-label="Close change password"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1.5">Current password</label>
            <input
              type="password"
              required
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">New password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword1}
                onChange={(e) => setNewPassword1(e.target.value)}
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Confirm new password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword2}
                onChange={(e) => setNewPassword2(e.target.value)}
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              />
            </div>
          </div>
          <div className="flex items-center gap-3 pt-1">
            <button
              type="submit"
              disabled={savingPassword}
              className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold px-6 py-2.5 cursor-pointer"
            >
              {savingPassword ? "Updating..." : "Update Password"}
            </button>
            <button
              type="button"
              onClick={() => setShowPasswordBox(false)}
              className="rounded-full glass-subtle px-5 py-2.5 text-sm font-medium cursor-pointer"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

export function ProfileView() {
  const { user, platform } = useApp();
  if (!user) return null;
  return <ProfileForm key={user.id} user={user} platform={platform} />;
}
