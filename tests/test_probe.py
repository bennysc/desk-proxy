import json

from desk_proxy.probe import PROFILES, compare
from desk_proxy.screen import DESKTOPS, HERE


def test_every_desktop_has_a_script_and_a_profile() -> None:
    kinds = []
    for d in DESKTOPS.values():
        assert (HERE / "desktops" / d.script).exists()
        profile = json.loads((PROFILES / f"{d.target}.json").read_text(encoding="utf-8"))
        assert profile["source"]
        kinds.append(set(profile["behaviour"]))
    assert all(k == kinds[0] for k in kinds)


def test_verdicts() -> None:
    target = {"title_bar_px": 32, "drag_top_edge": "maximize", "restore": True, "super_left": None}
    found = {"title_bar_px": 33, "drag_top_edge": "nothing", "restore": False, "super_left": "left half"}
    assert compare(found, target) == {
        "title_bar_px": "close",
        "drag_top_edge": "differs",
        "restore": "differs",
        "super_left": "unknown",
    }
    assert compare({"title_bar_px": 25}, {"title_bar_px": 32}) == {"title_bar_px": "differs"}
