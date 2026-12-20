#!/usr/bin/env python3
"""Fila do preparo: leva as músicas baixadas para o jogo, uma de cada vez, em segundo plano.

    .venv/bin/python fila.py            mostra como está a fila
    .venv/bin/python fila.py --iniciar  começa a fila (se já não estiver rodando)

A fila roda o preparar.py do jogo, uma música por vez, até não sobrar música nova em entrada/ e MP3/.
- Roda num processo à parte: continua se a tela ou o Terminal forem fechados.
- Só existe uma fila por vez (trava em .fila.trava).
- Se outro preparar.py estiver rodando no jogo (aberto à mão), espera ele terminar.
- Uma música que dá problema fica de lado (falhas.json) e a fila segue com as outras.
- Um pedido que chega enquanto a fila termina (.fila.pedido) faz ela dar mais uma volta.
- No fim, leva os nomes do nomes.json para a lista do jogo.
- Enquanto há show no jogo, o servidor do jogo congela o preparo (ferramentas/servidor_jogo.py); a fila só mostra isso.
O que o preparo escreve fica em preparo.log, nesta pasta.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import jogo as J

LOG = J.DADOS / "preparo.log"
TRAVA = J.DADOS / ".fila.trava"
PEDIDO = J.DADOS / ".fila.pedido"   # "tem coisa nova": quem pede cria, a fila apaga ao começar a volta
FALHAS = J.DADOS / "falhas.json"    # {pasta: motivo} das músicas que o preparo não conseguiu fazer
LOG_MAXIMO = 2_000_000      # bytes; acima disso, o começo do log é cortado
ESPERA = 10                 # segundos entre olhadas quando outro preparo está rodando
TENTAR_TRAVA = 3.0          # segundos tentando pegar a trava antes de desistir
_MARCA_INICIO = "=== fila do preparo começou"


def python_do_jogo(jogo: Path) -> Path:
    return jogo / ".venv" / "bin" / "python"


# ---------------------------------------------------------------- trava

def rodando() -> bool:
    """A fila está rodando agora? (alguém segura a trava)"""
    try:
        with open(TRAVA, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(f, fcntl.LOCK_UN)
            return False
    except BlockingIOError:
        return True


def _pegar_trava(tentar: float):
    """Abre e trava. Tenta por alguns segundos: quem só olha se a fila roda (a tela, a cada
    2 s) segura a trava por um instante, e isso não pode fazer a fila desistir."""
    f = open(TRAVA, "a")
    limite = time.monotonic() + tentar
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except BlockingIOError:
            if time.monotonic() >= limite:
                f.close()
                return None
            time.sleep(0.1)


def _e_preparar(args: list[str]) -> bool:
    """O processo é um Python rodando preparar.py? (e não um editor abrindo o arquivo)"""
    if len(args) < 2 or "python" not in Path(args[0]).name.lower():
        return False
    resto = [a for a in args[1:] if not a.startswith("-")]
    return bool(resto) and Path(resto[0]).name == "preparar.py"


def outros_preparos(jogo: Path) -> list[int]:
    """PIDs de preparar.py deste jogo que não foram abertos pela fila."""
    try:
        r = subprocess.run(["pgrep", "-f", r"preparar\.py"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return []
    pids = []
    alvo = jogo.resolve()
    for linha in r.stdout.split():
        pid = int(linha)
        if pid == os.getpid():
            continue
        try:
            cmd = subprocess.run(["ps", "-o", "args=", "-p", str(pid)],
                                 capture_output=True, text=True, timeout=5).stdout.split()
            cwd = subprocess.run(["lsof", "-a", "-d", "cwd", "-p", str(pid), "-Fn"],
                                 capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        if not _e_preparar(cmd):
            continue
        pasta = next((l[1:] for l in cwd.splitlines() if l.startswith("n")), "")
        script = Path(next(a for a in cmd[1:] if not a.startswith("-")))
        onde = script if script.is_absolute() else Path(pasta or "/") / script
        if onde.parent.resolve() == alvo:
            pids.append(pid)
    return pids


# ---------------------------------------------------------------- falhas

def falhas() -> dict:
    return J.ler_json(FALHAS, {})


def _marcar_falha(pasta: str, motivo: Optional[str]) -> None:
    dados = falhas()
    if motivo:
        dados[pasta] = motivo
    else:
        dados.pop(pasta, None)
    J._gravar_atomico(FALHAS, json.dumps(dados, ensure_ascii=False, indent=1) + "\n")


# ---------------------------------------------------------------- iniciar e trabalhar

def iniciar(jogo: Optional[Path]) -> bool:
    """Pede uma volta da fila e, se ela não estiver rodando, começa em segundo plano.
    Devolve False se este jogo não tem como preparar."""
    if not jogo or not (jogo / "preparar.py").is_file() or not python_do_jogo(jogo).exists():
        return False
    J.DADOS.mkdir(parents=True, exist_ok=True)
    PEDIDO.touch()  # antes de olhar a trava: se a fila estiver terminando, ela vê o pedido
    if rodando():
        return True
    env = {**os.environ, "DOWNLOADER_DADOS": str(J.DADOS)}
    with open(LOG, "a") as log:
        subprocess.Popen(
            [sys.executable, str(J.AQUI / "fila.py"), "--trabalhar", str(jogo)],
            cwd=J.AQUI, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True, close_fds=True, env=env)
    return True


def _aparar_log() -> None:
    try:
        if LOG.stat().st_size > LOG_MAXIMO:
            with open(LOG, "rb") as f:
                f.seek(-LOG_MAXIMO // 8, os.SEEK_END)
                resto = f.read()
            LOG.write_bytes("(...começo do log cortado...)\n".encode() + resto)
    except OSError:
        pass


def _uma_volta(jogo: Path, log, espera: float) -> int:
    """Prepara, uma por vez, as músicas pendentes. Devolve quantas deram problema."""
    def escrever(msg: str) -> None:
        log.write(f"{msg}\n")
        log.flush()

    deixadas: set[str] = set()   # deram problema nesta volta: não tenta de novo agora
    avisou = False
    while True:
        while outros_preparos(jogo):
            if not avisou:
                escrever("Outro preparo está rodando no jogo; a fila espera ele terminar.")
                avisou = True
            time.sleep(espera)
        pendentes = [p for p in J.pendentes(jogo) if J.slug(p.stem) not in deixadas]
        if not pendentes:
            return len(deixadas)
        arq = pendentes[0]
        pasta = J.slug(arq.stem)
        escrever(f"Preparando {arq.name} ({len(pendentes)} na fila).")
        env = {**os.environ, "PYTHONUNBUFFERED": "1"}
        rc = subprocess.run([str(python_do_jogo(jogo)), "preparar.py", str(arq.resolve())], cwd=jogo,
                            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                            env=env).returncode
        if pasta not in J.pastas_feitas(jogo) or rc != 0:
            # O preparar.py para a rodada inteira na primeira música que falha; por isso uma por vez.
            deixadas.add(pasta)
            motivo = f"O preparo parou com erro (código {rc}). Veja o preparo.log."
            _marcar_falha(pasta, motivo)
            escrever(f"Não deu certo com {arq.name} (código {rc}). Seguindo com as outras.")
        else:
            _marcar_falha(pasta, None)


def trabalhar(jogo: Path, espera: float = ESPERA, tentar: float = TENTAR_TRAVA) -> int:
    """Roda o preparo até acabar a fila. Devolve 0 se terminou tudo, 1 se alguma música deu problema."""
    codigo = 0
    while True:
        trava = _pegar_trava(tentar)
        if trava is None:
            return codigo  # outra fila está cuidando (ela também vai ver o pedido)
        try:
            PEDIDO.unlink(missing_ok=True)
            _aparar_log()
            with open(LOG, "a", encoding="utf-8") as log:
                log.write(f"\n{_MARCA_INICIO} ({datetime.now():%d/%m %H:%M}) ===\n")
                log.flush()
                try:
                    codigo = 1 if _uma_volta(jogo, log, espera) else 0
                    if not outros_preparos(jogo):
                        try:
                            if J.atualizar_lista(jogo):
                                log.write("Nomes levados para a lista do jogo.\n")
                        except Exception as e:  # noqa: BLE001 — o preparo já terminou; só registra
                            log.write(f"Não consegui atualizar os nomes na lista do jogo: {e}\n")
                finally:
                    log.write(f"=== fila do preparo terminou ({datetime.now():%d/%m %H:%M}) ===\n")
        finally:
            fcntl.flock(trava, fcntl.LOCK_UN)
            trava.close()
        if not PEDIDO.exists():
            return codigo
        # alguém pediu enquanto a fila terminava: mais uma volta


# ---------------------------------------------------------------- estado, para a tela

_PREPARANDO = re.compile(r"^(?:♪ (.+)|Separating track (.+))$")


def musica_atual() -> Optional[str]:
    """Nome do arquivo (sem extensão) que o preparo está fazendo, lido do fim do log."""
    try:
        with open(LOG, "rb") as f:
            f.seek(max(0, LOG.stat().st_size - 200_000))
            texto = f.read().decode("utf-8", "replace")
    except OSError:
        return None
    texto = texto.replace("\r", "\n")
    ini = texto.rfind(_MARCA_INICIO)
    atual = None
    for linha in texto[ini if ini >= 0 else 0:].splitlines():
        m = _PREPARANDO.match(linha.strip())
        if m:
            atual = m.group(1) or Path(m.group(2)).stem
    return atual


MARCA_PAUSA = ".preparo-em-pausa"   # o servidor do jogo renova este arquivo enquanto há show (ferramentas/servidor_jogo.py)
PAUSA_VALE = 20                     # segundos: marca mais velha que isso é resto de uma queda, não conta


def em_pausa(jogo: Path) -> bool:
    """O jogo está com um show rodando e, por isso, o preparo está congelado?"""
    try:
        return time.time() - (jogo / MARCA_PAUSA).stat().st_mtime < PAUSA_VALE
    except OSError:
        return False


def estado(jogo: Optional[Path]) -> dict:
    if not jogo:
        return {"jogo": None, "rodando": False, "outro": False, "em_pausa": False, "atual": None,
                "pendentes": [], "falhas": {}}
    ativo = rodando()
    outro = bool(outros_preparos(jogo))
    atual = musica_atual() if (ativo or outro) else None
    return {
        "jogo": str(jogo),
        "rodando": ativo,
        "outro": outro and not ativo,
        "em_pausa": (ativo or outro) and em_pausa(jogo),
        "atual": atual,
        "atual_pasta": J.slug(atual) if atual else None,
        "pendentes": [p.stem for p in J.pendentes(jogo)],
        "falhas": falhas(),
        "pode_preparar": python_do_jogo(jogo).exists(),
    }


def situacao_da_musica(jogo: Path, pasta: str, est: dict, no_jogo: set[str],
                       pendentes: set[str], feitas: set[str]) -> str:
    """Onde a música está no caminho até o jogo."""
    ocupado = est["rodando"] or est["outro"]
    if pasta in no_jogo:
        return "no_jogo"
    if ocupado and est.get("atual_pasta") == pasta:
        return "preparando"
    if pasta in (est.get("falhas") or {}) and not ocupado:
        return "falhou"
    if pasta in pendentes:
        return "na_fila_preparo" if ocupado else "aguardando_preparo"
    if pasta in feitas:
        return "preparando" if ocupado else "falhou"
    return "sumiu"


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "--trabalhar":
        return trabalhar(Path(argv[1]))
    jogo = J.raiz()
    if not jogo:
        print("CrazyLife não encontrado neste Mac.")
        return 1
    if argv[:1] == ["--iniciar"]:
        print("Fila iniciada." if iniciar(jogo) else "Este jogo não tem o preparo instalado (.venv).")
    est = estado(jogo)
    if est["em_pausa"]:
        print(f"Em pausa: tem show rodando no jogo. Parou em: {est['atual'] or '(começando)'}")
    elif est["rodando"]:
        print(f"A fila está rodando. Agora: {est['atual'] or '(começando)'}")
    elif est["outro"]:
        print(f"Um preparo aberto fora da fila está rodando. Agora: {est['atual'] or '?'}")
    else:
        print("A fila está parada.")
    if est["pendentes"]:
        print(f"Esperando preparo ({len(est['pendentes'])}):")
        for nome in est["pendentes"]:
            print(f"  - {nome}")
    for pasta, motivo in est["falhas"].items():
        print(f"  ! {pasta}: {motivo}")
    print(f"Log: {LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
