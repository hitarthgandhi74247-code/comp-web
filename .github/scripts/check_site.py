"""Validate static HTML, CSS, and local asset references for the site."""

from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OPTIONAL_ASSETS = {"assets/infrastructure.mp4"}


class SiteHTMLValidator(HTMLParser):
    """Collect local links, image alt checks, and element IDs from an HTML file."""

    def __init__(self, filename: str) -> None:
        super().__init__(convert_charrefs=True)
        self.filename = filename
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)

        if "id" in attr_map and attr_map["id"] is not None:
            el_id = attr_map["id"]
            if el_id in self.ids:
                self.errors.append(f"{self.filename}: duplicate id '{el_id}'")
            self.ids.add(el_id)

        if tag == "img" and "alt" not in attr_map:
            self.errors.append(f"{self.filename}: <img> missing alt attribute")

        for attr_name in ("href", "src"):
            val = attr_map.get(attr_name)
            if not val:
                continue
            if val.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:")):
                continue
            clean = val.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            target = (ROOT / clean).resolve()
            if not target.exists():
                if clean in OPTIONAL_ASSETS:
                    self.warnings.append(
                        f"{self.filename}: optional asset '{clean}' not present (poster fallback active)"
                    )
                else:
                    self.errors.append(f"{self.filename}: missing {attr_name} target '{val}'")


def check_css(css_path: Path) -> list[str]:
    """Verify stylesheet exists and has balanced curly braces."""
    if not css_path.exists():
        return ["Missing style.css"]
    text = css_path.read_text(encoding="utf-8")
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return ["style.css: unexpected closing brace '}'"]
    if depth != 0:
        return [f"style.css: unclosed braces (balance={depth})"]
    return []


def main() -> int:
    html_files = sorted(ROOT.glob("*.html"))
    if not html_files:
        print("::error::No HTML files found in repository root.")
        return 1

    errors = check_css(ROOT / "style.css")
    warnings: list[str] = []

    for html_file in html_files:
        validator = SiteHTMLValidator(html_file.name)
        validator.feed(html_file.read_text(encoding="utf-8"))
        validator.close()
        errors.extend(validator.errors)
        warnings.extend(validator.warnings)

    for warning in warnings:
        print(f"::warning::{warning}")

    if errors:
        for err in errors:
            print(f"::error::{err}")
        print(f"Validation failed with {len(errors)} error(s) across {len(html_files)} HTML files.")
        return 1

    print(f"Validated {len(html_files)} HTML files and style.css with 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
