#!/usr/bin/env python3
"""Convert a Sky Studio UTF-16LE .txt sheet into a visual vector PDF."""

import os
import re
import sys


def parse_sky_txt(path: str):
    raw = open(path, "rb").read()
    text = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    header = lines[0] if lines else ""
    body = " ".join(lines[1:]) if len(lines) > 1 else ""
    tokens = body.split()

    # Extract header metadata if present
    bpm = ""
    artist = ""
    arranger = ""
    parts = header.split()
    if len(parts) >= 2 and parts[1].isdigit():
        bpm = parts[1]
    if len(parts) >= 5:
        artist = parts[4].replace("_", " ").strip()
    if len(parts) >= 6:
        arranger = parts[5].replace("_", " ").strip()

    return bpm, artist, arranger, tokens


def tokenize_items(tokens):
    """Group consecutive rests '.' into rest-run items between note boxes."""
    items = []
    rest_count = 0
    for tok in tokens:
        if tok == ".":
            rest_count += 1
        else:
            if rest_count > 0:
                items.append(("rest", rest_count))
                rest_count = 0
            notes = re.findall(r"[ABC][1-5]", tok)
            if notes:
                items.append(("note", notes))
    if rest_count > 0:
        items.append(("rest", rest_count))
    return items


def pdf_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def rounded_rect_cmd(x: float, y: float, w: float, h: float, r: float) -> str:
    """Return PDF path commands for a rounded rectangle (y is bottom)."""
    r = min(r, w / 2, h / 2)
    k = 0.5522847498 * r
    cmds = [
        f"{x + r:.2f} {y:.2f} m",
        f"{x + w - r:.2f} {y:.2f} l",
        f"{x + w - r + k:.2f} {y:.2f} {x + w:.2f} {y + r - k:.2f} {x + w:.2f} {y + r:.2f} c",
        f"{x + w:.2f} {y + h - r:.2f} l",
        f"{x + w:.2f} {y + h - r + k:.2f} {x + w - r + k:.2f} {y + h:.2f} {x + w - r:.2f} {y + h:.2f} c",
        f"{x + r:.2f} {y + h:.2f} l",
        f"{x + r - k:.2f} {y + h:.2f} {x:.2f} {y + h - r + k:.2f} {x:.2f} {y + h - r:.2f} c",
        f"{x:.2f} {y + r:.2f} l",
        f"{x:.2f} {y + r - k:.2f} {x + r - k:.2f} {y:.2f} {x + r:.2f} {y:.2f} c",
    ]
    return "\n".join(cmds)


def build_pdf(title: str, subtitle: str, footer_left: str, items, out_path: str):
    W, H = 842.0, 595.0  # A4 Landscape
    margin_x = 46.0
    max_x = W - margin_x
    top_y = H - 96.0
    bottom_y = 56.0

    box_w = 56.0
    box_h = 36.0
    row_gap = 12.0
    row_step = box_h + row_gap

    # Colors (RGB 0..1)
    bg_rgb = "0.078 0.082 0.114"
    card_bg = "0.106 0.110 0.153"
    card_border = "0.260 0.270 0.340"
    dot_dim = "0.200 0.210 0.275"
    line_rgb = "0.350 0.365 0.440"
    row_colors = {
        "C": "0.753 0.569 0.969",  # Purple (top)
        "B": "0.380 0.576 0.949",  # Blue (middle)
        "A": "0.345 0.702 0.431",  # Green (bottom)
    }

    def rest_width(count: int) -> float:
        if count <= 1:
            return 8.0
        if count <= 3:
            return 22.0
        return 42.0

    # Layout items into pages -> rows
    pages = []
    current_page = []
    x = margin_x
    y = top_y

    for kind, val in items:
        w = box_w if kind == "note" else rest_width(val)
        # Don't start a new row with a rest
        if kind == "rest" and x == margin_x:
            continue
        if x + w > max_x:
            x = margin_x
            y -= row_step
            if y - box_h < bottom_y:
                pages.append(current_page)
                current_page = []
                y = top_y
            if kind == "rest":
                continue
        current_page.append((kind, val, x, y, w))
        x += w

    if current_page:
        pages.append(current_page)

    # Render PDF page streams
    page_streams = []
    total_pages = len(pages)
    for page_idx, page_items in enumerate(pages, start=1):
        cmds = []
        # Full dark background
        cmds.append(f"{bg_rgb} rg 0 0 {W:.2f} {H:.2f} re f")

        # Title & Subtitle
        cmds.append("BT")
        cmds.append(f"/F2 18 Tf 1 1 1 rg")
        title_x = W / 2 - len(title) * 4.7
        cmds.append(f"1 0 0 1 {title_x:.2f} {H - 42:.2f} Tm ({pdf_escape(title)}) Tj")
        cmds.append(f"/F1 10 Tf 0.65 0.67 0.74 rg")
        sub_x = W / 2 - len(subtitle) * 2.6
        cmds.append(f"1 0 0 1 {sub_x:.2f} {H - 60:.2f} Tm ({pdf_escape(subtitle)}) Tj")
        cmds.append("ET")

        # Draw boxes & rest lines
        for kind, val, ix, iy, iw in page_items:
            by = iy - box_h
            if kind == "rest":
                mid_y = by + box_h / 2
                cmds.append(f"{line_rgb} RG 1.1 w {ix:.2f} {mid_y:.2f} m {ix + iw:.2f} {mid_y:.2f} l S")
                if val >= 4:
                    label = str(val)
                    lx = ix + iw / 2 - len(label) * 2.6
                    cmds.append(f"BT /F2 8.5 Tf 0.72 0.74 0.80 rg 1 0 0 1 {lx:.2f} {mid_y + 5:.2f} Tm ({label}) Tj ET")
            else:
                # Rounded box
                cmds.append(f"{card_bg} rg {card_border} RG 0.8 w")
                cmds.append(rounded_rect_cmd(ix, by, box_w, box_h, 5.0) + " B")

                # 3x5 grid inside box
                active = set(val)
                pad_x = 6.5
                pad_y = 5.5
                cell_w = (box_w - 2 * pad_x) / 4.0
                cell_h = (box_h - 2 * pad_y) / 2.0

                for r_idx, row_letter in enumerate(["C", "B", "A"]):
                    cy = (by + box_h - pad_y) - r_idx * cell_h
                    for col_idx in range(5):
                        cx = ix + pad_x + col_idx * cell_w
                        key = f"{row_letter}{col_idx + 1}"
                        if key in active:
                            sq = 7.4
                            cmds.append(f"{row_colors[row_letter]} rg")
                            cmds.append(rounded_rect_cmd(cx - sq / 2, cy - sq / 2, sq, sq, 1.8) + " f")
                        else:
                            dot = 2.0
                            cmds.append(f"{dot_dim} rg")
                            cmds.append(f"{cx - dot / 2:.2f} {cy - dot / 2:.2f} {dot:.2f} {dot:.2f} re f")

        # Footer
        cmds.append("BT")
        cmds.append(f"/F1 8.5 Tf 0.48 0.50 0.58 rg 1 0 0 1 {margin_x:.2f} 24.00 Tm ({pdf_escape(footer_left)}) Tj")
        p_label = f"{page_idx} / {total_pages}"
        cmds.append(f"/F2 8.5 Tf 0.65 0.67 0.74 rg 1 0 0 1 {W - margin_x - 24:.2f} 24.00 Tm ({p_label}) Tj")
        cmds.append("ET")

        page_streams.append("\n".join(cmds).encode("latin-1"))

    # Assemble raw PDF objects
    objects = []
    # 1: Catalog, 2: Pages, 3: F1 Helvetica, 4: F2 Helvetica-Bold
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_obj_nums = []
    # Reserve index 1 (obj 2) for Pages
    objects.append(b"")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    for stream_bytes in page_streams:
        content_num = len(objects) + 1
        objects.append(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream"
        )
        page_num = len(objects) + 1
        page_obj_nums.append(page_num)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W:.0f} {H:.0f}] "
            f"/Contents {content_num} 0 R "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>".encode("latin-1")
        )

    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_nums)} >>".encode("latin-1")

    with open(out_path, "wb") as f:
        f.write(b"%PDF-1.4\n")
        offsets = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(f.tell())
            f.write(f"{idx} 0 obj\n".encode("latin-1"))
            f.write(obj)
            f.write(b"\nendobj\n")
        xref_pos = f.tell()
        f.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
        f.write(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            f.write(f"{off:010d} 00000 n \n".encode("latin-1"))
        f.write(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
        )


if __name__ == "__main__":
    in_txt = "/home/antigravity/sheet-music-web/public/sheets/love.v.2.txt"
    out_pdf = "/home/antigravity/sheet-music-web/public/sheets/love.v.2.pdf"
    bpm, artist, arranger, tokens = parse_sky_txt(in_txt)
    items = tokenize_items(tokens)
    sub = f"{artist} · Arr. {arranger}" if arranger else artist
    footer = f"SkySheet · {bpm} BPM · 16-Key" if bpm else "SkySheet"
    build_pdf("love. (v.2)", sub, footer, items, out_pdf)
    print(f"Generated {out_pdf} ({os.path.getsize(out_pdf)} bytes)")
