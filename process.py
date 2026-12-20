#!/usr/bin/env python3
"""
SPM Media Processor CLI.

Usage:
  python process.py configure                                     First-time machine setup
  python process.py scan       <folder> [--output-dir D]          Classify files, look up calendar
  python process.py analyze    <folder> [--output-dir D] [opts]   Detect band segments from audio
  python process.py review     <folder> [--output-dir D]          Browser waveform review (long videos)
  python process.py export     <folder> [--output-dir D]          Cut approved clips
  python process.py metadata   <folder> [--output-dir D]          Generate YouTube metadata
  python process.py batch      <year-folder> [--output-dir D]     Process all event folders in a year dir
  python process.py rename     <folder> [--output-dir D] [--dry-run]
                                                                   Copy-rename images and short clips
  python process.py deep-batch <root-dir> [--output-dir D] [opts] Process all years under a root dir
  python process.py clean-audio <target> [--output-dir D] [--mode M] [--notch-freq HZ] [--strength N]
                                                                   Remove whine/noise from exported MP4s
  python process.py status     <year-folder> [--output-dir D]     What still needs scan/analyze/trim/labels
  python process.py publish    <folder|year-folder> [--dry-run] [--no-shorts] [--shorts-only]
                                                                   Render intro + set + outro (and Shorts)
                                                                   into publish_dir (e.g. E:\\_processed)
  python process.py needs-info <year-folder>                       Preview images + sheet for sets with no band name
  python process.py apply-info <band_info.csv>                     Write the filled-in band info back

All commands read default_output_dir from config.json when --output-dir is not given.
All intermediate files and output clips go to output_dir/event_folder_name/ — originals untouched.

Options for analyze / batch / deep-batch:
  --gap-db FLOAT              Volume drop in dB that signals a set change (default: 12)
  --gap-sec FLOAT             Minimum gap duration in seconds (default: 30)
  --single-band-threshold INT Max minutes for auto-approval as single band (default: 75)

Options for deep-batch:
  --dry-run                   Preview folders without processing
  --year YYYY                 Only process this year (e.g. --year 2024)
  --no-rename                 Skip image/short-video renaming step
"""

import argparse
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _add_output_dir(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Where to write all outputs (overrides config.json default_output_dir)",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SPM Media Processor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("configure", help="Set up this machine (FFmpeg, Google Calendar, defaults)")

    scan_p = sub.add_parser("scan", help="Classify files in a folder")
    scan_p.add_argument("folder", type=Path)
    _add_output_dir(scan_p)

    analyze_p = sub.add_parser("analyze", help="Detect band segments from audio volume")
    analyze_p.add_argument("folder", type=Path)
    _add_output_dir(analyze_p)
    analyze_p.add_argument("--gap-db", type=float, default=None)
    analyze_p.add_argument("--gap-sec", type=float, default=None)
    analyze_p.add_argument("--single-band-threshold", type=float, default=None)

    review_p = sub.add_parser("review", help="Open browser review UI for long videos")
    review_p.add_argument("folder", type=Path)
    _add_output_dir(review_p)

    export_p = sub.add_parser("export", help="Cut approved clips to output folder")
    export_p.add_argument("folder", type=Path)
    _add_output_dir(export_p)

    meta_p = sub.add_parser("metadata", help="Generate YouTube metadata for exported clips")
    meta_p.add_argument("folder", type=Path)
    _add_output_dir(meta_p)

    batch_p = sub.add_parser("batch", help="Process all event folders inside a year/root folder")
    batch_p.add_argument("year_folder", type=Path, help="Folder containing event subfolders (e.g. EVENTS/2026/)")
    _add_output_dir(batch_p)
    batch_p.add_argument("--gap-db", type=float, default=None)
    batch_p.add_argument("--gap-sec", type=float, default=None)
    batch_p.add_argument("--single-band-threshold", type=float, default=None)

    rename_p = sub.add_parser("rename", help="Copy-rename images and short clips by EXIF source/date")
    rename_p.add_argument("folder", type=Path)
    _add_output_dir(rename_p)
    rename_p.add_argument("--dry-run", action="store_true", help="Preview renames without copying files")

    deep_p = sub.add_parser("deep-batch", help="Process all years/events under a root directory")
    deep_p.add_argument(
        "root_dir", type=Path, help="Root containing year subfolders (e.g. EVENTS/ with 2024/, 2025/, ...)"
    )
    _add_output_dir(deep_p)
    deep_p.add_argument("--dry-run", action="store_true", help="Preview folders without processing")
    deep_p.add_argument(
        "--year", type=str, default=None, metavar="YYYY", help="Only process this year (e.g. --year 2024)"
    )
    deep_p.add_argument("--no-rename", action="store_true", help="Skip image/short-video renaming step")
    deep_p.add_argument("--gap-db", type=float, default=None)
    deep_p.add_argument("--gap-sec", type=float, default=None)
    deep_p.add_argument("--single-band-threshold", type=float, default=None)

    clean_p = sub.add_parser("clean-audio", help="Remove high-pitched whine or noise from exported MP4s")
    clean_p.add_argument("target", type=Path, nargs="?", help="Single .mp4 file or folder containing .mp4 files")
    _add_output_dir(clean_p)
    clean_p.add_argument(
        "--mode",
        choices=["auto", "notch", "highcut"],
        default=None,
        help="Removal mode: auto (FFT denoiser), notch (single freq), highcut (lowpass 14kHz)",
    )
    clean_p.add_argument(
        "--notch-freq",
        type=int,
        default=None,
        metavar="HZ",
        help="Frequency to notch in Hz (required for --mode notch)",
    )
    clean_p.add_argument(
        "--strength",
        type=int,
        default=None,
        metavar="1-97",
        help="Denoiser strength for auto mode (default: 20; >40 may affect cymbals)",
    )
    clean_p.add_argument(
        "--notch-harmonics", action="store_true", help="Also notch at 2x the --notch-freq (for harmonic whines)"
    )
    clean_p.add_argument(
        "--preset",
        type=str,
        default=None,
        metavar="NAME",
        help="Apply a saved preset (overrides --mode / --notch-freq / --strength)",
    )
    clean_p.add_argument(
        "--save-preset", type=str, default=None, metavar="NAME", help="Save current settings as a named preset"
    )
    clean_p.add_argument("--list-presets", action="store_true", help="List all saved presets and exit")

    status_p = sub.add_parser("status", help="Report what each event still needs before publishing")
    status_p.add_argument("year_folder", type=Path)
    _add_output_dir(status_p)

    inv_p = sub.add_parser(
        "inventory", help="ffprobe inventory per event (durations, cameras, photos, upgrade candidates)"
    )
    inv_p.add_argument("year_folder", type=Path)
    _add_output_dir(inv_p)

    publish_p = sub.add_parser("publish", help="Render YouTube videos + Shorts with intro/outro cards")
    publish_p.add_argument("target", type=Path, help="Event folder or year folder")
    _add_output_dir(publish_p)
    publish_p.add_argument("--dry-run", action="store_true", help="List what would be rendered")
    publish_p.add_argument("--no-shorts", action="store_true", help="Only render full videos")
    publish_p.add_argument("--shorts-only", action="store_true", help="Only render Shorts")

    info_p = sub.add_parser("needs-info", help="Build the band-info review sheet for sets with no band name")
    info_p.add_argument("year_folder", type=Path)
    _add_output_dir(info_p)

    new_p = sub.add_parser("scan-new", help="Safely scan + analyze every event folder not processed yet (no prompts)")
    new_p.add_argument("root", type=Path, help="Year folder, e.g. E:\\2026")
    new_p.add_argument("--dry-run", action="store_true", help="List what would run, change nothing")
    new_p.add_argument("--limit", type=int, default=None, help="Only process the first N (smallest) folders")

    gate_p = sub.add_parser("approve-upload", help="Human gate: review rendered videos and approve them for upload")
    gate_p.add_argument("year_folder", type=Path)
    gate_p.add_argument("action", choices=["list", "sheet", "approve", "revoke", "export-queue"])
    gate_p.add_argument("names", nargs="*", help="Part of the output file name (e.g. the band)")

    apply_p = sub.add_parser("apply-info", help="Apply a filled-in band_info.csv")
    apply_p.add_argument("sheet", type=Path, nargs="?", default=None)

    args = parser.parse_args()

    if args.command == "configure":
        from configure import run_configure

        run_configure()

    elif args.command == "scan":
        from classify import run_scan

        run_scan(args.folder, output_dir=args.output_dir)

    elif args.command == "analyze":
        from config import load_config

        cfg = load_config()
        gap_db = args.gap_db if args.gap_db is not None else cfg["gap_db"]
        gap_sec = args.gap_sec if args.gap_sec is not None else cfg["gap_sec"]
        threshold = (
            args.single_band_threshold if args.single_band_threshold is not None else cfg["single_band_threshold_min"]
        )
        from analyze import run_analyze

        run_analyze(
            args.folder, output_dir=args.output_dir, gap_db=gap_db, gap_sec=gap_sec, single_band_threshold=threshold
        )

    elif args.command == "review":
        from review_server import run_review

        run_review(args.folder, output_dir=args.output_dir)

    elif args.command == "export":
        from export import run_export

        run_export(args.folder, output_dir=args.output_dir)

    elif args.command == "metadata":
        from metadata import run_metadata

        run_metadata(args.folder, output_dir=args.output_dir)

    elif args.command == "batch":
        from batch import run_batch
        from config import load_config

        cfg = load_config()
        gap_db = args.gap_db if args.gap_db is not None else cfg["gap_db"]
        gap_sec = args.gap_sec if args.gap_sec is not None else cfg["gap_sec"]
        threshold = (
            args.single_band_threshold if args.single_band_threshold is not None else cfg["single_band_threshold_min"]
        )
        run_batch(
            args.year_folder,
            output_dir=args.output_dir,
            gap_db=gap_db,
            gap_sec=gap_sec,
            single_band_threshold=threshold,
        )

    elif args.command == "rename":
        from rename_media import run_rename

        run_rename(args.folder, output_dir=args.output_dir, dry_run=args.dry_run)

    elif args.command == "deep-batch":
        from deep_batch import run_deep_batch
        from config import load_config

        cfg = load_config()
        gap_db = args.gap_db if args.gap_db is not None else cfg["gap_db"]
        gap_sec = args.gap_sec if args.gap_sec is not None else cfg["gap_sec"]
        threshold = (
            args.single_band_threshold if args.single_band_threshold is not None else cfg["single_band_threshold_min"]
        )
        run_deep_batch(
            args.root_dir,
            output_dir=args.output_dir,
            dry_run=args.dry_run,
            year_filter=args.year,
            no_rename=args.no_rename,
            gap_db=gap_db,
            gap_sec=gap_sec,
            single_band_threshold=threshold,
        )

    elif args.command == "clean-audio":
        from audio_clean import run_clean_audio, list_presets
        from config import load_config

        if args.list_presets:
            list_presets()
        elif args.target is None:
            print("Error: target is required unless --list-presets is set")
        else:
            cfg = load_config()
            mode = args.mode if args.mode is not None else cfg.get("clean_audio_mode", "auto")
            strength = args.strength if args.strength is not None else cfg.get("clean_audio_strength", 20)
            notch_freq = args.notch_freq if args.notch_freq is not None else cfg.get("clean_audio_notch_freq", None)
            run_clean_audio(
                args.target,
                output_dir=args.output_dir,
                mode=mode,
                notch_freq=notch_freq,
                strength=strength,
                notch_harmonics=args.notch_harmonics,
                preset=args.preset,
                save_preset_name=args.save_preset,
                config=cfg,
            )

    elif args.command == "status":
        from publish import run_status

        run_status(args.year_folder, output_dir=args.output_dir)

    elif args.command == "inventory":
        from inventory import run_inventory

        run_inventory(args.year_folder, output_dir=args.output_dir)

    elif args.command == "approve-upload":
        from upload_gate import run_gate

        run_gate(args.year_folder, args.action, args.names)

    elif args.command == "scan-new":
        from pipeline import run_scan_new

        run_scan_new(args.root, dry_run=args.dry_run, limit=args.limit)

    elif args.command == "needs-info":
        from publish import run_needs_info

        run_needs_info(args.year_folder, output_dir=args.output_dir)

    elif args.command == "apply-info":
        from publish import run_apply_info

        run_apply_info(args.sheet)

    elif args.command == "publish":
        from publish import run_publish

        run_publish(
            args.target,
            output_dir=args.output_dir,
            dry_run=args.dry_run,
            shorts=not args.no_shorts,
            videos=not args.shorts_only,
        )


if __name__ == "__main__":
    main()
