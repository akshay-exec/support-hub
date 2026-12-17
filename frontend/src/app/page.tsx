"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useApp } from "@/components/providers";

export default function RootPage() {
  const router = useRouter();
  const { user, loading, platform } = useApp();

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace("/login");
    } else if (user.role === "admin") {
      router.replace("/admin");
    } else {
      router.replace("/portal");
    }
  }, [loading, user, router]);

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <div className="glass-panel rounded-3xl px-8 py-6 flex flex-col items-center gap-3 text-sm font-medium">
        <div className="flex items-center gap-3">
          <div className="w-5 h-5 rounded-full border-2 border-blue-600 border-t-transparent animate-spin" />
          <span>Opening {platform.platform_name}...</span>
        </div>
        <Link
          href="/login"
          className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
        >
          Go to Sign In
        </Link>
      </div>
    </div>
  );
}
