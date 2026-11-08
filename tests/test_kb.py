import pytest

from bobby import config
from bobby.kb import kb_as_prompt, load_articles, parse_frontmatter


def test_loads_all_current_articles_with_unique_ids():
    articles = load_articles(config.KB_DIR)
    assert len(articles) == 15
    assert len({a.id for a in articles}) == 15
    assert not any(a.stale for a in articles)


def test_stale_articles_are_flagged():
    stale = load_articles(config.STALE_KB_DIR)
    assert stale and all(a.stale for a in stale)


def test_parse_frontmatter_splits_meta_and_body():
    meta, body = parse_frontmatter("---\nid: kb-x\ntitle: A: B\n---\nHello\n")
    assert meta == {"id": "kb-x", "title": "A: B"}
    assert body == "Hello"


@pytest.mark.parametrize("text", ["no frontmatter", "---\nid: x\nbody without closing"])
def test_parse_frontmatter_rejects_malformed(text):
    with pytest.raises(ValueError):
        parse_frontmatter(text)


def test_kb_prompt_tags_each_article():
    prompt = kb_as_prompt(load_articles(config.KB_DIR))
    assert prompt.count("<article id=") == 15
