from collections import Counter
import logging
from pathlib import Path

from app.core.config import AppSettings, ConsoleConfig, LibraryRootConfig
from app.schemas.scanner import ScanResponse, ScannedRom, ScanSummary
from app.services.matcher import _normalize_title_from_name


logger = logging.getLogger(__name__)


class LibraryScanner:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        self.console_lookup = self._build_console_lookup()
        self.allowed_extensions = {
            extension.lower()
            for console in settings.library.consoles.values()
            for extension in console.extensions
        }

    def scan(self) -> ScanResponse:
        roms: list[ScannedRom] = []
        warnings: list[str] = []
        by_console: Counter[str] = Counter()
        skipped_files = 0

        for root in self.settings.library.roots:
            root_path = Path(root.path)
            if not root_path.exists():
                warning = f"Library root does not exist: {root.path}"
                warnings.append(warning)
                logger.warning(warning)
                continue

            for file_path in root_path.rglob("*"):
                if not file_path.is_file():
                    continue

                extension = file_path.suffix.lower()
                if extension not in self.allowed_extensions:
                    skipped_files += 1
                    continue

                scanned = self._scan_file(root, file_path)
                roms.append(scanned)
                if scanned.console_slug:
                    by_console[scanned.console_slug] += 1

        matched_files = sum(1 for item in roms if item.console_slug)
        summary = ScanSummary(
            total_files=len(roms),
            matched_files=matched_files,
            unmatched_files=len(roms) - matched_files,
            skipped_files=skipped_files,
            by_console=dict(by_console),
        )
        return ScanResponse(summary=summary, roms=roms, warnings=warnings)

    def _scan_file(self, root: LibraryRootConfig, file_path: Path) -> ScannedRom:
        relative_path = file_path.relative_to(root.path)
        console_slug, detection_source = self._detect_console(root, file_path, file_path.suffix.lower())
        console_name = self.settings.library.consoles[console_slug].name if console_slug else None

        return ScannedRom(
            file_path=str(file_path),
            root_name=root.name,
            file_name=file_path.name,
            relative_path=str(relative_path),
            extension=file_path.suffix.lower(),
            size_bytes=file_path.stat().st_size,
            console_slug=console_slug,
            console_name=console_name,
            detection_source=detection_source,
            normalized_title=_normalize_title_from_name(file_path.name),
        )

    def _detect_console(
        self,
        root: LibraryRootConfig,
        file_path: Path,
        extension: str,
    ) -> tuple[str | None, str | None]:
        if root.console and root.console in self.settings.library.consoles:
            return root.console, "root_override"

        directory_tokens = [part.lower() for part in file_path.parts]
        for token in directory_tokens:
            if token in self.console_lookup["folders"]:
                return self.console_lookup["folders"][token], "folder_name"

        if extension in self.console_lookup["extensions"]:
            return self.console_lookup["extensions"][extension], "extension"

        return None, None

    def _build_console_lookup(self) -> dict[str, dict[str, str]]:
        folder_lookup: dict[str, str] = {}
        extension_lookup: dict[str, str] = {}

        for slug, console in self.settings.library.consoles.items():
            self._register_console_folders(folder_lookup, slug, console)
            for extension in console.extensions:
                extension_lookup.setdefault(extension.lower(), slug)

        return {"folders": folder_lookup, "extensions": extension_lookup}

    @staticmethod
    def _register_console_folders(folder_lookup: dict[str, str], slug: str, console: ConsoleConfig) -> None:
        for value in [console.name, *console.aliases, *console.folder_names]:
            normalized = value.strip().lower()
            if normalized:
                folder_lookup.setdefault(normalized, slug)
