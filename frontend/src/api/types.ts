export type LibrarySummaryResponse = {
  total_roms: number;
  matched_roms: number;
  unmatched_roms: number;
  duplicate_groups: number;
  duplicate_files: number;
  region_issues: number;
  warnings: string[];
  consoles: ConsoleStats[];
};

export type ConsoleStats = {
  console_slug: string;
  console_name: string;
  total_games: number;
  matched_files: number;
  missing_titles: number;
  duplicate_groups: number;
};

export type ConsoleResource = {
  id: number;
  slug: string;
  name: string;
  root_count: number;
  game_count: number;
};

export type GameResource = {
  id: number;
  console_slug: string;
  title: string;
  normalized_title: string;
  release_year: number | null;
  developer: string | null;
  publisher: string | null;
  genre: string | null;
  region_summary: string | null;
  version_summary: string | null;
  metadata_count: number;
  rom_count: number;
  best_match_provenance: string | null;
  hash_verified_roms: number;
  title_fallback_roms: number;
  unmatched_roms: number;
};

export type RomFileResource = {
  id: number;
  file_name: string;
  file_path: string;
  relative_path: string;
  console_slug: string | null;
  game_title: string | null;
  size_bytes: number;
  crc32: string | null;
  md5: string | null;
  sha1: string | null;
  match_provenance: string | null;
  is_unmatched: boolean;
};

export type JobRunResource = {
  id: number;
  job_type: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  message: string | null;
};

export type DuplicateAnalysisResponse = {
  summary: {
    total_files: number;
    duplicate_groups: number;
    duplicate_files: number;
    flagged_region_issues: number;
  };
  groups: Array<{
    group_key: string;
    console_slug: string | null;
    title: string;
    preferred_file_path: string | null;
    candidates: Array<{
      file_path: string;
      file_name: string;
      console_slug: string | null;
      normalized_title: string;
      regions: string[];
      versions: string[];
      dump_flags: string[];
      preference_score: number;
      is_preferred_copy: boolean;
    }>;
  }>;
  region_issues: Array<{
    file_path: string;
    file_name: string;
    console_slug: string | null;
    normalized_title: string;
    regions: string[];
    dump_flags: string[];
    issue_types: string[];
  }>;
};

export type DownloadQueueResponse = {
  summary: {
    total: number;
    queued: number;
    grabbed: number;
    completed: number;
    failed: number;
  };
  clients: string[];
  indexers: string[];
  items: Array<{
    id: number;
    game_id: number | null;
    title: string;
    console_slug: string | null;
    status: string;
    source_type: string;
    indexer_name: string | null;
    download_client_name: string | null;
    release_name: string | null;
    size_bytes: number | null;
    error_message: string | null;
    requested_at: string | null;
    completed_at: string | null;
  }>;
};

export type QueueEnqueueResponse = {
  item: {
    id: number;
    title: string;
    console_slug: string | null;
    status: string;
  };
};
