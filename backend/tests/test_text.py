"""Tokenizer and contextual headers shared by indexing and search."""

from rag.text import contextual_header, contextual_text, human_date, tokenize


def test_tokenize_drops_punctuation_but_keeps_dotted_tokens():
    assert tokenize("What caused the July 2, 2019 outage?") == ["what", "caused", "the", "july", "2", "2019", "outage"]
    assert tokenize("1.1.1.1 resolver at p99.") == ["1.1.1.1", "resolver", "at", "p99"]
    assert tokenize("Cloudflare’s WAF") == ["cloudflare's", "waf"]


def test_human_date_matches_how_questions_write_dates():
    assert human_date("2019-07-02") == "July 2, 2019"
    assert human_date("not a date") == ""
    assert human_date("") == ""


def test_header_has_title_date_and_section():
    metadata = {"title": "Cloudflare outage", "date": "2019-07-02", "section_heading": "Timeline"}
    assert contextual_header(metadata) == "Cloudflare outage. Published July 2, 2019. Section: Timeline"


def test_header_skips_a_section_that_repeats_the_title_or_is_missing():
    assert contextual_header({"title": "T", "date": "2020-01-05", "section_heading": "T"}) == "T. Published January 5, 2020"
    assert contextual_header({"title": "T"}) == "T"


def test_contextual_text_prepends_the_header():
    chunk = {"text": "Body.", "metadata": {"title": "T", "date": "2020-01-05"}}
    assert contextual_text(chunk) == "T. Published January 5, 2020\n\nBody."
    assert contextual_text({"text": "Body.", "metadata": {}}) == "Body."
