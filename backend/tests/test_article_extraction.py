from backend.src.app.utils.article_extraction import extract_article_from_html


def test_extract_article_prefers_article_paragraphs() -> None:
    html = """
    <html>
      <head><title>Fallback title</title><meta property="og:title" content="Clean Energy Policy"></head>
      <body>
        <nav>This menu should not be included in the extracted article.</nav>
        <article>
          <h1>Clean Energy Investment</h1>
          <p>Governments are investing in renewable energy to reduce long-term environmental risks.</p>
          <p>Researchers argue that consistent investment can make clean energy more reliable.</p>
        </article>
        <p>This unrelated footer paragraph is long enough but should not be preferred by the extractor.</p>
      </body>
    </html>
    """

    extracted = extract_article_from_html(html, "https://example.com/news/clean-energy")

    assert extracted.title == "Clean Energy Policy"
    assert extracted.source_name == "example.com"
    assert "renewable energy" in extracted.content
    assert "unrelated footer" not in extracted.content


def test_extract_article_prefers_json_ld_article_body() -> None:
    html = """
    <html>
      <head>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "NewsArticle",
          "headline": "Structured Climate Story",
          "articleBody": "First structured paragraph has enough useful reading content for extraction, including policy background, evidence, expert comments, and context that belongs to the story rather than the surrounding page. It gives the learner a cleaner reading passage with fewer menus and promotional fragments.\\nSecond structured paragraph keeps the main article text clean and avoids page chrome while preserving the central argument, the reported developments, and the consequences that readers need to understand. This makes the imported text more reliable for vocabulary extraction and reading practice."
        }
        </script>
      </head>
      <body>
        <article>
          <h1>Visible title</h1>
          <p>This visible paragraph is long enough but should lose to the structured article body.</p>
        </article>
      </body>
    </html>
    """

    extracted = extract_article_from_html(html, "https://example.com/climate")

    assert extracted.title == "Structured Climate Story"
    assert "First structured paragraph" in extracted.content
    assert "visible paragraph" not in extracted.content
