# desk-proxy

[![check](https://github.com/bennysc/desk-proxy/actions/workflows/check.yml/badge.svg)](https://github.com/bennysc/desk-proxy/actions/workflows/check.yml)

Linux desktops that behave like Windows or macOS, and a probe that measures how close they are. For testing and training
computer-use models on more than one kind of desktop, in containers, without a Windows or macOS licence.

Part of [DeskBench](https://deskbench.ai) ([code](https://github.com/bennysc/desk-bench)). Made by
[Ben Cunningham](https://contextbandit.com).

> **Early prototype.** Two desktops and six behaviours. The targets come from public documentation. No real Windows or Mac has been
> measured yet.

| Like Windows 11 (KDE Plasma) | Like macOS 15 (Xfce and Plank) |
|---|---|
| ![A window on the Windows-like desktop](docs/windows.jpg) | ![A window on the Mac-like desktop](docs/mac.jpg) |

## What is measured

The probe uses a real mouse pointer and keyboard on a plain window, and looks at what the window did.

| | Windows-like | Windows 11 | Mac-like | macOS 15 |
|---|---|---|---|---|
| Height of the title bar | 33 px | 32 px | 28 px | not known yet |
| Double-click the title | maximize | maximize | maximize | maximize |
| Drag to the left edge | left half | left half | left half | left half |
| Drag to the top edge | maximize | maximize | maximize | maximize |
| Super + Left | left half | left half | nothing | not known yet |
| Minimize, and back from the bar | works | works | works | works |

## Try it

```sh
docker build -t desk-proxy .
docker run --rm --network none desk-proxy          # both desktops, about a minute
docker run --rm --network none desk-proxy windows  # one of them
```

`--out FOLDER` also writes the results as JSON and a picture of the desktop. The exit code is 1 if a behaviour differs.

## Where things are

- `desk_proxy/desktops/`: one script per desktop. It starts the window manager and the bar on any X11 screen, so it can be used without the rest.
- `profiles/`: what the real systems do, one file per version, and where we know it from. `null` means we don't know yet.
- `desk_proxy/probe.py`: the actions, and what counts as the same.

## Next

- [ ] Run the same actions on a real Windows 11, then on a real Mac, and replace the documented values.
- [ ] More behaviours: snapping to quarters, window switching, menus, file dialogs, scrolling, keyboard shortcuts.
- [ ] Let DeskBench vary the desktop around an app the way it already varies window, size and wording.

Please don't add icons, fonts, wallpapers or logos of Apple or Microsoft. This project copies behaviour, not artwork, and has no
connection to either company.

## Work on it

```sh
uv run ruff check . && uv run mypy && uv run pytest
```

Apache-2.0. The desktops in the container have their own licences.
