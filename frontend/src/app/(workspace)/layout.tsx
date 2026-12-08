"use client";

import React, { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import styles from "./workspace.module.css";
import { apiFetch } from "@/lib/api/client";
import { ApiError, CurrentUser } from "@/lib/api/types";
import { AppHeader } from "@/components/navigation/AppHeader";
import { AppSidebar } from "@/components/navigation/AppSidebar";
import { LoadingSpinner } from "@/components/feedback/LoadingSpinner";
import { AlertBanner } from "@/components/feedback/AlertBanner";
import { Button } from "@/components/forms/Button";

export default function WorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const {
    data: fetchedUser,
    isLoading,
    error,
    refetch,
  } = useQuery<CurrentUser>({
    queryKey: ["currentUser"],
    queryFn: () => apiFetch<CurrentUser>("/api/v1/auth/me/"),
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const isUnauthorized =
    (error instanceof ApiError && error.status === 401) ||
    (!isLoading && !error && !fetchedUser);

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

  if (isLoading) {
    return (
      <div className={styles.centerLoading}>
        <LoadingSpinner label="Connecting to workspace..." />
      </div>
    );
  }

  if (error || !fetchedUser) {
    const message =
      error instanceof ApiError
        ? error.message
        : "Unable to connect to the authentication service. Please try again.";
    return (
      <div className={styles.centerLoading}>
        <div style={{ maxWidth: 460, width: "100%", display: "flex", flexDirection: "column", gap: "1rem" }}>
          <AlertBanner
            type="error"
            title="Session Verification Failed"
            message={message}
          />
          <div style={{ display: "flex", justifyContent: "center" }}>
            <Button variant="primary" onClick={() => refetch()}>
              Retry Connection
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.container}>
      <AppSidebar user={fetchedUser} userRole={fetchedUser.role} />
      <div className={styles.contentWrapper}>
        <AppHeader user={fetchedUser} />
        <main className={styles.main}>{children}</main>
      </div>
    </div>
  );
}
