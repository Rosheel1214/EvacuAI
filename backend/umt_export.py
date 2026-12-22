"""Create a single offline version from the same source files as the live preview."""
import json
from pathlib import Path

from .umt_map import ROOT, build_graph, load_campus, route


def render_html():
    model = load_campus()
    graph = build_graph(model)
    targets = model["landmarks"] + model["gates"] + model["areas"]
    paths = {
        b["id"]: {t["id"]: route(graph, b["door"], t["point"]) for t in targets}
        for b in model["buildings"]
    }
    payload = json.dumps({"map": model, "paths": paths}, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c")
    source = ROOT / "frontend" / "umt"

    def read(filename):
        return (source / filename).read_text(encoding="utf-8")

    artwork = read("art.js").replace("export ", "")
    # The module import is replaced by the inlined artwork above.
    controller = read("map.js").split("from './art.js';", 1)[1]
    html = read("index.html").replace(
        '<link rel="stylesheet" href="style.css" />',
        f'<style>\n{read("style.css")}\n</style>',
    )
    html = html.replace('<script src="/pixi.min.js"></script>', "")
    return html.replace(
        '<script type="module" src="map.js"></script>',
        f'<script type="module">\nwindow.EVACUAI_OFFLINE={payload};\n'
        f'{artwork}\n{controller}\n</script>',
    )


if __name__ == "__main__":
    destination = Path("EvacuAI-Solar-Walk.html")
    with destination.open("x", encoding="utf-8") as file:
        file.write(render_html())
    print(f"Open {destination.resolve()} in your browser.")
