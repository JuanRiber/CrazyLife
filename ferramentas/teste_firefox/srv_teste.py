# Servidor do teste: serve a pasta do jogo e, no index.html, põe os medidores (sem mudar o arquivo de verdade).
import http.server, os, re, sys
RAIZ, OUT, PORTA = sys.argv[1], sys.argv[2], int(sys.argv[3])
AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(RAIZ)
GANCHO = ("window.__J={get state(){return state},get players(){return players},get C(){return C},get t0(){return t0},"
          "get ac(){return ac},get RATE(){return RATE},get SEEK(){return SEEK},get PEDP(){return PEDP},PED,"
          "get PREP(){return PREP},PI0,get songIdx(){return songIdx},get offset(){return offset},KEYSETS,songAt,"
          "get SOMINT(){return SOMINT},CAL,get voffset(){return voffset},listPads,PONTE,get duel(){return duel},seats,cabe};\n")

def pagina(consulta=''):
    s = open('index.html', encoding='utf-8').read()
    a = '<script>\n{\n'
    b = 'requestAnimationFrame(loop);\n}\n</script>'
    assert s.count(a) == 1 and s.count(b) == 1
    s = s.replace(a, '<script src="/__teste.js"></script>\n' + a, 1)
    s = s.replace(b, 'requestAnimationFrame(loop);\n' + GANCHO + '}\n</script>', 1)
    # O jogo do teste nunca fala com a ponte de verdade dos Joy-Con (porta 8770): um controle ligado no Mac entraria no meio do
    # teste. Com ponte=<porta> na página ele fala com a ponte falsa (ponte_falsa.py); sem isso, com uma porta onde não há nada.
    m = re.search(r'(?:^|&)ponte=(\d+)', consulta)
    if "'http://127.0.0.1:8770/'" in s:
        assert s.count("'http://127.0.0.1:8770/'") == 1
        s = s.replace("'http://127.0.0.1:8770/'", "'http://127.0.0.1:%s/'" % (m.group(1) if m else '9'))
    return s.encode()

def bloco():
    s = open('index.html', encoding='utf-8').read()
    return s[s.index('// ---------- música aos pedaços ----------'):s.index('function playPrepared(')]

class H(http.server.SimpleHTTPRequestHandler):
    def manda(self, corpo, tipo):
        self.send_response(200)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(corpo)
    def do_GET(self):
        p = self.path.split('?')[0]
        consulta = self.path.split('?', 1)[1] if '?' in self.path else ''
        if p in ('/', '/index.html'):
            return self.manda(pagina(consulta), 'text/html; charset=utf-8')
        if p == '/__teste.js':
            return self.manda(b'\n'.join(open(AQUI + '/' + n, 'rb').read() for n in ('teste_jogo.js', 'teste_controles.js')), 'text/javascript; charset=utf-8')
        if p.startswith('/__p/') and '/' not in p[5:] and p.endswith('.html'):
            h = open(AQUI + '/' + p[5:], encoding='utf-8').read().replace('/*BLOCO*/', bloco())
            return self.manda(h.encode(), 'text/html; charset=utf-8')
        if p == '/__emenda.html':
            h = open(AQUI + '/emenda.html', encoding='utf-8').read().replace('/*BLOCO*/', bloco())
            return self.manda(h.encode(), 'text/html; charset=utf-8')
        return super().do_GET()
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        with open(OUT, 'ab') as f:
            f.write(self.rfile.read(n) + b'\n')
        self.send_response(200)
        self.send_header('Content-Length', '0')
        self.end_headers()
    def log_message(self, *a):
        pass

try:      # se o index.html mudou de um jeito que o teste não se encaixa mais, avisa na hora em vez de ficar esperando
    pagina(); bloco()
except (AssertionError, ValueError):
    sys.exit('o index.html mudou: não achei os pontos onde o teste se encaixa (o começo e o fim do script do jogo, '
             'ou o bloco "música aos pedaços" até playPrepared). Ajuste pagina() e bloco() em srv_teste.py.')
http.server.ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
