"""
Single Certificate Generator
-----------------------------
Two modes:
  1. Single  — enter one name + team, generates one certificate
  2. CSV     — pick a CSV file, map name/team columns, generates all into a subfolder

Usage:
    python single_certificate.py

Dependencies:
    pip install Pillow
"""

import os
import re
import csv
import sys
from PIL import Image, ImageDraw, ImageFont

# ── Constants ─────────────────────────────────────────────────────────────────
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))

TEXT_Y_RATIO    = 0.59   # fallback if auto-detect fails
UNDERLINE_RATIO = 0.595  # fallback if auto-detect fails
FONT_SIZE      = 52
MIN_FONT_SIZE  = 24
MAX_WIDTH_RATIO = 0.70  # text must fit within 70% of image width
TEXT_COLOR     = "#000000"

FONT_CANDIDATES = [
    "C:/Windows/Fonts/timesbd.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/georgiab.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/Library/Fonts/Times New Roman Bold.ttf",
]

# ── Font style catalogue ──────────────────────────────────────────────────────
# Each entry: (display label, [candidate paths in priority order])
FONT_STYLES = [
    ("Times New Roman Bold (serif, formal)", [
        "C:/Windows/Fonts/timesbd.ttf",
        "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
        "/Library/Fonts/Times New Roman Bold.ttf",
    ]),
    ("Times New Roman Bold Italic (serif, elegant)", [
        "C:/Windows/Fonts/timesbi.ttf",
        "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold_Italic.ttf",
        "/Library/Fonts/Times New Roman Bold Italic.ttf",
    ]),
    ("Georgia Bold (serif, classic)", [
        "C:/Windows/Fonts/georgiab.ttf",
        "/usr/share/fonts/truetype/msttcorefonts/Georgia_Bold.ttf",
        "/Library/Fonts/Georgia Bold.ttf",
    ]),
    ("Georgia Bold Italic (serif, stylish)", [
        "C:/Windows/Fonts/georgiaz.ttf",
        "/Library/Fonts/Georgia Bold Italic.ttf",
    ]),
    ("Arial Bold (sans-serif, clean)", [
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
    ]),
    ("Arial Bold Italic (sans-serif, modern)", [
        "C:/Windows/Fonts/arialbi.ttf",
        "/usr/share/fonts/truetype/msttcorefonts/Arial_Bold_Italic.ttf",
        "/Library/Fonts/Arial Bold Italic.ttf",
    ]),
    ("Calibri Bold (sans-serif, contemporary)", [
        "C:/Windows/Fonts/calibrib.ttf",
        "/Library/Fonts/Calibri Bold.ttf",
    ]),
    ("FreeSerif Bold Italic (open, elegant)", [
        "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf",
        "C:/Windows/Fonts/FreeSerifBoldItalic.ttf",
    ]),
    ("DejaVu Serif Bold (open, readable)", [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "C:/Windows/Fonts/DejaVuSerif-Bold.ttf",
    ]),
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def pick_font_style() -> str | None:
    """Show available font styles, plus a custom path option."""
    available = []
    for label, paths in FONT_STYLES:
        for path in paths:
            if os.path.isfile(path):
                available.append((label, path))
                break

    print("\nAvailable text styles:")
    for i, (label, _) in enumerate(available, 1):
        print(f"  [{i}] {label}")
    print(f"  [{len(available) + 1}] Custom — enter your own font file path")

    while True:
        choice = input("\nPick a text style (number): ").strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(available):
                label, path = available[idx - 1]
                print(f"  Selected: {label}")
                return path
            if idx == len(available) + 1:
                while True:
                    custom = input("  Enter full path to .ttf/.otf font file: ").strip().strip('"')
                    if os.path.isfile(custom):
                        print(f"  Using: {custom}")
                        return custom
                    print(f"  [ERROR] File not found: {custom}")
                    retry = input("  Try again? (y/n): ").strip().lower()
                    if retry != "y":
                        print("  Falling back to PIL default.")
                        return None
        print("  Invalid choice, try again.")


def pick_text_color() -> str:
    """Ask user for a text color as hex or named color."""
    print("\nText color options:")
    print("  [1] Black       (#000000)")
    print("  [2] Dark Navy   (#0F0F28)")
    print("  [3] Dark Blue   (#1a1a2e)")
    print("  [4] White       (#FFFFFF)")
    print("  [5] Custom hex  (e.g. #FF5733)")

    presets = {
        "1": "#000000",
        "2": "#0F0F28",
        "3": "#1a1a2e",
        "4": "#FFFFFF",
    }

    while True:
        choice = input("\nPick a color (number or type a hex code directly): ").strip()
        if choice in presets:
            color = presets[choice]
            print(f"  Selected: {color}")
            return color
        if choice == "5" or choice.startswith("#"):
            raw = choice if choice.startswith("#") else input("  Enter hex color (e.g. #FF5733): ").strip()
            if re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", raw):
                print(f"  Selected: {raw}")
                return raw
            print("  Invalid hex color. Use format #RRGGBB or #RGB.")
            continue
        print("  Invalid choice, try again.")


def load_font(font_path: str | None, size: int):
    if font_path:
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default()


def pick_font_size() -> int:
    """Ask user for a starting font size."""
    print("\nFont size:")
    print("  [1] Small   (36px)")
    print("  [2] Medium  (52px)  ← default")
    print("  [3] Large   (68px)")
    print("  [4] X-Large (84px)")
    print("  [5] Custom  (enter any number)")
    presets = {"1": 36, "2": 52, "3": 68, "4": 84}
    while True:
        choice = input("\nPick font size (number): ").strip()
        if choice in presets:
            size = presets[choice]
            print(f"  Selected: {size}px")
            return size
        if choice == "5":
            raw = input("  Enter font size (e.g. 60): ").strip()
            if raw.isdigit() and int(raw) > 0:
                print(f"  Selected: {raw}px")
                return int(raw)
            print("  Invalid size.")
            continue
        # Allow typing a number directly
        if choice.isdigit() and int(choice) > 0:
            print(f"  Selected: {choice}px")
            return int(choice)
        print("  Invalid choice, try again.")


def open_preview(img: Image.Image) -> None:
    """Save preview as temp PNG and open with Windows default viewer."""
    preview_path = os.path.join(BASE_DIR, "_preview_tmp.png")
    img.save(preview_path)
    print(f"\n  Preview saved → {preview_path}")
    try:
        os.startfile(preview_path)
    except Exception as e:
        print(f"  [WARN] Could not open preview automatically: {e}")
        print(f"  Open manually: {preview_path}")
    input("  Press Enter here after reviewing the preview to continue...")


def sanitize(text: str) -> str:
    return re.sub(r'[\\/*?:"<>|]', "_", str(text)).strip().replace(" ", "_")


def list_templates() -> list[str]:
    """Return PNG/JPG images in BASE_DIR, excluding generated output and temp files."""
    exts    = (".png", ".jpg", ".jpeg")
    exclude = {"_preview_tmp.png", "preview.png", "test_preview.png"}
    return [
        f for f in sorted(os.listdir(BASE_DIR))
        if f.lower().endswith(exts)
        and f not in exclude
        and not f.startswith("_")
    ]


def pick_template(templates: list[str]) -> str:
    """Let the user pick a template by number."""
    print("\nAvailable certificate templates:")
    for i, name in enumerate(templates, 1):
        print(f"  [{i}] {name}")
    while True:
        choice = input("\nEnter template number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(templates):
            return os.path.join(BASE_DIR, templates[int(choice) - 1])
        print("  Invalid choice, try again.")


def detect_underline_y(template_path: str) -> int:
    """
    Scan the template for the most prominent horizontal line
    in the 50%–75% vertical band. Returns pixel Y position.
    Falls back to UNDERLINE_RATIO if nothing found.
    """
    img  = Image.open(template_path).convert("RGB")
    w, h = img.size
    y_start = int(h * 0.50)
    y_end   = int(h * 0.75)
    best_y, best_count = int(h * UNDERLINE_RATIO), 0

    for y in range(y_start, y_end):
        colored = 0
        for x in range(50, w - 50, 8):
            r, g, b = img.getpixel((x, y))
            brightness = (r + g + b) / 3
            if brightness < 160 or max(r, g, b) - min(r, g, b) > 40:
                colored += 1
        if colored > best_count:
            best_count = colored
            best_y = y

    return best_y


def generate(template_path: str, text: str, font_path: str | None, out_path: str,
             color: str = TEXT_COLOR, font_size: int = FONT_SIZE) -> Image.Image:
    """Composite text onto template, auto-detecting underline position per template."""
    img    = Image.open(template_path).convert("RGBA")
    draw   = ImageDraw.Draw(img)
    img_w, img_h = img.size

    max_width   = int(img_w * MAX_WIDTH_RATIO)
    underline_y = detect_underline_y(template_path)

    # Auto-shrink from chosen size if text is too wide
    size = font_size
    font = load_font(font_path, size)
    while size > MIN_FONT_SIZE:
        font = load_font(font_path, size)
        bb   = draw.textbbox((0, 0), text, font=font)
        if (bb[2] - bb[0]) <= max_width:
            break
        size -= 2

    # Position text so its actual rendered bottom sits just above the underline
    # Use bb[3] (absolute bottom offset) not bb[3]-bb[1] to account for font ascent
    bb     = draw.textbbox((0, 0), text, font=font)
    text_w = bb[2] - bb[0]
    y      = underline_y - bb[3] - 4   # actual bottom of glyphs = underline_y - 4px
    x      = (img_w - text_w) // 2

    draw.text((x, y), text, font=font, fill=color)
    img.save(out_path)
    return img


# ── CSV mode helpers ──────────────────────────────────────────────────────────

def list_csvs() -> list[str]:
    return [f for f in sorted(os.listdir(BASE_DIR)) if f.lower().endswith(".csv")]


def pick_csv(csvs: list[str]) -> str:
    print("\nAvailable CSV files:")
    for i, name in enumerate(csvs, 1):
        print(f"  [{i}] {name}")
    while True:
        choice = input("\nEnter CSV number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(csvs):
            return os.path.join(BASE_DIR, csvs[int(choice) - 1])
        print("  Invalid choice, try again.")


def pick_column(headers: list[str], prompt: str) -> int | None:
    """Let user pick a column index, or skip."""
    print(f"\n{prompt}")
    for i, h in enumerate(headers):
        print(f"  [{i}] {h}")
    print(f"  [s] Skip (no team column)")
    while True:
        choice = input("Enter column number (or s to skip): ").strip().lower()
        if choice == "s":
            return None
        if choice.isdigit() and 0 <= int(choice) < len(headers):
            return int(choice)
        print("  Invalid choice, try again.")


def run_csv_mode(template_path: str, font_path: str | None, color: str = TEXT_COLOR, font_size: int = FONT_SIZE) -> None:
    csvs = list_csvs()
    if not csvs:
        print("[ERROR] No CSV files found in the folder.")
        return

    csv_path      = pick_csv(csvs)
    csv_name      = os.path.splitext(os.path.basename(csv_path))[0]
    template_name = os.path.splitext(os.path.basename(template_path))[0]

    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = list(csv.reader(f))

    if len(reader) < 2:
        print("[ERROR] CSV has no data rows.")
        return

    # Auto-detect header row: first row whose cells are mostly non-numeric
    header_idx = 0
    for i, row in enumerate(reader[:5]):
        non_empty = [c.strip() for c in row if c.strip()]
        numeric   = sum(1 for c in non_empty if c.replace(".", "").isdigit())
        if non_empty and numeric < len(non_empty) / 2:
            header_idx = i
            break

    headers   = [h.strip() for h in reader[header_idx]]
    data_rows = reader[header_idx + 1:]

    # Show columns clearly, numbered
    print(f"\nColumns found ({len(headers)} total):")
    for i, h in enumerate(headers):
        print(f"  [{i}]  {h if h else '(empty)'}")

    name_col = pick_column(headers, "\nWhich column is the PARTICIPANT NAME?")
    if name_col is None:
        print("[ERROR] Name column is required.")
        return
    team_col = pick_column(headers, "\nWhich column is the TEAM NAME?")

    # Subfolder = csv_name__template_name so different templates never collide
    subfolder = os.path.join(BASE_DIR, f"{sanitize(csv_name)}__{sanitize(template_name)}")
    os.makedirs(subfolder, exist_ok=True)
    print(f"\nOutput folder: {subfolder}")

    # ── Preview first participant before running full batch ───────────────────
    # Find first valid row to use as preview
    preview_name, preview_team = None, ""
    last_team_scan = ""
    for row in data_rows:
        if team_col is not None and len(row) > team_col and row[team_col].strip():
            last_team_scan = row[team_col].strip()
        if len(row) > name_col and row[name_col].strip():
            preview_name = row[name_col].strip()
            preview_team = last_team_scan if team_col is not None else ""
            break

    if preview_name:
        preview_combined = f"{preview_name} - {preview_team}" if preview_team else preview_name
        print(f"\n  Preview participant: {preview_combined}")
        print("  [1] Preview before generating all")
        print("  [2] Skip preview and generate all now")
        choice = input("  Choice: ").strip()
        if choice == "1":
            tmp_path = os.path.join(BASE_DIR, "_preview_tmp.png")
            current_size = font_size
            while True:
                img = generate(template_path, preview_combined, font_path, tmp_path, color, current_size)
                open_preview(img)
                print("\n  [1] Looks good — generate all certificates")
                print("  [2] Change font size and re-preview")
                print("  [3] Cancel")
                action = input("  Choice: ").strip()
                if action == "1":
                    font_size = current_size  # apply adjusted size to full batch
                    break
                elif action == "2":
                    current_size = pick_font_size()
                elif action == "3":
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                    print("  Cancelled.")
                    return
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    print(f"\nGenerating {len([r for r in data_rows if len(r) > name_col and r[name_col].strip()])} certificates...\n")

    total, failed = 0, []
    last_team = ""

    for row in data_rows:
        # Carry forward team name when cell is empty
        if team_col is not None and len(row) > team_col:
            cell = row[team_col].strip()
            if cell:
                last_team = cell
        team = last_team if team_col is not None else ""

        if len(row) <= name_col:
            continue
        name = row[name_col].strip()
        if not name:
            continue

        combined = f"{name} - {team}" if team else name
        out_path = os.path.join(subfolder, f"{sanitize(name)}.png")
        try:
            generate(template_path, combined, font_path, out_path, color, font_size)
            print(f"  ✔  {combined:<55}  →  {os.path.basename(out_path)}")
            total += 1
        except Exception as exc:
            print(f"  ✘  {name}  →  failed: {exc}")
            failed.append(name)

    print(f"\nDone. {total} certificates saved to {subfolder}/")
    if failed:
        print(f"Failed: {', '.join(failed)}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    templates = list_templates()
    if not templates:
        print(f"[ERROR] No image files found in:\n  {BASE_DIR}")
        sys.exit(1)

    template_path = pick_template(templates)
    print(f"\nSelected: {os.path.basename(template_path)}")

    print("\nMode:")
    print("  [1] Single person")
    print("  [2] Bulk from CSV")
    while True:
        mode = input("\nEnter mode (1 or 2): ").strip()
        if mode in ("1", "2"):
            break
        print("  Enter 1 or 2.")

    font_path = pick_font_style()
    color     = pick_text_color()
    font_size = pick_font_size()

    if mode == "1":
        # ── Preview first, before asking for name/team ────────────────────────
        print("\n  Do you want to preview the template positioning first?")
        print("  [1] Yes — preview with placeholder text")
        print("  [2] No  — enter name directly")
        do_preview = input("  Choice: ").strip()

        if do_preview == "1":
            placeholder = "Sample Name - Sample Team"
            tmp_path    = os.path.join(BASE_DIR, "_preview_tmp.png")
            while True:
                img = generate(template_path, placeholder, font_path, tmp_path, color, font_size)
                open_preview(img)
                print("\n  [1] Looks good — enter real name now")
                print("  [2] Change font size and re-preview")
                print("  [3] Exit without generating")
                action = input("  Choice: ").strip()
                if action == "1":
                    break
                elif action == "2":
                    font_size = pick_font_size()
                elif action == "3":
                    print("  Exited.")
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                    return
                else:
                    print("  Enter 1, 2, or 3.")
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        # ── Now collect real name and team ────────────────────────────────────
        name = input("\nEnter participant name (leave blank to use 'Participant'): ").strip()
        if not name:
            name = "Participant"
        team          = input("Enter team name (leave blank to skip): ").strip()
        combined      = f"{name} - {team}" if team else name
        template_name = os.path.splitext(os.path.basename(template_path))[0]
        subfolder     = os.path.join(BASE_DIR, sanitize(template_name))
        os.makedirs(subfolder, exist_ok=True)
        out_path      = os.path.join(subfolder, f"{sanitize(name)}.png")

        # Final preview + save loop
        while True:
            img = generate(template_path, combined, font_path, out_path, color, font_size)
            open_preview(img)
            print("\n  [1] Save and finish")
            print("  [2] Change font size and re-preview")
            print("  [3] Discard and exit")
            action = input("  Choice: ").strip()
            if action == "1":
                print(f"\n✔  Certificate saved → {out_path}")
                break
            elif action == "2":
                font_size = pick_font_size()
            elif action == "3":
                if os.path.exists(out_path):
                    os.remove(out_path)
                print("  Discarded.")
                break
            else:
                print("  Enter 1, 2, or 3.")

        # Clean up temp preview file
        tmp = os.path.join(BASE_DIR, "_preview_tmp.png")
        if os.path.exists(tmp):
            os.remove(tmp)
    else:
        run_csv_mode(template_path, font_path, color, font_size)


if __name__ == "__main__":
    main()
