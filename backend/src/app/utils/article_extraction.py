from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
import json
from urllib.parse import urlparse


@dataclass
class ExtractedArticle:
    title: str
    content: str
    source_name: str | None = None


class ArticleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.skip_depth = 0
        self.title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.paragraphs: list[tuple[int, str]] = []
        self.meta_title: str | None = None
        self.structured_title: str | None = None
        self.structured_body: str | None = None
        self.ld_json_parts: list[str] = []
        self.in_ld_json = False
        self.current_tag: str | None = None
        self.current_parts: list[str] = []
        self.current_score = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        if tag == "script" and "ld+json" in attrs_dict.get("type", "").lower():
            self.in_ld_json = True
            self.ld_json_parts = []
            self.stack.append(tag)
            return
        if tag in {"script", "style", "noscript", "svg", "nav", "header", "footer", "form", "button"}:
            self.skip_depth += 1
        self.stack.append(tag)

        if tag == "meta":
            name = (attrs_dict.get("name") or attrs_dict.get("property") or "").lower()
            content = attrs_dict.get("content", "").strip()
            if content and name in {"og:title", "twitter:title"}:
                self.meta_title = content
            return

        if tag in {"title", "h1", "p"} and self.skip_depth == 0:
            self.current_tag = tag
            self.current_parts = []
            self.current_score = 2 if {"article", "main"}.intersection(self.stack) else 1

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "script" and self.in_ld_json:
            self._consume_ld_json("".join(self.ld_json_parts))
            self.in_ld_json = False
            self.ld_json_parts = []
            if self.stack:
                self.stack.pop()
            return
        if self.current_tag == tag:
            text = normalize_spaces(" ".join(self.current_parts))
            if tag == "title" and text:
                self.title_parts.append(text)
            elif tag == "h1" and text:
                self.h1_parts.append(text)
            elif tag == "p" and len(text) >= 40:
                self.paragraphs.append((self.current_score, text))
            self.current_tag = None
            self.current_parts = []
            self.current_score = 0

        if self.stack:
            try:
                index = len(self.stack) - 1 - self.stack[::-1].index(tag)
                del self.stack[index:]
            except ValueError:
                self.stack.pop()
        if tag in {"script", "style", "noscript", "svg", "nav", "header", "footer", "form", "button"}:
            self.skip_depth = max(0, self.skip_depth - 1)

    def handle_data(self, data: str) -> None:
        if self.in_ld_json:
            self.ld_json_parts.append(data)
            return
        if self.current_tag and self.skip_depth == 0:
            self.current_parts.append(data)

    def _consume_ld_json(self, raw: str) -> None:
        try:
            data = json.loads(raw.strip())
        except json.JSONDecodeError:
            return
        article = find_structured_article(data)
        if not article:
            return
        headline = article.get("headline") or article.get("name")
        body = article.get("articleBody")
        if isinstance(headline, str) and headline.strip():
            self.structured_title = normalize_spaces(headline)
        if isinstance(body, str) and body.strip():
            self.structured_body = normalize_structured_body(body)


def normalize_spaces(text: str) -> str:
    return " ".join(unescape(text or "").split())


def extract_article_from_html(html: str, url: str) -> ExtractedArticle:
    parser = ArticleHTMLParser()
    parser.feed(html)

    if parser.structured_body and len(parser.structured_body.split()) >= 80:
        clean_paragraphs = split_structured_body(parser.structured_body)
    else:
        preferred_paragraphs = [text for score, text in parser.paragraphs if score >= 2]
        paragraphs = preferred_paragraphs if len(preferred_paragraphs) >= 2 else [text for _, text in parser.paragraphs]
        clean_paragraphs = dedupe_paragraphs(paragraphs)

    title = (
        parser.structured_title
        or parser.meta_title
        or (parser.h1_parts[0] if parser.h1_parts else None)
        or (parser.title_parts[0] if parser.title_parts else None)
        or "Imported reading article"
    )
    title = normalize_spaces(title.split("|")[0].split(" - ")[0])[:300]

    host = urlparse(url).netloc.removeprefix("www.")
    return ExtractedArticle(
        title=title or "Imported reading article",
        content="\n\n".join(clean_paragraphs),
        source_name=host or None,
    )


def dedupe_paragraphs(paragraphs: list[str]) -> list[str]:
    seen: set[str] = set()
    clean_paragraphs: list[str] = []
    for paragraph in paragraphs:
        if paragraph not in seen:
            clean_paragraphs.append(paragraph)
            seen.add(paragraph)
    return clean_paragraphs


def find_structured_article(data: object) -> dict | None:
    if isinstance(data, list):
        for item in data:
            found = find_structured_article(item)
            if found:
                return found
    if not isinstance(data, dict):
        return None
    graph = data.get("@graph")
    if graph:
        found = find_structured_article(graph)
        if found:
            return found
    article_type = data.get("@type")
    type_values = article_type if isinstance(article_type, list) else [article_type]
    if any(str(value).lower() in {"article", "newsarticle", "reportage", "blogposting"} for value in type_values):
        return data
    return None


def normalize_structured_body(body: str) -> str:
    text = body.replace("\r\n", "\n").replace("\r", "\n")
    return "\n\n".join(normalize_spaces(part) for part in text.split("\n") if normalize_spaces(part))


def split_structured_body(body: str) -> list[str]:
    paragraphs = [part.strip() for part in body.split("\n\n") if len(part.split()) >= 8]
    return dedupe_paragraphs(paragraphs)
