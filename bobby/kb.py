"""Load knowledge base articles stored as Markdown files with a simple frontmatter block."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Article:
    id: str
    title: str
    category: str
    last_updated: str
    body: str
    stale: bool = False


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split '---' delimited 'key: value' frontmatter from the body.

    Our frontmatter is flat key/value pairs only, so a YAML library isn't needed.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("File does not start with a '---' frontmatter block")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("Frontmatter block is not closed with '---'") from None

    meta = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"Bad frontmatter line: {line!r}")
        meta[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1 :]).strip()
    return meta, body


def load_article(path: Path) -> Article:
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    missing = {"id", "title", "category", "last_updated"} - meta.keys()
    if missing:
        raise ValueError(f"{path.name}: missing frontmatter fields {sorted(missing)}")
    return Article(
        id=meta["id"],
        title=meta["title"],
        category=meta["category"],
        last_updated=meta["last_updated"],
        body=body,
        stale=meta.get("stale", "false").lower() == "true",
    )


def load_articles(directory: Path) -> list[Article]:
    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise FileNotFoundError(f"No .md articles found in {directory}")
    return [load_article(p) for p in paths]


def kb_as_prompt(articles: list[Article]) -> str:
    """Render articles as tagged blocks so a model can cite them by id."""
    blocks = [
        f'<article id="{a.id}" title="{a.title}" last_updated="{a.last_updated}">\n{a.body}\n</article>'
        for a in articles
    ]
    return "\n\n".join(blocks)
