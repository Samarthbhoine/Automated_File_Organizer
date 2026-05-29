
import os
import shutil
import logging
from datetime import datetime
from collections import defaultdict

#  FILE CATEGORY DEFINITIONS
FILE_CATEGORIES = {
    "Images":     [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg",
                   ".webp", ".ico", ".tiff", ".heic"],
    "Videos":     [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".flv",
                   ".webm", ".m4v", ".3gp"],
    "Audio":      [".mp3", ".wav", ".aac", ".flac", ".ogg", ".wma",
                   ".m4a", ".opus"],
    "Documents":  [".pdf", ".doc", ".docx", ".txt", ".xls", ".xlsx",
                   ".ppt", ".pptx", ".odt", ".csv", ".rtf", ".md"],
    "Archives":   [".zip", ".rar", ".tar", ".gz", ".7z", ".bz2",
                   ".xz", ".iso"],
    "Code":       [".py", ".js", ".ts", ".html", ".css", ".cpp",
                   ".c", ".java", ".rb", ".go", ".php", ".swift",
                   ".kt", ".rs", ".sh", ".json", ".xml", ".yaml",
                   ".yml", ".sql"],
    "Executables":[".exe", ".msi", ".apk", ".dmg", ".deb", ".rpm"],
    "Fonts":      [".ttf", ".otf", ".woff", ".woff2"],
}

#  LOGGING SETUP
def setup_logger(log_dir: str) -> logging.Logger:
    """Configure and return a logger that writes to file + console."""
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"organizer_{timestamp}.log")

    logger = logging.getLogger("FileOrganizer")
    logger.setLevel(logging.DEBUG)

    # File handler
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "[%(asctime)s]  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S"
    )
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)

    logger.addHandler(fh)
    logger.addHandler(ch)

    logger.info(f"Log file created → {log_file}")
    return logger



#  HELPER: RESOLVE DUPLICATE FILENAMES
def resolve_duplicate(destination: str) -> str:
    """
    If a file already exists at 'destination', append a counter
    to the filename stem until a unique path is found.
    e.g.  report.pdf  →  report_1.pdf  →  report_2.pdf
    """
    if not os.path.exists(destination):
        return destination

    base, ext = os.path.splitext(destination)
    counter = 1
    while os.path.exists(f"{base}_{counter}{ext}"):
        counter += 1
    return f"{base}_{counter}{ext}"


#  HELPER: GET CATEGORY FOR A FILE
def get_category(filename: str) -> str:
    """Return the category name for a given filename."""
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in FILE_CATEGORIES.items():
        if ext in extensions:
            return category
    return "Others"


#  CORE: ORGANIZE FILES
def organize_directory(
    target_dir: str,
    dry_run: bool = False,
    logger: logging.Logger = None
) -> dict:
    """
    Scan 'target_dir' and move every file into a matching
    category sub-folder.

    Parameters
    ----------
    target_dir : str   – Path to the folder to organize.
    dry_run    : bool  – If True, only simulate (no files moved).
    logger     : Logger – Logger instance.

    Returns
    -------
    dict  –  Summary { category: count_of_files_moved }
    """
    if logger is None:
        logger = logging.getLogger("FileOrganizer")

    target_dir = os.path.abspath(target_dir)

    # ── Validate target directory ──────────────────────────────
    if not os.path.isdir(target_dir):
        logger.error(f"Directory not found: {target_dir}")
        raise FileNotFoundError(f"'{target_dir}' is not a valid directory.")

    mode_label = "[DRY RUN] " if dry_run else ""
    logger.info(f"{mode_label}Organizing → {target_dir}")
    logger.info("─" * 60)

    summary = defaultdict(int)
    skipped = 0

    # ── Iterate over items in target directory ─────────────────
    for item in os.listdir(target_dir):
        item_path = os.path.join(target_dir, item)

        # Skip sub-directories (don't move folders)
        if os.path.isdir(item_path):
            logger.debug(f"Skipped (folder): {item}")
            skipped += 1
            continue

        # Determine category
        category = get_category(item)
        category_folder = os.path.join(target_dir, category)
        destination = resolve_duplicate(os.path.join(category_folder, item))

        if dry_run:
            logger.info(
                f"[PREVIEW] '{item}'  →  {category}/{os.path.basename(destination)}"
            )
        else:
            os.makedirs(category_folder, exist_ok=True)
            shutil.move(item_path, destination)
            logger.info(
                f"Moved '{item}'  →  {category}/{os.path.basename(destination)}"
            )

        summary[category] += 1

    return dict(summary), skipped


#  DISPLAY SUMMARY REPORT
def print_summary(summary: dict, skipped: int, dry_run: bool):
    """Print a formatted summary report to the console."""
    total = sum(summary.values())
    mode  = "PREVIEW (Dry Run)" if dry_run else "COMPLETED"

    print("\n" + "═" * 50)
    print(f"   FILE ORGANIZER — {mode}")
    print("═" * 50)

    if summary:
        print(f"  {'Category':<20} {'Files':>6}")
        print("  " + "─" * 30)
        for category, count in sorted(summary.items()):
            print(f"  {category:<20} {count:>6}")
        print("  " + "─" * 30)
        print(f"  {'TOTAL MOVED':<20} {total:>6}")
    else:
        print("  No files were moved.")

    print(f"  {'Folders skipped':<20} {skipped:>6}")
    print("═" * 50 + "\n")


#  MAIN ENTRY POINT
def main():
    print("╔══════════════════════════════════════════════╗")
    print("║       AUTOMATED FILE ORGANIZER               ║")
    print("╚══════════════════════════════════════════════╝\n")

    # ── Get target directory from user ────────────────────────
    target = input("Enter the full path of the folder to organize\n> ").strip()
    if not target:
        print("No path entered. Exiting.")
        return

    # ── Ask for dry-run preference ─────────────────────────────
    dry_choice = input("\nRun in DRY RUN mode (preview only, no files moved)? [y/N]: ").strip().lower()
    dry_run = dry_choice == "y"

    # ── Set up logger (log file stored inside target folder) ───
    log_dir = os.path.join(os.path.abspath(target), "_organizer_logs")
    logger  = setup_logger(log_dir)

    print()

    # ── Run organizer ─────────────────────────────────────────
    try:
        summary, skipped = organize_directory(target, dry_run=dry_run, logger=logger)
        print_summary(summary, skipped, dry_run)

        if dry_run:
            print("  ℹ  This was a DRY RUN — no files were moved.")
            print("     Run again and choose 'N' to actually organize.\n")

    except FileNotFoundError as e:
        print(f"\n  ✗ Error: {e}\n")


if __name__ == "__main__":
    main()
