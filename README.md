# Taiki Cursor 大気

![AUR Version](https://img.shields.io/aur/version/xcursor-taiki-git) ![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/p-mng/taiki_cursor/build-cursor.yaml)

A free, scalable cursor theme.

| Light Theme                      | Dark Theme                     |
| -------------------------------- | ------------------------------ |
| ![Light Theme](assets/light.png) | ![Dark Theme](assets/dark.png) |

## Features

- Pixel-perfect rendering on different resolutions (`24px`, `36px`, `48px`, `72px`, and `96px` variants are built by default)
- Light and dark variants, with and without drop shadows

## Installation

A package is available on the AUR: [`xcursor-taiki-git`](https://aur.archlinux.org/packages/xcursor-taiki-git). Manual installation:

1. Install Python, Inkscape, ImageMagick, and xcursorgen
2. Build the cursor theme with `make build`
3. Install manually or run `sudo make install`
4. Select one of the installed cursor variants in your desktop environment's settings

Uninstall using `sudo make uninstall`.

## Contributing

Help is always welcome. However, I would like to discuss large changes, such as design modifications, before any contributions are made. The following resources may be helpful when editing the source files:

- W3C cursor specification: <https://www.w3.org/TR/css-ui-3/#predefined-cursors>
- Freedesktop.org cursor specification: <https://www.freedesktop.org/wiki/Specifications/cursor-spec/>
- MDN CSS reference: <https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/cursor#keyword>

The following features are planned and could be added in the future:

- Windows support
- Support for the [hyprcursor](https://github.com/hyprwm/hyprcursor) format
- More "novelty" cursors (e.g., `pirate`, `wayland-cursor`, and `coffee_mug`)

The theme is fully designed using Inkscape, and relies on a custom build pipeline (`build.py`) to build the theme.

## Honorable Mentions

- The cursor's design is heavily based on [White Cursor](https://www.deviantart.com/1davi/art/White-Cursor-382757360) by 1davi
- Most aliases were taken straight from [hackneyed-x11-cursors](https://gitlab.com/Enthymeme/hackneyed-x11-cursors) by Richard Ferreira
- Preview background by [@danesduet](https://unsplash.com/@danesduet)

## Licensing

![CC BY-SA 4.0 Badge](https://licensebuttons.net/l/by-sa/4.0/88x31.png)

All source code files in this repository (e.g., build scripts) are licensed under the MIT License. Media files, including the cursor source file (`taiki_cursor.svg`) and image assets, are licensed under the Creative Commons BY-SA 4.0 license.
