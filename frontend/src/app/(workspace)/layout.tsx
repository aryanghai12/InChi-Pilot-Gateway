"use client";

import React, { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import styles from "./workspace.module.css";
import { apiFetch } from "@/lib/api/client";
import { CurrentUser } from "@/lib/api/types";
import { AppHeader } from "@/components/navigation/AppHeader";
import { AppSidebar } from "@/components/navigation/AppSidebar";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";

export default function WorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const {
    data: fetchedUser,
    isLoading,
    error,
  } = useQuery<CurrentUser>({
    queryKey: ["currentUser"],
    queryFn: () => apiFetch<CurrentUser>("/api/v1/auth/me/"),
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  // Redirect any unauthenticated or failed /auth/me/ check (401, 502 proxy error, or backend offline)
  // to /login?next=<returnUrl>; never render a workspace or demo fallback user (ISSUE-022/023, M1-AC2).
  const isUnauthorized = Boolean(error) || (!isLoading && !fetchedUser);

  useEffect(() => {
    if (isUnauthorized) {
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
        const returnUrl = encodeURIComponent(window.location.pathname + window.location.search);
        // eslint-disable-next-line @next/next/no-location-assign-relative-destination
        window.location.href = `/login?next=${returnUrl}`;
      }
    }
  }, [isUnauthorized]);

  if (isUnauthorized) {
    return (
      <div className={styles.centerLoading}>
        <LoadingSpinner label="Redirecting to login..." />
      </div>
    );
  }

  if (isLoading || !fetchedUser) {
    return (
      <div className={styles.centerLoading}>
        <LoadingSpinner label="Connecting to workspace..." />
      </div>
    );
  }

  return (
    <div className={styles.container}>
      <a href="#main-content" className="skipLink">
        Skip to main content
      </a>
      <AppSidebar user={fetchedUser} userRole={fetchedUser.role} />
      <div className={styles.contentWrapper}>
        <AppHeader user={fetchedUser} />
        <main id="main-content" tabIndex={-1} className={styles.main}>
          {children}
        </main>
      </div>
    </div>
  );
}
