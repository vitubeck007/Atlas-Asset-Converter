"""Servidor de sessão restrito à máquina e aos arquivos da interface."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from urllib.parse import parse_qs,urlsplit
import webbrowser

from incremental.store import exclusive
from .service import Studio

STATIC = Path(__file__).with_name("web")
TYPES = {"":"text/html","theme.css":"text/css","i18n.js":"text/javascript","app.js":"text/javascript","icons.svg":"image/svg+xml"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self,*args):
        pass

    def route(self):
        url = urlsplit(self.path)
        if self.headers.get("Host")!=self.server.host or not url.path.startswith(self.server.prefix):
            raise ValueError("Sessão inválida.")
        return url.path[len(self.server.prefix):],parse_qs(url.query)

    def reply(self,data,mime="application/json",status=200):
        if not isinstance(data,bytes):
            data = json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8" if mime!="image/png" else mime)
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        try:
            path,params = self.route()
            if path in TYPES:
                self.reply((STATIC/(path or "index.html")).read_bytes(),TYPES[path])
            elif path=="image":
                app = self.server.app
                with app.lock:
                    catalog = app.catalog(params["lib"][0])
                self.reply(catalog.image(params["path"][0],"large" in params),"image/png")
            else:
                self.reply({},status=404)
        except ConnectionError:
            pass
        except Exception as exc:
            self.reply({"error":str(exc)},status=400)

    def do_POST(self):
        try:
            path,_ = self.route()
            if (path!="api" or self.headers.get("Origin")!="http://"+self.server.host
                    or self.headers.get_content_type()!="application/json"):
                raise ValueError("Solicitação fora da sessão.")
            size = int(self.headers.get("Content-Length","0"))
            if not 0<size<=1_000_000:
                raise ValueError("Tamanho da solicitação inválido.")
            args = json.loads(self.rfile.read(size))
            if args["action"]=="quit":
                if self.server.app.call("status").get("busy"):
                    raise ValueError("Aguarde a operação terminar.")
                self.reply({"closed":True})
                Thread(target=self.server.shutdown,daemon=True).start()
            elif args["action"]=="browse":
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                try:
                    root.attributes("-topmost", True)
                    title = "Pasta de imagens" if self.server.app.config.get("locale")=="pt-BR" else "Image folder"
                    folder = filedialog.askdirectory(parent=root,mustexist=True,title=title)
                finally:
                    root.destroy()
                self.reply({"folder":str(folder or "")})
            else:
                self.reply(self.server.app.call(**args))
        except ConnectionError:
            pass
        except Exception as exc:
            self.close_connection = True
            self.reply({"error":str(exc)},status=400)


def create(app):
    server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
    server.app = app
    server.host = "127.0.0.1:"+str(server.server_port)
    server.prefix = "/"+token_urlsafe(24)+"/"
    server.url = "http://"+server.host+server.prefix
    return server


def main(open_browser=True):
    app = Studio()
    with exclusive(app.settings.parent), create(app) as server:
        if app.config.get("locale")=="pt-BR":
            print("Atlas | Conversor para Dungeondraft\nMantenha esta janela aberta enquanto usa o aplicativo.")
            print("Endereco local para reabrir esta sessao:",server.url,flush=True)
        else:
            print("Atlas | Dungeondraft converter\nKeep this window open while using Atlas.")
            print("Local address to reopen this session:",server.url,flush=True)
        if open_browser:
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
