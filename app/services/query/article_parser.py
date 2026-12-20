import logging
import re
from collections.abc import Iterator
from pathlib import Path
from bs4 import BeautifulSoup
from app.schemas.article import Article, Author
from app.utils.date_utils import parse_reuters_date

logger = logging.getLogger(__name__)


def _remove_control_marker(match: re.Match) -> str:
    code = int(match.group(1))
    if code < 32 and code not in (9, 10, 13):
        return ""
    return match.group()


def _read_text(parent, tag_name: str) -> str:
    element = parent.find(tag_name)
    if element is None:
        return ""
    return " ".join(element.get_text(" ", strip=True).split())


def _read_labels(parent, tag_name: str) -> list[str]:
    container = parent.find(tag_name)
    if container is None:
        return []
    return [
        " ".join(item.get_text(" ", strip=True).split())
        for item in container.find_all("d", recursive=True)
        if item.get_text(" ", strip=True)
    ]


def parse_article(block: str) -> Article:
    clean_block = re.sub(r"&#(\d+);", _remove_control_marker, block)
    soup = BeautifulSoup(clean_block, "html.parser")
    article_element = soup.find("reuters")

    if article_element is None:
        raise ValueError("Reuters record does not contain a REUTERS element")

    article_id = article_element.get("newid")
    if not article_id:
        raise ValueError("Reuters record is missing NEWID")

    raw_date = _read_text(article_element, "date")
    if not raw_date:
        raise ValueError(f"Reuters article {article_id} is missing DATE")
    publication_date = parse_reuters_date(raw_date)

    content = _read_text(article_element, "body")
    text_element = article_element.find("text")
    if not content and text_element is not None and text_element.get("type") == "unproc":
        content = _read_text(article_element, "text")

    byline = _read_text(article_element, "author").split(",", 1)[0]
    author_name = re.sub(r"^by\s+", "", byline, flags=re.IGNORECASE).strip()
    authors = []
    if author_name:
        name_parts = author_name.split(maxsplit=1)
        authors.append(Author(
            first_name=name_parts[0],
            last_name=name_parts[1] if len(name_parts) > 1 else "",
            email=None,
        ))

    return Article(
        article_id=str(article_id),
        title=_read_text(article_element, "title"),
        content=content,
        date=publication_date,
        dateline=_read_text(article_element, "dateline").rstrip(" -"),
        places=_read_labels(article_element, "places"),
        topics=_read_labels(article_element, "topics"),
        authors=authors,
    )


def iter_reuters_blocks(raw_text: str) -> Iterator[str]:
    pattern = re.compile(r"<REUTERS\b.*?</REUTERS\s*>", re.IGNORECASE | re.DOTALL)
    for match in pattern.finditer(raw_text):
        yield match.group(0)


def parse_collection_text(raw_text: str) -> Iterator[Article]:
    for block_number, block in enumerate(iter_reuters_blocks(raw_text), start=1):
        try:
            yield parse_article(block)
        except Exception:
            logger.exception("Could not parse Reuters record number %s", block_number)


def parse_sgml_file(file_path) -> Iterator[Article]:
    path = Path(file_path)
    raw_text = path.read_text(encoding="latin-1")
    yield from parse_collection_text(raw_text)


def find_reuters_files(data_dir) -> list[Path]:
    directory = Path(data_dir).expanduser()
    if not directory.exists():
        raise FileNotFoundError(f"Reuters data directory does not exist: {directory}")
    files = sorted([*directory.glob("reut2-*.sgm"), *directory.glob("reut2-*.sgml")])
    if not files:
        raise FileNotFoundError(
            f"No reut2-*.sgm or reut2-*.sgml files found directly inside {directory}"
        )
    return files


def parse_collection(data_dir) -> Iterator[Article]:
    files = find_reuters_files(data_dir)
    logger.info("Found %d Reuters SGML files", len(files))
    for file_path in files:
        logger.info("Reading %s", file_path.name)
        yield from parse_sgml_file(file_path)
