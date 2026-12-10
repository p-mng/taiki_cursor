import contextlib
import json
import math
import subprocess
from pathlib import Path
from typing import NamedTuple, TypedDict, cast

Aliases = dict[str, list[str]]


class Cursor(TypedDict):
    """Represents an entry in the `cursors.json` file."""

    hotspot: tuple[int, int]
    layers: list[str] | None
    rotation_layer: str | None
    rotation_steps: int | None


Cursors = dict[str, Cursor]


class Variant(NamedTuple):
    """A build variant of the cursor theme."""

    dirname: str
    name: str
    invert: bool
    shadow: bool


SOURCE_FILE = "taiki_cursor.svg"
DELAY_MS = 35
PNG_SIZES = [24, 36, 48, 72, 96]

# drop shadow, scaled per 24px of cursor size from the approved preview
SHADOW_OPACITY = 35
SHADOW_SIGMA = 0.75
SHADOW_OFFSET = 0.6

DIR_PNG = "pngs"
DIR_DIST = "dist"

# the first variant is exported from Inkscape; the others derive from its PNGs
VARIANTS = [
    Variant("taiki_cursor", "Taiki", False, False),
    Variant("taiki_cursor_shadow", "Taiki Shadow", False, True),
    Variant("taiki_cursor_black", "Taiki Black", True, False),
    Variant("taiki_cursor_black_shadow", "Taiki Black Shadow", True, True),
]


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
        "--export-id",
        ";".join(layers),
        "--export-width",
        f"{size}",
        "--export-height",
        f"{size}",
        "--export-id-only",
        "--export-area-page",
        "--export-type",
        "png",
    ]

    if len(actions) > 0:
        args.append("--actions")
        args.append(";".join(actions))

    _ = subprocess.run(args, check=True)


def shadow_args(size: int) -> list[str]:
    """Return ImageMagick arguments to add a drop shadow to a `size` px PNG."""
    scale = size / 24
    sigma = SHADOW_SIGMA * scale
    offset = SHADOW_OFFSET * scale
    pad = math.ceil(offset + 3 * sigma)

    return [
        "(",
        "+clone",
        "-background",
        "black",
        "-shadow",
        f"{SHADOW_OPACITY}x{sigma:g}+{offset:g}+{offset:g}",
        ")",
        "+swap",
        "-background",
        "none",
        "-compose",
        "over",
        "-composite",
        # anchor the cursor and pad the canvas for the shadow
        "-gravity",
        "NorthWest",
        "-background",
        "none",
        "-extent",
        f"{size + pad}x{size + pad}",
    ]


def transform_png(
    filename_src: str,
    filename_dst: str,
    size: int,
    variant: Variant,
) -> None:
    """Apply a variant's inversion and drop shadow to a PNG."""
    args = ["magick", filename_src]

    if variant.invert:
        args.extend(["-channel", "RGB", "-negate", "+channel"])

    if variant.shadow:
        args.extend(shadow_args(size))

    args.append(filename_dst)
    _ = subprocess.run(args, check=True)


def write_index_theme(filename: str, name: str) -> None:
    """Write the `index.theme` file with the theme set to `name`."""
    content = (
        Path("index.theme")
        .read_text()
        .replace(
            "Name = Taiki",
            f"Name = {name}",
        )
    )
    _ = Path(filename).write_text(content)


def write_xcursor_config(
    filename: str,
    cursor_name: str,
    cursor: Cursor,
    size: int,
    dir_png: str,
) -> None:
    """Write an Xcursor config file for use with `xcursorgen`."""
    xhot = math.floor(cursor["hotspot"][0] * (size / 32))
    yhot = math.floor(cursor["hotspot"][1] * (size / 32))

    with Path(filename).open(mode="a") as f:
        if cursor["rotation_steps"] is None:
            _ = f.write(f"{size} {xhot} {yhot} {dir_png}/{cursor_name}_{size}.png\n")
            return
        for i in range(cursor["rotation_steps"]):
            filename = f"{dir_png}/{cursor_name}_{size}_{i}.png"
            _ = f.write(f"{size} {xhot} {yhot} {filename} {DELAY_MS}\n")


def build_all_cursors(cursors: Cursors, aliases: Aliases) -> None:
    """Build and symlink all cursors in `cursors.json`."""
    for variant in VARIANTS:
        base = not (variant.invert or variant.shadow)
        dir_png = f"{DIR_PNG}/{variant.dirname}"
        dir_cursor = f"{DIR_DIST}/{variant.dirname}"
        dir_xcursor = f"{dir_cursor}/cursors"

        Path(dir_png).mkdir(parents=True, exist_ok=True)
        Path(dir_xcursor).mkdir(parents=True, exist_ok=True)
        write_index_theme(f"{dir_cursor}/index.theme", variant.name)

        for cursor_name, cursor in cursors.items():
            # remove existing Xcursor file
            xcursor_filename = f"{dir_png}/xcursor_{cursor_name}"

            with contextlib.suppress(FileNotFoundError):
                Path(xcursor_filename).unlink()

            layers = [cursor_name] if cursor["layers"] is None else cursor["layers"]

            if cursor["rotation_steps"] is None:
                # build static PNGs
                for size in PNG_SIZES:
                    filename_png = f"{dir_png}/{cursor_name}_{size}.png"
                    if base:
                        export_inkscape(filename_png, layers, [], size)
                    else:
                        transform_png(
                            f"{DIR_PNG}/taiki_cursor/{cursor_name}_{size}.png",
                            filename_png,
                            size,
                            variant,
                        )
                    write_xcursor_config(
                        xcursor_filename,
                        cursor_name,
                        cursor,
                        size,
                        dir_png,
                    )
            else:
                steps = cursor["rotation_steps"]
                degrees = 360 // steps
                rotation_layer = (
                    layers[0]
                    if cursor["rotation_layer"] is None
                    else cursor["rotation_layer"]
                )

                for i in range(steps):
                    actions = [
                        f"select-by-id:{rotation_layer}",
                        f"transform-rotate:{degrees * i}",
                    ]

                    # build animated PNGs
                    for size in PNG_SIZES:
                        filename_png = f"{dir_png}/{cursor_name}_{size}_{i}.png"
                        if base:
                            export_inkscape(
                                filename_png,
                                layers,
                                actions,
                                size,
                            )
                        else:
                            transform_png(
                                f"{DIR_PNG}/taiki_cursor/{cursor_name}_{size}_{i}.png",
                                filename_png,
                                size,
                                variant,
                            )
                        write_xcursor_config(
                            xcursor_filename,
                            cursor_name,
                            cursor,
                            size,
                            dir_png,
                        )

            # build Xcursor file
            _ = subprocess.run(
                [
                    "/usr/bin/env",
                    "xcursorgen",
                    xcursor_filename,
                    f"{dir_xcursor}/{cursor_name}",
                ],
                check=True,
            )

            # link Xcursor aliases
            for alias in aliases.get(cursor_name, []):
                filename = f"{dir_xcursor}/{alias}"
                with contextlib.suppress(FileNotFoundError):
                    Path(filename).unlink()
                Path(filename).symlink_to(cursor_name)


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
    cursors = load_cursors("data/cursors.json")
    aliases = load_aliases("data/aliases.json")

    build_all_cursors(cursors, aliases)


if __name__ == "__main__":
    main()
