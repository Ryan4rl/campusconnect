/** Thin, typed wrappers around the authentication endpoints. */

import { apiFetch } from "@/lib/api";
import type {
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  TokenPair,
  UpdateProfilePayload,
  UserMe,
  UserPublic,
} from "@/types/auth";

const BASE = "/api/v1";

export function register(payload: RegisterPayload): Promise<UserMe> {
  return apiFetch<UserMe>(`${BASE}/auth/register`, { method: "POST", body: payload });
}

export function login(payload: LoginPayload): Promise<TokenPair> {
  return apiFetch<TokenPair>(`${BASE}/auth/login`, { method: "POST", body: payload });
}

export function refresh(refreshToken: string): Promise<TokenPair> {
  return apiFetch<TokenPair>(`${BASE}/auth/refresh`, {
    method: "POST",
    body: { refresh_token: refreshToken },
  });
}

export function logout(refreshToken: string): Promise<void> {
  return apiFetch<void>(`${BASE}/auth/logout`, {
    method: "POST",
    body: { refresh_token: refreshToken },
  });
}

export function verifyEmail(token: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>(`${BASE}/auth/verify-email`, {
    method: "POST",
    body: { token },
  });
}

export function requestPasswordReset(email: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>(`${BASE}/auth/password/reset-request`, {
    method: "POST",
    body: { email },
  });
}

export function resetPassword(token: string, newPassword: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>(`${BASE}/auth/password/reset`, {
    method: "POST",
    body: { token, new_password: newPassword },
  });
}

export function getCurrentUser(accessToken: string): Promise<UserMe> {
  return apiFetch<UserMe>(`${BASE}/users/me`, { token: accessToken });
}

export function updateProfile(
  accessToken: string,
  payload: UpdateProfilePayload,
): Promise<UserMe> {
  return apiFetch<UserMe>(`${BASE}/users/me`, {
    method: "PATCH",
    token: accessToken,
    body: payload,
  });
}

export function getUser(userId: string): Promise<UserPublic> {
  return apiFetch<UserPublic>(`${BASE}/users/${userId}`);
}
