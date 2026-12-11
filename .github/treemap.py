#!/usr/bin/env python3
"""Draw a treemap of every game's Game units as a PNG, for the Discord progress post and the README.

Usage:
    treemap.py CUR_DIR OUT.png [PREV_DIR]

Each directory holds <VERSION>_report/report.json, as for progress.py.

There is one column per game, oldest on the left. Each is headed by the game's name and, smaller, its whole code's
match. That match is the fuzzy-matched code as progress.py's badges compute it, over the game's first version with a
report.

A column holds the game's files, its folders stacked, largest overall first, each under a label.
The files are the units of the game's versions, each taken from the first version with code for it.
Rat's DEBUG comes before its other builds, and units without code are left out.

There is one box per file and game, sized by its code bytes, so a byte takes about the same area everywhere.
Tiny units are raised to a minimum box, and narrow columns to a minimum width.
Every folder's height also gets FOLDER_MIN under its label.

Green is complete, grey has nothing matched, and blue is partly matched.
Blue's brightness rises in a straight line with the matched code.
With PREV_DIR, a game's file whose match changed in any of that game's versions gets an outline, or a yellow fill when
too small for one.

Every label is drawn. The game names share one font size, the largest at which every heading fits its column.
The folder labels share another.
The image is wide and short, to stay readable on a phone without filling the screen.

This script needs Pillow and progress.py doesn't, so a failure here only costs the post its image.
"""
import json
import sys

from PIL import Image, ImageDraw, ImageFont

import progress
from progress import GAME_OF, GAMES, VERSIONS, is_game, pct, report_path

WIDTH, HEIGHT = 1000, 420
MARGIN = 4
GAP = 2
GAME_GAP = 8
NAME_FONT = 26  # the game names' largest size
PCT_SCALE = 0.6  # the match percentage's font size against its game name's
HEADING = NAME_FONT + 6
LABEL_FONT = 15  # the folder labels' largest size
LABEL = LABEL_FONT + 4
MIN_FONT = 9
FOLDER_MIN = 10  # the least height of a folder's boxes
OUTLINE = 4
MIN_BOX = 1  # the smallest unit box side, so that every unit shows as its own box
PHI = (1 + 5 ** 0.5) / 2
SURFACE = (0x1a, 0x1a, 0x19)
INK = (0xf0, 0xef, 0xec)
MATCHED = (0x1f, 0xa8, 0x4f)
PARTIAL = (0x39, 0x87, 0xe5)
UNMATCHED = (0x3c, 0x3c, 0x39)
CHANGED = (0xff, 0xd3, 0x3d)


def load(d, ver):
    """{unit path without the build's prefix: its measures and metadata} of the Game units, or None without a report."""
    path = report_path(d, ver)
    if not path.exists():
        return None
    units = {}
    for unit in json.loads(path.read_text())["units"]:
        if is_game(unit, ver):
            units[unit["name"].split("/", 1)[-1]] = unit
    return units


def match_state(unit):
    """What progress.py's list of changed units compares."""
    if unit is None:
        return "0.00", False
    fuzzy = float(unit.get("measures", {}).get("fuzzy_match_percent") or 0.0)
    return f"{fuzzy:.2f}", bool(unit.get("metadata", {}).get("complete"))


def changed_units(cur_dir, prev_dir):
    """(game, file name) of each file whose match changed in any of that game's versions."""
    changed = set()
    for ver in VERSIONS if prev_dir else []:
        cur, prev = load(cur_dir, ver), load(prev_dir, ver)
        if cur and prev:
            changed |= {(GAME_OF[ver], key.split("/")[-1]) for key, unit in cur.items()
                        if match_state(unit) != match_state(prev.get(key))}
    return changed


def squarify(values, x0, y0, x1, y1):
    """Rectangles for values sorted large to small, in d3.treemap's squarified layout."""
    boxes, total, i0, n = [], sum(values), 0, len(values)
    while i0 < n:
        dx, dy = x1 - x0, y1 - y0
        i1 = i0 + 1
        row = low = high = values[i0]
        alpha = max(dy / dx, dx / dy) / (total * PHI)
        beta = row * row * alpha
        best = max(high / beta, beta / low)
        while i1 < n:
            value = values[i1]
            beta = (row + value) * (row + value) * alpha
            ratio = max(max(high, value) / beta, beta / min(low, value))
            if ratio > best:
                break
            row, low, high, best, i1 = row + value, min(low, value), max(high, value), ratio, i1 + 1
        if dx < dy:  # a horizontal row across the top
            bottom = y0 + dy * row / total
            x = x0
            for value in values[i0:i1]:
                boxes.append((x, y0, x + dx * value / row, bottom))
                x += dx * value / row
            y0 = bottom
        else:  # a vertical column on the left
            right = x0 + dx * row / total
            y = y0
            for value in values[i0:i1]:
                boxes.append((x0, y, right, y + dy * value / row))
                y += dy * value / row
            x0 = right
        total -= row
        i0 = i1
    return boxes


def unit_boxes(values, x0, y0, x1, y1):
    """Boxes for values sorted large to small, tiny values raised until every box is at least MIN_BOX on a side."""
    width, height = x1 - x0, y1 - y0
    if width <= 0 or height <= 0:
        return []
    cell = (MIN_BOX + GAP) ** 2
    for _ in range(12):  # squarify's last cells can be thin: raise the floor until they fit
        floor = 0
        for _ in range(8):  # the floor grows the total, which lowers the bytes per pixel
            floor = cell * sum(max(v, floor) for v in values) / (width * height)
        boxes = [(round(bx0), round(by0), round(bx1) - GAP - 1, round(by1) - GAP - 1)
                 for bx0, by0, bx1, by1 in squarify([max(v, floor) for v in values], x0, y0, x1, y1)]
        if all(min(r - l, b - u) + 1 >= MIN_BOX for l, u, r, b in boxes):
            break
        cell *= 2
    return [(l, u, max(l, r), max(u, b)) for l, u, r, b in boxes]


def code(unit):
    return int(unit.get("measures", {}).get("total_code", 0))


def matched(unit):
    if unit.get("metadata", {}).get("complete"):
        return code(unit)
    return min(code(unit), int(unit.get("measures", {}).get("matched_code") or 0))


def color(unit):
    """Green when complete, else grey to blue by how much is matched, in a straight line."""
    if unit.get("metadata", {}).get("complete"):
        return MATCHED
    share = matched(unit) / code(unit)
    return tuple(round(u + (p - u) * share) for u, p in zip(UNMATCHED, PARTIAL))


def column_widths(weights, total):
    """total split in proportion to weights, each share at least MIN_BOX + 1 so that its boxes still show."""
    floor = MIN_BOX + 1
    fixed = set()
    while True:
        free = total - floor * len(fixed)
        rest = sum(w for i, w in enumerate(weights) if i not in fixed) or 1
        widths = [floor if i in fixed else free * w / rest for i, w in enumerate(weights)]
        small = {i for i, w in enumerate(widths) if w < floor} - fixed
        if not small:
            return widths
        fixed |= small


def font(size, scale=1.0):
    return ImageFont.load_default(size=max(1, round(size * scale)))


def fit_size(draw, size, lines):
    """The largest font size from size down to MIN_FONT at which every line fits its width, else MIN_FONT.
    Each line is a ([(text, font scale)], width) pair."""
    while size > MIN_FONT and any(sum(draw.textlength(text, font=font(size, scale)) for text, scale in pieces) > width
                                  for pieces, width in lines):
        size -= 1
    return size


def main():
    cur_dir, out, prev_dir = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else None)
    changed = changed_units(cur_dir, prev_dir)
    files = {}  # game: {folder: [(bytes, file name, unit)]}
    for game, vers in GAMES.items():
        seen = set()
        for ver in vers:
            for key, unit in (load(cur_dir, ver) or {}).items():
                if not code(unit) or key in seen:
                    continue
                seen.add(key)
                parts = key.split("/")[1:]  # without the game's source folder
                # the tree's folder names, since Incredibles' units keep HI's GAME
                folder = "/".join([{"GAME": "Game"}.get(p, p) for p in parts[:-1] if p != "Engine"][:2]) or "(top)"
                files.setdefault(game, {}).setdefault(folder, []).append((code(unit), parts[-1], unit))
    games = [game for game in reversed(GAMES) if game in files]  # GAMES lists the newest first
    size = {}
    for folders in files.values():
        for folder, units in folders.items():
            size[folder] = size.get(folder, 0) + sum(u[0] for u in units)
    order = sorted(size, key=lambda f: -size[f])
    columns = [{folder: files[game][folder] for folder in order if folder in files[game]} for game in games]
    percents = []
    for game in games:
        # from the first version with a report, as the column's files fall back to
        totals = next(filter(None, (progress.load(cur_dir, ver) for ver in GAMES[game])))
        percents.append(f"{pct(totals[0], 'fuzzy_code', 'total_code'):.2f}%")

    image = Image.new("RGB", (WIDTH, HEIGHT), SURFACE)
    draw = ImageDraw.Draw(image)
    height = HEIGHT - 2 * MARGIN - HEADING
    # each column as wide as its bytes over its boxes' height, so a byte takes about the same area in every column
    widths = column_widths([sum(u[0] for units in folders.values() for u in units)
                            / (height - len(folders) * (LABEL + FOLDER_MIN)) for folders in columns],
                           WIDTH - 2 * MARGIN - (len(columns) - 1) * GAME_GAP)
    name_size = fit_size(draw, NAME_FONT, [([(game + " ", 1.0), (percent, PCT_SCALE)], width + GAME_GAP - 2 * GAP)
                                           for game, percent, width in zip(games, percents, widths)])
    label_size = fit_size(draw, LABEL_FONT, [([(folder, 1.0)], width + GAME_GAP - 2 * GAP)
                                             for folders, width in zip(columns, widths) for folder in folders])

    outlines = []
    x = MARGIN
    for game, percent, folders, width in zip(games, percents, columns, widths):
        baseline = MARGIN + NAME_FONT  # the names' baseline, the percentage on it too
        draw.text((x, baseline), game + " ", font=font(name_size), fill=INK, anchor="ls")
        draw.text((x + draw.textlength(game + " ", font=font(name_size)), baseline), percent,
                  font=font(name_size, PCT_SCALE), fill=INK, anchor="ls")
        total = sum(u[0] for units in folders.values() for u in units)
        room = height - len(folders) * (LABEL + FOLDER_MIN)
        y = MARGIN + HEADING
        for folder, units in folders.items():
            bottom = y + LABEL + FOLDER_MIN + room * sum(u[0] for u in units) / total
            draw.text((x, y), folder, font=font(label_size), fill=INK)
            units.sort(key=lambda u: -u[0])
            for (_, file, unit), box in zip(units, unit_boxes([u[0] for u in units], x, y + LABEL, x + width + GAP,
                                                              bottom)):
                draw.rectangle(box, fill=color(unit))
                if (game, file) in changed:
                    outlines.append(box)
            y = bottom
        x += width + GAME_GAP
    for box in outlines:  # last, so that no neighbour covers one
        if min(box[2] - box[0], box[3] - box[1]) < 2 * OUTLINE + 1:  # too small for an outline around a 2 px hole
            draw.rectangle(box, fill=CHANGED)
        else:
            draw.rectangle(box, outline=CHANGED, width=OUTLINE)
    image.save(out)


if __name__ == "__main__":
    main()
