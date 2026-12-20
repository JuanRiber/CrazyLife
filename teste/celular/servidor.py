"""Teste de atraso do celular como controle.

Serve as páginas do teste e um WebSocket (só biblioteca padrão) na rede local.
Cada mensagem recebida ganha a hora do servidor; o resultado de cada rodada
vai para teste/celular/resultados/.

Uso: .venv/bin/python teste/celular/servidor.py   (porta 8790)
"""
import asyncio, base64, hashlib, json, socket, struct, sys, time
from pathlib import Path

PASTA = Path(__file__).parent
RES = PASTA / "resultados"
RES.mkdir(exist_ok=True)
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
T0 = time.perf_counter()
BPM = 100
INICIO_METRONOMO = None  # hora do servidor (ms) da batida 0; definida pelo Mac
clientes = set()


def agora():
    return (time.perf_counter() - T0) * 1000.0


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


async def ler_quadro(r):
    cab = await r.readexactly(2)
    op = cab[0] & 0x0F
    n = cab[1] & 0x7F
    if n == 126:
        n = struct.unpack(">H", await r.readexactly(2))[0]
    elif n == 127:
        n = struct.unpack(">Q", await r.readexactly(8))[0]
    mascara = await r.readexactly(4) if cab[1] & 0x80 else b"\0\0\0\0"
    dados = bytearray(await r.readexactly(n))
    for i in range(n):
        dados[i] ^= mascara[i % 4]
    return op, bytes(dados)


def quadro(texto):
    b = texto.encode()
    n = len(b)
    if n < 126:
        cab = struct.pack(">BB", 0x81, n)
    elif n < 65536:
        cab = struct.pack(">BBH", 0x81, 126, n)
    else:
        cab = struct.pack(">BBQ", 0x81, 127, n)
    return cab + b


async def websocket(r, w, chave, ua=""):
    global INICIO_METRONOMO
    quem = w.get_extra_info("peername")
    t_ini = time.time()
    conta = {}
    print(f"{time.strftime('%H:%M:%S')} conectou {quem[0]} {ua[:70]}", flush=True)
    aceite = base64.b64encode(hashlib.sha1((chave + GUID).encode()).digest()).decode()
    w.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
             f"Sec-WebSocket-Accept: {aceite}\r\n\r\n").encode())
    await w.drain()
    w.transport.get_extra_info("socket").setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    clientes.add(w)
    try:
        while True:
            op, dados = await ler_quadro(r)
            chegou = agora()
            if op == 8:
                break
            if op == 9:
                w.write(bytes([0x8A, len(dados)]) + dados)
                continue
            if op != 1:
                continue
            m = json.loads(dados)
            t = m.get("t")
            conta[t] = conta.get(t, 0) + 1
            if t != "ping":
                print(f"{time.strftime('%H:%M:%S')} {quem[0]} -> {t} {m.get('quem', '')} {m.get('n', '')}", flush=True)
            if t == "ping":
                w.write(quadro(json.dumps({"t": "pong", "id": m["id"], "c": m["c"], "s": chegou, "s2": agora()})))
            elif t == "toque":
                m["chegou"] = chegou
                with open(RES / "toques_chegada.jsonl", "a") as f:
                    f.write(json.dumps(m) + "\n")
            elif t == "metronomo":
                INICIO_METRONOMO = m["inicio"]
                msg = quadro(json.dumps({"t": "metronomo", "inicio": INICIO_METRONOMO, "bpm": BPM}))
                for c in list(clientes):
                    try:
                        c.write(msg)
                    except Exception:
                        pass
            elif t == "estado":
                w.write(quadro(json.dumps({"t": "metronomo", "inicio": INICIO_METRONOMO, "bpm": BPM})))
            elif t == "resultado":
                nome = f"{time.strftime('%Y%m%d-%H%M%S')}-{m.get('quem', 'x')}-{m.get('fase', 'x')}.json"
                (RES / nome).write_text(json.dumps(m))
                w.write(quadro(json.dumps({"t": "salvo", "arquivo": nome})))
                print("salvo", nome, flush=True)
            await w.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        print(f"{time.strftime('%H:%M:%S')} saiu {quem[0]} depois de {time.time() - t_ini:.0f} s: {conta}", flush=True)
        clientes.discard(w)
        w.close()


TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript"}


async def atender(r, w):
    try:
        linha = (await r.readline()).decode()
        cab = {}
        while True:
            l = (await r.readline()).decode().strip()
            if not l:
                break
            k, _, v = l.partition(":")
            cab[k.strip().lower()] = v.strip()
        caminho = linha.split(" ")[1].split("?")[0] if " " in linha else "/"
        if cab.get("upgrade", "").lower() == "websocket":
            return await websocket(r, w, cab["sec-websocket-key"], cab.get("user-agent", ""))
        print(f"{time.strftime('%H:%M:%S')} {w.get_extra_info('peername')[0]} GET {caminho}", flush=True)
        nome = {"/": "celular.html", "/mac": "mac.html"}.get(caminho, caminho.lstrip("/"))
        arq = PASTA / nome
        if "/" in nome or not arq.is_file() or arq.suffix not in TIPOS:
            w.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")
        else:
            corpo = arq.read_bytes()
            w.write((f"HTTP/1.1 200 OK\r\nContent-Type: {TIPOS[arq.suffix]}\r\n"
                     f"Content-Length: {len(corpo)}\r\nCache-Control: no-store\r\n\r\n").encode() + corpo)
        await w.drain()
        w.close()
    except Exception:
        w.close()


async def main():
    srv = await asyncio.start_server(atender, "0.0.0.0", PORTA)
    ip = ip_local()
    print(f"Celular: http://{ip}:{PORTA}/", flush=True)
    print(f"Mac:     http://localhost:{PORTA}/mac", flush=True)
    async with srv:
        await srv.serve_forever()


asyncio.run(main())
