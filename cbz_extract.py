#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


DEFAULT_PATTERN = r"(?i)(?:^|.*?)(?:v|vol|volume|\s)(?P<volume>\d+)(?:\D*)$"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract each CBZ into volume_XX with flattened sequential page names."
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Directory containing .cbz files.",
    )
    parser.add_argument(
        "--pattern",
        default=DEFAULT_PATTERN,
        help="Regex used against the CBZ filename stem. Must include a 'volume' capture group.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the planned output folders and page ranges without extracting files.",
    )
    return parser.parse_args()


def collect_cbz_files(input_dir: Path) -> list[Path]:
    if not input_dir.is_dir():
        raise SystemExit(f"Input directory does not exist: {input_dir}")

    return sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() == ".cbz"
    )


def parse_volume(stem: str, pattern: re.Pattern[str]) -> int:
    match = pattern.search(stem)
    if not match:
        raise SystemExit(f"Filename did not match pattern: {stem}")

    volume = match.groupdict().get("volume")
    if volume is None:
        raise SystemExit("Pattern must define a named capture group called 'volume'")

    try:
        return int(volume)
    except ValueError as exc:
        raise SystemExit(f"Invalid volume number {volume!r} in {stem}") from exc


def build_output_dir(input_dir: Path, volume: int) -> Path:
    return input_dir / f"volume_{volume:02}"


def safe_member_path(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute():
        raise SystemExit(f"Archive entry has an absolute path: {name}")
    if any(part in ("", ".", "..") for part in path.parts):
        raise SystemExit(f"Archive entry has an unsafe path: {name}")
    return path


def collect_file_members(archive: ZipFile) -> list[str]:
    members: list[str] = []
    for info in archive.infolist():
        member_path = safe_member_path(info.filename)
        if info.is_dir():
            continue
        members.append(str(member_path))
    members.sort()
    return members


def planned_range(total_pages: int) -> str | None:
    if total_pages == 0:
        return None
    width = max(3, len(str(total_pages - 1)))
    return f"{0:0{width}d}.<ext> ... {total_pages - 1:0{width}d}.<ext>"


def extract_archive(cbz_path: Path, output_dir: Path) -> tuple[int, str | None]:
    if output_dir.exists():
        raise SystemExit(f"Output directory already exists: {output_dir}")

    with ZipFile(cbz_path) as archive:
        members = collect_file_members(archive)
        page_range = planned_range(len(members))
        output_dir.mkdir(parents=True, exist_ok=False)

        try:
            width = max(3, len(str(len(members) - 1))) if members else 3
            for page_index, member in enumerate(members):
                suffix = PurePosixPath(member).suffix
                output_name = f"{page_index:0{width}d}{suffix}"
                out_path = output_dir / output_name

                with archive.open(member) as src, out_path.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
        except Exception:
            shutil.rmtree(output_dir, ignore_errors=True)
            raise

    return len(members), page_range


def inspect_archive(cbz_path: Path) -> tuple[int, str | None]:
    with ZipFile(cbz_path) as archive:
        members = collect_file_members(archive)
    return len(members), planned_range(len(members))


def main() -> int:
    args = parse_args()
    pattern = re.compile(args.pattern)
    cbz_files = collect_cbz_files(args.input_dir)

    if not cbz_files:
        print(f"No .cbz files found in {args.input_dir}")
        return 0

    for cbz_path in cbz_files:
        volume = parse_volume(cbz_path.stem, pattern)
        output_dir = build_output_dir(args.input_dir, volume)
        page_count, page_range = inspect_archive(cbz_path)

        if args.dry_run:
            print(f"{cbz_path} -> {output_dir}")
            print(f"  page_count: {page_count}")
            if page_range:
                print(f"  writing: {page_range}")
            continue

        print(f"Extracting {cbz_path} -> {output_dir}")
        print(f"  page_count: {page_count}")
        if page_range:
            print(f"  writing: {page_range}")
        extract_archive(cbz_path, output_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
