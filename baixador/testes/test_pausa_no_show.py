"""O servidor do jogo congela o preparo enquanto há show e solta depois (ferramentas/servidor_jogo.py)."""
from __future__ import annotations

import importlib.util
import json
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


# ---------------------------------------------------------------- recordes num arquivo

def test_junta_ficando_com_o_melhor():
    a = {"m": {"gtr:2": {"a": 0.9, "s": 1000, "d": 0, "q": 50}}}
    b = {"m": {"gtr:2": {"a": 0.8, "s": 2000, "d": 0, "q": 40, "fc": 1}, "bass:1": {"a": 0.5, "s": 1, "d": 0, "q": 3}},
         "n": {"gtr:0": {"a": 1, "s": 5, "d": 0, "q": 9}}}
    j = S.juntar_recordes(a, b)
    assert j["m"]["gtr:2"] == {"a": 0.9, "s": 2000, "d": 0, "q": 50, "fc": 1}
    assert j["m"]["bass:1"]["a"] == 0.5 and j["n"]["gtr:0"]["q"] == 9
    assert S.juntar_recordes(b, a) == j                     # tanto faz a ordem
    assert a["m"]["gtr:2"]["s"] == 1000                     # não mexe no que recebeu


def test_limpa_o_que_nao_e_recorde():
    sujo = {"m": {"gtr:2": {"a": 0.9, "s": "muito", "x": 1, "q": -3, "d": True}, "lixo": 7}, "n": [1], 3: {}}
    assert S.limpar_recordes(sujo) == {"m": {"gtr:2": {"a": 0.9}}}
    assert S.limpar_recordes([1, 2]) == {}


def test_guarda_no_arquivo_e_nao_perde_o_que_ja_tinha(tmp_path):
    assert S.ler_recordes(tmp_path) == {}
    S.guardar_recordes(tmp_path, {"m": {"gtr:2": {"a": 0.9, "s": 1000, "d": 0, "q": 50}}})
    # outro navegador, com menos coisa e um recorde pior: o arquivo fica com o melhor dos dois
    junto = S.guardar_recordes(tmp_path, {"m": {"gtr:2": {"a": 0.4, "s": 10, "d": 0, "q": 5}},
                                          "n": {"bass:0": {"a": 0.7, "s": 3, "d": 0, "q": 8}}})
    assert junto["m"]["gtr:2"]["a"] == 0.9 and "n" in junto
    assert S.ler_recordes(tmp_path) == junto
    assert json.loads((tmp_path / "recordes.json").read_text())["versao"] == 2
    S.guardar_recordes(tmp_path, {})                        # navegador zerado não apaga o arquivo
    assert S.ler_recordes(tmp_path) == junto
    (tmp_path / "recordes.json").write_text("{quebrado")    # arquivo estragado: recomeça em vez de travar
    assert S.guardar_recordes(tmp_path, {"m": {"gtr:2": {"a": 0.5}}}) == {"m": {"gtr:2": {"a": 0.5}}}
    assert not [p for p in tmp_path.iterdir() if p.name.endswith(".tmp")]


def test_recordes_pelo_servidor(tmp_path):
    jogo = _jogo(tmp_path / "jogo")
    codigo = ("import sys; import importlib.util as u; from pathlib import Path;"
              f"s=u.spec_from_file_location('s', {str(RAIZ.parent / 'ferramentas' / 'servidor_jogo.py')!r});"
              "m=u.module_from_spec(s); s.loader.exec_module(m);"
              f"sys.exit(m.servir(18766, Path({str(jogo)!r})))")
    srv = subprocess.Popen(["/usr/bin/python3", "-c", codigo])

    def manda(corpo: bytes, caminho: str = "/recordes", origem: str | None = None):
        req = urllib.request.Request(f"http://127.0.0.1:18766{caminho}", data=corpo, method="POST")
        if origem:
            req.add_header("Origin", origem)
        try:
            r = urllib.request.urlopen(req, timeout=5)
            return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, None

    try:
        for _ in range(100):
            try:
                urllib.request.urlopen("http://127.0.0.1:18766/preparar.py", timeout=1)
                break
            except OSError:
                time.sleep(0.05)
        um = {"m": {"gtr:2": {"a": 0.9, "s": 1000, "d": 0, "q": 50}}}
        assert manda(json.dumps(um).encode(), origem="http://evil.example")[0] == 403
        assert not (jogo / "recordes.json").exists()
        assert manda(json.dumps(um).encode()) == (200, um)
        assert manda(b"nao e json")[0] == 400
        try:                                                # grande demais: recusa, às vezes antes de ler tudo
            assert manda(b"x" * 2_100_000)[0] == 413
        except urllib.error.URLError:
            pass
        assert S.ler_recordes(jogo) == um
        st, junto = manda(json.dumps({"m": {"gtr:2": {"a": 0.2, "s": 5000}}}).encode())
        assert st == 200 and junto["m"]["gtr:2"] == {"a": 0.9, "s": 5000, "d": 0, "q": 50}
        r = urllib.request.urlopen("http://127.0.0.1:18766/recordes.json", timeout=5)   # é assim que o jogo lê
        assert r.headers["Cache-Control"] == "no-store"
        assert json.loads(r.read())["recordes"] == junto
        assert manda(b"", "/recordes?apagar=1") == (200, {})
        assert S.ler_recordes(jogo) == {}
    finally:
        srv.terminate()
        srv.wait(timeout=10)


# ---------------------------------------------------------------- perfis com nome

def _env(**k):
    return {"versao": 2, **k}


def test_nome_do_recorde_da_casa_acompanha_o_maior_acerto():
    bela = {"m": {"gtr:1": {"a": 0.8, "s": 10, "por": "Bela"}}}
    juan = {"m": {"gtr:1": {"a": 0.9, "s": 5, "por": "Juan"}}}
    j = S.juntar_recordes(bela, juan)["m"]["gtr:1"]
    assert j["por"] == "Juan" and j["a"] == 0.9 and j["s"] == 10      # o nome vai com o acerto; os pontos, com o maior
    assert S.juntar_recordes(juan, bela)["m"]["gtr:1"]["por"] == "Juan"
    convidado = {"m": {"gtr:1": {"a": 0.95}}}                  # quem passa sem nome tira o nome antigo
    assert "por" not in S.juntar_recordes(juan, convidado)["m"]["gtr:1"]
    assert S.juntar_recordes(convidado, juan)["m"]["gtr:1"].get("por") is None


def test_pessoas_no_arquivo(tmp_path):
    um = {"m": {"gtr:1": {"a": 0.8, "s": 10, "d": 0, "q": 4}}}
    t = S.guardar_tudo(tmp_path, _env(recordes={"m": {"gtr:1": {"a": 0.8, "s": 10, "por": "Bela"}}},
                                      pessoas={"nomes": ["Bela", " Juan  ", "Bela", 7], "recordes": {"Bela": um}}))
    assert t["pessoas"]["nomes"] == ["Bela", "Juan"]
    assert t["pessoas"]["recordes"]["Bela"] == um
    assert S.ler_tudo(tmp_path) == t
    # outro show: os recordes da pessoa se juntam, com o melhor de cada número
    t = S.guardar_tudo(tmp_path, _env(pessoas={"nomes": ["Bela", "Juan"],
                                               "recordes": {"Bela": {"m": {"gtr:1": {"a": 0.5, "s": 99}}}}}))
    assert t["pessoas"]["recordes"]["Bela"]["m"]["gtr:1"] == {"a": 0.8, "s": 99, "d": 0, "q": 4}
    # o jogo de antes dos perfis (sem envelope) continua valendo e não mexe nas pessoas
    assert S.guardar_recordes(tmp_path, {"n": {"bass:0": {"a": 0.3}}})["n"]["bass:0"]["a"] == 0.3
    assert S.ler_tudo(tmp_path)["pessoas"]["nomes"] == ["Bela", "Juan"]


def test_renomear_e_tirar(tmp_path):
    S.guardar_tudo(tmp_path, _env(recordes={"m": {"gtr:1": {"a": 0.8, "por": "Bela"}}},
                                  pessoas={"nomes": ["Bela", "Juan"],
                                           "recordes": {"Bela": {"m": {"gtr:1": {"a": 0.8}}},
                                                        "Juan": {"m": {"gtr:1": {"a": 0.6}}}}}))
    # o jogo já manda os dados com o nome novo, junto com o pedido
    t = S.guardar_tudo(tmp_path, _env(renomear=["Bela", "Isabela"],
                                      recordes={"m": {"gtr:1": {"a": 0.8, "por": "Isabela"}}},
                                      pessoas={"nomes": ["Isabela", "Juan"],
                                               "recordes": {"Isabela": {"m": {"gtr:1": {"a": 0.8}}}}}))
    assert t["pessoas"]["nomes"] == ["Isabela", "Juan"]
    assert sorted(t["pessoas"]["recordes"]) == ["Isabela", "Juan"]
    assert t["recordes"]["m"]["gtr:1"]["por"] == "Isabela"
    t = S.guardar_tudo(tmp_path, _env(tirar="Juan", pessoas={"nomes": ["Isabela"], "recordes": {}}))
    assert t["pessoas"]["nomes"] == ["Isabela"] and list(t["pessoas"]["recordes"]) == ["Isabela"]
    S.apagar_recordes(tmp_path)                                 # apagar recordes deixa os nomes
    assert S.ler_tudo(tmp_path) == {"recordes": {}, "pessoas": {"nomes": ["Isabela"], "recordes": {}}}


# ---------------------------------------------------------------- correções das notas (POST /correcoes)

def test_correcoes_limpa_o_que_nao_e_do_jogo():
    limpo = S.limpar_correcoes_lista([
        {"t": 12.3456, "tipo": "tira"},
        {"t": 12.3456, "tipo": "tira"},                    # repetida
        {"t": 20, "tipo": "poe", "lane": 2, "n": 1},
        {"t": -1, "tipo": "tira"}, {"t": "x", "tipo": "tira"}, {"t": 5, "tipo": "outra"},
        {"t": 5, "tipo": "poe", "lane": 9}, "lixo",
    ])
    assert limpo == [{"t": 12.346, "tipo": "tira", "lane": 0, "n": 0}, {"t": 20.0, "tipo": "poe", "lane": 2, "n": 1}]


def test_correcoes_guarda_troca_e_apaga(tmp_path):
    S.guardar_correcoes(tmp_path, {"pasta": "musica-a", "ins": "bass", "lista": [{"t": 1, "tipo": "tira"}]})
    tudo = S.guardar_correcoes(tmp_path, {"pasta": "musica-a", "ins": "gtr", "lista": [{"t": 2, "tipo": "poe", "lane": 1, "n": 0}]})
    assert set(tudo["musica-a"]) == {"bass", "gtr"}
    assert S.ler_correcoes(tmp_path) == tudo
    tudo = S.guardar_correcoes(tmp_path, {"pasta": "musica-a", "ins": "bass", "lista": []})
    assert set(tudo["musica-a"]) == {"gtr"}
    assert S.guardar_correcoes(tmp_path, {"pasta": "musica-a", "ins": "gtr", "lista": []}) == {}


def test_correcoes_recusa_pasta_e_instrumento_estranhos(tmp_path):
    for corpo in ({"pasta": "../fora", "ins": "gtr", "lista": []}, {"pasta": "a/b", "ins": "gtr", "lista": []},
                  {"pasta": "musica-a", "ins": "piano", "lista": []}, [], "x"):
        with pytest.raises(ValueError):
            S.guardar_correcoes(tmp_path, corpo)
    assert not (tmp_path / "correcoes.json").exists()
