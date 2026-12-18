from cdn_server import app as cdn_app


def test_cdn_serves_static_assets_with_cache_headers():
    client = cdn_app.test_client()

    expected = {
        "/images/student-ivanov.svg": "public, max-age=3600",
        "/images/student-petrova.svg": "public, max-age=3600",
        "/images/department-informatics.svg": "public, max-age=3600",
        "/css/style.css": "public, max-age=86400",
        "/js/app.js": "public, max-age=86400",
    }

    for url, cache_control in expected.items():
        response = client.get(url)
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == cache_control
        assert response.headers["X-CDN-Server"] == "local-cdn"
        assert response.headers["Access-Control-Allow-Origin"] == "*"


def test_cdn_demo_page_and_missing_asset():
    client = cdn_app.test_client()

    page = client.get("/index.html")
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-cache"

    missing = client.get("/images/missing.svg")
    assert missing.status_code == 404
