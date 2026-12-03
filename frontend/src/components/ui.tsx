"use client";

import type { ReactNode } from "react";

export function Section({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <section className="mt-10">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-xl font-bold tracking-tight">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export function Empty({ text }: { text: string }) {
  return <p className="rounded-lg border border-dashed border-zinc-300 px-4 py-6 text-sm text-zinc-500">{text}</p>;
}

export function ErrorBox({ message }: { message: string | null }) {
  if (!message) return null;
  return <p className="rounded-lg bg-red-50 px-4 py-3 text-sm font-medium text-red-800">{message}</p>;
}

export function Card({ children }: { children: ReactNode }) {
  return <div className="rounded-lg border border-zinc-200 px-4 py-3">{children}</div>;
}

export const inputCls =
  "w-full rounded-md border border-zinc-300 px-3 py-2 text-sm outline-none focus:border-emerald-600";
export const btnCls =
  "rounded-md bg-emerald-700 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-800 disabled:opacity-50";
