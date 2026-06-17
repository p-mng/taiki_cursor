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
        args.extend(["--export-plain-svg", "--export-type", "svg"])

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
        # remove existing Xcursor file
        xcursor_filename = f"{DIR_PNG}/xcursor_{cursor_name}"

        with contextlib.suppress(FileNotFoundError):
            Path(xcursor_filename).unlink()

        layers = [cursor_name] if cursor["layers"] is None else cursor["layers"]

        svg_dirname = f"{DIR_SCALABLE}/{cursor_name}"
        Path(svg_dirname).mkdir(parents=True, exist_ok=True)

        if cursor["rotation_steps"] is None:
            # build static PNGs
            for size in PNG_SIZES:
                filename_png = f"{DIR_PNG}/{cursor_name}_{size}.png"
                export_inkscape(filename_png, "png", layers, [], size)
                write_xcursor_config(xcursor_filename, cursor_name, cursor, size)

            # build static SVG
            filename_svg = f"{svg_dirname}/{cursor_name}.svg"
            export_inkscape(filename_svg, "svg", layers, [], 32)

            metadata = [
                {
                    "filename": f"{cursor_name}.svg",
                    "hotspot_x": cursor["hotspot"][0],
                    "hotspot_y": cursor["hotspot"][1],
                    "nominal_size": 32,
                },
            ]
            with Path(f"{svg_dirname}/metadata.json").open(mode="w+") as f:
                json.dump(metadata, f)
        else:
            steps = cursor["rotation_steps"]
            degrees = 360 // steps
            rotation_layer = (
                layers[0]
                if cursor["rotation_layer"] is None
                else cursor["rotation_layer"]
            )

            metadata = []

            for i in range(steps):
                actions = [
                    f"select-by-id:{rotation_layer}",
                    f"transform-rotate:{degrees * i}",
                ]

                # build animated PNGs
                for size in PNG_SIZES:
                    filename_png = f"{DIR_PNG}/{cursor_name}_{size}_{i}.png"
                    export_inkscape(filename_png, "png", layers, actions, size)
                    write_xcursor_config(xcursor_filename, cursor_name, cursor, size)

                # build animated SVGs
                filename_svg = f"{svg_dirname}/{cursor_name}_{i}.svg"
                export_inkscape(filename_svg, "svg", layers, actions, 32)

                metadata.append(
                    {
                        "filename": filename_svg,
                        "delay": DELAY_MS,
                        "hotspot_x": cursor["hotspot"][0],
                        "hotspot_y": cursor["hotspot"][1],
                        "nominal_size": 32,
                    },
                )
                with Path(f"{svg_dirname}/metadata.json").open(mode="w+") as f:
                    json.dump(metadata, f)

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

        # link Xcursor/SVG aliases
        for alias in aliases.get(cursor_name, []):
            Path(f"{DIR_XCURSOR}/{alias}").symlink_to(cursor_name)
            Path(f"{DIR_SCALABLE}/{alias}").symlink_to(
                cursor_name,
                target_is_directory=True,
            )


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
