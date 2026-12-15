import pytest
from datetime import datetime
from app.services.article_parser import parse_article, iter_reuters_blocks, parse_collection_text

SAMPLE = """
<REUTERS TOPICS="YES" LEWISSPLIT="TRAIN" CGISPLIT="TRAINING-SET" OLDID="" NEWID="123">
<DATE>26-FEB-1987 15:01:01.79</DATE>
<TOPICS><D>earn</D><D>acq</D></TOPICS>
<PLACES><D>usa</D><D>uk</D></PLACES>
<TITLE>Example headline</TITLE>
<DATELINE>LONDON, Feb 26 -</DATELINE>
<AUTHOR>By Jane Doe, Reuters</AUTHOR>
<BODY>London markets rose today.</BODY>
</REUTERS>
"""


def test_parse_article_fields():
    article = parse_article(SAMPLE)
    assert article.article_id == "1001"
    assert article.title == "SANDOZ PLANS WEEDKILLER JOINT VENTURE IN USSR"
    assert article.content == "London markets rose today."
    assert article.date == datetime(1987, 2, 26, 15, 1, 1)
    assert article.dateline == "LONDON, Feb 26"
    assert article.places == ["usa", "uk"]
    assert article.topics == ["earn", "acq"]
    assert article.authors[0].first_name == "Jane"
    assert article.authors[0].last_name == "Doe"


def test_iter_reuters_blocks_finds_multiple_records():
    raw = SAMPLE + "\n" + SAMPLE.replace('NEWID="1001"', 'NEWID="456"')
    assert len(list(iter_reuters_blocks(raw))) == 2


def test_missing_newid_raises():
    bad = SAMPLE.replace('NEWID="1001"', '')
    with pytest.raises(ValueError, match="NEWID"):
        parse_article(bad)


def test_parse_collection_text_skips_invalid_record(caplog):
    bad = "<REUTERS><DATE>bad</DATE></REUTERS>"
    parsed = list(parse_collection_text(bad + SAMPLE))
    assert len(parsed) == 1
    assert parsed[0].article_id == "1001"
