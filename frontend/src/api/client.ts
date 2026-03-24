import type {
  ConsoleResource,
  DownloadQueueResponse,
  DuplicateAnalysisResponse,
  GameResource,
  JobRunResource,
  LibrarySummaryResponse,
  QueueEnqueueResponse,
  RomFileResource,
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(`Request failed for ${path}: ${response.status}`);
  }
  return (await response.json()) as T;
}

async function postJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
  });
  if (!response.ok) {
    throw new Error(`Request failed for ${path}: ${response.status}`);
  }
  return (await response.json()) as T;
}

async function postJsonWithBody<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`Request failed for ${path}: ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function fetchDashboardData() {
  const [summary, consoles, jobs, duplicates, games, queue, roms] = await Promise.all([
    getJson<LibrarySummaryResponse>("/library/summary"),
    getJson<ConsoleResource[]>("/consoles"),
    getJson<JobRunResource[]>("/jobs"),
    postJson<DuplicateAnalysisResponse>("/duplicates/analyze"),
    getJson<GameResource[]>("/games"),
    getJson<DownloadQueueResponse>("/downloads/queue"),
    getJson<RomFileResource[]>("/roms"),
  ]);

  return { summary, consoles, jobs, duplicates, games, queue, roms };
}

export async function enqueueDownload(title: string, consoleSlug: string | null, gameId?: number | null) {
  return postJsonWithBody<QueueEnqueueResponse>("/downloads/queue", {
    title,
    console_slug: consoleSlug,
    game_id: gameId ?? null,
    source_type: "manual",
  });
}
