import apiClient from "./client";

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  role: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
}

export async function register(payload: {
  username: string;
  email: string;
  password: string;
}) {
  const { data } = await apiClient.post<AuthUser>("/auth/register", payload);
  return data;
}

export async function login(payload: { username_or_email: string; password: string }) {
  const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
  return data;
}

export async function getMe() {
  const { data } = await apiClient.get<AuthUser>("/auth/me");
  return data;
}
