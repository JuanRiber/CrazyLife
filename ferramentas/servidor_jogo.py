#!/usr/bin/env python3
"""Servidor do jogo: entrega os arquivos, pausa o preparo de músicas enquanto há show e guarda os recordes num arquivo.

    /usr/bin/python3 ferramentas/servidor_jogo.py [porta]     (quem abre é o jogar.command)
    /usr/bin/python3 ferramentas/servidor_jogo.py --soltar    solta um preparo que tenha ficado congelado

O preparo (preparar.py, aberto pela fila do DOWNloader ou à mão) usa vários núcleos e faz o jogo engasgar.
O jogo avisa aqui quando o show começa (POST /show com "1", repetido a cada 5 s) e quando acaba ("0").
Enquanto o último aviso tiver menos de VALE segundos, todo preparar.py deste jogo e os filhos dele ficam
congelados (SIGSTOP); depois continuam do ponto em que pararam (SIGCONT). Sem aviso (navegador fechado ou
travado), o preparo é solto sozinho. Ao abrir e ao fechar, o servidor solta tudo.

Enquanto há show existe o arquivo .preparo-em-pausa na pasta do jogo, renovado a cada volta: a fila do
DOWNloader lê esse arquivo para dizer "Em pausa: tem show rodando".

Recordes: o jogo guarda os recordes no navegador, e eles somem se os dados do navegador forem apagados. Por isso
ele também manda os recordes para cá (POST /recordes, em JSON), e o servidor junta com o que já está em
recordes.json, na pasta do jogo, ficando com o melhor de cada número. Ao abrir, o jogo lê esse arquivo e junta
com os do navegador. POST /recordes?apagar=1 esvazia os recordes (botão "Apagar recordes").

Perfis: o arquivo também guarda os nomes de quem joga e os recordes de cada pessoa ("pessoas"), e o recorde da
casa pode ter o nome de quem fez ("por"). Aí o jogo manda um envelope: {"versao": 2, "recordes": ..., "pessoas":
{"nomes": [...], "recordes": {nome: ...}}}, e pode pedir "renomear": [de, para] ou "tirar": nome. A lista de nomes
que chega troca a do arquivo; os recordes sempre se juntam, com o melhor de cada número.

Só usa a biblioteca padrão e roda no Python do macOS (3.9).
"""
from __future__ import annotations

import functools
import json
import re
import os
import signal
import subprocess
import sys
import tempfile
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


# ---------------------------------------------------------------- recordes

RECORDES = "recordes.json"
RECORDES_MAXIMO = 2_000_000     # bytes: um pedido maior que isso não é do jogo
_NUMEROS = ("a", "s", "d", "q")  # maior acerto, pontos na Banda, pontos de duelo, maior sequência
NOME_MAXIMO = 16                 # letras de um nome de pessoa
PESSOAS_MAXIMO = 12


def limpar_nome(nome) -> str:
    return " ".join(nome.split())[:NOME_MAXIMO] if isinstance(nome, str) else ""


def limpar_nomes(lista) -> list:
    nomes: list = []
    for n in lista if isinstance(lista, list) else []:
        n = limpar_nome(n)
        if n and n not in nomes and len(nomes) < PESSOAS_MAXIMO:
            nomes.append(n)
    return nomes
_trava_recordes = threading.Lock()


def limpar_recordes(dado) -> dict:
    """Só o que tem a forma dos recordes do jogo: {música: {"instrumento:dificuldade": {a, s, d, q, fc}}}."""
    limpo: dict = {}
    if not isinstance(dado, dict):
        return limpo
    for musica, recs in dado.items():
        if not isinstance(musica, str) or not isinstance(recs, dict):
            continue
        for chave, r in recs.items():
            if not isinstance(chave, str) or not isinstance(r, dict):
                continue
            n = {k: r[k] for k in _NUMEROS
                 if isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) and 0 <= r[k] < 1e12}
            if r.get("fc"):
                n["fc"] = 1
            if n and limpar_nome(r.get("por")):
                n["por"] = limpar_nome(r.get("por"))     # quem fez o maior acerto (recorde da casa)
            if n:
                limpo.setdefault(musica[:300], {})[chave[:40]] = n
    return limpo


def juntar_recordes(a: dict, b: dict) -> dict:
    """O melhor de cada número, dos dois lados (a mesma regra do jogo)."""
    junto = {m: {k: dict(r) for k, r in recs.items()} for m, recs in a.items()}
    for musica, recs in b.items():
        for chave, r in recs.items():
            o = junto.setdefault(musica, {}).setdefault(chave, {})
            if r.get("a", 0) > o.get("a", 0) or (r.get("a", 0) == o.get("a", 0) and "por" not in o):
                # o nome acompanha o maior acerto; acerto maior sem nome (Convidado) tira o nome antigo
                o.pop("por", None)
                if r.get("por"):
                    o["por"] = r["por"]
            for k in _NUMEROS:
                if k in r or k in o:
                    o[k] = max(o.get(k, 0), r.get(k, 0))
            if r.get("fc") or o.get("fc"):
                o["fc"] = 1
    return junto


def limpar_pessoas(dado) -> dict:
    """{"nomes": [...], "recordes": {nome: recordes}} só com o que tem a forma certa."""
    dado = dado if isinstance(dado, dict) else {}
    recs = {}
    for nome, r in (dado.get("recordes") if isinstance(dado.get("recordes"), dict) else {}).items():
        nome, r = limpar_nome(nome), limpar_recordes(r)
        for por_musica in r.values():          # recorde de pessoa não tem dono: o dono é ela
            for x in por_musica.values():
                x.pop("por", None)
        if nome and r:
            recs[nome] = juntar_recordes(recs.get(nome, {}), r)
    return {"nomes": limpar_nomes(dado.get("nomes")), "recordes": recs}


def ler_tudo(jogo: Path) -> dict:
    """O arquivo inteiro: {"recordes": da casa, "pessoas": {"nomes", "recordes"}}."""
    try:
        dado = json.loads((jogo / RECORDES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dado = None
    dado = dado if isinstance(dado, dict) else {}
    return {"recordes": limpar_recordes(dado.get("recordes")), "pessoas": limpar_pessoas(dado.get("pessoas"))}


def ler_recordes(jogo: Path) -> dict:
    return ler_tudo(jogo)["recordes"]


def gravar_tudo(jogo: Path, tudo: dict) -> None:
    """Grava inteiro ou não grava: escreve ao lado e troca no fim."""
    texto = json.dumps({"versao": 2, **tudo}, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(jogo), prefix=".recordes-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(tmp, jogo / RECORDES)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def guardar_tudo(jogo: Path, corpo: dict) -> dict:
    """Junta o que o jogo mandou (o envelope) com o arquivo, grava se mudou e devolve o arquivo inteiro."""
    with _trava_recordes:
        antes = ler_tudo(jogo)
        tudo = json.loads(json.dumps(antes))
        pes = tudo["pessoas"]
        ren = corpo.get("renomear")
        if isinstance(ren, list) and len(ren) == 2:
            de, para = limpar_nome(ren[0]), limpar_nome(ren[1])
            if de and para and de != para:
                if de in pes["recordes"]:
                    pes["recordes"][para] = juntar_recordes(pes["recordes"].get(para, {}), pes["recordes"].pop(de))
                for recs in tudo["recordes"].values():
                    for r in recs.values():
                        if r.get("por") == de:
                            r["por"] = para
        if limpar_nome(corpo.get("tirar")):
            pes["recordes"].pop(limpar_nome(corpo.get("tirar")), None)
        tudo["recordes"] = juntar_recordes(tudo["recordes"], limpar_recordes(corpo.get("recordes")))
        if isinstance(corpo.get("pessoas"), dict):
            novas = limpar_pessoas(corpo["pessoas"])
            if isinstance(corpo["pessoas"].get("nomes"), list):
                pes["nomes"] = novas["nomes"]            # a lista que chega troca a do arquivo
            for nome, r in novas["recordes"].items():
                pes["recordes"][nome] = juntar_recordes(pes["recordes"].get(nome, {}), r)
        if tudo != antes or not (jogo / RECORDES).exists():
            gravar_tudo(jogo, tudo)
        return tudo


def guardar_recordes(jogo: Path, novos) -> dict:
    """Só os recordes da casa (o que o jogo mandava antes dos perfis). Devolve os da casa, já juntos."""
    return guardar_tudo(jogo, {"recordes": novos})["recordes"]


def apagar_recordes(jogo: Path) -> None:
    """Esvazia os recordes da casa e os de cada pessoa. Os nomes ficam."""
    with _trava_recordes:
        tudo = ler_tudo(jogo)
        gravar_tudo(jogo, {"recordes": {}, "pessoas": {"nomes": tudo["pessoas"]["nomes"], "recordes": {}}})


# ---------------------------------------------------------------- correções das notas
# No treino, a pessoa marca "esta nota não existe" e "faltou nota aqui". O jogo manda a lista de um instrumento de
# uma música (POST /correcoes) e ela fica em correcoes.json, na pasta do jogo. O notas.json não é tocado: o jogo
# aplica as correções ao carregar a música. Apagar o arquivo (ou uma música dele) desfaz tudo.

CORRECOES = "correcoes.json"
CORR_INSTRUMENTOS = ("gtr", "bass", "keys", "drums", "voz", "synth")
CORR_MAXIMO = 500               # marcações por instrumento de uma música
_PASTA_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,150}$")
_trava_correcoes = threading.Lock()


def limpar_correcoes_lista(lista) -> list:
    """Só o que o jogo grava: {"t": segundos, "tipo": "tira" ou "poe", "lane": pista, "n": nível}."""
    saida, vistos = [], set()
    if not isinstance(lista, list):
        return saida
    for c in lista[:CORR_MAXIMO * 2]:
        if not isinstance(c, dict) or c.get("tipo") not in ("tira", "poe"):
            continue
        t, lane, n = c.get("t"), c.get("lane", 0), c.get("n", 0)
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not (0 <= t <= 7200):
            continue
        if isinstance(lane, bool) or not isinstance(lane, int) or not (0 <= lane <= 4):
            continue
        if isinstance(n, bool) or not isinstance(n, int) or not (0 <= n <= 3):
            continue
        chave = (c["tipo"], round(t, 2), lane if c["tipo"] == "poe" else 0)
        if chave in vistos:
            continue
        vistos.add(chave)
        saida.append({"t": round(float(t), 3), "tipo": c["tipo"], "lane": lane, "n": n})
    return sorted(saida, key=lambda c: c["t"])[:CORR_MAXIMO]


def ler_correcoes(jogo: Path) -> dict:
    try:
        d = json.loads((jogo / CORRECOES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    ms = d.get("musicas") if isinstance(d, dict) else None
    saida = {}
    if isinstance(ms, dict):
        for pasta, por_ins in ms.items():
            if not (isinstance(pasta, str) and _PASTA_OK.match(pasta) and isinstance(por_ins, dict)):
                continue
            limpo = {i: limpar_correcoes_lista(por_ins.get(i)) for i in CORR_INSTRUMENTOS}
            limpo = {i: v for i, v in limpo.items() if v}
            if limpo:
                saida[pasta] = limpo
    return saida


def guardar_correcoes(jogo: Path, corpo) -> dict:
    """Troca a lista de um instrumento de uma música pela que veio (lista vazia apaga). Devolve tudo."""
    if not isinstance(corpo, dict):
        raise ValueError("corpo")
    pasta, ins = corpo.get("pasta"), corpo.get("ins")
    if not (isinstance(pasta, str) and _PASTA_OK.match(pasta)) or ins not in CORR_INSTRUMENTOS:
        raise ValueError("pasta ou instrumento")
    lista = limpar_correcoes_lista(corpo.get("lista"))
    with _trava_correcoes:
        tudo = ler_correcoes(jogo)
        m = tudo.setdefault(pasta, {})
        if lista:
            m[ins] = lista
        else:
            m.pop(ins, None)
        if not m:
            tudo.pop(pasta, None)
        texto = json.dumps({"versao": 1, "musicas": tudo}, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
        fd, tmp = tempfile.mkstemp(dir=str(jogo), prefix=".correcoes-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(texto)
            os.replace(tmp, jogo / CORRECOES)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    return tudo


# ---------------------------------------------------------------- servidor

class Pedido(SimpleHTTPRequestHandler):
    pausa: Pausa = None  # type: ignore[assignment]

    def log_message(self, *a):   # silencioso, como era com o http.server mandado para /dev/null
        pass

    def end_headers(self):
        # o arquivo dos recordes muda a cada show: o navegador não pode guardar uma cópia velha
        if self.path.split("?")[0] in ("/" + RECORDES, "/" + CORRECOES):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _recordes(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > RECORDES_MAXIMO:
            self.send_error(413)
            return
        jogo = Path(self.directory)
        try:
            if "apagar=1" in self.path.partition("?")[2].split("&"):
                self.rfile.read(n)
                apagar_recordes(jogo)
                junto = {}
            else:
                corpo = json.loads(self.rfile.read(n) or b"{}")
                if isinstance(corpo, dict) and "versao" in corpo:
                    junto = guardar_tudo(jogo, corpo)
                else:
                    junto = guardar_recordes(jogo, corpo)
        except ValueError:
            self.send_error(400)
            return
        except OSError:
            self.send_error(500)
            return
        corpo = json.dumps(junto, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _correcoes(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > 200_000:
            self.send_error(413)
            return
        try:
            tudo = guardar_correcoes(Path(self.directory), json.loads(self.rfile.read(n) or b"{}"))
        except ValueError:
            self.send_error(400)
            return
        except OSError:
            self.send_error(500)
            return
        corpo = json.dumps({"versao": 1, "musicas": tudo}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        caminho = self.path.split("?")[0]
        if caminho not in ("/show", "/recordes", "/correcoes"):
            self.send_error(404)
            return
        # só a própria página do jogo manda: outra página aberta no navegador não mexe no preparo nem nos recordes
        origem = self.headers.get("Origin")
        porta = self.server.server_address[1]
        if origem and origem not in (f"http://localhost:{porta}", f"http://127.0.0.1:{porta}"):
            self.send_error(403)
            return
        if caminho == "/recordes":
            self._recordes()
            return
        if caminho == "/correcoes":
            self._correcoes()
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
