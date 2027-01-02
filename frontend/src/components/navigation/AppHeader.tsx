"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import styles from "./navigation.module.css";
import { CurrentUser } from "@/lib/api/types";
import { apiFetch } from "@/lib/api/client";

interface AppHeaderProps {
  user?: CurrentUser | null;
}

export function AppHeader({ user }: AppHeaderProps) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const handleLogout = async () => {
    try {
      await apiFetch("/api/v1/auth/logout/", { method: "POST" });
    } catch (err) {
      console.warn("Logout error:", err);
    } finally {
      if (typeof document !== "undefined") {
        document.cookie = "sessionid=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
      }
      queryClient.clear();
      router.push("/login");
    }
  };

  const getInitials = (user?: CurrentUser | null) => {
    if (!user) return "U";
    if (user.first_name && user.last_name) {
      return (user.first_name[0] + user.last_name[0]).toUpperCase();
    }
    if (user.first_name) {
      return user.first_name.slice(0, 2).toUpperCase();
    }
    if (user.email) {
      return user.email.slice(0, 2).toUpperCase();
    }
    return "U";
  };

  const getDisplayName = (user?: CurrentUser | null) => {
    if (!user) return "User";
    if (user.first_name) return user.first_name;
    if (user.email) return user.email.split("@")[0];
    return "User";
  };

  return (
    <header className={styles.header} aria-label="Gateway Header">
      <div className={styles.greetingSection}>
        <h2 className={styles.greetingTitle}>Hello, {getDisplayName(user)}</h2>
        <span className={styles.greetingSubtitle}>BNCS Internal Workspace</span>
      </div>

      <div className={styles.headerRight}>
        <div className={styles.userProfileMenu}>
          {user ? (
            <>
              <div className={styles.avatar} title={`${user.email} (${user.role_display || user.role})`}>
                {getInitials(user)}
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className={styles.headerLogoutBtn}
                aria-label="Sign out of your account"
              >
                Sign out
              </button>
            </>
          ) : (
            <Link href="/login" className={styles.headerLogoutBtn}>
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
