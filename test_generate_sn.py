import csv

import pytest

from generate_sn import (
    CSV_FIELDS,
    build_rows,
    check_code,
    display_sn,
    display_sn_line1,
    display_sn_line2,
    display_sn_single,
    iso_yyww,
    main,
    make_sn,
    validate_sn,
    write_csv,
)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        rows = list(reader)
        return reader.fieldnames, rows


def test_j1_check_code_and_full_sn():
    assert check_code("J126310001") == "N"
    assert make_sn("J1", "2631", 1) == "J126310001N"


def test_dm_sn_generation_and_validation():
    sn = make_sn("DM", "2631", 1)

    assert sn == "DM263100015"
    assert validate_sn(sn) is True


def test_validate_display_sn_with_hyphens():
    assert validate_sn("J1-2631-0001-N") is True


def test_validate_bad_check_code():
    assert validate_sn("J126310001X") is False


def test_iso_yyww_uses_iso_calendar():
    assert iso_yyww("2026-07-27") == (2026, 31, "2631")


def test_invalid_tt_raises():
    with pytest.raises(ValueError, match="Invalid TT"):
        make_sn("S1", "2631", 1)


def test_serial_over_9999_raises():
    with pytest.raises(ValueError, match="serial_no"):
        make_sn("J1", "2631", 10000)


def test_two_line_display_fields_for_flag_label():
    sn = make_sn("J1", "2631", 3)

    assert sn == "J126310003G"
    assert display_sn(sn) == "J1-2631\n0003-G"
    assert display_sn_single(sn) == "J1-2631-0003-G"
    assert display_sn_line1(sn) == "J1-2631"
    assert display_sn_line2(sn) == "0003-G"

    rows = build_rows(
        [("J1", 1)],
        iso_year=2026,
        iso_week=31,
        yyww="2631",
        start=3,
        created_at="2026-07-27T00:00:00",
        batch_id="TWOLINE-2631-001",
    )
    row = rows[0]
    assert row["display_sn"] == "J1-2631\n0003-G"
    assert row["display_sn_single"] == "J1-2631-0003-G"
    assert row["display_sn_line1"] == "J1-2631"
    assert row["display_sn_line2"] == "0003-G"
    assert row["qr_payload"] == row["sn"]
    assert "\n" not in row["qr_payload"]
    assert "-" not in row["qr_payload"]


def test_output_csv_fields_complete(tmp_path):
    output_path = tmp_path / "sn.csv"

    exit_code = main(
        [
            "--date",
            "2026-07-27",
            "--type",
            "J1",
            "--count",
            "2",
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    fieldnames, rows = read_csv(output_path)

    assert fieldnames == CSV_FIELDS
    assert len(rows) == 2
    assert rows[0]["sn"] == "J126310001N"
    assert rows[0]["display_sn"] == "J1-2631\n0001-N"
    assert rows[0]["display_sn_single"] == "J1-2631-0001-N"
    assert rows[0]["display_sn_line1"] == "J1-2631"
    assert rows[0]["display_sn_line2"] == "0001-N"
    assert rows[0]["qr_payload"] == rows[0]["sn"]
    assert rows[0]["status"] == "GENERATED"
    assert rows[0]["batch_id"].startswith("BATCH-2631-20260727-")


def test_csv_roundtrip_preserves_display_sn_newline(tmp_path):
    output_path = tmp_path / "sn_twoline.csv"
    rows = build_rows(
        [("J1", 1)],
        iso_year=2026,
        iso_week=31,
        yyww="2631",
        start=3,
        created_at="2026-07-27T00:00:00",
        batch_id="TWOLINE-2631-001",
    )
    write_csv(rows, output_path)

    fieldnames, read_rows = read_csv(output_path)

    assert fieldnames == CSV_FIELDS
    assert read_rows[0]["sn"] == "J126310003G"
    assert read_rows[0]["display_sn"] == "J1-2631\n0003-G"
    assert read_rows[0]["display_sn_single"] == "J1-2631-0003-G"
    assert read_rows[0]["display_sn_line1"] == "J1-2631"
    assert read_rows[0]["display_sn_line2"] == "0003-G"


def test_duplicate_sn_generation_is_rejected():
    with pytest.raises(ValueError, match="Duplicate SN"):
        build_rows(
            [("J1", 1), ("J1", 1)],
            iso_year=2026,
            iso_week=31,
            yyww="2631",
            start=1,
            created_at="2026-07-27T00:00:00",
        )


def test_registry_is_created_when_missing(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    output_path = tmp_path / "sn_batch_001.csv"

    exit_code = main(
        [
            "--date",
            "2026-07-27",
            "--types",
            "J1:2,J2:2,DM:1",
            "--registry",
            str(registry_path),
            "--output",
            str(output_path),
            "--batch-id",
            "PILOT-2631-001",
        ]
    )

    assert exit_code == 0
    assert registry_path.exists()
    registry_fields, registry_rows = read_csv(registry_path)
    output_fields, output_rows = read_csv(output_path)
    assert registry_fields == CSV_FIELDS
    assert output_fields == CSV_FIELDS
    assert registry_rows == output_rows
    assert len(registry_rows) == 5
    assert registry_rows[0]["batch_id"] == "PILOT-2631-001"


def test_registry_auto_continues_serials_without_repeats(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    output_001 = tmp_path / "sn_batch_001.csv"
    output_002 = tmp_path / "sn_batch_002.csv"

    main(
        [
            "--date",
            "2026-07-27",
            "--types",
            "J1:2,J2:2,DM:1",
            "--registry",
            str(registry_path),
            "--output",
            str(output_001),
            "--batch-id",
            "PILOT-2631-001",
        ]
    )
    main(
        [
            "--date",
            "2026-07-27",
            "--types",
            "J1:2,J2:2,DM:1",
            "--registry",
            str(registry_path),
            "--output",
            str(output_002),
            "--batch-id",
            "PILOT-2631-002",
        ]
    )

    _, second_rows = read_csv(output_002)
    assert [row["serial_no"] for row in second_rows if row["tt"] == "J1"] == [
        "0003",
        "0004",
    ]
    assert [row["serial_no"] for row in second_rows if row["tt"] == "J2"] == [
        "0003",
        "0004",
    ]
    assert [row["serial_no"] for row in second_rows if row["tt"] == "DM"] == ["0002"]

    _, registry_rows = read_csv(registry_path)
    registry_sns = [row["sn"] for row in registry_rows]
    assert len(registry_rows) == 10
    assert len(registry_sns) == len(set(registry_sns))


def test_explicit_start_conflicts_with_registry(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    output_001 = tmp_path / "sn_batch_001.csv"
    output_002 = tmp_path / "sn_batch_002.csv"

    main(
        [
            "--date",
            "2026-07-27",
            "--type",
            "J1",
            "--count",
            "2",
            "--registry",
            str(registry_path),
            "--output",
            str(output_001),
        ]
    )

    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--date",
                "2026-07-27",
                "--type",
                "J1",
                "--count",
                "1",
                "--start",
                "1",
                "--registry",
                str(registry_path),
                "--output",
                str(output_002),
            ]
        )

    assert exc_info.value.code == 2
    assert not output_002.exists()
    _, registry_rows = read_csv(registry_path)
    assert len(registry_rows) == 2


def test_dry_run_does_not_write_registry(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    preview_path = tmp_path / "sn_preview.csv"

    exit_code = main(
        [
            "--date",
            "2026-07-27",
            "--type",
            "J1",
            "--count",
            "1",
            "--registry",
            str(registry_path),
            "--output",
            str(preview_path),
            "--batch-id",
            "DRY-2631-001",
            "--dry-run",
        ]
    )

    assert exit_code == 0
    assert not registry_path.exists()
    fieldnames, preview_rows = read_csv(preview_path)
    assert fieldnames == CSV_FIELDS
    assert preview_rows[0]["status"] == "PREVIEW"
    assert preview_rows[0]["batch_id"] == "DRY-2631-001"


def test_registry_duplicate_sn_is_rejected(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    output_path = tmp_path / "sn_batch.csv"
    rows = build_rows(
        [("J1", 1)],
        iso_year=2026,
        iso_week=31,
        yyww="2631",
        start=1,
        created_at="2026-07-27T00:00:00",
        batch_id="PILOT-2631-001",
    )
    write_csv(rows + rows, registry_path)

    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--date",
                "2026-07-27",
                "--type",
                "J1",
                "--count",
                "1",
                "--registry",
                str(registry_path),
                "--output",
                str(output_path),
            ]
        )

    assert exc_info.value.code == 2
    assert not output_path.exists()


def test_registry_missing_fields_is_rejected(tmp_path):
    registry_path = tmp_path / "sn_master.csv"
    output_path = tmp_path / "sn_batch.csv"
    registry_path.write_text("sn,tt,yyww\nJ126310001N,J1,2631\n", encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--date",
                "2026-07-27",
                "--type",
                "J1",
                "--count",
                "1",
                "--registry",
                str(registry_path),
                "--output",
                str(output_path),
            ]
        )

    assert exc_info.value.code == 2
    assert not output_path.exists()
