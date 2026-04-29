"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/lib/stores/auth-store";
import { roleHomePath } from "@/lib/constants/navigation";

export default function Home() {
  const router = useRouter();
  const { isAuthenticated, role, isLoading } = useAuthStore();

  useEffect(() => {
    if (isLoading) return;

    if (isAuthenticated && role) {
      router.replace(roleHomePath(role));
    } else {
      router.replace("/login");
    }
  }, [isAuthenticated, role, isLoading, router]);

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
    </div>
  );
}
