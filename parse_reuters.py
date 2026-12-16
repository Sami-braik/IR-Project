import re
from datetime import datetime
from pathlib import Path
import json
from bs4 import BeautifulSoup


def remove_control_marker(match):
    code = int(match.group(1))
    if code < 32 and code not in (9, 10, 13):
        return ""
    return match.group()


def read_text(parent, tag_name):
    element = parent.find(tag_name)
    if element is None:
        return ""
    return " ".join(element.get_text(" ", strip=True).split())


def read_labels(parent, tag_name):
    container = parent.find(tag_name)
    if container is None:
        return []
    return [item.get_text(strip=True) for item in container.find_all("d")]


def parse_article(block):
    clean_block = re.sub(r"&#(\d+);", remove_control_marker, block)
    article = BeautifulSoup(clean_block, "html.parser").find("reuters")
    article_id = article["newid"]

    raw_date = read_text(article, "date")
    date_without_fraction = raw_date.split(".", 1)[0]

    # Preserve the publication day when the source has an invalid hour.
    if article_id == "17192" and raw_date == "31-MAR-1987 605:12:19.12":
        print(f"Warning: article {article_id} has invalid time: {raw_date}. Using midnight.")
        date_without_fraction = "31-MAR-1987 00:00:00"

    publication_date = datetime.strptime(
        date_without_fraction, "%d-%b-%Y %H:%M:%S"
    )

    content = read_text(article, "body")
    text_element = article.find("text")
    if not content and text_element is not None and (text_element.get("type") or "").lower() == "unproc":
        content = read_text(article, "text")

    byline = read_text(article, "author").split(",", 1)[0]
    name = re.sub(r"^by\s+", "", byline, flags=re.IGNORECASE)
    name_parts = name.split(maxsplit=1)

    authors = []
    if name_parts:
        authors.append({
            "first_name": name_parts[0],
            "last_name": name_parts[1] if len(name_parts) > 1 else "",
            "email": None,
        })

    return {
        "id": article_id,
        "title": read_text(article, "title"),
        "content": content,
        "date": publication_date.isoformat(timespec="seconds"),
        "dateline": read_text(article, "dateline").rstrip(" -"),
        "places": read_labels(article, "places"),
        "topics": read_labels(article, "topics"),
        "authors": authors,
    }


def parse_collection(data_dir, missing):
    files = sorted(data_dir.glob("reut2-*.sgm"))
    print("SGML files found:", len(files))

    if len(files) != 22:
        raise ValueError(f"Expected 22 SGML files in {data_dir}, found {len(files)}.")

    for file_path in files:
        print("Reading:", file_path.name)
        raw_text = file_path.read_text(encoding="latin-1")

        for match in re.finditer(r"<REUTERS\b.*?</REUTERS>", raw_text, re.S):
            block = match.group()

            for tag in missing:
                if f"<{tag}>" not in block:
                    missing[tag] += 1

            yield parse_article(block)


def main():
    project_dir = Path(__file__).resolve().parent
    data_dir = project_dir / "data" / "reuters"
    output_path = project_dir / "data" / "reuters_parsed.jsonl"

    missing = {"TITLE": 0, "BODY": 0, "DATELINE": 0}
    article_count = 0
    unique_ids = set()

    with output_path.open("w", encoding="utf-8") as output:
        for record in parse_collection(data_dir, missing):
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            article_count += 1
            unique_ids.add(record["id"])

    print("Articles parsed:", article_count)
    print("Unique article IDs:", len(unique_ids))

    for tag, count in missing.items():
        print(f"Missing {tag}: {count}")

    print("Output file:", output_path)


if __name__ == "__main__":
    main()