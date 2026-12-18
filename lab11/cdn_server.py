import argparse
from pathlib import Path

from flask import Flask, abort, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = Flask(__name__, static_folder=None)


@app.after_request
def add_cache_headers(response):
    """Имитация заголовков CDN для разных типов статических ресурсов."""
    path = request.path
    if path.startswith("/images/"):
        response.headers["Cache-Control"] = "public, max-age=3600"
    elif path.endswith((".css", ".js")):
        response.headers["Cache-Control"] = "public, max-age=86400"
    else:
        response.headers["Cache-Control"] = "no-cache"

    response.headers["X-CDN-Server"] = "local-cdn"
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.get("/")
def index():
    return (
        "<h1>Локальный CDN-сервер</h1>"
        "<ul>"
        '<li><a href="/index.html">Демонстрационная страница</a></li>'
        '<li><a href="/images/student-ivanov.svg">Фото Иванова</a></li>'
        '<li><a href="/images/student-petrova.svg">Фото Петровой</a></li>'
        '<li><a href="/images/department-informatics.svg">Факультет ИТ</a></li>'
        '<li><a href="/css/style.css">style.css</a></li>'
        '<li><a href="/js/app.js">app.js</a></li>'
        "</ul>",
        200,
        {"Content-Type": "text/html; charset=utf-8"},
    )


@app.get("/health")
def health():
    return {"status": "ok", "server": "local-cdn"}, 200


@app.get("/<path:filename>")
def static_content(filename: str):
    if not (STATIC_DIR / filename).is_file():
        abort(404)
    return send_from_directory(STATIC_DIR, filename, conditional=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Локальная имитация CDN")
    parser.add_argument("--port", type=int, default=5001)
    args = parser.parse_args()
    app.run(host="127.0.0.1", port=args.port, debug=False)
