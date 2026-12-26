"""A virtual screen with one of the desktops on it and one plain window to do things to."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
TITLE = "Desk Proxy test window"
WINDOW = f"import tkinter; w = tkinter.Tk(); w.title({TITLE!r}); w.geometry('1100x700+420+160'); w.mainloop()"


@dataclass(frozen=True)
class Desktop:
    script: str
    target: str
    bar: str
    """Window class of the task bar or dock."""
    minimize_x: int
    """Where the minimize button is, from the left edge of the frame, or from the right edge if negative."""
    task_y: int
    """Height, from the bottom of the screen, of the row in the task bar or dock where a minimized window comes back."""


DESKTOPS = {
    "windows": Desktop("windows.sh", "windows-11", "plasmashell", minimize_x=-75, task_y=22),
    "mac": Desktop("mac.sh", "macos-15", "plank", minimize_x=46, task_y=40),
}


class Screen:
    def __init__(self, desktop: Desktop, number: int = 90, size: tuple[int, int] = (1920, 1080)) -> None:
        self.size = size
        self.home = tempfile.mkdtemp(prefix="desk-proxy-")
        runtime = Path(self.home, "run")
        runtime.mkdir(mode=0o700)
        self.env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin", "LANG": "C.UTF-8", "HOME": self.home, "DISPLAY": f":{number}",
            "XDG_RUNTIME_DIR": str(runtime), "XDG_DATA_DIRS": "/usr/share", "XDG_CONFIG_DIRS": "/etc/xdg",
        }  # fmt: skip
        self.running: list[subprocess.Popen[bytes]] = []
        self.start("Xvfb", f":{number}", "-screen", "0", f"{size[0]}x{size[1]}x24", "-nolisten", "tcp")
        self.until(lambda: subprocess.run(["xdpyinfo"], env=self.env, capture_output=True).returncode == 0, "the screen")
        self.start("dbus-run-session", "bash", str(HERE / "desktops" / desktop.script))
        self.until(lambda: "Name:" in self.sh("wmctrl -m"), "the window manager")
        self.until(lambda: self.sh(f"xdotool search --onlyvisible --class '{desktop.bar}'") != "", "the task bar or dock")
        self.start(sys.executable, "-c", WINDOW)
        self.until(lambda: self.sh(f"xdotool search --onlyvisible --name '^{TITLE}'") != "", "the test window")
        self.window = self.sh(f"xdotool search --onlyvisible --name '^{TITLE}'").split()[0]
        self.until(self.still, "the desktop to finish drawing", 40)

    def start(self, *command: str) -> None:
        log = open(Path(self.home, "log.txt"), "ab")
        self.running.append(subprocess.Popen(command, env=self.env, stdout=log, stderr=log, start_new_session=True))

    def until(self, done: Callable[[], bool], what: str, seconds: float = 30) -> None:
        end = time.time() + seconds
        while time.time() < end:
            if done():
                return
            time.sleep(0.25)
        raise TimeoutError(f"waited {seconds:.0f} s for {what}; see {self.home}/log.txt")

    def still(self) -> bool:
        """Two pictures, a second and a half apart, are the same."""
        first = self.picture()
        time.sleep(1.5)
        return first == self.picture()

    def picture(self) -> bytes:
        return subprocess.run(["import", "-window", "root", "rgb:-"], env=self.env, capture_output=True, check=True).stdout

    def save(self, path: Path) -> None:
        subprocess.run(["import", "-window", "root", str(path)], env=self.env, check=True)

    def sh(self, command: str) -> str:
        return subprocess.run(command, shell=True, env=self.env, capture_output=True, text=True).stdout

    def do(self, *words: object) -> None:
        """One xdotool command."""
        subprocess.run(["xdotool", *map(str, words)], env=self.env, check=True)

    def close(self) -> None:
        for p in reversed(self.running):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
