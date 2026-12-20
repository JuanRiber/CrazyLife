# Ponte falsa, só para o teste. Fala como ferramentas/ponte_controles (um JSON a cada mudança, em Server-Sent Events, e um
# sinal por segundo), mas quem diz o estado dos controles é a página de teste, com POST /estado.
# uso: ponte_falsa.py <porta>
import http.server, json, sys, threading

PORTA = int(sys.argv[1])
estado = '{"pads":[]}'
versao = 0
cond = threading.Condition()


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        try:
            self.wfile.write(b'retry: 2000\n\n')
            v = -1
            while True:
                with cond:
                    if v == versao:
                        cond.wait(1.0)
                    v, e = versao, estado
                self.wfile.write(('data: ' + e + '\n\n').encode())
                self.wfile.flush()
        except OSError:
            pass

    def do_POST(self):
        global estado, versao
        corpo = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()
        json.loads(corpo)
        with cond:
            estado = corpo
            versao += 1
            cond.notify_all()
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
