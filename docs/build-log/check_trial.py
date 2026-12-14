"""Keep the management scoreboard and its linked trial evidence consistent."""

from pathlib import Path
import re

base = Path(__file__).resolve().parent
register = (base / "claims-register.md").read_text()
pilot = (base / "development-pilot.md").read_text()
sections = {
    heading.lower().replace(" ", "-"): body
    for heading, body in (s.split("\n", 1) for s in pilot.split("\n## ")[1:])
}

for number in range(36, 41):
    claim = f"C-{number}"
    rows = [s for s in register.splitlines() if s.startswith(f"| {claim} |")]
    if len(rows) != 1 or register.count(f"- **{claim} · ") != 1:
        raise SystemExit(f"{claim} needs one scoreboard row and its original registration")
    grade = re.search(r"\*\*([A-Z ]+)(?:, scoped)?\*\*", rows[0])
    link = re.search(r"\(development-pilot\.md#([a-z-]+)\)", rows[0])
    if not grade or not link or link[1] not in sections:
        raise SystemExit(f"Missing grade or evidence section for {claim}")
    if f"**{claim} · {grade[1]}" not in sections[link[1]]:
        raise SystemExit(f"Check the evidence and scoreboard grade for {claim}")

for name in ("development-pilot.md", "trial-layout.md", "isolated-rehearsal.md", "clean-bootstrap.md"):
    source = (base / name).read_text()
    for href in re.findall(r"\]\(([^)]+)\)", source):
        if href.startswith(("https://", "#")):
            continue
        if not (base / href.split("#", 1)[0]).is_file():
            raise SystemExit(f"{name} links to a missing file at {href}")
print("Verified the management trial grades and local evidence links.")
