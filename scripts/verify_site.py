"""Verify HTML page structure and local asset/link references for CODSOFT showcase."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.has_title = False
        self._in_title = False
        self.title_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "title":
            self._in_title = True
        for key, val in attrs:
            if key.lower() in {"href", "src"} and val:
                self.links.append(val.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text += data
            if self.title_text.strip():
                self.has_title = True


def main() -> int:
    html_files = sorted(ROOT.glob("*.html"))
    if not html_files:
        print("ERROR: No HTML files found in repository root.")
        return 1

    errors: list[str] = []
    checked_links = 0

    for html_path in html_files:
        content = html_path.read_text(encoding="utf-8", errors="replace")
        if "<!doctype html" not in content.lower():
            errors.append(f"{html_path.name}: missing <!DOCTYPE html>")

        parser = LinkCollector()
        parser.feed(content)
        if not parser.has_title:
            errors.append(f"{html_path.name}: missing non-empty <title>")

        for raw in parser.links:
            if raw.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#")):
                continue
            rel = unquote(raw.split("#", 1)[0].split("?", 1)[0])
            if not rel:
                continue
            target = (html_path.parent / rel).resolve()
            checked_links += 1
            if not target.exists():
                errors.append(f"{html_path.name}: broken local reference '{raw}'")

    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        return 1

    print(f"Verified {len(html_files)} HTML pages and {checked_links} local asset/page links cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
