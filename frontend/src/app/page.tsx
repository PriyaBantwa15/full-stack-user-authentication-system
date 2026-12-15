"use client";

import Link from "next/link";
import { ArrowRight, KeyRound, LockKeyhole, ShieldCheck, Users } from "lucide-react";

import { useAuthStore } from "@/store/auth-store";

export default function HomePage() {
  const { isAuthenticated, user } = useAuthStore();

  return (
    <div className="space-y-12 py-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-12">
        <div className="max-w-2xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>JWT + Rotating Refresh Tokens + httpOnly Cookies</span>
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
            Full-Stack User Authentication System
          </h1>
          <p className="text-base leading-relaxed text-slate-600">
            Production-structured authentication built with Next.js App Router, Zustand, FastAPI
            Clean Architecture, Argon2 password hashing, and PostgreSQL-backed session revocation.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            {isAuthenticated ? (
              <>
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-700"
                >
                  <span>Go to Dashboard</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/profile"
                  className="inline-flex items-center rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
                >
                  Signed in as {user?.name}
                </Link>
              </>
            ) : (
              <>
                <Link
                  href="/register"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-700"
                >
                  <span>Create Account</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
                >
                  Sign In
                </Link>
              </>
            )}
          </div>
        </div>
      </section>

      <section className="grid gap-6 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <LockKeyhole className="h-5 w-5" />
          </div>
          <h2 className="text-base font-semibold text-slate-900">httpOnly Session Cookies</h2>
          <p className="mt-1.5 text-sm text-slate-600">
            Access and refresh tokens live in httpOnly cookies, keeping credentials out of
            localStorage and client-side scripts.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
            <KeyRound className="h-5 w-5" />
          </div>
          <h2 className="text-base font-semibold text-slate-900">Token Rotation & Revocation</h2>
          <p className="mt-1.5 text-sm text-slate-600">
            Refresh tokens are hashed and tracked in PostgreSQL, supporting instant logout
            invalidation and reuse detection.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
            <Users className="h-5 w-5" />
          </div>
          <h2 className="text-base font-semibold text-slate-900">RBAC & Brute-Force Guard</h2>
          <p className="mt-1.5 text-sm text-slate-600">
            Includes role-based user directory access, login sliding-window rate limiting, email
            verification, and password reset.
          </p>
        </div>
      </section>
    </div>
  );
}
