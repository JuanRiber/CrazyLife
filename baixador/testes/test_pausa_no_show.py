"""O servidor do jogo congela o preparo enquanto há show e solta depois (ferramentas/servidor_jogo.py)."""
from __future__ import annotations

import importlib.util
import os
import signal
import subprocess
import sys
import textwrap
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import fila

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("servidor_jogo", RAIZ.parent / "ferramentas" / "servidor_jogo.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

# Um preparar.py de mentira que "trabalha": ele e um filho somam num arquivo a cada 20 ms.
TRABALHA = textwrap.dedent('''
    import subprocess, sys, time
    from pathlib import Path
    aqui = Path(__file__).resolve().parent
    conta = "import sys,time\\nn=0\\nwhile True:\\n n+=1\\n open(sys.argv[1],'w').write(str(n))\\n time.sleep(.02)\\n"
    subprocess.Popen([sys.executable, "-c", conta, str(aqui / "filho.txt")])
    n = 0
    while True:
        n += 1
        (aqui / "pai.txt").write_text(str(n))
        time.sleep(.02)
''')


def _jogo(pasta: Path) -> Path:
    pasta.mkdir()
    (pasta / "musicas").mkdir()
    (pasta / "preparar.py").write_text(TRABALHA)
    return pasta


def _le(p: Path) -> int:
    for _ in range(50):
        try:
            return int(p.read_text())
        except (OSError, ValueError):
            time.sleep(0.01)
    return -1


def _anda(jogo: Path, espera: float = 0.4) -> bool:
    """O pai e o filho do preparo estão somando?"""
    a = (_le(jogo / "pai.txt"), _le(jogo / "filho.txt"))
    time.sleep(espera)
    b = (_le(jogo / "pai.txt"), _le(jogo / "filho.txt"))
    return b[0] > a[0] and b[1] > a[1]


def _parado(jogo: Path, espera: float = 0.4) -> bool:
    a = (_le(jogo / "pai.txt"), _le(jogo / "filho.txt"))
    time.sleep(espera)
    return (_le(jogo / "pai.txt"), _le(jogo / "filho.txt")) == a


@pytest.fixture
def preparo(tmp_path):
    """Um jogo de mentira com o preparo rodando, e outro jogo ao lado com o preparo dele."""
    jogos, procs = [], []
    for nome in ("jogo", "outro"):
        j = _jogo(tmp_path / nome)
        procs.append(subprocess.Popen([sys.executable, "preparar.py"], cwd=j, start_new_session=True))
        jogos.append(j)
    for j in jogos:
        for _ in range(200):
            if (j / "pai.txt").exists() and (j / "filho.txt").exists():
                break
            time.sleep(0.02)
    yield jogos[0], jogos[1]
    for p in procs:
        try:
            os.killpg(p.pid, signal.SIGCONT)
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.wait()


def test_acha_o_preparo_e_os_filhos_so_deste_jogo(preparo):
    jogo, outro = preparo
    daqui, de_la = S.preparos(jogo), S.preparos(outro)
    assert len(daqui) == 2 and len(de_la) == 2
    assert not set(daqui) & set(de_la)


def test_congela_no_show_e_solta_no_fim(preparo):
    jogo, outro = preparo
    pausa = S.Pausa(jogo, jogo / ".preparo-em-pausa")
    assert _anda(jogo)
    pausa.aviso(True)
    pausa.volta()
    assert _parado(jogo)
    assert _anda(outro)                      # o preparo de outro jogo não é tocado
    assert fila.em_pausa(jogo) and not fila.em_pausa(outro)
    pausa.aviso(False)
    pausa.volta()
    assert _anda(jogo)                       # continua de onde parou
    assert not fila.em_pausa(jogo)


def test_solta_sozinho_quando_os_avisos_param(preparo):
    jogo, _ = preparo
    pausa = S.Pausa(jogo, jogo / ".preparo-em-pausa", vale=0.6)
    parar = threading.Event()
    threading.Thread(target=pausa.vigiar, args=(parar,), daemon=True).start()
    try:
        pausa.aviso(True)
        time.sleep(0.4)
        assert _parado(jogo, 0.1)
        time.sleep(1.0)                      # o navegador "fechou": nenhum aviso novo
        assert _anda(jogo)
        assert not (jogo / ".preparo-em-pausa").exists()
    finally:
        parar.set()


def test_preparo_que_comeca_no_meio_do_show_tambem_congela(tmp_path, monkeypatch):
    jogo = _jogo(tmp_path / "jogo")
    monkeypatch.setattr(S, "OLHAR", 0.2)
    pausa = S.Pausa(jogo, jogo / ".preparo-em-pausa")
    parar = threading.Event()
    threading.Thread(target=pausa.vigiar, args=(parar,), daemon=True).start()
    pausa.aviso(True)
    p = subprocess.Popen([sys.executable, "preparar.py"], cwd=jogo, start_new_session=True)
    try:
        time.sleep(1.5)
        assert _parado(jogo)
        pausa.soltar()
        assert _anda(jogo)
    finally:
        parar.set()
        os.killpg(p.pid, signal.SIGCONT)
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()


def test_marca_velha_nao_conta(tmp_path):
    marca = tmp_path / fila.MARCA_PAUSA
    marca.touch()
    assert fila.em_pausa(tmp_path)
    velho = time.time() - 60
    os.utime(marca, (velho, velho))
    assert not fila.em_pausa(tmp_path)


def _post(porta: int, corpo: bytes, caminho: str = "/show", origem: str | None = None) -> int:
    req = urllib.request.Request(f"http://127.0.0.1:{porta}{caminho}", data=corpo, method="POST")
    if origem:
        req.add_header("Origin", origem)
    try:
        return urllib.request.urlopen(req, timeout=5).status
    except urllib.error.HTTPError as e:
        return e.code


def test_servidor_de_verdade(preparo):
    """O servidor inteiro, como o jogar.command abre: entrega arquivo, congela com o aviso, solta ao fechar."""
    jogo, _ = preparo
    (jogo / "index.html").write_text("oi")
    codigo = ("import sys; sys.argv=['x']; import importlib.util as u; from pathlib import Path;"
              f"s=u.spec_from_file_location('s', {str(RAIZ.parent / 'ferramentas' / 'servidor_jogo.py')!r});"
              "m=u.module_from_spec(s); s.loader.exec_module(m);"
              f"sys.exit(m.servir(18765, Path({str(jogo)!r})))")
    srv = subprocess.Popen(["/usr/bin/python3", "-c", codigo])
    try:
        for _ in range(100):
            try:
                assert urllib.request.urlopen("http://127.0.0.1:18765/index.html", timeout=1).read() == b"oi"
                break
            except OSError:
                time.sleep(0.05)
        else:
            pytest.fail("o servidor não abriu")
        assert _post(18765, b"1", origem="http://evil.example") == 403
        assert _anda(jogo)
        assert _post(18765, b"1", "/outra") == 404
        assert _post(18765, b"1", origem="http://localhost:18765") == 204
        assert _parado(jogo)
        assert _post(18765, b"0") == 204
        assert _anda(jogo)
        assert _post(18765, b"1") == 204
        assert _parado(jogo)
        srv.send_signal(signal.SIGHUP)       # fechar a janela do Terminal
        srv.wait(timeout=10)
        assert _anda(jogo)
        assert not (jogo / ".preparo-em-pausa").exists()
    finally:
        if srv.poll() is None:
            srv.kill()
            srv.wait()
