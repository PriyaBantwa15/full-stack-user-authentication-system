"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/store/auth-store";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const attemptedTokenRef = useRef<string | null>(null);

  const [status, setStatus] = useState<"loading" | "success" | "error">("loading");
  const [message, setMessage] = useState<string>("Verifying your email address...");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Verification token is missing from the link.");
      return;
    }

    if (attemptedTokenRef.current === token) {
      return;
    }
    attemptedTokenRef.current = token;

    (async () => {
      try {
        const updatedUser = await authService.verifyEmail(token);
        const { isAuthenticated: authed, setUser } = useAuthStore.getState();
        if (authed) {
          setUser(updatedUser);
        }
        setStatus("success");
        setMessage("Your email address has been verified! Full access is now unlocked.");
      } catch (err) {
        setStatus("error");
        setMessage(
          err instanceof ApiError
            ? err.message
            : "Verification failed. The link may have expired."
        );
      }
    })();
  }, [token]);

  return (
    <div className="mx-auto mt-12 max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
      {status === "loading" && (
        <div className="space-y-3">
          <Loader2 className="mx-auto h-8 w-8 animate-spin text-indigo-600" />
          <h1 className="text-xl font-semibold text-slate-900">Verifying email</h1>
          <p className="text-sm text-slate-600">{message}</p>
        </div>
      )}

      {status === "success" && (
        <div className="space-y-4">
          <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
          <h1 className="text-xl font-semibold text-slate-900">Email Verified</h1>
          <p className="text-sm text-slate-600">{message}</p>
          <Link
            href={isAuthenticated ? "/dashboard" : "/login"}
            className="inline-flex items-center justify-center rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-700"
          >
            {isAuthenticated ? "Go to Dashboard" : "Sign in"}
          </Link>
        </div>
      )}

      {status === "error" && (
        <div className="space-y-4">
          <AlertCircle className="mx-auto h-10 w-10 text-rose-600" />
          <h1 className="text-xl font-semibold text-slate-900">Verification Failed</h1>
          <p className="text-sm text-slate-600">{message}</p>
          <Link
            href="/dashboard"
            className="inline-flex items-center justify-center rounded-lg border border-slate-200 px-5 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            Return to Dashboard
          </Link>
        </div>
      )}
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-[50vh] items-center justify-center text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      }
    >
      <VerifyEmailContent />
    </Suspense>
  );
}
