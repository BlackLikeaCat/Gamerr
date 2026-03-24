import { useEffect, useMemo, useState } from "react";

import { enqueueDownload, fetchDashboardData } from "./api/client";
import type {
  ConsoleResource,
  DownloadQueueResponse,
  DuplicateAnalysisResponse,
  GameResource,
  JobRunResource,
  LibrarySummaryResponse,
  RomFileResource,
} from "./api/types";

type DashboardState = {
  summary: LibrarySummaryResponse;
  consoles: ConsoleResource[];
  jobs: JobRunResource[];
  duplicates: DuplicateAnalysisResponse;
  games: GameResource[];
  queue: DownloadQueueResponse;
  roms: RomFileResource[];
};

type FilterMode = "all" | "hash_verified" | "title_fallback" | "unmatched" | "duplicates" | "region_issues";
type Selection =
  | { type: "game"; value: GameResource }
  | { type: "rom"; value: RomFileResource }
  | null;

function formatDate(value: string | null): string {
  if (!value) {
    return "Pending";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatMatchBadge(provenance: string | null): string {
  switch (provenance) {
    case "hash_verified":
      return "Hash Verified";
    case "title_fallback":
      return "Title Fallback";
    case "unmatched":
      return "Unmatched";
    default:
      return "No Match Data";
  }
}

function formatRomProvenance(provenance: string | null): string {
  switch (provenance) {
    case "hash_sha1":
      return "SHA1 Match";
    case "hash_md5":
      return "MD5 Match";
    case "hash_crc32":
      return "CRC32 Match";
    case "title_fallback":
      return "Title Fallback";
    case "unmatched":
      return "Unmatched";
    default:
      return "Unknown";
  }
}

function formatSize(sizeBytes: number): string {
  if (sizeBytes < 1024) {
    return `${sizeBytes} B`;
  }
  if (sizeBytes < 1024 * 1024) {
    return `${(sizeBytes / 1024).toFixed(1)} KB`;
  }
  return `${(sizeBytes / (1024 * 1024)).toFixed(2)} MB`;
}

function matchesSearch(haystack: Array<string | null | undefined>, query: string): boolean {
  if (!query) {
    return true;
  }
  const normalized = query.trim().toLowerCase();
  return haystack.some((value) => (value ?? "").toLowerCase().includes(normalized));
}

export function App() {
  const [data, setData] = useState<DashboardState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedConsole, setSelectedConsole] = useState("all");
  const [filterMode, setFilterMode] = useState<FilterMode>("all");
  const [selection, setSelection] = useState<Selection>(null);

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError(null);

    fetchDashboardData()
      .then((payload) => {
        if (!isMounted) {
          return;
        }
        setData(payload);
      })
      .catch((requestError: Error) => {
        if (!isMounted) {
          return;
        }
        setError(requestError.message);
      })
      .finally(() => {
        if (isMounted) {
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, []);

  const filteredGames = useMemo(() => {
    if (!data) {
      return [];
    }

    return data.games.filter((game) => {
      if (selectedConsole !== "all" && game.console_slug !== selectedConsole) {
        return false;
      }

      if (!matchesSearch([game.title, game.console_slug, game.developer, game.publisher], searchQuery)) {
        return false;
      }

      if (filterMode === "hash_verified" && game.best_match_provenance !== "hash_verified") {
        return false;
      }
      if (filterMode === "title_fallback" && game.best_match_provenance !== "title_fallback") {
        return false;
      }
      if (filterMode === "unmatched" && game.unmatched_roms === 0) {
        return false;
      }
      if (filterMode === "duplicates" && !data.duplicates.groups.some((group) => group.title === game.title)) {
        return false;
      }
      if (
        filterMode === "region_issues" &&
        !data.duplicates.region_issues.some((issue) => issue.normalized_title.toLowerCase() === game.normalized_title)
      ) {
        return false;
      }

      return true;
    });
  }, [data, filterMode, searchQuery, selectedConsole]);

  const filteredRoms = useMemo(() => {
    if (!data) {
      return [];
    }

    return data.roms.filter((rom) => {
      if (selectedConsole !== "all" && rom.console_slug !== selectedConsole) {
        return false;
      }

      if (!matchesSearch([rom.file_name, rom.game_title, rom.relative_path, rom.sha1], searchQuery)) {
        return false;
      }

      if (filterMode === "hash_verified" && !(rom.match_provenance ?? "").startsWith("hash_")) {
        return false;
      }
      if (filterMode === "title_fallback" && rom.match_provenance !== "title_fallback") {
        return false;
      }
      if (filterMode === "unmatched" && !rom.is_unmatched) {
        return false;
      }
      if (filterMode === "duplicates" && !data.duplicates.groups.some((group) => group.candidates.some((candidate) => candidate.file_path === rom.file_path))) {
        return false;
      }
      if (filterMode === "region_issues" && !data.duplicates.region_issues.some((issue) => issue.file_path === rom.file_path)) {
        return false;
      }

      return true;
    });
  }, [data, filterMode, searchQuery, selectedConsole]);

  const reviewItems = useMemo(() => {
    if (!data) {
      return [];
    }

    return [
      {
        key: "unmatched",
        label: "Unmatched ROMs",
        count: data.roms.filter((rom) => rom.is_unmatched).length,
        action: () => setFilterMode("unmatched"),
      },
      {
        key: "fallback",
        label: "Title Fallback Matches",
        count: data.roms.filter((rom) => rom.match_provenance === "title_fallback").length,
        action: () => setFilterMode("title_fallback"),
      },
      {
        key: "duplicates",
        label: "Duplicate Groups",
        count: data.duplicates.groups.length,
        action: () => setFilterMode("duplicates"),
      },
      {
        key: "region",
        label: "Region Issues",
        count: data.duplicates.region_issues.length,
        action: () => setFilterMode("region_issues"),
      },
      {
        key: "failed",
        label: "Failed Downloads",
        count: data.queue.summary.failed,
        action: () => setFilterMode("all"),
      },
    ].filter((item) => item.count > 0);
  }, [data]);

  async function handleQueueDownload() {
    if (!selection) {
      return;
    }

    try {
      if (selection.type === "game") {
        await enqueueDownload(selection.value.title, selection.value.console_slug, selection.value.id);
        setActionMessage(`Queued download for ${selection.value.title}.`);
      } else {
        await enqueueDownload(selection.value.game_title ?? selection.value.file_name, selection.value.console_slug, null);
        setActionMessage(`Queued download for ${selection.value.game_title ?? selection.value.file_name}.`);
      }

      const refreshed = await fetchDashboardData();
      setData(refreshed);
    } catch (requestError) {
      setActionMessage(requestError instanceof Error ? requestError.message : "Queue request failed.");
    }
  }

  async function handleCopyHash() {
    if (selection?.type !== "rom") {
      return;
    }

    const hash = selection.value.sha1 ?? selection.value.md5 ?? selection.value.crc32;
    if (!hash) {
      setActionMessage("No hash available for the selected ROM.");
      return;
    }

    try {
      await navigator.clipboard.writeText(hash);
      setActionMessage(`Copied hash for ${selection.value.file_name}.`);
    } catch {
      setActionMessage("Clipboard write failed.");
    }
  }

  function handleShowDuplicates() {
    setFilterMode("duplicates");
    if (selection?.type === "game") {
      setSearchQuery(selection.value.title);
    }
    if (selection?.type === "rom") {
      setSearchQuery(selection.value.game_title ?? selection.value.file_name);
    }
    setActionMessage("Filtered dashboard to duplicate review.");
  }

  return (
    <main className="dashboard-shell">
      <section className="dashboard-hero">
        <div>
          <p className="eyebrow">Gamerr Control Deck</p>
          <h1>ROM cataloging, DAT matching, and collection hygiene in one console.</h1>
          <p className="lede">
            Built for self-hosted libraries with a Radarr-style operational view:
            current coverage, duplicate pressure, metadata readiness, import workflow.
          </p>
        </div>
        <div className="hero-chip-row">
          <span className="hero-chip">FastAPI Backend</span>
          <span className="hero-chip">SQLite Ready</span>
          <span className="hero-chip">Plugin-Oriented</span>
        </div>
      </section>

      {isLoading && <section className="panel status-panel">Loading dashboard data...</section>}
      {error && <section className="panel status-panel error-panel">{error}</section>}
      {actionMessage && <section className="panel status-panel">{actionMessage}</section>}

      {data ? (
        <>
          <section className="review-strip">
            {reviewItems.length === 0 ? (
              <article className="panel review-card review-card-calm">
                <span className="review-label">Review Queue</span>
                <strong>No urgent items</strong>
                <button className="review-action" type="button" onClick={() => setFilterMode("all")}>
                  View All
                </button>
              </article>
            ) : null}
            {reviewItems.map((item) => (
              <article className="panel review-card" key={item.key}>
                <span className="review-label">{item.label}</span>
                <strong>{item.count}</strong>
                <button className="review-action" type="button" onClick={item.action}>
                  Review
                </button>
              </article>
            ))}
          </section>

          <section className="stats-grid">
            <article className="panel stat-card">
              <span className="stat-label">Tracked ROMs</span>
              <strong>{data.summary.total_roms}</strong>
            </article>
            <article className="panel stat-card">
              <span className="stat-label">Matched</span>
              <strong>{data.summary.matched_roms}</strong>
            </article>
            <article className="panel stat-card">
              <span className="stat-label">Unmatched</span>
              <strong>{data.summary.unmatched_roms}</strong>
            </article>
            <article className="panel stat-card">
              <span className="stat-label">Duplicate Groups</span>
              <strong>{data.summary.duplicate_groups}</strong>
            </article>
            <article className="panel stat-card">
              <span className="stat-label">Variant Issues</span>
              <strong>{data.summary.region_issues}</strong>
            </article>
          </section>

          <section className="workspace-grid">
            <section className="main-workspace">
              <section className="panel filters-panel">
                <div className="section-header">
                  <div>
                    <p className="eyebrow">Workbench</p>
                    <h2>Filters And Search</h2>
                  </div>
                </div>
                <div className="filter-controls">
                  <label className="filter-field">
                    <span>Search</span>
                    <input
                      value={searchQuery}
                      onChange={(event) => setSearchQuery(event.target.value)}
                      placeholder="Search games, files, hashes, developers"
                    />
                  </label>
                  <label className="filter-field">
                    <span>Console</span>
                    <select value={selectedConsole} onChange={(event) => setSelectedConsole(event.target.value)}>
                      <option value="all">All consoles</option>
                      {data.consoles.map((consoleItem) => (
                        <option key={consoleItem.id} value={consoleItem.slug}>
                          {consoleItem.name}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <div className="filter-chip-row">
                  {[
                    ["all", "All Items"],
                    ["hash_verified", "Hash Verified"],
                    ["title_fallback", "Title Fallback"],
                    ["unmatched", "Unmatched"],
                    ["duplicates", "Duplicates"],
                    ["region_issues", "Region Issues"],
                  ].map(([value, label]) => (
                    <button
                      key={value}
                      className={`filter-chip ${filterMode === value ? "filter-chip-active" : ""}`}
                      type="button"
                      onClick={() => setFilterMode(value as FilterMode)}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </section>

              <section className="content-grid">
                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">Coverage</p>
                      <h2>Console Overview</h2>
                    </div>
                  </div>
                  <div className="console-list">
                    {data.summary.consoles.map((consoleStats) => (
                      <div className="console-row" key={consoleStats.console_slug}>
                        <div>
                          <strong>{consoleStats.console_name}</strong>
                          <p>{consoleStats.console_slug}</p>
                        </div>
                        <dl>
                          <div>
                            <dt>Total</dt>
                            <dd>{consoleStats.total_games}</dd>
                          </div>
                          <div>
                            <dt>Matched</dt>
                            <dd>{consoleStats.matched_files}</dd>
                          </div>
                          <div>
                            <dt>Missing</dt>
                            <dd>{consoleStats.missing_titles}</dd>
                          </div>
                          <div>
                            <dt>Dupes</dt>
                            <dd>{consoleStats.duplicate_groups}</dd>
                          </div>
                        </dl>
                      </div>
                    ))}
                  </div>
                </article>

                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">Operations</p>
                      <h2>Recent Jobs</h2>
                    </div>
                  </div>
                  <div className="job-list">
                    {data.jobs.length === 0 ? <p className="muted-copy">No jobs recorded yet.</p> : null}
                    {data.jobs.slice(0, 5).map((job) => (
                      <div className="job-row" key={job.id}>
                        <div>
                          <strong>{job.job_type}</strong>
                          <p>{job.message ?? "No message"}</p>
                        </div>
                        <div className={`job-status status-${job.status.toLowerCase()}`}>{job.status}</div>
                        <span>{formatDate(job.finished_at ?? job.started_at)}</span>
                      </div>
                    ))}
                  </div>
                </article>

                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">Acquisition</p>
                      <h2>Download Queue</h2>
                    </div>
                    <span className="section-meta">{data.queue.summary.total} items</span>
                  </div>
                  <div className="queue-summary-bar">
                    <span>Queued {data.queue.summary.queued}</span>
                    <span>Grabbed {data.queue.summary.grabbed}</span>
                    <span>Completed {data.queue.summary.completed}</span>
                    <span>Failed {data.queue.summary.failed}</span>
                  </div>
                  <div className="job-list">
                    {data.queue.items.length === 0 ? <p className="muted-copy">No queued downloads yet.</p> : null}
                    {data.queue.items.slice(0, 5).map((item) => (
                      <div className="job-row" key={item.id}>
                        <div>
                          <strong>{item.title}</strong>
                          <p>
                            {(item.console_slug ?? "unknown console")} | {(item.indexer_name ?? "no indexer")} | {(item.download_client_name ?? "no client")}
                          </p>
                        </div>
                        <div className={`job-status status-${item.status.toLowerCase()}`}>{item.status}</div>
                        <span>{formatDate(item.completed_at ?? item.requested_at)}</span>
                      </div>
                    ))}
                  </div>
                </article>

                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">Variant Flags</p>
                      <h2>Region And Dump Issues</h2>
                    </div>
                  </div>
                  <div className="review-list">
                    {data.duplicates.region_issues.length === 0 ? <p className="muted-copy">No region issues detected.</p> : null}
                    {data.duplicates.region_issues.slice(0, 5).map((issue) => (
                      <div className="review-row" key={issue.file_path}>
                        <div>
                          <strong>{issue.normalized_title}</strong>
                          <p>{issue.regions.join(", ") || "Unknown region"}</p>
                        </div>
                        <span>{issue.issue_types.join(", ")}</span>
                      </div>
                    ))}
                  </div>
                </article>
              </section>

              <section className="bottom-grid">
                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">Inventory</p>
                      <h2>Tracked Games</h2>
                    </div>
                    <span className="section-meta">{filteredGames.length} visible</span>
                  </div>
                  <div className="table-scroll">
                    <table className="games-table interactive-table">
                      <thead>
                        <tr>
                          <th>Title</th>
                          <th>Console</th>
                          <th>Match Quality</th>
                          <th>Year</th>
                          <th>Developer</th>
                          <th>Metadata</th>
                          <th>ROMs</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredGames.length === 0 ? (
                          <tr>
                            <td colSpan={7} className="empty-cell">
                              No games match the current filters.
                            </td>
                          </tr>
                        ) : null}
                        {filteredGames.slice(0, 12).map((game) => (
                          <tr
                            key={game.id}
                            className={selection?.type === "game" && selection.value.id === game.id ? "row-selected" : ""}
                            onClick={() => setSelection({ type: "game", value: game })}
                          >
                            <td>
                              <strong>{game.title}</strong>
                            </td>
                            <td>{game.console_slug}</td>
                            <td>
                              <span className={`provenance-badge provenance-${game.best_match_provenance ?? "none"}`}>
                                {formatMatchBadge(game.best_match_provenance)}
                              </span>
                              <div className="provenance-metrics">
                                <span>Hash {game.hash_verified_roms}</span>
                                <span>Fallback {game.title_fallback_roms}</span>
                              </div>
                            </td>
                            <td>{game.release_year ?? "-"}</td>
                            <td>{game.developer ?? "-"}</td>
                            <td>{game.metadata_count}</td>
                            <td>{game.rom_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </article>

                <article className="panel">
                  <div className="section-header">
                    <div>
                      <p className="eyebrow">ROM Files</p>
                      <h2>File Inventory</h2>
                    </div>
                    <span className="section-meta">{filteredRoms.length} visible</span>
                  </div>
                  <div className="table-scroll">
                    <table className="games-table rom-table interactive-table">
                      <thead>
                        <tr>
                          <th>File</th>
                          <th>Game</th>
                          <th>Console</th>
                          <th>Provenance</th>
                          <th>Size</th>
                          <th>SHA1</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredRoms.length === 0 ? (
                          <tr>
                            <td colSpan={6} className="empty-cell">
                              No ROM files match the current filters.
                            </td>
                          </tr>
                        ) : null}
                        {filteredRoms.slice(0, 10).map((rom) => (
                          <tr
                            key={rom.id}
                            className={selection?.type === "rom" && selection.value.id === rom.id ? "row-selected" : ""}
                            onClick={() => setSelection({ type: "rom", value: rom })}
                          >
                            <td>
                              <strong>{rom.file_name}</strong>
                              <div className="rom-subline">{rom.relative_path}</div>
                            </td>
                            <td>{rom.game_title ?? "Unmatched"}</td>
                            <td>{rom.console_slug ?? "-"}</td>
                            <td>
                              <span className={`provenance-badge provenance-${rom.match_provenance ?? "none"}`}>
                                {formatRomProvenance(rom.match_provenance)}
                              </span>
                            </td>
                            <td>{formatSize(rom.size_bytes)}</td>
                            <td className="hash-cell">{rom.sha1 ? rom.sha1.slice(0, 12) : "-"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </article>
              </section>
            </section>

            <aside className="detail-drawer">
              <section className="panel drawer-panel">
                <div className="section-header">
                  <div>
                    <p className="eyebrow">Inspector</p>
                    <h2>{selection ? "Selected Item" : "Nothing Selected"}</h2>
                  </div>
                  {selection ? (
                    <button className="drawer-close" type="button" onClick={() => setSelection(null)}>
                      Close
                    </button>
                  ) : null}
                </div>

                {!selection ? (
                  <p className="muted-copy">
                    Select a game or ROM row to inspect hashes, provenance, linkage, and current review context.
                  </p>
                ) : null}

                {selection?.type === "game" ? (
                  <div className="drawer-stack">
                    <div className="drawer-actions">
                      <button className="filter-chip filter-chip-active" type="button" onClick={handleQueueDownload}>
                        Queue Download
                      </button>
                      <button className="filter-chip" type="button" onClick={handleShowDuplicates}>
                        Show Duplicates
                      </button>
                    </div>
                    <div>
                      <p className="drawer-label">Title</p>
                      <strong className="drawer-title">{selection.value.title}</strong>
                    </div>
                    <div className="drawer-grid">
                      <div>
                        <p className="drawer-label">Console</p>
                        <span>{selection.value.console_slug}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Match Quality</p>
                        <span className={`provenance-badge provenance-${selection.value.best_match_provenance ?? "none"}`}>
                          {formatMatchBadge(selection.value.best_match_provenance)}
                        </span>
                      </div>
                      <div>
                        <p className="drawer-label">Metadata Records</p>
                        <span>{selection.value.metadata_count}</span>
                      </div>
                      <div>
                        <p className="drawer-label">ROM Count</p>
                        <span>{selection.value.rom_count}</span>
                      </div>
                    </div>
                    <div className="drawer-grid">
                      <div>
                        <p className="drawer-label">Hash Verified</p>
                        <span>{selection.value.hash_verified_roms}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Fallback</p>
                        <span>{selection.value.title_fallback_roms}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Unmatched</p>
                        <span>{selection.value.unmatched_roms}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Developer</p>
                        <span>{selection.value.developer ?? "-"}</span>
                      </div>
                    </div>
                  </div>
                ) : null}

                {selection?.type === "rom" ? (
                  <div className="drawer-stack">
                    <div className="drawer-actions">
                      <button className="filter-chip filter-chip-active" type="button" onClick={handleQueueDownload}>
                        Queue Download
                      </button>
                      <button className="filter-chip" type="button" onClick={handleShowDuplicates}>
                        Show Duplicates
                      </button>
                      <button className="filter-chip" type="button" onClick={handleCopyHash}>
                        Copy Hash
                      </button>
                    </div>
                    <div>
                      <p className="drawer-label">File</p>
                      <strong className="drawer-title">{selection.value.file_name}</strong>
                      <p className="rom-subline">{selection.value.relative_path}</p>
                    </div>
                    <div className="drawer-grid">
                      <div>
                        <p className="drawer-label">Linked Game</p>
                        <span>{selection.value.game_title ?? "Unmatched"}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Console</p>
                        <span>{selection.value.console_slug ?? "-"}</span>
                      </div>
                      <div>
                        <p className="drawer-label">Provenance</p>
                        <span className={`provenance-badge provenance-${selection.value.match_provenance ?? "none"}`}>
                          {formatRomProvenance(selection.value.match_provenance)}
                        </span>
                      </div>
                      <div>
                        <p className="drawer-label">Size</p>
                        <span>{formatSize(selection.value.size_bytes)}</span>
                      </div>
                    </div>
                    <div className="drawer-hashes">
                      <div>
                        <p className="drawer-label">SHA1</p>
                        <code>{selection.value.sha1 ?? "-"}</code>
                      </div>
                      <div>
                        <p className="drawer-label">MD5</p>
                        <code>{selection.value.md5 ?? "-"}</code>
                      </div>
                      <div>
                        <p className="drawer-label">CRC32</p>
                        <code>{selection.value.crc32 ?? "-"}</code>
                      </div>
                      <div>
                        <p className="drawer-label">Path</p>
                        <code>{selection.value.file_path}</code>
                      </div>
                    </div>
                  </div>
                ) : null}
              </section>
            </aside>
          </section>
        </>
      ) : null}
    </main>
  );
}
