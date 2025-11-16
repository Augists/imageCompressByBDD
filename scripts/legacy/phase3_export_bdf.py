"""
Phase 3 Step 2: Convert existing JSON BDD outputs into the compact BDF format.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bdd.serialize import NodeEntry, write_bdf


PHASE1_COMPRESSED = ROOT / "data" / "phase-1" / "compressed"
PHASE2_COMPRESSED = ROOT / "data" / "phase-2" / "compressed"
OUTPUT_DIR = ROOT / "data" / "bdf"


def collect_json_files() -> list[Path]:
    files = []
    for directory in (PHASE1_COMPRESSED, PHASE2_COMPRESSED):
        if directory.exists():
            files.extend(directory.glob("*.json"))
    return files


def convert_file(path: Path) -> Path:
    data = json.loads(path.read_text(encoding="utf-8"))
    nodes = []
    metadata = {
        "width": data.get("width"),
        "height": data.get("height"),
        "variable_order": [],
        "planes": [],
        "type": "binary",
        "name": data.get("name", path.stem),
    }
    if "planes" in data:
        metadata["type"] = data.get("type", "grayscale")
        for plane in data["planes"]:
            metadata["variable_order"] = plane["bdd"]["order"]
            metadata["planes"].append({"bit": plane["bit"], "root": plane["bdd"]["root"]})
            for entry in plane["bdd"]["nodes"]:
                nodes.append(NodeEntry(entry["id"], entry["level"], entry["low"], entry["high"]))
    elif "channels" in data:
        metadata["type"] = "rgb"
        for channel in data["channels"]:
            channel_entry = {"channel": channel["channel"], "planes": []}
            for plane in channel["planes"]:
                channel_entry["planes"].append({"bit": plane["bit"], "root": plane["bdd"]["root"]})
                metadata["variable_order"] = plane["bdd"]["order"]
                for entry in plane["bdd"]["nodes"]:
                    nodes.append(NodeEntry(entry["id"], entry["level"], entry["low"], entry["high"]))
            metadata["planes"].append(channel_entry)
    else:
        metadata["variable_order"] = data["order"]
        metadata["root"] = data["root"]
        for entry in data["nodes"]:
            nodes.append(NodeEntry(entry["id"], entry["level"], entry["low"], entry["high"]))
    output_path = OUTPUT_DIR / f"{path.stem}.bdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_bdf(output_path, metadata, nodes, use_varint=True)
    return output_path


def run() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = []
    for json_file in collect_json_files():
        outputs.append(str(convert_file(json_file)))
    print("Generated BDF files:", len(outputs))


if __name__ == "__main__":
    run()
