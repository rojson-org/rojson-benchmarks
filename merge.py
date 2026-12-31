"""Joins the files of the results folder into results.json."""
import json
from pathlib import Path

HERE = Path(__file__).parent
read = lambda name: json.loads((HERE / "results" / f"{name}.json").read_text("utf-8"))


def layout(value, indent=0):
    """One measurement per line, so that changes are easy to compare."""
    pad = " " * (indent + 1)
    if isinstance(value, dict) and any(isinstance(x, (dict, list)) for x in value.values()):
        lines = [f"{pad}{json.dumps(key)}: {layout(x, indent + 1)}" for key, x in value.items()]
        return "{\n" + ",\n".join(lines) + "\n" + " " * indent + "}"
    if isinstance(value, list):
        return "[\n" + ",\n".join(pad + layout(x, indent + 1) for x in value) + "\n" + " " * indent + "]"
    return json.dumps(value)


results = {
    "sizes": read("shapes"),
    "python": {"flat": read("python-flat"), "orders": read("python-orders")},
    "small": read("small"),
    **{name: read(name) for name in ("php", "javascript", "java", "dotnet")},
}
(HERE / "results.json").write_text(layout(results) + "\n", "utf-8")
