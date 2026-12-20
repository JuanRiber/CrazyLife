#!/usr/bin/env python3
"""DOWNloader: baixa o áudio de um link como MP3 de alta qualidade e manda para o CrazyLife.

Uso pela linha de comando:
    .venv/bin/python baixar_mp3.py <link> [<link> ...] [-q 320] [-o PASTA] [-p] [--sem-preparar]

Com o jogo neste Mac, cada música:
- vai para CrazyLife/MP3 com o nome "Artista - Nome.mp3";
- ganha artista e nome em musicas/nomes.json (sem mexer nos nomes escritos à mão);
- entra na fila do preparo, que roda em segundo plano (veja fila.py).
Uma música que já está no jogo não é baixada de novo.

Funciona com qualquer site suportado pelo yt-dlp. Precisa do ffmpeg.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import yt_dlp
from yt_dlp.postprocessor.common import PostProcessor

import jogo as J
from nomes_musica import artista_e_nome, nome_do_arquivo

QUALIDADES = ("320", "256", "192", "128")
REGISTRO = J.DADOS / "baixados.json"  # {id do vídeo: pasta da música}
AUTO = object()  # jogo=AUTO: procura o jogo sozinho

ProgressoCallback = Callable[[dict], None]


class ErroDownload(Exception):
    pass


@dataclass
class Resultado:
    link: str
    artista: str
    nome: str
    pasta: str              # nome da pasta da música em musicas/
    situacao: str           # "baixada" ou "repetida"
    arquivo: Optional[Path] = None
    motivo: str = ""        # por que não baixou, quando repetida
    aviso: str = ""         # baixou, mas algo à parte não deu certo (ex.: nomes.json com erro)


def _runtimes_js() -> dict:
    """Programas de JavaScript para o yt-dlp resolver o desafio do YouTube (sem eles, erro 403).

    O padrão do yt-dlp é só o deno; aqui entram também node e bun, achados no PATH ou
    no nvm (o baixar.command não carrega o nvm). Os scripts vêm do pacote yt-dlp-ejs.
    """
    rt: dict = {}
    for nome in ("deno", "node", "bun"):
        caminho = shutil.which(nome)
        if not caminho and nome == "node":
            nvm = sorted(Path.home().glob(".nvm/versions/node/*/bin/node"))
            caminho = str(nvm[-1]) if nvm else None
        if caminho:
            rt[nome] = {"path": caminho}
    return rt or {"deno": {}}


# Músicas sendo baixadas agora, neste processo (a tela baixa duas de cada vez).
_em_andamento: set[str] = set()
_trava_andamento = threading.Lock()


# ---------------------------------------------------------------- erros em português

_ERROS = [
    (r"private video|vídeo privado", "Esse vídeo é privado."),
    (r"sign in to confirm your age|age[- ]restricted|inappropriate for some users",
     "Esse vídeo tem restrição de idade e só abre com login no YouTube."),
    (r"not available in your country|blocked it in your country|geo.?restrict",
     "Esse vídeo não está disponível no Brasil."),
    (r"members[- ]only|join this channel", "Esse vídeo é só para membros do canal."),
    (r"premieres in|live event will begin|this live event", "Esse vídeo ainda não estreou."),
    (r"video unavailable|has been removed|no longer available|does not exist|is unavailable",
     "Vídeo indisponível: foi removido ou o link está errado."),
    (r"unsupported url", "Esse site não é suportado."),
    (r"getaddrinfo|name or service not known|nodename nor servname|network is unreachable|"
     r"timed out|connection (refused|reset)|failed to resolve|unable to download webpage",
     "Sem conexão com a internet (ou o site não respondeu). Tente de novo."),
    (r"http error 429|too many requests", "O YouTube bloqueou por excesso de pedidos. Espere alguns minutos."),
    (r"sign in to confirm you.?re not a bot", "O YouTube pediu para confirmar que não é robô. "
     "Espere um pouco ou atualize o yt-dlp (o baixar.command atualiza sozinho)."),
]


def traduzir_erro(msg: str) -> str:
    texto = re.sub(r"^(ERROR:\s*)?(\[[^\]]+\]\s*[\w-]+:\s*)?", "", str(msg)).strip()
    baixo = texto.lower()
    for padrao, amigavel in _ERROS:
        if re.search(padrao, baixo):
            return amigavel
    return f"{texto} (se continuar, feche e abra o baixar.command para atualizar o yt-dlp)"


# ---------------------------------------------------------------- links

_URL = re.compile(r"https?://[^\s<>\"']+")


def extrair_links(texto: str) -> list[str]:
    """Todos os links de um texto colado (um por linha, separados por espaço, no meio de frases)."""
    links = [u.rstrip(".,;:!?)]}") for u in _URL.findall(texto or "")]
    return list(dict.fromkeys(links))  # sem repetir, na mesma ordem


def verificar_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise ErroDownload("ffmpeg não encontrado. Instale com:  brew install ffmpeg")


# ---------------------------------------------------------------- download

def _nomear(info: dict) -> dict:
    """Decide artista, nome, nome do arquivo e pasta da música (campos dl_*) a partir do info do yt-dlp."""
    artista, nome = artista_e_nome(info)
    base = nome_do_arquivo(artista, nome)
    if J.slug(base) == "musica" and info.get("id"):
        # Título sem letras latinas (ex.: "Кино - Группа крови"): o preparo daria a pasta
        # "musica" a todas. O id do vídeo deixa o nome único.
        base = nome_do_arquivo(artista, f"{nome} [{info['id']}]")
    info.update(dl_artista=artista, dl_nome=nome, dl_arquivo=base, dl_pasta=J.slug(base))
    return info


def _motivo_repetida(info: dict, jogo, destino: Path, conhecidos: dict) -> Optional[str]:
    """Por que não baixar esta música (já está no jogo, esperando o preparo...), ou None."""
    pasta = info.get("dl_pasta") or ""
    if jogo:
        vid = info.get("id") if "youtube" in (info.get("extractor") or info.get("extractor_key") or "").lower() else None
        candidatas = {pasta} | conhecidos.get(vid, set())
        if candidatas & J.no_jogo(jogo):
            return "Já está no jogo."
        if candidatas & {J.slug(p.stem) for p in J.pendentes(jogo)}:
            return "Já foi baixada e está esperando o preparo."
        if pasta in J.pastas_feitas(jogo):
            return "Já existe uma música com esse nome no jogo."
    if (destino / f"{info.get('dl_arquivo')}.mp3").exists():
        return "Já estava baixada nesta pasta."
    return None


class _Nomear(PostProcessor):
    """Antes de baixar: decide artista, nome e nome do arquivo (o yt-dlp usa no outtmpl)."""

    def run(self, info):
        _nomear(info)
        # tags do MP3 limpas também
        info["track"] = info["dl_nome"]
        if info["dl_artista"]:
            info["artist"] = info["dl_artista"]
        return [], info


class _Logger:
    def __init__(self):
        self.erros: list[str] = []

    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        self.erros.append(msg)


def baixar(link: str, *, destino: Optional[Path] = None, jogo=AUTO, qualidade: str = "320",
           playlist: bool = False, progresso: Optional[ProgressoCallback] = None,
           registro: Optional[Path] = None, _permitir_arquivo: bool = False) -> list[Resultado]:
    """Baixa um link (ou todas as faixas de uma playlist) e devolve o que aconteceu com cada uma."""
    if qualidade not in QUALIDADES:
        raise ErroDownload(f"Qualidade inválida: {qualidade}. Use {', '.join(QUALIDADES)}.")
    link = (link or "").strip()
    esquemas = ("http://", "https://") + (("file://",) if _permitir_arquivo else ())
    if not link.startswith(esquemas):
        raise ErroDownload("O link precisa começar com http:// ou https://")
    verificar_ffmpeg()

    if jogo is AUTO:
        jogo = J.raiz()
    destino = Path(destino).expanduser() if destino else J.pasta_destino(jogo)
    destino.mkdir(parents=True, exist_ok=True)
    if jogo and destino.resolve() != J.pasta_destino(jogo).resolve():
        jogo = None  # outra pasta escolhida: o jogo não entra nesta conta
    # O yt-dlp monta os arquivos aqui e só põe o MP3 pronto no destino: o preparo nunca vê
    # um arquivo pela metade na pasta MP3 do jogo.
    temporarios = J.DADOS / "temporarios"
    temporarios.mkdir(parents=True, exist_ok=True)
    meus: set[str] = set()  # nomes que este download reservou em _em_andamento

    resultados: list[Resultado] = []
    avisar = progresso or (lambda ev: None)
    registro = registro or REGISTRO  # lido agora, não na importação (os testes trocam)
    conhecidos = J.videos_conhecidos(jogo, registro)

    def motivo_repetida(info) -> Optional[str]:
        return _motivo_repetida(info, jogo, destino, conhecidos)

    def filtro(info, *, incomplete=False):
        if incomplete:
            return None
        with _trava_andamento:
            motivo = motivo_repetida(info)
            chave = info.get("dl_pasta") or info.get("dl_arquivo") or ""
            if not motivo and chave in _em_andamento:
                motivo = "Já está sendo baixada agora."
            if not motivo:
                _em_andamento.add(chave)
                meus.add(chave)
        if motivo:
            r = Resultado(link=info.get("webpage_url") or link, artista=info.get("dl_artista", ""),
                          nome=info.get("dl_nome", info.get("title", "")),
                          pasta=info.get("dl_pasta", ""), situacao="repetida", motivo=motivo)
            resultados.append(r)
            avisar({"status": "repetida", "artista": r.artista, "nome": r.nome, "motivo": motivo})
        return motivo

    def hook_download(d: dict) -> None:
        info = d.get("info_dict") or {}
        base = {"artista": info.get("dl_artista", ""), "nome": info.get("dl_nome") or info.get("title") or "…",
                "indice": info.get("playlist_index"), "total_itens": info.get("n_entries")}
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = (d.get("downloaded_bytes") or 0) / total * 100 if total else 0.0
            avisar({**base, "status": "baixando", "percentual": round(min(pct, 100.0), 1),
                    "velocidade": d.get("speed"), "eta": d.get("eta")})
        elif d["status"] == "finished":
            avisar({**base, "status": "convertendo", "percentual": 100.0})

    def hook_pos(d: dict) -> None:
        if d.get("status") != "finished" or d.get("postprocessor") != "MoveFiles":
            return
        info = d.get("info_dict") or {}
        # o info é uma cópia de antes da mudança: o caminho ainda é o dos temporários
        arquivo = destino / Path(info["filepath"]).name if info.get("filepath") else None
        r = Resultado(link=info.get("webpage_url") or link, artista=info.get("dl_artista", ""),
                      nome=info.get("dl_nome", ""), pasta=J.slug(arquivo.stem) if arquivo else "",
                      situacao="baixada", arquivo=arquivo)
        resultados.append(r)
        vid = info.get("id") if "youtube" in (info.get("extractor") or "").lower() else None
        try:
            if jogo and vid and r.pasta:
                J.gravar_registro(registro, vid, r.pasta)
            if jogo and r.pasta and r.nome:
                J.gravar_nome(jogo, r.pasta, r.artista, r.nome, substituir=False)
        except (J.ArquivoComErro, OSError) as e:
            # o MP3 já está pronto; só o nome não foi guardado
            r.aviso = str(e)
        avisar({"status": "pronta", "artista": r.artista, "nome": r.nome,
                "arquivo": str(arquivo) if arquivo else None, "pasta": r.pasta, "aviso": r.aviso})

    logger = _Logger()
    opcoes = {
        "format": "bestaudio/best",  # a melhor faixa de áudio que o site oferece
        "outtmpl": "%(dl_arquivo)s.%(ext)s",
        "paths": {"home": str(destino), "temp": str(temporarios)},
        "noplaylist": not playlist,
        "ignoreerrors": playlist,  # na playlist, pula a faixa que falhar e segue
        "match_filter": filtro,
        "writethumbnail": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": qualidade},
            {"key": "FFmpegMetadata", "add_metadata": True},
            {"key": "EmbedThumbnail"},  # capa dentro do MP3
        ],
        "progress_hooks": [hook_download],
        "postprocessor_hooks": [hook_pos],
        "logger": logger,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "enable_file_urls": _permitir_arquivo,
        "js_runtimes": _runtimes_js(),
    }
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            ydl.add_post_processor(_Nomear(ydl), when="pre_process")
            ydl.download([link])
    except yt_dlp.utils.DownloadError as e:
        raise ErroDownload(traduzir_erro(str(e))) from None
    finally:
        with _trava_andamento:
            _em_andamento.difference_update(meus)

    if not resultados:
        if logger.erros:
            raise ErroDownload(traduzir_erro(logger.erros[-1]))
        raise ErroDownload("Nenhum áudio foi baixado. Confira se o link está certo.")
    return resultados


def ver_link(link: str, *, playlist: bool = False, jogo=AUTO, registro: Optional[Path] = None,
             _permitir_arquivo: bool = False) -> dict:
    """Olha um link sem baixar: artista e nome como ficariam no jogo, se é playlist e se já está no jogo.
    Serve para a lista da tela mostrar o que cada link é antes de baixar."""
    link = (link or "").strip()
    esquemas = ("http://", "https://") + (("file://",) if _permitir_arquivo else ())
    if not link.startswith(esquemas):
        raise ErroDownload("O link precisa começar com http:// ou https://")
    if jogo is AUTO:
        jogo = J.raiz()
    logger = _Logger()
    opcoes = {"quiet": True, "no_warnings": True, "noplaylist": not playlist, "skip_download": True,
              "logger": logger, "enable_file_urls": _permitir_arquivo,
              "js_runtimes": _runtimes_js()}
    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            info = ydl.extract_info(link, download=False, process=False)
    except yt_dlp.utils.DownloadError as e:
        raise ErroDownload(traduzir_erro(str(e))) from None
    if not info:
        raise ErroDownload(traduzir_erro(logger.erros[-1]) if logger.erros else "Não achei nada nesse link.")
    if info.get("_type") == "playlist":
        return {"playlist": True, "artista": info.get("uploader") or "", "nome": info.get("title") or link,
                "motivo": None}
    _nomear(info)
    conhecidos = J.videos_conhecidos(jogo, registro or REGISTRO)
    return {"playlist": False, "artista": info["dl_artista"], "nome": info["dl_nome"], "pasta": info["dl_pasta"],
            "motivo": _motivo_repetida(info, jogo, J.pasta_destino(jogo), conhecidos)}


# ---------------------------------------------------------------- linha de comando

def _mostrar(ev: dict) -> None:
    st = ev["status"]
    rotulo = f"{ev['artista']} - {ev['nome']}" if ev.get("artista") else ev.get("nome", "")
    if st == "baixando":
        pct = ev["percentual"]
        cheio = int(pct / 4)
        prefixo = f"[{ev['indice']}/{ev['total_itens']}] " if ev.get("indice") and ev.get("total_itens") else ""
        sys.stdout.write(f"\r{prefixo}{rotulo[:40]:<40} [{'#' * cheio}{'.' * (25 - cheio)}] {pct:5.1f}%")
        sys.stdout.flush()
    elif st == "convertendo":
        sys.stdout.write("\n  → convertendo para MP3…\n")
    elif st == "pronta":
        print(f"  ✓ {ev.get('arquivo')}")
        if ev.get("aviso"):
            print(f"  ! {ev['aviso']}")
    elif st == "repetida":
        print(f"  = {rotulo}: {ev['motivo']}")


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Baixa links como MP3 de alta qualidade e manda para o CrazyLife.")
    p.add_argument("links", nargs="+", help="um ou mais links (pode colar um texto com vários)")
    p.add_argument("-o", "--pasta", help="pasta de destino (padrão: a pasta MP3 do jogo)")
    p.add_argument("-q", "--qualidade", default="320", choices=QUALIDADES,
                   help="bitrate do MP3 em kbps (padrão: 320)")
    p.add_argument("-p", "--playlist", action="store_true",
                   help="se o link for de uma playlist, baixa todas as faixas")
    p.add_argument("--sem-preparar", action="store_true",
                   help="não manda as músicas novas para o preparo do jogo")
    args = p.parse_args(argv)

    links = extrair_links(" ".join(args.links))
    if not links:
        print("Nenhum link encontrado. Os links precisam começar com http:// ou https://", file=sys.stderr)
        return 2

    jogo = J.raiz()
    destino = Path(args.pasta).expanduser() if args.pasta else None
    print(f"Salvando em {destino or J.pasta_destino(jogo)}")
    falhas = baixadas = 0
    for link in links:
        print(f"\n▶ {link}")
        try:
            rs = baixar(link, destino=destino, jogo=jogo, qualidade=args.qualidade,
                        playlist=args.playlist, progresso=_mostrar)
            baixadas += sum(r.situacao == "baixada" for r in rs)
        except ErroDownload as e:
            falhas += 1
            print(f"\n  ✗ {e}", file=sys.stderr)

    vai_pro_jogo = jogo and (destino is None or destino.resolve() == J.pasta_destino(jogo).resolve())
    if baixadas and vai_pro_jogo and not args.sem_preparar:
        import fila
        fila.iniciar(jogo)
        print(f"\n♪ Preparo para o jogo em segundo plano. Andamento em {fila.LOG}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
