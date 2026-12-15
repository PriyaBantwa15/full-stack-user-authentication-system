"use client";

import { Calendar, CheckCircle2, Clock, Mail, Shield, User as UserIcon } from "lucide-react";

import { AuthGuard } from "@/components/AuthGuard";
import { useAuthStore } from "@/store/auth-store";

export default function ProfilePage() {
  const user = useAuthStore((state) => state.user);

  const formattedCreatedAt = user?.created_at
    ? new Date(user.created_at).toLocaleString(undefined, {
        dateStyle: "long",
        timeStyle: "short",
      })
    : "—";

  return (
    <AuthGuard>
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="flex items-center gap-4 border-b border-slate-100 pb-6">
            <div className="flex h-14 w-14 items-center justify-center rounded-full bg-indigo-100 text-indigo-700">
              <UserIcon className="h-7 w-7" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">
                {user?.name}
              </h1>
              <p className="text-sm text-slate-600">{user?.email}</p>
            </div>
          </div>

          <dl className="mt-6 grid gap-5 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
              <dt className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-500">
                <UserIcon className="h-3.5 w-3.5" />
                <span>Full Name</span>
              </dt>
              <dd className="mt-1.5 text-sm font-semibold text-slate-900">{user?.name}</dd>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
              <dt className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-500">
                <Mail className="h-3.5 w-3.5" />
                <span>Email Address</span>
              </dt>
              <dd className="mt-1.5 text-sm font-semibold text-slate-900">{user?.email}</dd>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
              <dt className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-500">
                <Calendar className="h-3.5 w-3.5" />
                <span>Account Created</span>
              </dt>
              <dd className="mt-1.5 text-sm font-semibold text-slate-900">
                {formattedCreatedAt}
              </dd>
            </div>

            <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-4">
              <dt className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-500">
                <Shield className="h-3.5 w-3.5" />
                <span>Role &amp; Verification</span>
              </dt>
              <dd className="mt-1.5 flex flex-wrap items-center gap-2 text-sm font-semibold">
                <span className="rounded-md bg-indigo-100 px-2 py-0.5 text-xs text-indigo-800">
                  {user?.role}
                </span>
                {user?.is_verified ? (
                  <span className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-xs text-emerald-800">
                    <CheckCircle2 className="h-3 w-3" />
                    Verified
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-xs text-amber-800">
                    <Clock className="h-3 w-3" />
                    Unverified
                  </span>
                )}
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </AuthGuard>
  );
}
