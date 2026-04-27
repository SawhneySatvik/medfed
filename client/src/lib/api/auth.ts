import apiClient from "./client";
import type { AuthResponse, LoginRequest, RegisterRequest, TokenResponse, User } from "@/lib/types";

export async function login(data: LoginRequest): Promise<TokenResponse> {
  const res = await apiClient.post("/auth/login", data);
  return res.data;
}

export async function register(data: RegisterRequest): Promise<AuthResponse> {
  const res = await apiClient.post("/auth/register", data);
  return res.data;
}

export async function getMe(): Promise<User> {
  const res = await apiClient.get("/auth/me");
  return res.data;
}

export async function refreshToken(): Promise<TokenResponse> {
  const res = await apiClient.post("/auth/refresh");
  return res.data;
}

export async function uploadAvatar(file: File): Promise<User> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await apiClient.post("/auth/avatar", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}
