"""Verify HTML page structure, security attributes, and local asset references for CODSOFT showcase."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.has_title = False
        self.has_lang = False
        self.has_viewport = False
        self.unsafe_blank_links: list[str] = []
        self._in_title = False
        self.title_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        attr_map = {k.lower(): (v or "").strip() for k, v in attrs}

        if lower == "html" and attr_map.get("lang"):
            self.has_lang = True
        elif lower == "meta" and attr_map.get("name", "").lower() == "viewport":
            self.has_viewport = bool(attr_map.get("content"))
        elif lower == "title":
            self._in_title = True
        elif lower == "a" and attr_map.get("target", "").lower() == "_blank":
            rel_tokens = {tok.lower() for tok in attr_map.get("rel", "").split()}
            if "noopener" not in rel_tokens:
                self.unsafe_blank_links.append(attr_map.get("href", "<unknown>"))

        for key in ("href", "src"):
            val = attr_map.get(key)
            if val:
                self.links.append(val)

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
        if not parser.has_lang:
            errors.append(f"{html_path.name}: missing <html lang=...>")
        if not parser.has_viewport:
            errors.append(f"{html_path.name}: missing <meta name=\"viewport\">")
        if not parser.has_title:
            errors.append(f"{html_path.name}: missing non-empty <title>")
        for href in parser.unsafe_blank_links:
            errors.append(f"{html_path.name}: target=\"_blank\" link missing rel=\"noopener\": {href}")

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
