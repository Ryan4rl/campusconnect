"use client";

import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import { getUniversity } from "@/services/university";
import { applyToJoin } from "@/services/membership";
import { listAnnouncements, markAnnouncementRead } from "@/services/announcement";
import { listCourses } from "@/services/catalog";
import { createResource, listResources } from "@/services/resource";
import { createStudyGroup, listStudyGroups } from "@/services/study";
import { createLostItem, listLostItems } from "@/services/lostFound";
import { createService, listServiceCategories, listServices } from "@/services/service";
import type { University } from "@/types/university";
import type { Announcement } from "@/types/announcement";
import type { Course } from "@/types/catalog";
import type { Resource } from "@/types/resource";
import type { StudyGroup } from "@/types/study";
import type { LostItem } from "@/types/lostFound";
import type { ServiceCategory, ServiceListing } from "@/types/service";
import { btnCls, Card, Empty, ErrorBox, inputCls, Section } from "@/components/ui";

export default function UniversityWorkspace({ slug }: { slug: string }) {
  const { user, accessToken } = useAuth();
  const [uni, setUni] = useState<University | null>(null);
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [resources, setResources] = useState<Resource[]>([]);
  const [groups, setGroups] = useState<StudyGroup[]>([]);
  const [lost, setLost] = useState<LostItem[]>([]);
  const [services, setServices] = useState<ServiceListing[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [categories, setCategories] = useState<ServiceCategory[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setUni(await getUniversity(slug));
      setAnnouncements((await listAnnouncements(slug, accessToken ?? undefined)).items);
      setResources((await listResources(slug, {}, accessToken ?? undefined)).items);
      setGroups((await listStudyGroups(slug)).items);
      setLost((await listLostItems(slug)).items);
      setServices((await listServices(slug)).items);
      setCourses((await listCourses(slug, 100)).items);
      setCategories(await listServiceCategories(slug));
    } catch (e) {
      setError((e as Error).message);
    }
  }, [slug, accessToken]);

  // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect
  useEffect(() => { void load(); }, [load]);

  async function guard(fn: () => Promise<void>) {
    try { await fn(); await load(); } catch (e) { setError((e as Error).message); }
  }

  async function onJoin() {
    if (!accessToken) return;
    await guard(async () => {
      await applyToJoin(accessToken, slug, {});
      setNotice("Join request sent. A university admin will review it.");
    });
  }

  async function onResource(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken) return;
    const data = new FormData(event.currentTarget);
    await guard(async () => {
      await createResource(accessToken, slug, {
        course_id: String(data.get("course_id")), title: String(data.get("title")),
        kind: "link", url: String(data.get("url")),
      });
    });
    event.currentTarget.reset();
  }

  async function onGroup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken) return;
    const data = new FormData(event.currentTarget);
    await guard(async () => {
      await createStudyGroup(accessToken, slug, { name: String(data.get("name")) });
    });
    event.currentTarget.reset();
  }

  async function onLost(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken) return;
    const data = new FormData(event.currentTarget);
    await guard(async () => {
      await createLostItem(accessToken, slug, {
        kind: String(data.get("kind")) as "lost" | "found", title: String(data.get("title")),
        category: String(data.get("category")), location: String(data.get("location")),
        occurred_at: new Date().toISOString(),
      });
    });
    event.currentTarget.reset();
  }

  async function onService(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessToken) return;
    const data = new FormData(event.currentTarget);
    await guard(async () => {
      await createService(accessToken, slug, {
        category_id: String(data.get("category_id")), title: String(data.get("title")),
        description: String(data.get("description")),
      });
    });
    event.currentTarget.reset();
  }

  return (
    <div>
      <h1 className="text-3xl font-bold tracking-tight">{uni?.name ?? slug}</h1>
      {uni?.email_domain && <p className="mt-1 text-sm text-zinc-500">Student emails: @{uni.email_domain}</p>}
      <div className="mt-4 space-y-3">
        <ErrorBox message={error} />
        {notice && <p className="rounded-lg bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">{notice}</p>}
        {user && <button className={btnCls} onClick={onJoin}>Request to join</button>}
        {!user && <p className="text-sm text-zinc-600">Sign in to join, post and message members.</p>}
      </div>

      <Section title="Announcements">
        {announcements.length === 0 && <Empty text="No announcements yet." />}
        <div className="space-y-2">
          {announcements.map((a) => (
            <Card key={a.id}>
              <p className="font-semibold">{a.pinned ? "Pinned · " : ""}{a.title}</p>
              <p className="text-sm text-zinc-600">{a.body}</p>
              <p className="mt-1 text-xs text-zinc-500">{a.author.full_name} · {a.audience}</p>
              {accessToken && !a.is_read && (
                <button className="mt-2 text-sm font-medium text-emerald-700" onClick={() => guard(async () => { await markAnnouncementRead(accessToken, a.id); })}>
                  Mark read
                </button>
              )}
            </Card>
          ))}
        </div>
      </Section>

      <Section title="Learning resources">
        {resources.length === 0 && <Empty text="No notes shared yet." />}
        <div className="space-y-2">
          {resources.map((r) => (
            <Card key={r.id}>
              <p className="font-semibold">{r.title}</p>
              <p className="text-sm text-zinc-600">{r.description ?? r.url ?? ""}</p>
              <p className="text-xs text-zinc-500">{r.author.full_name} · {r.download_count} downloads{r.rating_avg ? ` · ★ ${r.rating_avg}` : ""}</p>
            </Card>
          ))}
        </div>
        {user && courses.length > 0 && (
          <form onSubmit={onResource} className="mt-3 flex flex-wrap gap-2">
            <select name="course_id" className={`${inputCls} max-w-56`}>{courses.map((c) => <option key={c.id} value={c.id}>{c.code} — {c.title}</option>)}</select>
            <input name="title" required className={`${inputCls} max-w-56`} placeholder="Note title" />
            <input name="url" required type="url" className={`${inputCls} max-w-72`} placeholder="https://… link to notes" />
            <button className={btnCls}>Share</button>
          </form>
        )}
      </Section>

      <Section title="Study groups">
        {groups.length === 0 && <Empty text="No study groups yet." />}
        <div className="space-y-2">
          {groups.map((g) => (
            <Card key={g.id}><p className="font-semibold">{g.name}</p><p className="text-sm text-zinc-600">{g.member_count} members</p></Card>
          ))}
        </div>
        {user && (
          <form onSubmit={onGroup} className="mt-3 flex gap-2">
            <input name="name" required className={`${inputCls} max-w-72`} placeholder="New group name" />
            <button className={btnCls}>Create group</button>
          </form>
        )}
      </Section>

      <Section title="Lost & found">
        {lost.length === 0 && <Empty text="Nothing reported yet." />}
        <div className="space-y-2">
          {lost.map((item) => (
            <Card key={item.id}>
              <p className="font-semibold"><span className="uppercase text-emerald-700">{item.kind}</span> · {item.title}</p>
              <p className="text-sm text-zinc-600">{item.location} · {item.category} · {item.status}</p>
            </Card>
          ))}
        </div>
        {user && (
          <form onSubmit={onLost} className="mt-3 flex flex-wrap gap-2">
            <select name="kind" className={`${inputCls} max-w-32`}><option value="lost">Lost</option><option value="found">Found</option></select>
            <input name="title" required className={`${inputCls} max-w-56`} placeholder="Item" />
            <input name="category" required className={`${inputCls} max-w-40`} placeholder="Category" />
            <input name="location" required className={`${inputCls} max-w-56`} placeholder="Where" />
            <button className={btnCls}>Report</button>
          </form>
        )}
      </Section>

      <Section title="Student services">
        {services.length === 0 && <Empty text="No services offered yet." />}
        <div className="space-y-2">
          {services.map((s) => (
            <Card key={s.id}>
              <p className="font-semibold">{s.title} <span className="text-sm font-normal text-zinc-500">({s.category.name})</span></p>
              <p className="text-sm text-zinc-600">{s.description}</p>
              <p className="text-xs text-zinc-500">{s.provider.full_name}{s.price_text ? ` · ${s.price_text}` : ""} · {s.status}</p>
            </Card>
          ))}
        </div>
        {user && categories.length > 0 && (
          <form onSubmit={onService} className="mt-3 flex flex-wrap gap-2">
            <select name="category_id" className={`${inputCls} max-w-56`}>{categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
            <input name="title" required className={`${inputCls} max-w-56`} placeholder="Service title" />
            <input name="description" required className={`${inputCls} max-w-72`} placeholder="What you offer" />
            <button className={btnCls}>Offer service</button>
          </form>
        )}
      </Section>
    </div>
  );
}
