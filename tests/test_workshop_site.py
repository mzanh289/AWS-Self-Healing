from __future__ import annotations

import importlib.util
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "build_workshop_site.py"
SITE = ROOT / "workshop" / "site" / "index.html"


class WorkshopParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lesson_ids: list[str] = []
        self.nav_targets: list[str] = []
        self.lab_count = 0
        self.hrefs: list[str] = []
        self.in_nav = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "article" and values.get("class") == "lesson":
            self.lesson_ids.append(values.get("id", ""))
        if tag == "section" and values.get("class") == "lab":
            self.lab_count += 1
        if tag == "ol" and "nav" in (values.get("class") or "").split():
            self.in_nav = True
        if tag == "a":
            href = values.get("href")
            if href:
                self.hrefs.append(href)
                if self.in_nav and href.startswith("#lesson-"):
                    self.nav_targets.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag == "ol" and self.in_nav:
            self.in_nav = False


def test_standalone_workshop_site_builds_all_bilingual_lessons() -> None:
    spec = importlib.util.spec_from_file_location("build_workshop_site", BUILDER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build()

    markup = SITE.read_text(encoding="utf-8")
    parser = WorkshopParser()
    parser.feed(markup)

    assert len(parser.lesson_ids) == 15
    assert len(parser.nav_targets) == 15
    assert parser.lab_count == 15
    assert "<strong>VI:</strong>" in markup
    assert "<strong>EN:</strong>" in markup
    assert "not FCAJ template" in markup
    assert "PR proposal ≠ recovery" in markup
    assert "AWS deployment, live account evidence" in markup

    for href in parser.hrefs:
        if href.startswith(("http://", "https://", "mailto:", "#")):
            continue
        local = (SITE.parent / href.split("#", 1)[0]).resolve()
        assert local.is_relative_to(ROOT.resolve()), f"site link escapes repository: {href}"
        assert local.exists(), f"broken local workshop link: {href}"
