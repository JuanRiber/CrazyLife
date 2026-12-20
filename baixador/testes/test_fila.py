"""Fila do preparo, com o preparar.py de mentira do conftest."""
import json
import subprocess
import sys
import time
from pathlib import Path

import fila
import jogo as J


def _poe(jogo: Path, *nomes: str) -> None:
    for n in nomes:
        (jogo / "MP3" / n).write_bytes(b"x")


def _lista(jogo: Path) -> list[str]:
    return [m["pasta"] for m in json.loads((jogo / "musicas" / "lista.json").read_text())]


def test_prepara_tudo_e_solta_a_trava(jogo_falso, dados):
    _poe(jogo_falso, "Banda - Um.mp3", "Banda - Dois.mp3")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 0
    assert sorted(_lista(jogo_falso)) == ["banda-dois", "banda-um"]
    assert not fila.rodando()
    log = fila.LOG.read_text()
    assert "fila do preparo começou" in log and "fila do preparo terminou" in log
    assert "♪ Banda - Um" in log


def test_pega_musica_que_chegou_no_meio(jogo_falso, dados, monkeypatch):
    monkeypatch.setenv("NOVA_NO_MEIO", "Banda - Tarde.mp3")
    _poe(jogo_falso, "Banda - Cedo.mp3")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 0
    assert sorted(_lista(jogo_falso)) == ["banda-cedo", "banda-tarde"]


def test_musica_com_problema_fica_de_lado(jogo_falso, dados, monkeypatch):
    monkeypatch.setenv("FALHAR", "Quebrada")
    _poe(jogo_falso, "Banda - Quebrada.mp3")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 1
    assert "Não deu certo com Banda - Quebrada.mp3" in fila.LOG.read_text()
    assert "banda-quebrada" in fila.falhas()
    assert not fila.rodando()


def test_uma_musica_com_problema_nao_trava_as_outras(jogo_falso, dados, monkeypatch):
    # O preparar.py para a rodada inteira na primeira música que falha. A fila roda uma por vez,
    # então "C", que vem depois da "B" quebrada, também entra no jogo.
    monkeypatch.setenv("FALHAR", "Banda - B")
    _poe(jogo_falso, "Banda - A.mp3", "Banda - B.mp3", "Banda - C.mp3")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 1
    assert _lista(jogo_falso) == ["banda-a", "banda-c"]
    assert list(fila.falhas()) == ["banda-b"]


def test_falha_some_quando_a_musica_da_certo(jogo_falso, dados, monkeypatch):
    monkeypatch.setenv("FALHAR", "Banda - B")
    _poe(jogo_falso, "Banda - B.mp3")
    fila.trabalhar(jogo_falso, espera=0.01)
    monkeypatch.delenv("FALHAR")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 0
    assert fila.falhas() == {}
    assert _lista(jogo_falso) == ["banda-b"]


def test_pedido_que_chega_enquanto_a_fila_termina(jogo_falso, dados, monkeypatch):
    # Uma música baixada bem quando a fila está terminando (depois da última olhada):
    # iniciar() vê a fila rodando e não abre outra; o pedido faz a fila dar mais uma volta.
    _poe(jogo_falso, "Banda - Um.mp3")
    original = J.atualizar_lista
    chamadas = []

    def no_fim(jogo):
        if not chamadas:
            _poe(jogo, "Banda - Atrasada.mp3")
            assert fila.iniciar(jogo)  # a fila está rodando: só deixa o pedido
        chamadas.append(1)
        return original(jogo)

    monkeypatch.setattr(J, "atualizar_lista", no_fim)
    assert fila.trabalhar(jogo_falso, espera=0.01) == 0
    assert sorted(_lista(jogo_falso)) == ["banda-atrasada", "banda-um"]
    assert not fila.PEDIDO.exists()


def test_espera_a_trava_por_um_instante(jogo_falso, dados):
    # A tela olha a trava a cada 2 s; a fila não pode desistir por causa disso.
    import fcntl
    import threading
    _poe(jogo_falso, "Banda - Um.mp3")
    t = open(fila.TRAVA, "a")
    fcntl.flock(t, fcntl.LOCK_EX)
    threading.Timer(0.3, lambda: (fcntl.flock(t, fcntl.LOCK_UN), t.close())).start()
    assert fila.trabalhar(jogo_falso, espera=0.01, tentar=2) == 0
    assert _lista(jogo_falso) == ["banda-um"]


def test_espera_o_preparo_aberto_a_mao(jogo_falso, dados, monkeypatch):
    chamadas = iter([[123], [123], [], []])
    monkeypatch.setattr(fila, "outros_preparos", lambda jogo: next(chamadas, []))
    _poe(jogo_falso, "Banda - Um.mp3")
    assert fila.trabalhar(jogo_falso, espera=0.01) == 0
    assert "espera ele terminar" in fila.LOG.read_text()
    assert _lista(jogo_falso) == ["banda-um"]


def test_no_fim_leva_os_nomes_para_a_lista(jogo_falso, dados):
    _poe(jogo_falso, "Banda - Um.mp3")
    J.gravar_nome(jogo_falso, "banda-um", "Banda", "Um", substituir=False)
    fila.trabalhar(jogo_falso, espera=0.01)
    item = json.loads((jogo_falso / "musicas" / "lista.json").read_text())[0]
    assert (item["artista"], item["nome"]) == ("Banda", "Um")


def test_so_uma_fila_por_vez(jogo_falso, dados):
    import fcntl
    _poe(jogo_falso, "Banda - Um.mp3")
    with open(fila.TRAVA, "a") as t:
        fcntl.flock(t, fcntl.LOCK_EX)
        assert fila.rodando()
        assert fila.trabalhar(jogo_falso, espera=0.01, tentar=0.2) == 0  # sai sem fazer nada
        assert _lista(jogo_falso) == []
    assert not fila.rodando()


def test_iniciar_roda_em_segundo_plano(jogo_falso, dados):
    _poe(jogo_falso, "Banda - Fundo.mp3")
    assert fila.iniciar(jogo_falso)
    limite = time.time() + 30
    while time.time() < limite and _lista(jogo_falso) != ["banda-fundo"]:
        time.sleep(0.1)
    while time.time() < limite and fila.rodando():
        time.sleep(0.1)
    assert _lista(jogo_falso) == ["banda-fundo"]
    assert not fila.rodando()


def test_iniciar_sem_preparo_instalado(jogo_falso, dados):
    (jogo_falso / ".venv" / "bin" / "python").unlink()
    assert not fila.iniciar(jogo_falso)
    assert not fila.iniciar(None)


def test_acha_preparo_aberto_a_mao_so_deste_jogo(jogo_falso, tmp_path):
    outro = tmp_path / "outro"
    outro.mkdir()
    (outro / "preparar.py").write_text("import time; time.sleep(30)")
    (jogo_falso / "preparar.py").write_text("import time; time.sleep(30)")
    p1 = subprocess.Popen([sys.executable, "preparar.py"], cwd=jogo_falso)
    p2 = subprocess.Popen([sys.executable, "preparar.py"], cwd=outro)
    try:
        time.sleep(0.5)
        achados = fila.outros_preparos(jogo_falso)
        assert p1.pid in achados and p2.pid not in achados
    finally:
        p1.kill(); p2.kill(); p1.wait(); p2.wait()
    assert p1.pid not in fila.outros_preparos(jogo_falso)


def test_editor_abrindo_o_preparar_nao_conta(jogo_falso):
    # "vim preparar.py" ou "less preparar.py" na pasta do jogo não é um preparo rodando
    p = subprocess.Popen(["/bin/sh", "-c", "sleep 30", "preparar.py"], cwd=jogo_falso)
    try:
        time.sleep(0.3)
        assert p.pid not in fila.outros_preparos(jogo_falso)
    finally:
        p.kill(); p.wait()
    assert fila._e_preparar(["/x/.venv/bin/python", "preparar.py"])
    assert fila._e_preparar(["/opt/homebrew/.../Python.app/Contents/MacOS/Python", "-u", "/j/preparar.py", "a.mp3"])
    assert not fila._e_preparar(["vim", "preparar.py"])
    assert not fila._e_preparar(["python3", "outro.py", "preparar.py"])


def test_musica_atual_pelo_log(dados):
    fila.LOG.write_text(
        "=== fila do preparo começou (01/01 10:00) ===\n♪ Velha\n"
        "=== fila do preparo começou (01/01 11:00) ===\n♪ Banda - Um\nSeparando…\r 10%|##\r 20%|###\n"
        "Separating track /x/MP3/Banda - Dois.mp3\n")
    assert fila.musica_atual() == "Banda - Dois"
    fila.LOG.write_text("=== fila do preparo começou (01/01 11:00) ===\nnada ainda\n")
    assert fila.musica_atual() is None


def test_situacao_da_musica(jogo_falso):
    parado = {"rodando": False, "outro": False, "atual_pasta": None}
    rodando = {"rodando": True, "outro": False, "atual_pasta": "b"}
    s = lambda pasta, est: fila.situacao_da_musica(jogo_falso, pasta, est, no_jogo={"a"},
                                                    pendentes={"b", "c"}, feitas={"a", "d"})
    assert s("a", rodando) == "no_jogo"
    assert s("b", rodando) == "preparando"
    assert s("c", rodando) == "na_fila_preparo"
    assert s("c", parado) == "aguardando_preparo"
    assert s("d", parado) == "falhou"
    assert s("d", {**rodando, "atual_pasta": None}) == "preparando"
    assert s("zzz", parado) == "sumiu"
    assert s("c", {**parado, "falhas": {"c": "x"}}) == "falhou"
    assert s("c", {**rodando, "falhas": {"c": "x"}}) == "na_fila_preparo"  # vai tentar de novo


def test_estado_sem_jogo():
    assert fila.estado(None)["jogo"] is None
