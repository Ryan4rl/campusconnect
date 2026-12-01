/** Typed wrappers around messaging endpoints (REST; realtime deferred). */

import { apiFetch } from "@/lib/api";
import type { Paginated } from "@/types/common";
import type { Conversation, ConversationCreatePayload, Message } from "@/types/messaging";

const BASE = "/api/v1/conversations";

export function listConversations(accessToken: string): Promise<Paginated<Conversation>> {
  return apiFetch<Paginated<Conversation>>(BASE, { token: accessToken });
}

export function createConversation(
  accessToken: string, university: string, payload: ConversationCreatePayload,
): Promise<Conversation> {
  return apiFetch<Conversation>(`${BASE}?university=${university}`, {
    method: "POST", token: accessToken, body: payload,
  });
}

export function getConversation(accessToken: string, id: string): Promise<Conversation> {
  return apiFetch<Conversation>(`${BASE}/${id}`, { token: accessToken });
}

export function listMessages(accessToken: string, id: string): Promise<Paginated<Message>> {
  return apiFetch<Paginated<Message>>(`${BASE}/${id}/messages`, { token: accessToken });
}

export function sendMessage(accessToken: string, id: string, body: string): Promise<Message> {
  return apiFetch<Message>(`${BASE}/${id}/messages`, {
    method: "POST", token: accessToken, body: { body },
  });
}

export function markConversationRead(accessToken: string, id: string): Promise<Conversation> {
  return apiFetch<Conversation>(`${BASE}/${id}/read`, { method: "POST", token: accessToken });
}
