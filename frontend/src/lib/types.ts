export type User = {
  id: number;
  email: string;
  name: string;
};

export type AuthResponse = {
  token: string;
  user: User;
};

export type Site = {
  id: number;
  name: string;
  start_url: string;
  host: string;
  public_key: string;
  bot_name: string;
  greeting: string;
  accent: string;
  suggestions: string[];
  max_pages: number;
  max_depth: number;
  status: "idle" | "crawling" | "ready" | "error" | string;
  page_count: number;
  last_crawled_at: string | null;
  last_error: string | null;
  created_at: string;
};

export type IndexedPage = {
  id: number;
  url: string;
  title: string;
  status_code: number;
  word_count: number;
  fetched_at: string | null;
};

export type CrawlRun = {
  id: number;
  status: string;
  pages_seen: number;
  pages_changed: number;
  note: string | null;
  started_at: string;
  finished_at: string | null;
};

export type Source = {
  title: string;
  url: string;
  excerpt: string;
};

export type AskResponse = {
  conversation_id: number;
  answer: string;
  sources: Source[];
};

export type WidgetConfig = {
  bot_name: string;
  greeting: string;
  accent: string;
  suggestions: string[];
  site_name: string;
};

export type ConversationPreview = {
  id: number;
  started_at: string;
  preview: string;
};

export type TranscriptMessage = {
  id: number;
  role: "visitor" | "assistant" | string;
  body: string;
  sources: Source[] | null;
  created_at: string;
};

export type Transcript = {
  id: number;
  started_at: string;
  messages: TranscriptMessage[];
};
