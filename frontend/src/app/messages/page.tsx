"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useAuth } from "@/lib/auth";
import {
  listConversations, listMessages, markConversationRead, sendMessage,
} from "@/services/messaging";
import type { Conversation, Message } from "@/types/messaging";
import { btnCls, Card, Empty, ErrorBox, inputCls } from "@/components/ui";

export default function MessagesPage() {
  const { accessToken, user } = useAuth();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [body, setBody] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    listConversations(accessToken).then((p) => setConversations(p.items)).catch((e: Error) => setError(e.message));
  }, [accessToken]);

  async function open(id: string) {
    if (!accessToken) return;
    setActive(id);
    try {
      setMessages((await listMessages(accessToken, id)).items);
      setConversations((await listConversations(accessToken)).items);
      await markConversationRead(accessToken, id);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function onSend(event: FormEvent) {
    event.preventDefault();
    if (!accessToken || !active) return;
    try {
      await sendMessage(accessToken, active, body);
      setBody("");
      setMessages((await listMessages(accessToken, active)).items);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  if (!user) return <p className="text-zinc-600">Sign in to see your messages.</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold tracking-tight">Messages</h1>
      <div className="mt-4"><ErrorBox message={error} /></div>
      <div className="mt-4 grid gap-4 md:grid-cols-[280px_1fr]">
        <div className="space-y-2">
          {conversations.length === 0 && <Empty text="No conversations yet. Start one from a member's university page." />}
          {conversations.map((c) => (
            <button key={c.id} onClick={() => open(c.id)} className="w-full text-left">
              <Card>
                <p className="font-semibold">{c.title ?? c.participants.map((p) => p.user.full_name).join(", ")}</p>
                <p className="text-xs text-zinc-500">{c.kind}{c.unread_count > 0 ? ` · ${c.unread_count} unread` : ""}</p>
              </Card>
            </button>
          ))}
        </div>
        <div>
          {active ? (
            <>
              <div className="space-y-2">
                {messages.map((m) => (
                  <Card key={m.id}>
                    <p className="text-xs font-medium text-zinc-500">{m.sender.full_name}</p>
                    <p className="text-sm">{m.body}</p>
                  </Card>
                ))}
                {messages.length === 0 && <Empty text="No messages yet — say hello." />}
              </div>
              <form onSubmit={onSend} className="mt-3 flex gap-2">
                <input className={inputCls} value={body} onChange={(e) => setBody(e.target.value)} placeholder="Write a message…" required />
                <button className={btnCls}>Send</button>
              </form>
            </>
          ) : (
            <Empty text="Pick a conversation to read it." />
          )}
        </div>
      </div>
    </div>
  );
}
