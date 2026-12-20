"""A tela (servidor Flask), com o download trocado por um de mentira."""
import json
import time

import pytest

import app as A
import baixar_mp3 as B
import fila


@pytest.fixture
def cliente(jogo_falso, dados, monkeypatch):
    monkeypatch.setenv("CRAZYLIFE_DIR", str(jogo_falso))
    A.app.testing = True
    A.tarefas.clear()
    A._estado_fila["valor"] = None
    monkeypatch.setattr(fila, "outros_preparos", lambda jogo: [])
    yield A.app.test_client()
    A.tarefas.clear()


def _esperar(cliente, cond, limite=5):
    fim = time.time() + limite
    while time.time() < fim:
        A._estado_fila["valor"] = None
        d = cliente.get("/api/estado").get_json()
        if cond(d):
            return d
        time.sleep(0.05)
    raise AssertionError(f"não chegou lá: {d}")


def test_pagina_abre(cliente):
    r = cliente.get("/")
    assert r.status_code == 200 and b"DOWNloader" in r.data


def test_recusa_sem_link_e_qualidade_ruim(cliente):
    assert cliente.post("/api/baixar", json={"texto": "oi"}).status_code == 400
    assert cliente.post("/api/baixar", json={"texto": "https://youtu.be/x", "qualidade": "1"}).status_code == 400


def test_varios_links_viram_varias_tarefas(cliente, jogo_falso, monkeypatch):
    def falso(link, *, jogo, progresso, **kw):
        progresso({"status": "baixando", "artista": "Banda", "nome": link[-1], "percentual": 50.0})
        pasta = f"banda-{link[-1]}"
        (jogo / "MP3" / f"Banda - {link[-1]}.mp3").write_bytes(b"x")
        return [B.Resultado(link=link, artista="Banda", nome=link[-1], pasta=pasta, situacao="baixada")]

    iniciadas = []
    monkeypatch.setattr(A, "baixar", falso)
    monkeypatch.setattr(fila, "iniciar", lambda jogo: iniciadas.append(jogo) or True)
    r = cliente.post("/api/baixar", json={"texto": "https://a.com/1\nhttps://a.com/2 https://a.com/1",
                                          "preparar": True})
    assert len(r.get_json()["ids"]) == 2
    d = _esperar(cliente, lambda d: all(t["status"] == "concluida" for t in d["tarefas"]))
    musicas = sorted(m["pasta"] for t in d["tarefas"] for m in t["musicas"])
    assert musicas == ["banda-1", "banda-2"]
    assert all(m["jogo"] == "aguardando_preparo" for t in d["tarefas"] for m in t["musicas"])
    assert iniciadas == [jogo_falso, jogo_falso]
    assert d["destino"] == str(jogo_falso / "MP3")


def test_sem_preparar_nao_inicia_a_fila(cliente, monkeypatch):
    monkeypatch.setattr(A, "baixar", lambda link, **kw: [
        B.Resultado(link=link, artista="", nome="x", pasta="x", situacao="baixada")])
    monkeypatch.setattr(fila, "iniciar", lambda jogo: pytest.fail("não devia preparar"))
    cliente.post("/api/baixar", json={"texto": "https://a.com/1", "preparar": False})
    _esperar(cliente, lambda d: d["tarefas"] and d["tarefas"][0]["status"] == "concluida")


def test_erro_aparece_na_tarefa(cliente, monkeypatch):
    def falha(link, **kw):
        raise B.ErroDownload("Esse vídeo é privado.")
    monkeypatch.setattr(A, "baixar", falha)
    cliente.post("/api/baixar", json={"texto": "https://a.com/1"})
    d = _esperar(cliente, lambda d: d["tarefas"] and d["tarefas"][0]["status"] == "erro")
    assert d["tarefas"][0]["erro"] == "Esse vídeo é privado."


def test_corrigir_nome(cliente, jogo_falso):
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "banda-um", "titulo": "x"}]))
    r = cliente.post("/api/nome", json={"pasta": "banda-um", "artista": "Banda", "nome": "Um (certo)"})
    assert r.get_json() == {"ok": True, "agora": True}
    assert json.loads((jogo_falso / "musicas" / "nomes.json").read_text())["banda-um"] == ["Banda", "Um (certo)"]
    assert json.loads((jogo_falso / "musicas" / "lista.json").read_text())[0]["nome"] == "Um (certo)"


def test_corrigir_nome_com_preparo_rodando_fica_para_o_fim(cliente, jogo_falso, monkeypatch):
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "banda-um", "titulo": "x"}]))
    monkeypatch.setattr(fila, "rodando", lambda: True)
    monkeypatch.setattr(fila, "iniciar", lambda jogo: True)
    r = cliente.post("/api/nome", json={"pasta": "banda-um", "artista": "B", "nome": "U"})
    assert r.get_json() == {"ok": True, "agora": False}
    # o nomes.json já mudou; a lista do jogo espera o preparo terminar
    assert json.loads((jogo_falso / "musicas" / "nomes.json").read_text())["banda-um"] == ["B", "U"]
    assert "nome" not in json.loads((jogo_falso / "musicas" / "lista.json").read_text())[0]


@pytest.mark.parametrize("pasta", ["../fora", "Com Espaço", "", "a/b", "-x"])
def test_corrigir_nome_recusa_pasta_estranha(cliente, pasta):
    assert cliente.post("/api/nome", json={"pasta": pasta, "nome": "x"}).status_code == 400


def test_botoes_exigem_json(cliente, monkeypatch):
    monkeypatch.setattr(A.subprocess, "Popen", lambda *a, **k: None)
    assert cliente.post("/api/abrir-pasta").status_code == 400
    assert cliente.post("/api/abrir-pasta", json={}).status_code == 200
    assert cliente.post("/api/preparar").status_code == 400


def test_so_aceita_pedidos_deste_mac(jogo_falso, dados, monkeypatch):
    monkeypatch.setenv("CRAZYLIFE_DIR", str(jogo_falso))
    A.app.testing = False
    try:
        c = A.app.test_client()
        assert c.get("/", headers={"Host": "site-malicioso.com"}).status_code == 403
        assert c.get("/", headers={"Host": f"127.0.0.1:{A.PORTA}"}).status_code == 200
        assert c.get("/", headers={"Host": f"localhost:{A.PORTA}"}).status_code == 200
    finally:
        A.app.testing = True


def test_ver_link_para_a_lista(cliente, monkeypatch):
    vistos = []

    def falso(link, *, playlist):
        vistos.append((link, playlist))
        if "ruim" in link:
            raise B.ErroDownload("Vídeo indisponível: foi removido ou o link está errado.")
        return {"playlist": False, "artista": "Banda", "nome": "Música", "pasta": "banda-musica", "motivo": None}

    monkeypatch.setattr(A, "ver_link", falso)
    d = cliente.post("/api/ver", json={"link": " https://a.com/1 ", "playlist": True}).get_json()
    assert (d["link"], d["artista"], d["nome"], d["motivo"]) == ("https://a.com/1", "Banda", "Música", None)
    assert vistos == [("https://a.com/1", True)]
    d = cliente.post("/api/ver", json={"link": "https://a.com/ruim"}).get_json()
    assert "indisponível" in d["erro"]
    assert cliente.post("/api/ver", json={"link": "oi"}).status_code == 400
