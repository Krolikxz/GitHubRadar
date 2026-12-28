#!/usr/bin/env python3
"""Build a static offline catalogue from the public README only."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"^\[([^]]+)\]\((https://(?:github\.com|t\.me)/[^)]+)\)$")

def unwrap(value):
    match = LINK.fullmatch(value)
    return (match.group(1), match.group(2)) if match else (value, "")

def read_catalog(text):
    rows, seen = [], set()
    category = ""
    for line in text.splitlines():
        if line.startswith("## "):
            category = line[3:].strip()
        if not line.startswith("| [") or not line.endswith("|"):
            continue
        cells = [x.strip() for x in line.strip("|").split("|")]
        name, url = unwrap(cells[0])
        if not url.startswith("https://github.com/"):
            continue
        if len(cells) == 5:
            _, description, language, license_value, stars = cells
            topic, post_url = category, ""
            verified = False
        elif len(cells) == 7:
            _, topic, description, language, license_value, stars, post_value = cells
            _, post_url = unwrap(post_value)
            if not post_url.startswith("https://t.me/"):
                raise ValueError(f"No public Telegram post URL: {name}")
            verified = True
        else:
            raise ValueError(f"Unexpected table width for {name}: {len(cells)}")
        license_name, license_url = unwrap(license_value)
        digits = re.sub(r"\s", "", stars)
        canonical = url.rstrip("/").lower()
        if canonical in seen:
            raise ValueError(f"Duplicate project: {url}")
        seen.add(canonical)
        rows.append(dict(name=name, url=url, topic=topic,
                         description=description, language=language, license=license_name,
                         license_url=license_url, stars=int(digits) if digits.isdecimal() else None,
                         post_url=post_url, verified=verified))
    if not rows:
        raise ValueError("No project rows found")
    return rows

def main():
    rows = read_catalog((ROOT / "README.md").read_text(encoding="utf-8"))
    data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    template = (ROOT / "scripts" / "catalog_template.html").read_text(encoding="utf-8")
    if template.count("__CATALOG_DATA__") != 1:
        raise ValueError("Catalogue template placeholder missing or duplicated")
    output = ROOT / "docs" / "index.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(template.replace("__CATALOG_DATA__", data), encoding="utf-8")
    print(f"Built {len(rows)} projects ({sum(row['verified'] for row in rows)} with publication links): {output}")

if __name__ == "__main__":
    main()
