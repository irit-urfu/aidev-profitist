import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from kuda_poehat.catalog import CatalogNotFound
from kuda_poehat.web_service import WebService, WebValidationError


def create_server(port: int = 0, service: WebService | None = None) -> ThreadingHTTPServer:
    service = service if service is not None else WebService()
    root = Path(__file__).resolve().parents[2]
    frontend = root / "frontend"
    photos = root / "lab/lab4/prototype/assets"
    files = {"/app.js": frontend / "app.js", "/styles.css": frontend / "styles.css", "/credits": photos / "CREDITS.md", "/fonts/InterVariable.woff2": frontend / "fonts/InterVariable.woff2"}
    files.update({f"/assets/{p.name}": p for p in photos.glob("*.jpg")})

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self._handle()

        def do_POST(self):
            self._handle()

        def do_DELETE(self):
            self._send(405, {"error": "Метод не поддерживается"})

        do_PUT = do_DELETE
        do_PATCH = do_DELETE
        do_OPTIONS = do_DELETE
        do_HEAD = do_DELETE

        def log_message(self, format, *args):
            pass

        def _handle(self):
            path = urlsplit(self.path).path
            try:
                if self.command == "GET" and path in files:
                    file = files[path]
                    self._send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "text/plain")
                    return
                if path.startswith("/api/"):
                    payload = None
                    if self.command == "POST":
                        try:
                            size = int(self.headers.get("Content-Length", "0"))
                        except ValueError:
                            self._send(400, {"error": "Некорректный размер тела"})
                            return
                        if size > 16384 or size < 0:
                            self._send(413, {"error": "Слишком большой запрос"})
                            return
                        payload = json.loads(self.rfile.read(size))
                    if path == "/api/search" and self.command == "POST":
                        self._send(200, service.search(payload))
                    elif path.startswith("/api/destinations/") and path.count("/") == 3:
                        key = path.rsplit("/", 1)[1]
                        if self.command == "POST":
                            if not isinstance(payload, dict):
                                raise WebValidationError({"query": "Ожидается объект запроса"})
                            month = payload.get("month", 1)
                            query = payload.get("query")
                        else:
                            value = parse_qs(urlsplit(self.path).query).get("month", ["1"])[0]
                            try:
                                month = int(value)
                            except ValueError:
                                raise WebValidationError({"month": "Выберите месяц от 1 до 12"}) from None
                            query = None
                        self._send(200, service.detail(key, month, query))
                    else:
                        self._send(405 if path == "/api/search" else 404, {"error": "Маршрут не найден"})
                    return
                if self.command == "GET" and (path in ("/", "/results") or path.startswith("/destinations/")):
                    status = 200
                    if path.startswith("/destinations/"):
                        try:
                            service.detail(path.removeprefix("/destinations/"), 1)
                        except CatalogNotFound:
                            status = 404
                    self._send(status, (frontend / "index.html").read_bytes(), "text/html")
                    return
                self._send(404, {"error": "Маршрут не найден"})
            except WebValidationError as error:
                self._send(400, {"errors": error.errors})
            except CatalogNotFound:
                self._send(404, {"error": "Направление не найдено"})
            except (ValueError, UnicodeError):
                self._send(400, {"error": "Некорректный JSON"})
            except Exception:
                self._send(500, {"error": "Не удалось выполнить запрос"})

        def _send(self, status: int, data, content_type: str = "application/json"):
            body = json.dumps(data, ensure_ascii=False).encode() if isinstance(data, dict) else data
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store" if content_type != "image/jpeg" else "public, max-age=3600")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Локальный учебный сервис Куда поехать")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with create_server(args.port) as server:
        print(f"Куда поехать: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
