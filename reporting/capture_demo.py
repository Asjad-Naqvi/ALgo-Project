"""Run the public CLI for the loading trap and render its terminal transcript."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def capture(master, output):
    args = ["-m", "src", str(master), "1-47", "--mode", "both"]
    command = subprocess.run([sys.executable, *args], check=True, text=True, capture_output=True)
    campaign = json.loads(command.stdout)
    p, b = (campaign[mode][4] for mode in ("primary", "baseline"))
    if p["day"] != 5 or b["day"] != 5 or p["origin"] != 0 or p["route_cost"] != b["route_cost"]:
        raise ValueError("Unexpected Day 5 result for the campaign loading trap")
    suffix = f"Case {p['case_id']}   Day {p['day']}   HQ {p['origin']} -> site {p['target']}"
    lines = [
        "$ python3 " + " ".join(args),
        suffix + f"   Route cost {p['route_cost']}",
        f"Primary  | {p['status']} | load value {p['load_value']} | {len(p['alarm_dispatch'])} alarms",
        f"Baseline | {b['status']} | load value {b['load_value']}  | {len(b['alarm_dispatch'])} alarms",
    ]
    font = ImageFont.truetype("DejaVuSansMono.ttf", 29)
    width = max(int(font.getlength(line)) for line in lines) + 70
    face = Image.new("RGB", (width, 218), "#142C43")
    draw = ImageDraw.Draw(face)
    draw.rectangle((0, 0, width, 10), fill="#4B9B8B")
    for index, line in enumerate(lines):
        draw.text((33, 26 + 43 * index), line, font=font,
                  fill="#9AD8C9" if index == 0 else "#F4F8FB")
    output.parent.mkdir(parents=True, exist_ok=True)
    face.save(output)
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/analysis/campaign_cli.png"))
    args = parser.parse_args()
    capture(args.master, args.output)


if __name__ == "__main__":
    main()
