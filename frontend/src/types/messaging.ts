/** Types mirroring the slice 8 (Messaging) contract. */

import type { UserPublic } from "@/types/auth";

export type ConversationKind = "direct" | "group";

export interface Message {
  id: string;
  conversation_id: string;
  sender: UserPublic;
  body: string;
  created_at: string;
}

export interface Conversation {
  id: string;
  university_id: string;
  kind: ConversationKind;
  title: string | null;
  participants: { user: UserPublic }[];
  last_message_at: string | null;
  unread_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationCreatePayload {
  participant_ids: string[];
  title?: string;
}
