from app.core.config import AppConfig, AppSettings, LibraryConfig, PreferencesConfig
from app.schemas.scanner import ScanResponse, ScannedRom, ScanSummary
from app.services.duplicates.service import DuplicateDetector


def test_duplicate_detector_groups_variants_and_prefers_configured_region() -> None:
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(),
        preferences=PreferencesConfig(preferred_regions=["USA", "World", "Europe"]),
    )

    scan_response = ScanResponse(
        summary=ScanSummary(total_files=3, matched_files=3),
        roms=[
            ScannedRom(
                file_path="/roms/nes/Super Mario Bros. (USA).nes",
                root_name="NES",
                file_name="Super Mario Bros. (USA).nes",
                relative_path="Super Mario Bros. (USA).nes",
                extension=".nes",
                size_bytes=40976,
                console_slug="nes",
            ),
            ScannedRom(
                file_path="/roms/nes/Super Mario Bros. (Europe).nes",
                root_name="NES",
                file_name="Super Mario Bros. (Europe).nes",
                relative_path="Super Mario Bros. (Europe).nes",
                extension=".nes",
                size_bytes=40976,
                console_slug="nes",
            ),
            ScannedRom(
                file_path="/roms/nes/Super Mario Bros. (USA) [b].nes",
                root_name="NES",
                file_name="Super Mario Bros. (USA) [b].nes",
                relative_path="Super Mario Bros. (USA) [b].nes",
                extension=".nes",
                size_bytes=40976,
                console_slug="nes",
            ),
        ],
    )

    result = DuplicateDetector(settings).analyze(scan_response)

    assert result.summary.duplicate_groups == 1
    assert result.summary.duplicate_files == 3
    assert result.groups[0].preferred_file_path == "/roms/nes/Super Mario Bros. (USA).nes"
    assert result.groups[0].candidates[0].is_preferred_copy is True
    assert any(issue.file_path.endswith("(Europe).nes") for issue in result.region_issues)
    assert any("dump_flag" in issue.issue_types for issue in result.region_issues)


def test_duplicate_detector_ignores_singletons() -> None:
    settings = AppSettings(
        app=AppConfig(),
        library=LibraryConfig(),
        preferences=PreferencesConfig(preferred_regions=["USA"]),
    )

    scan_response = ScanResponse(
        summary=ScanSummary(total_files=1, matched_files=1),
        roms=[
            ScannedRom(
                file_path="/roms/genesis/Sonic the Hedgehog (USA).bin",
                root_name="Genesis",
                file_name="Sonic the Hedgehog (USA).bin",
                relative_path="Sonic the Hedgehog (USA).bin",
                extension=".bin",
                size_bytes=524288,
                console_slug="genesis",
            )
        ],
    )

    result = DuplicateDetector(settings).analyze(scan_response)

    assert result.summary.duplicate_groups == 0
    assert result.groups == []
    assert result.region_issues == []
