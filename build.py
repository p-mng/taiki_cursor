import contextlib
import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Literal, TypedDict, cast

Aliases = dict[str, list[str]]


class Cursor(TypedDict):
    """Represents an entry in the `cursors.json` file."""

    hotspot: tuple[int, int]
    layers: list[str] | None
    rotation_layer: str | None
    rotation_steps: int | None


Cursors = dict[str, Cursor]

SOURCE_FILE = "taiki_cursor.svg"
DELAY_MS = 35
PNG_SIZES = [32, 48, 64, 96, 128]

DIR_PNG = "pngs"
DIR_CURSOR = "dist/taiki_cursor"
DIR_XCURSOR = f"{DIR_CURSOR}/cursors"
DIR_SCALABLE = f"{DIR_CURSOR}/cursors_scalable"


def export_inkscape(
    output_filename: str,
    output_format: Literal["svg", "png"],
    layers: list[str],
    actions: list[str],
    size: int,
) -> None:
    """Export the provided layers as a PNG file using Inkscape."""
    args = [
        "inkscape",
        SOURCE_FILE,
        "--export-filename",
        output_filename,
        "--export-id",
        ";".join(layers),
        "--export-width",
        f"{size}",
        "--export-height",
        f"{size}",
        "--export-id-only",
        "--export-area-page",
    ]

    if output_format == "png":
        args.extend(["--export-type", "png"])
    else:
        args.extend(["--export-type", "svg"])

    if len(actions) > 0:
        args.append("--actions")
        args.append(";".join(actions))

    _ = subprocess.run(args, check=True)


def write_xcursor_config(
    filename: str,
    cursor_name: str,
    cursor: Cursor,
    size: int,
) -> None:
    """Write an Xcursor config file for use with `xcursorgen`."""
    xhot = math.floor(cursor["hotspot"][0] * (size / 32))
    yhot = math.floor(cursor["hotspot"][1] * (size / 32))

    with Path(filename).open(mode="a") as f:
        if cursor["rotation_steps"] is None:
            _ = f.write(f"{size} {xhot} {yhot} {DIR_PNG}/{cursor_name}_{size}.png\n")
            return
        for i in range(cursor["rotation_steps"]):
            filename = f"{DIR_PNG}/{cursor_name}_{size}_{i}.png"
            _ = f.write(f"{size} {xhot} {yhot} {filename} {DELAY_MS}\n")


def build_all_cursors(cursors: Cursors, aliases: Aliases) -> None:
    """Build and symlink all cursors in `cursors.json`."""
    for cursor_name, cursor in cursors.items():
        xcursor_filename = f"{DIR_PNG}/xcursor_{cursor_name}"

        with contextlib.suppress(FileNotFoundError):
            Path(xcursor_filename).unlink()

        layers = cursor["layers"] if cursor["layers"] is not None else [cursor_name]

        # build PNGs
        for size in PNG_SIZES:
            if cursor["rotation_steps"] is None:
                # static (non-animated cursor)
                filename = f"{DIR_PNG}/{cursor_name}_{size}.png"
                export_inkscape(filename, "png", layers, [], size)
            else:
                # animated cursor
                steps = cursor["rotation_steps"]
                degrees = 360 // steps
                rotation_layer = (
                    cursor["rotation_layer"]
                    if "rotation_layer" in cursor
                    else layers[0]
                )

                for i in range(steps):
                    filename = f"{DIR_PNG}/{cursor_name}_{size}_{i}.png"
                    actions = [
                        f"select-by-id:{rotation_layer}",
                        f"transform-rotate:{degrees * i}",
                    ]
                    export_inkscape(filename, "png", layers, actions, size)

            write_xcursor_config(xcursor_filename, cursor_name, cursor, size)

        # build Xcursor file
        _ = subprocess.run(
            [
                "/usr/bin/env",
                "xcursorgen",
                xcursor_filename,
                f"{DIR_XCURSOR}/{cursor_name}",
            ],
            check=True,
        )

        # link Xcursor aliases
        for alias in aliases.get(cursor_name, []):
            Path(f"{DIR_XCURSOR}/{alias}").symlink_to(cursor_name)


def load_cursors(filename: str) -> Cursors:
    """Load cursor data from `filename`."""
    with Path(filename).open() as c:
        cursors = cast("Cursors", json.load(c))

    for cursor in cursors.values():
        cursor["hotspot"] = cursor.get("hotspot")
        cursor["layers"] = cursor.get("layers", None)
        cursor["rotation_layer"] = cursor.get("rotation_layer", None)
        cursor["rotation_steps"] = cursor.get("rotation_steps", None)

    return cursors


def load_aliases(filename: str) -> Aliases:
    """Load all cursor aliases from `filename`."""
    with Path(filename).open() as a:
        return cast("Aliases", json.load(a))


def main() -> None:
    """Build the cursor theme."""
    for directory in [DIR_PNG, DIR_XCURSOR, DIR_SCALABLE]:
        Path(directory).mkdir(parents=True, exist_ok=True)
    _ = shutil.copy("index.theme", f"{DIR_CURSOR}/index.theme")

    cursors = load_cursors("data/cursors.json")
    aliases = load_aliases("data/aliases.json")

    build_all_cursors(cursors, aliases)


if __name__ == "__main__":
    main()
