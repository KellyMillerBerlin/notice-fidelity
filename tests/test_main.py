from html.parser import HTMLParser

from fastapi.testclient import TestClient

from notice_fidelity.main import app

client = TestClient(app)


class StructureParser(HTMLParser):
    """Records the page facts we check: html lang, tag counts, title text."""

    def __init__(self) -> None:
        super().__init__()
        self.html_lang: str | None = None
        self.counts: dict[str, int] = {}
        self.title_text = ""
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.counts[tag] = self.counts.get(tag, 0) + 1
        if tag == "html":
            self.html_lang = dict(attrs).get("lang")
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text += data


def test_index_page_structure() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")

    parser = StructureParser()
    parser.feed(response.text)

    assert parser.html_lang == "en"
    assert parser.counts.get("title") == 1
    assert parser.title_text.strip()
    assert parser.counts.get("main") == 1
    assert parser.counts.get("h1") == 1


def test_healthz() -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.text == "ok"
