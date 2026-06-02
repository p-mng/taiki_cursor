import contextlib
import json
import math
import shutil
import subprocess
import typing
from pathlib import Path

Aliases = dict[str, list[str]]


class Cursor(typing.TypedDict):
    """Represents an entry in the `cursors.json` file."""

    hotspot: tuple[int, int]
    layers: list[str]
    rotation_layer: str
    rotation_steps: int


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
        "--export-type",
        "png",
        "--export-id",
        ";".join(layers),
        "--export-width",
        f"{size}",
        "--export-height",
        f"{size}",
        "--export-id-only",
        "--export-area-page",
    ]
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
        if "rotation_steps" not in cursor:
            _ = f.write(f"{size} {xhot} {yhot} {DIR_PNG}/{cursor_name}_{size}.png\n")
            return
        for i in range(cursor["rotation_steps"]):
            filename = f"{DIR_PNG}/{cursor_name}_{size}_{i}.png"
            _ = f.write(
                f"{size} {xhot} {yhot} {filename} {DELAY_MS}\n",
            )


def build_all_cursors(cursors: Cursors, aliases: Aliases) -> None:
    """Build and symlink all cursors in `cursors.json`."""
    for cursor_name, cursor in cursors.items():
        with contextlib.suppress(FileNotFoundError):
            Path(f"{DIR_PNG}/xcursor_{cursor_name}").unlink()

        layers = cursor.get("layers", [cursor_name])
        for size in PNG_SIZES:
            if "rotation_steps" not in cursor:
                # static (non-animated cursor)
                export_inkscape(f"{DIR_PNG}/{cursor_name}_{size}.png", layers, [], size)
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
                    degrees_total = degrees * i
                    export_inkscape(
                        f"{DIR_PNG}/{cursor_name}_{size}_{i}.png",
                        layers,
                        [
                            f"select-by-id:{rotation_layer}",
                            f"transform-rotate:{degrees_total}",
                        ],
                        size,
                    )
            write_xcursor_config(
                f"{DIR_PNG}/xcursor_{cursor_name}",
                cursor_name,
                cursor,
                size,
            )

        _ = subprocess.run(
            [
                "/usr/bin/env",
                "xcursorgen",
                f"{DIR_PNG}/xcursor_{cursor_name}",
                f"{DIR_XCURSOR}/{cursor_name}",
            ],
            check=True,
        )

        for alias in aliases.get(cursor_name, []):
            Path(f"{DIR_XCURSOR}/{alias}").symlink_to(cursor_name)


def main() -> None:
    """Build the cursor theme."""
    for directory in [DIR_PNG, DIR_XCURSOR, DIR_SCALABLE]:
        Path(directory).mkdir(parents=True, exist_ok=True)
    _ = shutil.copy("index.theme", f"{DIR_CURSOR}/index.theme")

    with Path("data/cursors.json").open() as c:
        cursors: Cursors = json.load(c)
    with Path("data/aliases.json").open() as a:
        aliases: Aliases = json.load(a)

    build_all_cursors(cursors, aliases)


if __name__ == "__main__":
    main()
