"""Do things to a window with mouse and keyboard, note what happened, and compare that with a real system's profile.

python3 -m desk_proxy.probe [windows] [mac] [--out FOLDER]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from desk_proxy.screen import DESKTOPS, Desktop, Screen

PROFILES = Path(__file__).parent.parent / "profiles"


class Probe:
    def __init__(self, screen: Screen, desktop: Desktop) -> None:
        self.s, self.d = screen, desktop

    def frame(self) -> tuple[int, int, int, int, int]:
        """The window with its frame: left, top, width, height, and the height of the title bar."""
        edges = self.s.sh(f"xprop -id {self.s.window} _NET_FRAME_EXTENTS")
        left, right, top, bottom = (int(n) for n in re.findall(r"\d+", edges.split("=")[1]))
        info = self.s.sh(f"xwininfo -id {self.s.window}")
        x, y, w, h = (
            int(re.search(rf"{key}:\s+(-?\d+)", info)[1])  # type: ignore[index]
            for key in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")
        )
        return x - left, y - top, w + left + right, h + top + bottom, top

    def reset(self) -> None:
        self.s.sh(f"wmctrl -i -r {self.s.window} -b remove,maximized_vert,maximized_horz")
        time.sleep(0.5)
        w = self.s.window
        self.s.do("windowactivate", w, "windowsize", w, 1100, 700, "windowmove", w, 420, 160)
        time.sleep(1)

    def shape(self) -> str:
        width, height = self.s.size
        x, _, w, h, _ = self.frame()
        if w > width * 0.95 and h > height * 0.85:
            return "maximize"
        if x <= 8 and abs(w - width / 2) < width * 0.06 and h > height * 0.85:
            return "left half"
        return "nothing"

    def title(self) -> tuple[int, int]:
        """A point on the title bar, away from the buttons on either side."""
        x, y, w, _, bar = self.frame()
        return x + w // 3, y + bar // 2

    def drag_title(self, to_x: int, to_y: int) -> str:
        self.reset()
        x, y = self.title()
        self.s.do("mousemove", x, y, "sleep", 0.2, "mousedown", 1)
        for k in range(1, 31):
            self.s.do("mousemove", round(x + (to_x - x) * k / 30), round(y + (to_y - y) * k / 30), "sleep", 0.02)
        time.sleep(1.2)
        self.s.do("mouseup", 1)
        time.sleep(1)
        return self.shape()

    def visible(self) -> bool:
        shown = "IsViewable" in self.s.sh(f"xwininfo -id {self.s.window}")
        return shown and "HIDDEN" not in self.s.sh(f"xprop -id {self.s.window} _NET_WM_STATE")

    def minimize_and_restore(self) -> bool:
        """Minimize with the button, then click along the task bar or dock until the window is back."""
        self.reset()
        x, y, w, _, bar = self.frame()
        across = x + self.d.minimize_x + (w if self.d.minimize_x < 0 else 0)
        self.s.do("mousemove", across, y + bar // 2, "click", 1)
        time.sleep(1.5)
        if self.visible():
            return False
        width, height = self.s.size
        # A click on something else in the bar can open a menu, so Escape comes first each time.
        for spot in [width // 2 - 2, *range(180, width // 2, 60)]:
            self.s.do("key", "Escape", "mousemove", spot, height - self.d.task_y, "sleep", 0.6, "click", 1)
            time.sleep(1.2)
            if self.visible():
                return True
        return False

    def run(self) -> dict[str, Any]:
        width, height = self.s.size
        self.reset()
        found: dict[str, Any] = {"title_bar_px": self.frame()[4]}
        self.s.do("mousemove", *self.title(), "click", "--repeat", 2, "--delay", 90, 1)
        time.sleep(1.2)
        found["double_click_title"] = self.shape()
        found["drag_left_edge"] = self.drag_title(0, height // 2)
        found["drag_top_edge"] = self.drag_title(width // 2, 0)
        self.reset()
        self.s.do("key", "super+Left")
        time.sleep(1)
        found["super_left"] = self.shape()
        found["minimize_and_restore"] = self.minimize_and_restore()
        return found


def verdict(found: Any, target: Any) -> str:
    if target is None:
        return "unknown"
    if found == target:
        return "match"
    # Sizes come in steps on the Linux side, so a pixel or two is as near as it gets.
    sizes = type(found) is int and type(target) is int
    return "close" if sizes and abs(found - target) <= 2 else "differs"


def compare(found: dict[str, Any], target: dict[str, Any]) -> dict[str, str]:
    """For every behaviour of the target: match, close (sizes only), differs, or unknown where the target has no value."""
    return {k: verdict(found[k], want) for k, want in target.items()}


def main() -> None:
    p = argparse.ArgumentParser(description="Measure the desktops and compare them with the real systems' profiles.")
    p.add_argument("desktops", nargs="*", default=list(DESKTOPS), help=" ".join(DESKTOPS))
    p.add_argument("--out", type=Path, help="folder for the results and a picture of each desktop")
    a = p.parse_args()
    wrong = 0
    for n, name in enumerate(a.desktops):
        desktop = DESKTOPS[name]
        profile = json.loads((PROFILES / f"{desktop.target}.json").read_text(encoding="utf-8"))
        screen = Screen(desktop, 90 + n)
        try:
            if a.out:
                a.out.mkdir(parents=True, exist_ok=True)
                screen.save(a.out / f"{name}.png")
            found = Probe(screen, desktop).run()
        finally:
            screen.close()
        verdicts = compare(found, profile["behaviour"])
        wrong += "differs" in verdicts.values()
        print(f"\n{name}, compared with {desktop.target} ({profile['source']})")
        for k, v in verdicts.items():
            print(f"  {v:8} {k:21} here {found[k]!s:10} there {profile['behaviour'][k]}")
        if a.out:
            result = {"desktop": name, "target": desktop.target, "found": found, "verdict": verdicts}
            (a.out / f"{name}.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    sys.exit(wrong > 0)


if __name__ == "__main__":
    main()
