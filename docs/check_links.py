"""Check ordinary relative links between the Markdown pages in this repository.

It does not check full web addresses, HTML links or links that have a title.
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def anchors(page):
    """The section names GitHub creates from headings, plus named anchors."""
    found = set(re.findall(r'<a name="([^"]+)"', page.read_text()))
    counts = {}
    for title in re.findall(r"^#+ +(.+)$", page.read_text(), re.M):
        title = re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", title)
        slug = re.sub(r"[^\w\- ]", "", title.lower().strip()).replace(" ", "-")
        repeat = counts.get(slug, 0)
        counts[slug] = repeat + 1
        found.add(f"{slug}-{repeat}" if repeat else slug)
    return found


bad = []
total = 0
for page in sorted(ROOT.rglob("*.md")):
    for link in re.findall(r"\]\(([^)\s]+)\)", page.read_text()):
        if re.match(r"[a-z]+:", link):
            continue
        path, _, section = link.partition("#")
        target = (page.parent / path).resolve() if path else page
        # The installer guide also links to repositories checked out beside this one.
        if not target.is_relative_to(ROOT):
            continue
        total += 1
        missing_section = (
            section and target.suffix == ".md" and target.is_file()
            and section not in anchors(target)
        )
        if not target.exists() or missing_section:
            bad.append(f"{page.relative_to(ROOT)}: {link}")
if bad:
    raise SystemExit("Broken links:\n" + "\n".join(bad))
print(f"Checked {total} links between pages.")
