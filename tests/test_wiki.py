import json
from unittest.mock import MagicMock, patch

import pytest

from contests.wiki import Unavailable, Wiki, address, stamp


@pytest.mark.parametrize(
    "url",
    [
        "http://ar.wikipedia.org/wiki/A",
        "https://localhost/wiki/a",
        "https://ar.wikipedia.org@127.0.0.1/wiki/X",
        "https://ar.wikipedia.org.evil.net/wiki/A",
        "https://ar.wikipedia.org:80/wiki/A",
        "https://ar.wikipedia.org/wiki/a%7Cb",
        "https://ar.wikipedia.org/wiki/",
        "file:///etc/passwd",
        "https://en.wikipedia.org/w/api.php",
    ],
)
def test_outbound(url):
    with pytest.raises(ValueError):
        address(url)


def test_address():
    assert address("https://ar.wikipedia.org/wiki/A_B") == ("ar.wikipedia.org", "A B")


def response(code, data):
    r = MagicMock()
    r.__enter__.return_value = r
    r.status_code = code
    r.headers = {"Retry-After": "4"}
    r.iter_content.return_value = [json.dumps(data).encode()]
    return r


@pytest.mark.parametrize("code", [429, 503, 502, 504])
@patch("contests.wiki.time.sleep")
def test_retry(sleep, code):
    w = Wiki("ar.wikipedia.org")
    w.session.get = MagicMock(side_effect=[response(code, {}), response(200, {"query": {}})])
    w.get(action="edit")
    sleep.assert_any_call(4)
    assert w.session.get.call_args.kwargs["params"]["action"] == "query"
    assert not w.session.get.call_args.kwargs["allow_redirects"]


def test_redirect_denied():
    w = Wiki("ar.wikipedia.org")
    w.session.get = MagicMock(return_value=response(302, {}))
    with pytest.raises(Unavailable):
        w.get()


def test_continuation():
    w = Wiki("ar.wikipedia.org")
    w.get = MagicMock(
        side_effect=[{"query": {"a": 1}, "continue": {"apcontinue": "X"}}, {"query": {"b": 1}}]
    )
    assert len(list(w.pages())) == 2 and w.get.call_args.kwargs["apcontinue"] == "X"


def test_single_baseline():
    w = Wiki("ar.wikipedia.org")
    w.read = MagicMock(side_effect=[iter([1, 2, 3]), iter([4])])
    assert list(w.revisions(1, stamp("2026-01-02T00:00:00Z"), stamp("2026-02-02T00:00:00Z"))) == [
        1,
        4,
    ]


def test_discovery():
    w = Wiki("ar.wikipedia.org")

    def info(titles):
        for t in titles:
            name = "W:A/X/Y" if t == "W:alias" else t
            yield t, {"title": name, "pageid": name, "ns": 4}

    w.info = info

    def pages(**kw):
        if "apnamespace" in kw:
            yield {"allpages": [{"title": "W:A/X/Y"}]}
        else:
            yield {
                "pages": [
                    {
                        "links": [{"title": x, "ns": 4} for x in ["W:A", "W:alias", "W:external"]],
                        "templates": [],
                    }
                ]
            }

    w.pages = pages
    pages, cut = w.discover(["W:A", "W:B"])
    assert not cut and {p["title"] for p in pages} == {"W:A", "W:B", "W:A/X/Y", "W:external"}


def test_api_redirect_alias():
    w = Wiki("en.wikipedia.org")
    w.get = MagicMock(
        return_value={
            "query": {
                "pages": [{"title": "New", "pageid": 1}],
                "redirects": [{"from": "Old", "to": "New"}],
            }
        }
    )
    assert next(w.info(["Old"]))[1]["pageid"] == 1
