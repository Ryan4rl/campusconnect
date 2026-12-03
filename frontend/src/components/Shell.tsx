"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { useAuth } from "@/lib/auth";
import { listNotifications } from "@/services/notification";

const LINKS = [
  { href: "/", label: "Universities" },
  { href: "/announcements", label: "Announcements" },
  { href: "/messages", label: "Messages" },
  { href: "/notifications", label: "Notifications" },
];

export default function Shell({ children }: { children: ReactNode }) {
  const { user, accessToken, signOut } = useAuth();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    if (!accessToken) return;
    listNotifications(accessToken, true)
      .then((page) => setUnread(page.total))
      .catch(() => setUnread(0));
  }, [accessToken]);

  return (
    <div className="min-h-full flex flex-col bg-white text-zinc-900">
      <header className="border-b border-zinc-200">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-5 py-3">
          <Link href="/" className="text-lg font-bold tracking-tight">
            Campus<span className="text-emerald-700">Connect</span>
          </Link>
          <nav className="flex flex-wrap gap-x-4 gap-y-1 text-sm font-medium text-zinc-600">
            {LINKS.map((link) => (
              <Link key={link.href} href={link.href} className="hover:text-emerald-700">
                {link.label}
                {link.label === "Notifications" && unread > 0 ? ` (${unread})` : ""}
              </Link>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm">
            {user ? (
              <>
                <span className="font-medium">{user.full_name}</span>
                <button onClick={signOut} className="rounded-md border border-zinc-300 px-3 py-1.5 hover:bg-zinc-50">
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link href="/login" className="font-medium hover:text-emerald-700">Sign in</Link>
                <Link href="/register" className="rounded-md bg-emerald-700 px-3 py-1.5 font-medium text-white hover:bg-emerald-800">
                  Join
                </Link>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 py-8">{children}</main>
      <footer className="border-t border-zinc-200 py-4 text-center text-xs text-zinc-500">
        CampusConnect — notes, study groups, lost &amp; found and services for your university.
      </footer>
    </div>
  );
}
