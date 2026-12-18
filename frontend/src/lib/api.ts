import type {
  AskResponse,
  AuthResponse,
  ConversationPreview,
  CrawlRun,
  IndexedPage,
  Site,
  Transcript,
  User,
  WidgetConfig,
} from "./types";

const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010").replace(/\/$/, "");
const TOKEN_KEY = "wc.token";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function readError(response: Response) {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // response had no JSON body
  }
  return `Request failed (${response.status})`;
}

async function request<T>(path: string, init: RequestInit = {}, auth = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (auth) {
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(`Can't reach the API at ${API_URL}.`);
  }
  if (!response.ok) {
    if (response.status === 401 && auth) setToken(null);
    throw new ApiError(await readError(response), response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  register: (name: string, email: string, password: string) =>
    request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    }),

  login: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => request<User>("/api/auth/me"),

  sites: () => request<Site[]>("/api/sites"),

  site: (id: number) => request<Site>(`/api/sites/${id}`),

  createSite: (input: { name: string; start_url: string; max_pages: number; max_depth: number }) =>
    request<Site>("/api/sites", { method: "POST", body: JSON.stringify(input) }),

  updateSite: (id: number, patch: Partial<Site>) =>
    request<Site>(`/api/sites/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),

  deleteSite: (id: number) => request<void>(`/api/sites/${id}`, { method: "DELETE" }),

  crawl: (id: number) => request<{ status: string }>(`/api/sites/${id}/crawl`, { method: "POST" }),

  loadSample: () => request<Site>("/api/sites/sample", { method: "POST" }),

  pages: (id: number) => request<IndexedPage[]>(`/api/sites/${id}/pages`),

  crawls: (id: number) => request<CrawlRun[]>(`/api/sites/${id}/crawls`),

  conversations: (id: number) => request<ConversationPreview[]>(`/api/sites/${id}/conversations`),

  transcript: (siteId: number, conversationId: number) =>
    request<Transcript>(`/api/sites/${siteId}/conversations/${conversationId}`),

  widget: (publicKey: string) => request<WidgetConfig>(`/api/widget/${publicKey}`, {}, false),

  ask: (publicKey: string, message: string, conversationId: number | null) =>
    request<AskResponse>(
      `/api/widget/${publicKey}/messages`,
      {
        method: "POST",
        body: JSON.stringify({ message, conversation_id: conversationId }),
      },
      false,
    ),
};
