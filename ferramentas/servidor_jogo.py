#!/usr/bin/env python3
"""Servidor do jogo: entrega os arquivos e pausa o preparo de músicas enquanto há show.

    /usr/bin/python3 ferramentas/servidor_jogo.py [porta]     (quem abre é o jogar.command)
    /usr/bin/python3 ferramentas/servidor_jogo.py --soltar    solta um preparo que tenha ficado congelado

O preparo (preparar.py, aberto pela fila do DOWNloader ou à mão) usa vários núcleos e faz o jogo engasgar.
O jogo avisa aqui quando o show começa (POST /show com "1", repetido a cada 5 s) e quando acaba ("0").
Enquanto o último aviso tiver menos de VALE segundos, todo preparar.py deste jogo e os filhos dele ficam
congelados (SIGSTOP); depois continuam do ponto em que pararam (SIGCONT). Sem aviso (navegador fechado ou
travado), o preparo é solto sozinho. Ao abrir e ao fechar, o servidor solta tudo.

Enquanto há show existe o arquivo .preparo-em-pausa na pasta do jogo, renovado a cada volta: a fila do
DOWNloader lê esse arquivo para dizer "Em pausa: tem show rodando".

Só usa a biblioteca padrão e roda no Python do macOS (3.9).
"""
from __future__ import annotations

import functools
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

JOGO = Path(__file__).resolve().parent.parent
MARCA = JOGO / ".preparo-em-pausa"
VALE = 15.0      # segundos que um aviso de show vale
OLHAR = 2.0      # segundos entre as olhadas por preparo novo, durante o show


# ---------------------------------------------------------------- achar o preparo

def _processos() -> dict[int, tuple[int, list[str]]]:
    """{pid: (pai, comando)} de todos os processos."""
    try:
        r = subprocess.run(["ps", "-axo", "pid=,ppid=,args="], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return {}
    procs = {}
    for linha in r.stdout.splitlines():
        partes = linha.split(None, 2)
        if len(partes) >= 2 and partes[0].isdigit() and partes[1].isdigit():
            procs[int(partes[0])] = (int(partes[1]), partes[2].split() if len(partes) > 2 else [])
    return procs


def _e_preparar(args: list[str]) -> bool:
    """O processo é um Python rodando preparar.py? (a mesma regra da fila do DOWNloader)"""
    if len(args) < 2 or "python" not in Path(args[0]).name.lower():
        return False
    resto = [a for a in args[1:] if not a.startswith("-")]
    return bool(resto) and Path(resto[0]).name == "preparar.py"


def _pasta_de(pid: int) -> str:
    try:
        r = subprocess.run(["lsof", "-a", "-d", "cwd", "-p", str(pid), "-Fn"],
                           capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ""
    return next((l[1:] for l in r.stdout.splitlines() if l.startswith("n")), "")


def preparos(jogo: Path = JOGO) -> list[int]:
    """PIDs de todo preparar.py deste jogo e dos filhos deles (pais antes dos filhos)."""
    procs = _processos()
    alvo = jogo.resolve()
    raizes = []
    for pid, (_pai, args) in procs.items():
        if pid == os.getpid() or not _e_preparar(args):
            continue
        script = Path(next(a for a in args[1:] if not a.startswith("-")))
        onde = script if script.is_absolute() else Path(_pasta_de(pid) or "/") / script
        try:
            if onde.parent.resolve() == alvo:
                raizes.append(pid)
        except OSError:
            pass
    filhos: dict[int, list[int]] = {}
    for pid, (pai, _args) in procs.items():
        filhos.setdefault(pai, []).append(pid)
    todos, vez = [], list(raizes)
    while vez:
        pid = vez.pop(0)
        if pid not in todos:
            todos.append(pid)
            vez.extend(filhos.get(pid, []))
    return todos


def _sinal(pids: list[int], sinal: int) -> list[int]:
    feitos = []
    for pid in pids:
        try:
            os.kill(pid, sinal)
            feitos.append(pid)
        except OSError:       # já terminou, ou não é nosso
            pass
    return feitos


# ---------------------------------------------------------------- pausar e soltar

class Pausa:
    """Guarda quando chegou o último aviso de show e quem está congelado."""

    def __init__(self, jogo: Path = JOGO, marca: Path = MARCA, vale: float = VALE):
        self.jogo, self.marca, self.vale = jogo, marca, vale
        self.ultimo = -1e9            # relógio do último aviso de show
        self.parados: set[int] = set()
        self.em_pausa = False
        self.trava = threading.Lock()

    def aviso(self, tem_show: bool) -> None:
        self.ultimo = time.monotonic() if tem_show else -1e9

    def tem_show(self) -> bool:
        return time.monotonic() - self.ultimo < self.vale

    def volta(self) -> None:
        """Uma olhada: congela o que estiver rodando se há show; solta tudo se não há."""
        with self.trava:
            if self.tem_show():
                self.em_pausa = True
                # congela de novo quem já estava parado também: não custa, e pega quem alguém tenha soltado
                self.parados.update(_sinal(preparos(self.jogo), signal.SIGSTOP))
                try:
                    self.marca.touch()
                except OSError:
                    pass
            elif self.em_pausa:
                self._soltar()

    def _soltar(self) -> None:
        # os filhos primeiro: o pai só volta a andar com os filhos já soltos
        _sinal(sorted(self.parados | set(preparos(self.jogo)), reverse=True), signal.SIGCONT)
        self.parados.clear()
        self.em_pausa = False
        try:
            self.marca.unlink()
        except OSError:
            pass

    def soltar(self) -> None:
        with self.trava:
            self.ultimo = -1e9
            self._soltar()

    def vigiar(self, parar: threading.Event) -> None:
        proxima = 0.0
        while not parar.is_set():
            agora = time.monotonic()
            # durante o show olha a cada OLHAR segundos; fora dele, só reage ao aviso (barato)
            if (self.tem_show() and agora >= proxima) or (not self.tem_show() and self.em_pausa):
                self.volta()
                proxima = agora + OLHAR
            parar.wait(0.25)


# ---------------------------------------------------------------- servidor

class Pedido(SimpleHTTPRequestHandler):
    pausa: Pausa = None  # type: ignore[assignment]

    def log_message(self, *a):   # silencioso, como era com o http.server mandado para /dev/null
        pass

    def do_POST(self):
        if self.path.split("?")[0] != "/show":
            self.send_error(404)
            return
        # só a própria página do jogo avisa: outra página aberta no navegador não manda no preparo
        origem = self.headers.get("Origin")
        porta = self.server.server_address[1]
        if origem and origem not in (f"http://localhost:{porta}", f"http://127.0.0.1:{porta}"):
            self.send_error(403)
            return
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 16)
        except ValueError:
            n = 0
        corpo = self.rfile.read(n).strip() if n else b""
        tem_show = corpo == b"1"
        era = self.pausa.tem_show()
        self.pausa.aviso(tem_show)
        if tem_show != era:
            self.pausa.volta()    # na hora, sem esperar a próxima olhada
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()


def servir(porta: int, jogo: Path = JOGO) -> int:
    pausa = Pausa(jogo, jogo / MARCA.name)
    pausa.soltar()   # um preparo que tenha ficado congelado numa queda volta a andar
    Pedido.pausa = pausa
    srv = ThreadingHTTPServer(("127.0.0.1", porta), functools.partial(Pedido, directory=str(jogo)))
    srv.daemon_threads = True
    parar = threading.Event()
    threading.Thread(target=pausa.vigiar, args=(parar,), daemon=True).start()

    def fechar(*_):
        raise KeyboardInterrupt

    for s in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(s, fechar)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        parar.set()
        pausa.soltar()
        srv.server_close()
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--soltar"]:
        pids = preparos()
        Pausa().soltar()
        print(f"Preparo solto ({len(pids)} processo(s))." if pids else "Não há preparo rodando.")
        return 0
    return servir(int(argv[0]) if argv else 8765)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
