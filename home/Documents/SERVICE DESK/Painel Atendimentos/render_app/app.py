"""Painel de Atendimentos do SD no Render (só biblioteca padrão do Python).

Variáveis de ambiente, definidas no Render:
  PAINEL_USUARIO, PAINEL_SENHA   login de quem abre o site (Basic Auth)
  PAINEL_CHAVE                   chave secreta que a máquina do SD usa para enviar os dados
  PORT                           o Render define sozinho

Rotas:
  GET  /           painel (pede login)
  GET  /api/dados  último JSON recebido (pede login; 204 se ainda não chegou nada)
  POST /api/dados  recebe o JSON (gzip ou não), com o cabeçalho X-Chave
  GET  /saude      "ok", sem login (para o Render saber que o serviço está vivo)
"""
import base64
import gzip
import hmac
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join("/tmp", "painel_dados.json")
LIMITE = 8 * 1024 * 1024
USUARIO = os.environ.get("PAINEL_USUARIO", "")
SENHA = os.environ.get("PAINEL_SENHA", "")
CHAVE = os.environ.get("PAINEL_CHAVE", "")
trava = threading.Lock()
dados = None
if os.path.exists(ARQ):
    try:
        with open(ARQ, "rb") as f:
            dados = f.read()
    except OSError:
        dados = None
with open(os.path.join(AQUI, "index.html"), "rb") as f:
    PAGINA = f.read()


def igual(a, b):
    return bool(a) and bool(b) and hmac.compare_digest(a.encode(), b.encode())


class H(BaseHTTPRequestHandler):
    server_version = "painel"

    def log_message(self, fmt, *args):          # sem log de URL/cabeçalho (evita vazar dados)
        pass

    def _enviar(self, cod, corpo=b"", tipo="text/plain; charset=utf-8", extra=None):
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _logado(self):
        h = self.headers.get("Authorization", "")
        if h.startswith("Basic "):
            try:
                u, _, s = base64.b64decode(h[6:]).decode("utf-8").partition(":")
            except Exception:
                return False
            return igual(u, USUARIO) and igual(s, SENHA)
        return False

    def do_GET(self):
        caminho = self.path.split("?", 1)[0]
        if caminho == "/saude":
            return self._enviar(200, b"ok")
        if not self._logado():
            return self._enviar(401, "Login necessário".encode(), extra={"WWW-Authenticate": 'Basic realm="Painel SD", charset="UTF-8"'})
        if caminho in ("/", "/index.html"):
            return self._enviar(200, PAGINA, "text/html; charset=utf-8")
        if caminho == "/api/dados":
            with trava:
                d = dados
            return self._enviar(200, d, "application/json; charset=utf-8") if d else self._enviar(204)
        return self._enviar(404, b"nao encontrado")

    do_HEAD = do_GET

    def do_POST(self):
        global dados
        if self.path.split("?", 1)[0] != "/api/dados":
            return self._enviar(404, b"nao encontrado")
        if not igual(self.headers.get("X-Chave", ""), CHAVE):
            return self._enviar(403, b"chave invalida")
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > LIMITE:
            return self._enviar(413, b"tamanho invalido")
        corpo = self.rfile.read(n)
        try:
            if self.headers.get("Content-Encoding") == "gzip":
                corpo = gzip.decompress(corpo)
            obj = json.loads(corpo)
            assert isinstance(obj, dict) and isinstance(obj.get("atendimentos"), list)
        except Exception:
            return self._enviar(400, b"json invalido")
        bruto = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        with trava:
            dados = bruto
            try:
                with open(ARQ + ".tmp", "wb") as f:
                    f.write(bruto)
                os.replace(ARQ + ".tmp", ARQ)
            except OSError:
                pass
        return self._enviar(200, b"ok")


if __name__ == "__main__":
    if not (USUARIO and SENHA and CHAVE):
        raise SystemExit("Defina PAINEL_USUARIO, PAINEL_SENHA e PAINEL_CHAVE no Render.")
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), H).serve_forever()
