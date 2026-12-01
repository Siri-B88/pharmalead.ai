const API_URL = "http://127.0.0.1:8000";

export type Role = "admin" | "manager" | "representative";

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  organization_id: number | null;
}

export interface Session {
  token: string;
  user: User;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(
  path: string,
  method = "GET",
  body?: object,
  token?: string,
  signal?: AbortSignal
): Promise<T> {

  const headers: Record<string, string> = {
    "Content-Type": "application/json"
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    signal
  });

  const data = await response.json();

  if (!response.ok) {
    throw new ApiError(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed. Please check your input.",
      response.status
    );
  }

  return data as T;
}