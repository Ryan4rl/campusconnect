"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { listNotifications, markAllNotificationsRead, markNotificationRead } from "@/services/notification";
import type { Notification } from "@/types/notification";
import { btnCls, Card, Empty, ErrorBox } from "@/components/ui";

export default function NotificationsPage() {
  const { accessToken, user } = useAuth();
  const [items, setItems] = useState<Notification[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      setItems((await listNotifications(accessToken)).items);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [accessToken]);

  // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect
  useEffect(() => { void load(); }, [load]);

  if (!user) return <p className="text-zinc-600">Sign in to see your notifications.</p>;

  return (
    <div>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight">Notifications</h1>
        <button className={btnCls} onClick={async () => { if (accessToken) { await markAllNotificationsRead(accessToken); await load(); } }}>
          Mark all read
        </button>
      </div>
      <div className="mt-4"><ErrorBox message={error} /></div>
      {items.length === 0 && <Empty text="Nothing new. Notifications from messages, announcements and service requests land here." />}
      <div className="mt-3 space-y-2">
        {items.map((n) => (
          <Card key={n.id}>
            <p className="font-semibold">{n.read_at ? "" : "New · "}{n.title}</p>
            {n.body && <p className="text-sm text-zinc-600">{n.body}</p>}
            <p className="text-xs text-zinc-500">{n.type} · {new Date(n.created_at).toLocaleString()}</p>
            {!n.read_at && accessToken && (
              <button className="mt-1 text-sm font-medium text-emerald-700"
                onClick={async () => { await markNotificationRead(accessToken, n.id); await load(); }}>
                Mark read
              </button>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
