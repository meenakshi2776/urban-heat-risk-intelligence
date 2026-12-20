# Skip a date whose files cannot be read, and report it. Safe to run more than once.
import json

if "_process_once" not in globals():
    _process_once, _composite_once = process_scene, composite
    skipped = []


def process_scene(assets, grid):
    try:
        return _process_once(assets, grid)
    except Exception:
        name = assets["red"][0].split("?")[0].split("/")[-1]
        skipped.append(name)
        print("SKIPPED:", name)
        with open("skipped.json", "w") as handle:
            json.dump(skipped, handle)
        if len(skipped) > 3:
            raise RuntimeError("More than 3 dates failed; this looks like a wider problem")
        return None


def composite(scenes):
    return _composite_once([s for s in scenes if s is not None])
