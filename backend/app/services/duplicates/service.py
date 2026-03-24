from __future__ import annotations

from collections import defaultdict
import re

from app.core.config import AppSettings
from app.schemas.duplicates import (
    DuplicateAnalysisResponse,
    DuplicateAnalysisSummary,
    DuplicateCandidate,
    DuplicateGroup,
    RegionIssue,
)
from app.schemas.scanner import ScanResponse, ScannedRom


TAG_PATTERN = re.compile(r"\((.*?)\)")
FLAG_PATTERN = re.compile(r"\[(.*?)\]")
REGION_ALIASES = {
    "usa": "USA",
    "us": "USA",
    "world": "World",
    "europe": "Europe",
    "eu": "Europe",
    "japan": "Japan",
    "jp": "Japan",
    "asia": "Asia",
    "australia": "Australia",
    "france": "France",
    "germany": "Germany",
    "spain": "Spain",
    "italy": "Italy",
    "korea": "Korea",
    "brazil": "Brazil",
}
VERSION_PREFIXES = ("rev ", "revision ", "v", "ver ", "version ")
UNWANTED_FLAGS = {"b", "o", "proto", "beta", "demo", "sample", "hack", "pirate", "trainer"}


class DuplicateDetector:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.region_priority = {
            region: index
            for index, region in enumerate(settings.preferences.preferred_regions)
        }

    def analyze(self, scan_response: ScanResponse) -> DuplicateAnalysisResponse:
        grouped: dict[str, list[DuplicateCandidate]] = defaultdict(list)
        region_issues: list[RegionIssue] = []

        for rom in scan_response.roms:
            analysis = self._analyze_rom_name(rom)
            group_key = f"{rom.console_slug or 'unknown'}::{analysis.normalized_title.lower()}"
            grouped[group_key].append(analysis)

            issues = self._build_region_issue(rom, analysis)
            if issues:
                region_issues.append(issues)

        duplicate_groups: list[DuplicateGroup] = []
        duplicate_file_count = 0
        for group_key, candidates in grouped.items():
            if len(candidates) < 2:
                continue

            ranked_candidates = sorted(
                candidates,
                key=lambda item: (item.preference_score, item.file_name.lower()),
                reverse=True,
            )
            preferred_path = ranked_candidates[0].file_path if ranked_candidates else None
            for index, candidate in enumerate(ranked_candidates):
                candidate.is_preferred_copy = index == 0

            duplicate_groups.append(
                DuplicateGroup(
                    group_key=group_key,
                    console_slug=ranked_candidates[0].console_slug,
                    title=ranked_candidates[0].normalized_title,
                    preferred_file_path=preferred_path,
                    candidates=ranked_candidates,
                )
            )
            duplicate_file_count += len(ranked_candidates)

        summary = DuplicateAnalysisSummary(
            total_files=len(scan_response.roms),
            duplicate_groups=len(duplicate_groups),
            duplicate_files=duplicate_file_count,
            flagged_region_issues=len(region_issues),
        )
        return DuplicateAnalysisResponse(
            summary=summary,
            groups=duplicate_groups,
            region_issues=region_issues,
        )

    def _analyze_rom_name(self, rom: ScannedRom) -> DuplicateCandidate:
        base_name = PathLike.name_without_extension(rom.file_name)
        regions: list[str] = []
        versions: list[str] = []
        dump_flags: list[str] = []

        # ROM scene naming mixes release metadata into parenthetical tags and
        # dump-quality markers into bracket tags. Keeping the extraction logic
        # explicit here avoids brittle duplicate grouping later.
        for tag in TAG_PATTERN.findall(base_name):
            for token in [part.strip() for part in tag.split(",")]:
                normalized = token.lower()
                if normalized in REGION_ALIASES:
                    regions.append(REGION_ALIASES[normalized])
                elif normalized.startswith(VERSION_PREFIXES):
                    versions.append(token)

        for tag in FLAG_PATTERN.findall(base_name):
            for token in [part.strip() for part in tag.split(",")]:
                if token:
                    dump_flags.append(token)

        normalized_title = FLAG_PATTERN.sub("", TAG_PATTERN.sub("", base_name))
        normalized_title = re.sub(r"\s{2,}", " ", normalized_title).strip()
        preference_score = self._score_candidate(regions, dump_flags)

        return DuplicateCandidate(
            file_path=rom.file_path,
            file_name=rom.file_name,
            console_slug=rom.console_slug,
            normalized_title=normalized_title,
            regions=_unique(regions),
            versions=_unique(versions),
            dump_flags=_unique(dump_flags),
            preference_score=preference_score,
        )

    def _score_candidate(self, regions: list[str], dump_flags: list[str]) -> int:
        score = 0
        if regions:
            first_region = regions[0]
            if first_region in self.region_priority:
                score += 100 - self.region_priority[first_region]
        else:
            score += 5

        lowered_flags = {flag.lower() for flag in dump_flags}
        score -= len(lowered_flags.intersection(UNWANTED_FLAGS)) * 50
        return score

    def _build_region_issue(self, rom: ScannedRom, analysis: DuplicateCandidate) -> RegionIssue | None:
        issue_types: list[str] = []
        if analysis.regions and self.settings.preferences.preferred_regions:
            top_region = analysis.regions[0]
            if top_region != self.settings.preferences.preferred_regions[0]:
                issue_types.append("non_preferred_region")

        if any(flag.lower() in UNWANTED_FLAGS for flag in analysis.dump_flags):
            issue_types.append("dump_flag")

        if not issue_types:
            return None

        return RegionIssue(
            file_path=rom.file_path,
            file_name=rom.file_name,
            console_slug=rom.console_slug,
            normalized_title=analysis.normalized_title,
            regions=analysis.regions,
            dump_flags=analysis.dump_flags,
            issue_types=issue_types,
        )


class PathLike:
    @staticmethod
    def name_without_extension(file_name: str) -> str:
        suffix_start = file_name.rfind(".")
        if suffix_start == -1:
            return file_name
        return file_name[:suffix_start]


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
