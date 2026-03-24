from __future__ import annotations

from pathlib import Path
import re
import xml.etree.ElementTree as ET

from app.schemas.dat import DatGameEntry, DatImportResult, DatImportSummary, RomHashInfo


REGION_TOKENS = {
    "usa": "USA",
    "us": "USA",
    "world": "World",
    "europe": "Europe",
    "eu": "Europe",
    "japan": "Japan",
    "jp": "Japan",
    "asia": "Asia",
    "france": "France",
    "germany": "Germany",
    "spain": "Spain",
    "italy": "Italy",
    "australia": "Australia",
    "korea": "Korea",
    "brazil": "Brazil",
    "canada": "Canada",
}

VERSION_PREFIXES = ("rev ", "revision ", "v", "ver ", "version ")
DUMP_FLAG_PATTERN = re.compile(r"\[(.*?)\]")
TAG_PATTERN = re.compile(r"\((.*?)\)")


class DatParser:
    def parse_file(self, dat_path: str | Path) -> DatImportResult:
        path = Path(dat_path)
        root = ET.fromstring(path.read_text(encoding="utf-8"))
        return self._parse_root(root)

    def parse_string(self, xml_text: str) -> DatImportResult:
        root = ET.fromstring(xml_text)
        return self._parse_root(root)

    def _parse_root(self, root: ET.Element) -> DatImportResult:
        header = root.find("header")
        summary = DatImportSummary(
            source_name=self._find_text(header, "name"),
            source_description=self._find_text(header, "description"),
            source_version=self._find_text(header, "version"),
        )

        games: list[DatGameEntry] = []
        for node in root.findall("game") + root.findall("machine"):
            games.append(self._parse_game(node, summary.source_name))

        summary.total_games = len(games)
        summary.total_roms = sum(len(game.roms) for game in games)
        return DatImportResult(summary=summary, games=games)

    def _parse_game(self, node: ET.Element, source_name: str | None) -> DatGameEntry:
        name = node.attrib.get("name", "").strip()
        description = self._find_text(node, "description") or None
        title = description or name
        tags = self._extract_tags(title)

        roms = [
            RomHashInfo(
                name=rom.attrib.get("name", ""),
                size=self._to_int(rom.attrib.get("size")),
                crc=rom.attrib.get("crc"),
                md5=rom.attrib.get("md5"),
                sha1=rom.attrib.get("sha1"),
                status=rom.attrib.get("status"),
            )
            for rom in node.findall("rom")
        ]

        return DatGameEntry(
            source_id=name or title,
            title=self._strip_tags(title),
            description=description,
            source_name=source_name,
            console_hint=self._find_text(node, "category"),
            year=self._find_text(node, "year"),
            manufacturer=self._find_text(node, "manufacturer"),
            category=self._find_text(node, "genre") or self._find_text(node, "category"),
            regions=tags["regions"],
            versions=tags["versions"],
            dump_flags=tags["flags"],
            roms=roms,
        )

    def _extract_tags(self, title: str) -> dict[str, list[str]]:
        regions: list[str] = []
        versions: list[str] = []
        flags: list[str] = []

        # DAT names mix semantic release data in parenthetical tags and dump
        # quality markers in bracket tags, so parsing them separately keeps the
        # future matching pipeline deterministic.
        for tag_text in TAG_PATTERN.findall(title):
            for token in [part.strip() for part in tag_text.split(",")]:
                normalized = token.lower()
                if normalized in REGION_TOKENS:
                    regions.append(REGION_TOKENS[normalized])
                    continue

                if normalized.startswith(VERSION_PREFIXES):
                    versions.append(token)

        for tag_text in DUMP_FLAG_PATTERN.findall(title):
            for token in [part.strip() for part in tag_text.split(",")]:
                if token:
                    flags.append(token)

        return {
            "regions": _unique_preserve_order(regions),
            "versions": _unique_preserve_order(versions),
            "flags": _unique_preserve_order(flags),
        }

    @staticmethod
    def _strip_tags(value: str) -> str:
        without_parenthetical = TAG_PATTERN.sub("", value)
        without_flags = DUMP_FLAG_PATTERN.sub("", without_parenthetical)
        return re.sub(r"\s{2,}", " ", without_flags).strip()

    @staticmethod
    def _find_text(node: ET.Element | None, tag: str) -> str | None:
        if node is None:
            return None
        child = node.find(tag)
        if child is None or child.text is None:
            return None
        return child.text.strip() or None

    @staticmethod
    def _to_int(value: str | None) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            return None


def _unique_preserve_order(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
