/** Types mirroring the backend contract for slice 1 (identity & auth). */

export interface UserPublic {
  id: string;
  full_name: string;
  /** ISO 8601 timestamp. */
  created_at: string;
}

export interface UserMe extends UserPublic {
  email: string;
  is_email_verified: boolean;
}

export interface RegisterPayload {
  email: string;
  full_name: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  /** Access token lifetime in seconds. */
  expires_in: number;
}

export interface UpdateProfilePayload {
  full_name?: string;
}

export interface MessageResponse {
  detail: string;
}
