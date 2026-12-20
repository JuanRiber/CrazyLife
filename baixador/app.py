#!/usr/bin/env python3
"""DOWNloader: a tela. Rode `.venv/bin/python app.py` e abra http://127.0.0.1:8790

A porta 8765 é do jogo (jogar.command); a 8790 fica para o DOWNloader.
"""
from __future__ import annotations

import re
import socket
import subprocess
import sys
import threading
import time
import uuid
import webbrowser

from flask import Flask, abort, jsonify, request, send_from_directory

import fila
import jogo as J
from baixar_mp3 import QUALIDADES, ErroDownload, baixar, extrair_links, ver_link

PORTA = 8790
HOSTS = {f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"}
SIMULTANEOS = 2  # downloads ao mesmo tempo; os outros esperam na fila

app = Flask(__name__, static_folder=str(J.AQUI / "static"), static_url_path="/static")
tarefas: dict[str, dict] = {}
trava = threading.Lock()
vagas = threading.Semaphore(SIMULTANEOS)
_estado_fila: dict = {"quando": 0.0, "valor": None}


@app.before_request
def so_deste_mac():
    # Recusa pedidos que não vieram do próprio endereço da tela (protege contra sites
    # que tentam falar com servidores locais).
    if request.host not in HOSTS and not app.testing:
        abort(403)


def _estado_da_fila(jogo):
    """O estado da fila custa alguns comandos; guarda por 2 segundos."""
    agora = time.monotonic()
    if _estado_fila["valor"] is None or agora - _estado_fila["quando"] > 2:
        _estado_fila.update(quando=agora, valor=fila.estado(jogo))
    return _estado_fila["valor"]


# ---------------------------------------------------------------- downloads

def _executar(tid: str) -> None:
    t = tarefas[tid]

    def progresso(ev: dict) -> None:
        with trava:
            if ev.get("nome"):
                t["nome"] = ev["nome"]
                t["artista"] = ev.get("artista", t["artista"])
            st = ev["status"]
            if st == "baixando":
                t.update(status="baixando", percentual=ev["percentual"], velocidade=ev.get("velocidade"),
                         indice=ev.get("indice"), total_itens=ev.get("total_itens"))
            elif st == "convertendo":
                t.update(status="convertendo", percentual=100)

    with vagas:
        with trava:
            t["status"] = "comecando"
        jogo = J.raiz()
        try:
            rs = baixar(t["link"], jogo=jogo, qualidade=t["qualidade"], playlist=t["playlist"],
                        progresso=progresso)
            with trava:
                t["musicas"] = [{"artista": r.artista, "nome": r.nome, "pasta": r.pasta,
                                 "situacao": r.situacao, "motivo": r.motivo, "aviso": r.aviso} for r in rs]
                t.update(status="concluida", percentual=100)
            if t["preparar"] and jogo and any(r.situacao == "baixada" for r in rs):
                fila.iniciar(jogo)
                _estado_fila["valor"] = None
        except ErroDownload as e:
            with trava:
                t.update(status="erro", erro=str(e))
        except Exception as e:  # noqa: BLE001 — qualquer falha aparece para a pessoa
            with trava:
                t.update(status="erro", erro=f"Erro inesperado: {e}")


@app.get("/")
def index():
    return send_from_directory(J.AQUI / "static", "index.html")


@app.post("/api/baixar")
def api_baixar():
    dados = request.get_json(silent=True) or {}
    links = extrair_links(str(dados.get("texto") or dados.get("link") or ""))
    qualidade = str(dados.get("qualidade") or "320")
    if not links:
        return jsonify(erro="Cole pelo menos um link (começando com http:// ou https://)."), 400
    if qualidade not in QUALIDADES:
        return jsonify(erro="Qualidade inválida."), 400
    ids = []
    with trava:
        for link in links:
            tid = uuid.uuid4().hex[:10]
            tarefas[tid] = {"id": tid, "link": link, "qualidade": qualidade,
                            "playlist": bool(dados.get("playlist")),
                            "preparar": bool(dados.get("preparar", True)),
                            "status": "na_fila", "artista": "", "nome": link, "percentual": 0,
                            "musicas": [], "erro": None, "criada": time.time()}
            ids.append(tid)
    for tid in ids:
        threading.Thread(target=_executar, args=(tid,), daemon=True).start()
    return jsonify(ids=ids)


@app.post("/api/ver")
def api_ver():
    """Para a lista da tela: o que é um link (artista e nome, playlist, se já está no jogo), sem baixar."""
    dados = request.get_json(silent=True) or {}
    links = extrair_links(str(dados.get("link") or ""))
    if not links:
        return jsonify(erro="Isso não parece um link."), 400
    try:
        return jsonify(link=links[0], **ver_link(links[0], playlist=bool(dados.get("playlist"))))
    except ErroDownload as e:
        return jsonify(link=links[0], erro=str(e)), 200
    except Exception as e:  # noqa: BLE001 — a lista mostra o problema e deixa baixar mesmo assim
        return jsonify(link=links[0], erro=f"Não consegui ver o link: {e}"), 200


@app.get("/api/estado")
def api_estado():
    jogo = J.raiz()
    est = _estado_da_fila(jogo)
    with trava:
        lista = [dict(t, musicas=[dict(m) for m in t["musicas"]]) for t in tarefas.values()]
    if jogo:
        no_jogo, feitas = J.no_jogo(jogo), J.pastas_feitas(jogo)
        pendentes = {J.slug(n) for n in est["pendentes"]}
        for t in lista:
            for m in t["musicas"]:
                if m["situacao"] == "baixada" or m["motivo"].startswith("Já"):
                    m["jogo"] = fila.situacao_da_musica(jogo, m["pasta"], est, no_jogo, pendentes, feitas)
    lista.sort(key=lambda t: t["criada"], reverse=True)
    return jsonify(tarefas=lista, fila=est, destino=str(J.pasta_destino(jogo)),
                   jogo=str(jogo) if jogo else None)


_PASTA_OK = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@app.post("/api/nome")
def api_nome():
    """Corrige artista e nome de uma música no nomes.json do jogo."""
    jogo = J.raiz()
    if not jogo:
        return jsonify(erro="CrazyLife não encontrado."), 400
    dados = request.get_json(silent=True) or {}
    pasta = str(dados.get("pasta") or "")
    artista = str(dados.get("artista") or "").strip()[:120]
    nome = str(dados.get("nome") or "").strip()[:160]
    if not _PASTA_OK.match(pasta) or not nome:
        return jsonify(erro="Nome inválido."), 400
    J.gravar_nome(jogo, pasta, artista, nome, substituir=True)
    with trava:
        for t in tarefas.values():
            for m in t["musicas"]:
                if m["pasta"] == pasta:
                    m.update(artista=artista, nome=nome)
    # A lista do jogo só pode ser regravada com o preparo parado; senão a fila faz isso no fim.
    if fila.rodando() or fila.outros_preparos(jogo):
        fila.iniciar(jogo)
        return jsonify(ok=True, agora=False)
    J.atualizar_lista(jogo)
    return jsonify(ok=True, agora=True)


@app.post("/api/preparar")
def api_preparar():
    jogo = J.raiz()
    if request.get_json(silent=True) is None:
        abort(400)
    if not fila.iniciar(jogo):
        return jsonify(erro="O preparo do jogo não está instalado."), 400
    _estado_fila["valor"] = None
    return jsonify(ok=True)


@app.post("/api/abrir-pasta")
def api_abrir_pasta():
    if request.get_json(silent=True) is None:
        abort(400)
    destino = J.pasta_destino(J.raiz())
    destino.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(["open", str(destino)])
    return jsonify(ok=True)


def main() -> None:
    url = f"http://127.0.0.1:{PORTA}"
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORTA)) == 0:
            print(f"A porta {PORTA} já está em uso: o DOWNloader já deve estar aberto. Abrindo {url}")
            webbrowser.open(url)
            return
    jogo = J.raiz()
    print(f"DOWNloader rodando em {url}  (Ctrl+C para sair)")
    print(f"Músicas vão para {J.pasta_destino(jogo)}" + ("" if jogo else "  (CrazyLife não encontrado)"))
    if "--sem-navegador" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=PORTA, debug=False, threaded=True)


if __name__ == "__main__":
    main()
