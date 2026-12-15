"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  MailCheck,
  Shield,
  User as UserIcon,
  Users,
} from "lucide-react";

import { AuthGuard } from "@/components/AuthGuard";
import { ApiError } from "@/lib/api-client";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/store/auth-store";

export default function DashboardPage() {
  const user = useAuthStore((state) => state.user);
  const setUser = useAuthStore((state) => state.setUser);
  const [resendMsg, setResendMsg] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);
  const [resending, setResending] = useState(false);

  const [workspaceStatus, setWorkspaceStatus] = useState<string | null>(null);
  const [workspaceError, setWorkspaceError] = useState<string | null>(null);
  const [checkingWorkspace, setCheckingWorkspace] = useState(false);

  useEffect(() => {
    if (!user || user.is_verified) {
      return;
    }
    let cancelled = false;
    authService
      .getMe()
      .then((freshUser) => {
        if (!cancelled && freshUser.is_verified) {
          setUser(freshUser);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [user, setUser]);

  const handleResendVerification = async () => {
    setResending(true);
    setResendMsg(null);
    setResendError(null);
    try {
      const res = await authService.resendVerification();
      setResendMsg(res.message);
    } catch (err) {
      if (err instanceof ApiError && err.code === "ALREADY_VERIFIED") {
        const freshUser = await authService.getMe();
        setUser(freshUser);
      } else {
        setResendError(
          err instanceof ApiError ? err.message : "Failed to send verification link."
        );
      }
    } finally {
      setResending(false);
    }
  };

  const handleCheckVerifiedWorkspace = async () => {
    setCheckingWorkspace(true);
    setWorkspaceStatus(null);
    setWorkspaceError(null);
    try {
      const res = await authService.getVerifiedWorkspace();
      setWorkspaceStatus(res.message);
    } catch (err) {
      setWorkspaceError(
        err instanceof ApiError ? err.message : "Could not access verified workspace."
      );
    } finally {
      setCheckingWorkspace(false);
    }
  };

  return (
    <AuthGuard>
      <div className="space-y-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                Welcome back, {user?.name}
              </h1>
              <p className="mt-1 text-sm text-slate-600">
                Your session is secured via httpOnly cookies and automatic token rotation.
              </p>
            </div>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                user?.role === "admin"
                  ? "bg-purple-50 text-purple-700"
                  : "bg-indigo-50 text-indigo-700"
              }`}
            >
              <Shield className="h-3.5 w-3.5" />
              Role: {user?.role}
            </span>
          </div>
        </div>

        {user && !user.is_verified && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                <div>
                  <h2 className="text-sm font-semibold text-amber-900">
                    Email verification pending (limited access)
                  </h2>
                  <p className="mt-0.5 text-sm text-amber-800">
                    Unverified accounts cannot access verified-only workspace resources. Check the
                    backend logs for your verification link or request a new one.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleResendVerification}
                disabled={resending}
                className="inline-flex shrink-0 cursor-pointer items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-amber-700 disabled:opacity-60"
              >
                {resending && <Loader2 className="h-4 w-4 animate-spin" />}
                <span>{resending ? "Sending..." : "Resend verification"}</span>
              </button>
            </div>
            {resendMsg && <p className="mt-2 pl-8 text-xs font-medium text-emerald-700">{resendMsg}</p>}
            {resendError && <p className="mt-2 pl-8 text-xs font-medium text-rose-700">{resendError}</p>}
          </div>
        )}

        <div className="grid gap-6 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <UserIcon className="h-5 w-5" />
            </div>
            <h2 className="text-base font-semibold text-slate-900">Your Profile</h2>
            <p className="mt-1 text-sm text-slate-600">
              Inspect your account details, email verification state, and account creation date.
            </p>
            <Link
              href="/profile"
              className="mt-4 inline-flex items-center text-sm font-medium text-indigo-600 hover:text-indigo-700"
            >
              View profile &rarr;
            </Link>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <MailCheck className="h-5 w-5" />
            </div>
            <h2 className="text-base font-semibold text-slate-900">Verified Workspace Check</h2>
            <p className="mt-1 text-sm text-slate-600">
              Test access to the backend endpoint gated behind email verification.
            </p>
            <button
              type="button"
              onClick={handleCheckVerifiedWorkspace}
              disabled={checkingWorkspace}
              className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3.5 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-60"
            >
              {checkingWorkspace && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              <span>Check access</span>
            </button>
            {workspaceStatus && (
              <div className="mt-3 flex items-center gap-2 text-xs font-medium text-emerald-700">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>{workspaceStatus}</span>
              </div>
            )}
            {workspaceError && (
              <p className="mt-3 text-xs font-medium text-rose-600">{workspaceError}</p>
            )}
          </div>
        </div>

        {user?.role === "admin" && (
          <div className="rounded-xl border border-purple-200 bg-purple-50/50 p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <Users className="h-5 w-5 text-purple-700" />
                <div>
                  <h2 className="text-base font-semibold text-slate-900">Administrator Console</h2>
                  <p className="text-sm text-slate-600">
                    View all registered users and verification statuses.
                  </p>
                </div>
              </div>
              <Link
                href="/admin/users"
                className="rounded-lg bg-purple-700 px-4 py-2 text-sm font-medium text-white transition hover:bg-purple-800"
              >
                Open User Directory
              </Link>
            </div>
          </div>
        )}
      </div>
    </AuthGuard>
  );
}
