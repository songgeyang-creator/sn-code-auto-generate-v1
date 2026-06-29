#!/usr/bin/env python3
"""Generate product SN codes for sensors and demodulators."""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime
from pathlib import Path
from typing import Iterable


CHECK_CHARSET = "0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CHECK_WEIGHTS = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
VALID_TYPES = {
    "J1": "SENSOR",
    "J2": "SENSOR",
    "J3": "SENSOR",
    "J4": "SENSOR",
    "J5": "SENSOR",
    "J6": "SENSOR",
    "J7": "SENSOR",
    "DM": "DEMODULATOR",
}
CSV_FIELDS = [
    "sn",
    "display_sn",
    "display_sn_single",
    "display_sn_line1",
    "display_sn_line2",
    "object_type",
    "tt",
    "iso_year",
    "iso_week",
    "yyww",
    "serial_no",
    "check_code",
    "qr_payload",
    "status",
    "batch_id",
    "created_at",
]


def normalize_sn(sn: str) -> str:
    """Remove separators and whitespace from an SN, then uppercase it."""
    return "".join(char for char in sn if char != "-" and not char.isspace()).upper()


def check_code(body: str) -> str:
    """Return the 1-character check code for a 10-character SN body."""
    if len(body) != 10:
        raise ValueError("SN body must be exactly 10 characters")

    normalized_body = body.upper()
    total = 0
    for position, char in enumerate(normalized_body):
        if char not in CHECK_CHARSET:
            raise ValueError(f"SN body contains unsupported character: {char}")
        total += CHECK_CHARSET.index(char) * CHECK_WEIGHTS[position]
    return CHECK_CHARSET[total % len(CHECK_CHARSET)]


def make_sn(tt: str, yyww: str, serial_no: int) -> str:
    """Build and return a complete SN from type, ISO year-week, and serial."""
    normalized_tt = tt.upper()
    if normalized_tt not in VALID_TYPES:
        raise ValueError(f"Invalid TT '{tt}'. Allowed values: {', '.join(VALID_TYPES)}")
    if len(yyww) != 4 or not yyww.isdigit():
        raise ValueError("YYWW must be 4 digits")

    week = int(yyww[2:])
    if week < 1 or week > 53:
        raise ValueError("YYWW week must be between 01 and 53")
    if serial_no < 1 or serial_no > 9999:
        raise ValueError("serial_no must be between 1 and 9999")

    body = f"{normalized_tt}{yyww}{serial_no:04d}"
    return f"{body}{check_code(body)}"


def validate_sn(sn: str) -> bool:
    """Return True when an SN has valid format, type, character set, and check code."""
    normalized_sn = normalize_sn(sn)
    if len(normalized_sn) != 11:
        return False
    if any(char not in CHECK_CHARSET for char in normalized_sn):
        return False

    tt = normalized_sn[:2]
    yyww = normalized_sn[2:6]
    serial = normalized_sn[6:10]
    supplied_check_code = normalized_sn[10]

    if tt not in VALID_TYPES:
        return False
    if not yyww.isdigit() or not serial.isdigit():
        return False
    week = int(yyww[2:])
    serial_no = int(serial)
    if week < 1 or week > 53 or serial_no < 1 or serial_no > 9999:
        return False

    try:
        return check_code(normalized_sn[:10]) == supplied_check_code
    except ValueError:
        return False


def iso_yyww(date_str: str) -> tuple[int, int, str]:
    """Return ISO year, ISO week, and YYWW for a YYYY-MM-DD date string."""
    try:
        target_date = date.fromisoformat(date_str)
    except ValueError as exc:
        raise ValueError("date must use YYYY-MM-DD format") from exc

    iso_year, iso_week, _ = target_date.isocalendar()
    return iso_year, iso_week, f"{iso_year % 100:02d}{iso_week:02d}"


def display_sn(sn: str) -> str:
    """Return the two-line label display form of an SN."""
    return f"{display_sn_line1(sn)}\n{display_sn_line2(sn)}"


def display_sn_single(sn: str) -> str:
    """Return the single-line label display form of an SN with hyphen separators."""
    normalized_sn = normalize_sn(sn)
    return f"{normalized_sn[:2]}-{normalized_sn[2:6]}-{normalized_sn[6:10]}-{normalized_sn[10]}"


def display_sn_line1(sn: str) -> str:
    """Return the first label text line: TT-YYWW."""
    normalized_sn = normalize_sn(sn)
    return f"{normalized_sn[:2]}-{normalized_sn[2:6]}"


def display_sn_line2(sn: str) -> str:
    """Return the second label text line: NNNN-C."""
    normalized_sn = normalize_sn(sn)
    return f"{normalized_sn[6:10]}-{normalized_sn[10]}"


def make_batch_id(yyww: str, date_str: str, now: datetime | None = None) -> str:
    """Return a default batch ID for one generation run."""
    timestamp = now or datetime.now()
    compact_date = date_str.replace("-", "")
    return f"BATCH-{yyww}-{compact_date}-{timestamp:%H%M%S}"


def parse_type_counts(args: argparse.Namespace) -> list[tuple[str, int]]:
    """Parse CLI type/count input into ordered (TT, count) pairs."""
    if args.types:
        pairs = []
        seen_types = set()
        for item in args.types.split(","):
            item = item.strip()
            if not item:
                continue
            if ":" not in item:
                raise ValueError("--types entries must use TT:COUNT format")
            tt, count_text = item.split(":", 1)
            tt = tt.strip().upper()
            if tt in seen_types:
                raise ValueError(f"Duplicate TT in --types: {tt}")
            seen_types.add(tt)
            pairs.append((tt, parse_count(count_text.strip(), f"count for {tt}")))
        if not pairs:
            raise ValueError("--types must contain at least one TT:COUNT entry")
        return pairs

    tt = args.type.upper()
    return [(tt, parse_count(str(args.count), "--count"))]


def parse_count(value: str, name: str) -> int:
    """Parse and validate a positive count."""
    try:
        count = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if count < 1:
        raise ValueError(f"{name} must be at least 1")
    return count


def build_rows(
    type_counts: Iterable[tuple[str, int]],
    iso_year: int,
    iso_week: int,
    yyww: str,
    start: int | None,
    created_at: str,
    batch_id: str = "",
    status: str = "GENERATED",
    existing_sns: set[str] | None = None,
    start_by_key: dict[tuple[str, str], int] | None = None,
) -> list[dict[str, object]]:
    """Build CSV rows for the requested type/count pairs."""
    if start is not None and (start < 1 or start > 9999):
        raise ValueError("--start must be between 1 and 9999")

    rows = []
    generated_sns = set()
    registry_sns = existing_sns or set()
    for tt, count in type_counts:
        if tt not in VALID_TYPES:
            raise ValueError(f"Invalid TT '{tt}'. Allowed values: {', '.join(VALID_TYPES)}")
        effective_start = 1 if start is None else start
        if start_by_key is not None:
            effective_start = start_by_key.get((tt, yyww), effective_start)
        if effective_start < 1 or effective_start > 9999:
            raise ValueError(f"{tt} start serial must be between 1 and 9999")
        if effective_start + count - 1 > 9999:
            raise ValueError(f"{tt} serial range exceeds 9999")

        for serial_no in range(effective_start, effective_start + count):
            sn = make_sn(tt, yyww, serial_no)
            if sn in generated_sns:
                raise ValueError(f"Duplicate SN generated: {sn}")
            if sn in registry_sns:
                raise ValueError(f"SN already exists in registry: {sn}")
            generated_sns.add(sn)

            serial_text = f"{serial_no:04d}"
            row = {
                "sn": sn,
                "display_sn": display_sn(sn),
                "display_sn_single": display_sn_single(sn),
                "display_sn_line1": display_sn_line1(sn),
                "display_sn_line2": display_sn_line2(sn),
                "object_type": VALID_TYPES[tt],
                "tt": tt,
                "iso_year": iso_year,
                "iso_week": iso_week,
                "yyww": yyww,
                "serial_no": serial_text,
                "check_code": sn[-1],
                "qr_payload": sn,
                "status": status,
                "batch_id": batch_id,
                "created_at": created_at,
            }
            rows.append(row)
    return rows


def load_registry(registry_path: Path) -> tuple[set[str], dict[tuple[str, str], int]]:
    """Read a registry CSV and return existing SNs plus max serial by TT and YYWW."""
    if not registry_path.exists():
        return set(), {}

    existing_sns = set()
    max_serial_by_key: dict[tuple[str, str], int] = {}
    with registry_path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None:
            raise ValueError(f"registry missing CSV header: {registry_path}")

        missing_fields = [field for field in CSV_FIELDS if field not in reader.fieldnames]
        if missing_fields:
            raise ValueError(
                "registry missing required fields: " + ", ".join(missing_fields)
            )

        for line_number, row in enumerate(reader, start=2):
            if not any((value or "").strip() for value in row.values()):
                continue

            sn = normalize_sn(row["sn"])
            if sn in existing_sns:
                raise ValueError(f"registry contains duplicate SN at line {line_number}: {sn}")
            if not validate_sn(sn):
                raise ValueError(f"registry contains invalid SN at line {line_number}: {sn}")

            tt = (row["tt"] or "").strip().upper()
            yyww = (row["yyww"] or "").strip()
            serial_text = (row["serial_no"] or "").strip()
            if tt != sn[:2] or yyww != sn[2:6] or serial_text != sn[6:10]:
                raise ValueError(
                    f"registry row {line_number} does not match SN components: {sn}"
                )
            if len(serial_text) != 4 or not serial_text.isdigit():
                raise ValueError(f"registry row {line_number} has invalid serial_no")

            serial_no = int(serial_text)
            key = (tt, yyww)
            max_serial_by_key[key] = max(max_serial_by_key.get(key, 0), serial_no)
            existing_sns.add(sn)

    return existing_sns, max_serial_by_key


def resolve_start_by_key(
    type_counts: Iterable[tuple[str, int]],
    yyww: str,
    explicit_start: int | None,
    max_serial_by_key: dict[tuple[str, str], int],
) -> dict[tuple[str, str], int]:
    """Resolve the starting serial for each TT and YYWW pair."""
    starts = {}
    for tt, _ in type_counts:
        key = (tt, yyww)
        if explicit_start is not None:
            starts[key] = explicit_start
        else:
            starts[key] = max_serial_by_key.get(key, 0) + 1
    return starts


def write_csv(rows: list[dict[str, object]], output_path: Path) -> None:
    """Write generated SN rows to a UTF-8 CSV file."""
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def append_registry(rows: list[dict[str, object]], registry_path: Path) -> None:
    """Append generated SN rows to the registry, creating it when needed."""
    file_exists = registry_path.exists()
    with registry_path.open("a" if file_exists else "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)


def format_summary(type_counts: Iterable[tuple[str, int]]) -> str:
    """Return a compact type/count summary for CLI output."""
    return ", ".join(f"{tt}={count}" for tt, count in type_counts)


def format_start_summary(start_by_key: dict[tuple[str, str], int]) -> str:
    """Return a compact start-serial summary for CLI output."""
    return ", ".join(f"{tt}={start:04d}" for (tt, _), start in start_by_key.items())


def build_parser() -> argparse.ArgumentParser:
    """Create the command line argument parser."""
    parser = argparse.ArgumentParser(
        description="Batch-generate unique product SN codes for sensors and demodulators."
    )
    parser.add_argument("--date", required=True, help="Production date in YYYY-MM-DD format")
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--type", help="Single TT type, such as J1 or DM")
    input_group.add_argument(
        "--types",
        help="Comma-separated TT:COUNT pairs, such as J1:100,J2:100,DM:20",
    )
    parser.add_argument("--count", type=int, help="Quantity for --type")
    parser.add_argument(
        "--start",
        type=int,
        help="Starting serial number. Defaults to 1, or registry max + 1 when --registry is used.",
    )
    parser.add_argument("--output", help="Output batch CSV path")
    parser.add_argument("--registry", help="SN master registry CSV path")
    parser.add_argument("--batch-id", help="Batch ID for this generation run")
    parser.add_argument("--dry-run", action="store_true", help="Preview SNs without updating registry")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the SN generator CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.type and args.count is None:
        parser.error("--count is required when using --type")
    if args.types and args.count is not None:
        parser.error("--count cannot be used with --types; put counts in TT:COUNT entries")
    if not args.dry_run and not args.output:
        parser.error("--output is required unless using --dry-run")

    try:
        iso_year, iso_week, yyww = iso_yyww(args.date)
        type_counts = parse_type_counts(args)
        registry_sns: set[str] = set()
        max_serial_by_key: dict[tuple[str, str], int] = {}
        registry_path = Path(args.registry) if args.registry else None
        if registry_path is not None:
            registry_sns, max_serial_by_key = load_registry(registry_path)

        start_by_key = resolve_start_by_key(type_counts, yyww, args.start, max_serial_by_key)
        now = datetime.now()
        created_at = now.isoformat(timespec="seconds")
        batch_id = args.batch_id or make_batch_id(yyww, args.date, now)
        status = "PREVIEW" if args.dry_run else "GENERATED"
        rows = build_rows(
            type_counts,
            iso_year,
            iso_week,
            yyww,
            args.start,
            created_at,
            batch_id=batch_id,
            status=status,
            existing_sns=registry_sns,
            start_by_key=start_by_key,
        )
        if args.output:
            write_csv(rows, Path(args.output))
        if registry_path is not None and not args.dry_run:
            append_registry(rows, registry_path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    action = "Previewed" if args.dry_run else "Generated"
    if args.output:
        print(f"{action} {len(rows)} SNs to {args.output}")
    else:
        print(f"{action} {len(rows)} SNs")
    print(f"YYWW: {yyww}")
    print(f"Types: {format_summary(type_counts)}")
    print(f"Start serials: {format_start_summary(start_by_key)}")
    print(f"Batch ID: {batch_id}")
    if args.registry:
        registry_note = "not updated, dry-run" if args.dry_run else "updated"
        print(f"Registry: {args.registry} ({registry_note})")
    if args.dry_run and not args.output:
        preview_limit = 20
        for row in rows[:preview_limit]:
            print(row["sn"])
        if len(rows) > preview_limit:
            print(f"... {len(rows) - preview_limit} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
