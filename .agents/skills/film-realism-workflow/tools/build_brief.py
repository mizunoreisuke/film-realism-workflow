"""Rebuild the self-contained offline briefing form. No network or packages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build():
    def read(path):
        return path.read_text(encoding="utf-8").strip()
    mods = {}
    for path in sorted((ROOT / "modules").glob("*.md")):
        if path.stem == "README":
            continue
        content = read(path)
        mods[path.stem] = [content.splitlines()[0].lstrip("# "), content]
    start = read(ROOT / "AI_START.md")
    start = start[:start.index("**给创作者**")].rstrip() + "\n\n" + start[start.index("## 01　"):]
    data = dict(start=start, modules=mods)
    serialized = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    source = read(ROOT / "tools" / "brief.template.html")
    assert source.count("__WORKFLOW_DATA__") == 1
    return source.replace("__WORKFLOW_DATA__", serialized) + "\n"


if __name__ == "__main__":
    with (ROOT / "BRIEF.html").open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(build())
