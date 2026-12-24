import logging
from datetime import datetime
from unittest.mock import patch

import pytest

from scrapper.youtube_scraper import YouTubeScraper


@pytest.mark.parametrize(
    ("raw_votes", "expected"),
    [
        (0, 0),
        (42, 42),
        ("", 0),
        (None, 0),
        ("8", 8),
        ("1,234", 1234),
        ("1.2K", 1200),
        ("1,5 K", 1500),
        ("2.5M", 2500000),
        ("1,2 mil", 1200),
        ("invalid", 0),
    ],
)
def test_parse_votes(raw_votes, expected):
    assert YouTubeScraper._parse_votes(raw_votes) == expected


def test_extract_comments_parses_downloader_fields_and_compact_votes():
    fake_comments = [
        {
            "cid": "Ugy123",
            "text": "Excelente debate sobre las elecciones en el Perú.",
            "author": "@ciudadano",
            "channel": "UC_TEST_123",
            "time_parsed": 1771944249.0,
            "votes": "1.2K",
            "reply": True,
        }
    ]

    with patch("scrapper.youtube_scraper.YoutubeCommentDownloader") as mock_cls:
        mock_cls.return_value.get_comments_from_url.return_value = iter(fake_comments)
        scraper = YouTubeScraper(max_comments_per_video=10)
        comments = scraper.extract_comments("tHDB7CqMWXY", "Video Test")

    assert len(comments) == 1
    comment = comments[0]
    assert comment.comment_id == "Ugy123"
    assert comment.author == "@ciudadano"
    assert comment.author_id == "UC_TEST_123"
    assert comment.likes == 1200
    assert comment.is_reply is True
    assert comment.timestamp == datetime.fromtimestamp(1771944249.0)


def test_extract_comments_warns_when_downloader_yields_nothing(caplog):
    with patch("scrapper.youtube_scraper.YoutubeCommentDownloader") as mock_cls:
        mock_cls.return_value.get_comments_from_url.return_value = iter([])
        scraper = YouTubeScraper(max_comments_per_video=10)
        with caplog.at_level(logging.WARNING):
            comments = scraper.extract_comments("tHDB7CqMWXY", "Video Test")

    assert comments == []
    assert any("0 comentarios crudos" in record.message for record in caplog.records)
