"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import { createUniversity, listUniversities } from "@/services/university";
import { searchAll } from "@/services/search";
import type { University } from "@/types/university";
import type { SearchResult } from "@/types/search";
import { btnCls, Card, Empty, ErrorBox, inputCls } from "@/components/ui";

export default function Home() {
  const { user, accessToken } = useAuth();
  const [items, setItems] = useState<University[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<SearchResult[] | null>(null);
  const [slug, setSlug] = useState("");

  useEffect(() => {
    listUniversities(50)
      .then((page) => setItems(page.items))
      .catch((e: Error) => setError(e.message));
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    if (!accessToken) return;
    try {
      const created = await createUniversity(accessToken, { name });
      setItems((prev) => [created, ...prev]);
      setName("");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function onSearch(event: FormEvent) {
    event.preventDefault();
    if (!slug) return;
    try {
      const res = await searchAll(slug, q, undefined, accessToken ?? undefined);
      setHits(res.results);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div>
      <h1 className="text-3xl font-bold tracking-tight">Find your campus community</h1>
      <p className="mt-2 max-w-2xl text-zinc-600">
        Share notes, find study partners, report lost items and offer services — scoped to your university.
      </p>
      <div className="mt-6"><ErrorBox message={error} /></div>

      <form onSubmit={onSearch} className="mt-6 flex flex-wrap gap-2">
        <input className={`${inputCls} max-w-56`} placeholder="University slug, e.g. example-university"
          value={slug} onChange={(e) => setSlug(e.target.value)} />
        <input className={`${inputCls} max-w-md flex-1`} placeholder="Search notes, groups, lost items, services…"
          value={q} onChange={(e) => setQ(e.target.value)} />
        <button className={btnCls} disabled={!slug || !q}>Search</button>
      </form>
      {hits !== null && (
        <div className="mt-4 space-y-2">
          {hits.length === 0 && <Empty text="No results for that search." />}
          {hits.map((hit) => (
            <Card key={`${hit.type}-${hit.id}`}>
              <span className="text-xs font-semibold uppercase text-emerald-700">{hit.type}</span>
              <p className="font-medium">{hit.title}</p>
              {hit.snippet && <p className="text-sm text-zinc-600">{hit.snippet}</p>}
            </Card>
          ))}
        </div>
      )}

      <h2 className="mt-10 text-xl font-bold tracking-tight">Universities</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {items.length === 0 && <Empty text="No universities yet. Sign in and register the first one." />}
        {items.map((uni) => (
          <Card key={uni.id}>
            <Link href={`/universities/${uni.slug}`} className="text-lg font-semibold hover:text-emerald-700">
              {uni.name}
            </Link>
            <p className="text-sm text-zinc-500">
              {uni.slug}{uni.email_domain ? ` · @${uni.email_domain}` : ""}
            </p>
          </Card>
        ))}
      </div>

      {user && (
        <form onSubmit={onCreate} className="mt-8 flex max-w-lg gap-2">
          <input className={inputCls} placeholder="Register a new university…"
            value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
          <button className={btnCls} disabled={!name}>Create</button>
        </form>
      )}
    </div>
  );
}
