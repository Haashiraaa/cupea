// What the API sends: see backend/src/api/schemas.py.

export type Health = { status: string; version: string; sign_up_open: boolean };

export type User = {
  first_name: string;
  last_name: string;
  email: string;
  username: string;
  date_of_birth: string;
  created_at: string;
};

/** The answer to signing up, logging in and changing the password. The token is empty in a browser. */
export type SignedIn = { access_token: string; user: User };

export type Telegram = { connected: boolean; password_needed: boolean };

export type Channel = { id: number; title: string; private: boolean; protected: boolean; can_post: boolean };

export type Picked = { id: number; title: string };

export type RouteState = "stopped" | "starting" | "copying" | "retrying" | "failed" | "offline";

export type Route = {
  sources: Picked[];
  destination: Picked;
  enabled: boolean;
  state: RouteState;
  note: string | null;
  last_copied_at: string | null;
  copied: number;
};
