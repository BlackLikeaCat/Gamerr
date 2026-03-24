from app.services.dat.parser import DatParser


NOINTRO_SAMPLE = """
<datafile>
  <header>
    <name>No-Intro Nintendo - NES</name>
    <description>Nintendo Entertainment System</description>
    <version>2026-03-23</version>
  </header>
  <game name="Super Mario Bros. (USA)">
    <description>Super Mario Bros. (USA)</description>
    <year>1985</year>
    <manufacturer>Nintendo</manufacturer>
    <rom name="Super Mario Bros. (USA).nes" size="40976" crc="3337ec46" md5="811b027eaf99c2def7b933c5208636de" sha1="4a4c76e4c6b0a3be75d4e6e02f40f21d1a7cf0d1" />
  </game>
</datafile>
""".strip()


REDUMP_SAMPLE = """
<datafile>
  <header>
    <name>Redump - Sony - PlayStation</name>
    <description>Sony PlayStation discs</description>
    <version>2026-01-01</version>
  </header>
  <machine name="Tekken 3 (Europe) (Rev 1) [b]">
    <description>Tekken 3 (Europe) (Rev 1) [b]</description>
    <manufacturer>Namco</manufacturer>
    <rom name="Tekken 3 (Europe) (Rev 1) [b].bin" size="712345678" sha1="abcd" status="verified" />
  </machine>
</datafile>
""".strip()


def test_parser_reads_nointro_style_dat() -> None:
    result = DatParser().parse_string(NOINTRO_SAMPLE)

    assert result.summary.source_name == "No-Intro Nintendo - NES"
    assert result.summary.total_games == 1
    assert result.summary.total_roms == 1
    assert result.games[0].title == "Super Mario Bros."
    assert result.games[0].regions == ["USA"]
    assert result.games[0].year == "1985"
    assert result.games[0].manufacturer == "Nintendo"
    assert result.games[0].roms[0].crc == "3337ec46"


def test_parser_reads_machine_nodes_and_flags() -> None:
    result = DatParser().parse_string(REDUMP_SAMPLE)

    game = result.games[0]
    assert result.summary.source_name == "Redump - Sony - PlayStation"
    assert game.title == "Tekken 3"
    assert game.regions == ["Europe"]
    assert game.versions == ["Rev 1"]
    assert game.dump_flags == ["b"]
    assert game.roms[0].status == "verified"
