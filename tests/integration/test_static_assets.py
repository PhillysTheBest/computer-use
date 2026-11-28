import pytest
from fastapi.testclient import TestClient

from server.main import app


@pytest.mark.parametrize(
    ("url", "media_types"),
    [
        ("/", {"text/html"}),
        ("/web/style.css", {"text/css"}),
        ("/web/app.mjs", {"text/javascript", "application/javascript"}),
        ("/form/index.html", {"text/html"}),
    ],
)
def test_demo_asset_is_served_with_browser_media_type(url, media_types):
    with TestClient(app) as client:
        response = client.get(url)
    assert response.status_code == 200
    assert response.headers["content-type"].split(";", 1)[0] in media_types
