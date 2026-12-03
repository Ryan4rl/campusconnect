"use client";

import { useState } from "react";
import type { FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import { listAnnouncements } from "@/services/announcement";
import type { Announcement } from "@/types/announcement";
import { btnCls, Card, Empty, ErrorBox, inputCls } from "@/components/ui";

export default function AnnouncementsPage() {
  const { accessToken } = useAuth();
  const [slug, setSlug] = useState("");
  const [items, setItems] = useState<Announcement[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function onLoad(event: FormEvent) {
    event.preventDefault();
    try {
      setItems((await listAnnouncements(slug, accessToken ?? undefined)).items);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold tracking-tight">Announcements</h1>
      <form onSubmit={onLoad} className="mt-4 flex gap-2">
        <input className={`${inputCls} max-w-72`} placeholder="University slug" value={slug} onChange={(e) => setSlug(e.target.value)} required />
        <button className={btnCls}>Load</button>
      </form>
      <div className="mt-4"><ErrorBox message={error} /></div>
      {items !== null && items.length === 0 && <Empty text="No announcements for this university." />}
      <div className="mt-3 space-y-2">
        {items?.map((a) => (
          <Card key={a.id}>
            <p className="font-semibold">{a.pinned ? "Pinned · " : ""}{a.title}</p>
            <p className="text-sm text-zinc-600">{a.body}</p>
            <p className="text-xs text-zinc-500">{a.author.full_name}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
