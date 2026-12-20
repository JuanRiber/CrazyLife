"""Artista e nome limpos a partir do que o YouTube informa sobre o vídeo.

Regras, na ordem:
1. Se o vídeo tem os campos de música (canais "Topic" e YouTube Music): artista e faixa.
2. Senão, o título no formato "Artista - Nome".
3. Senão, o nome do canal (sem "- Topic", "VEVO" etc.) e o título inteiro.

Depois, sai do nome o que é só embalagem do vídeo, quando o parêntese ou colchete
inteiro é isso: "(Official Audio)", "[HD UPGRADE]", "(2012 Remaster)", "[Áudio Oficial]".
Fica o que muda a música: "(Live)", "(Extended Version)", "(12\" Mix)", "(Os Anjos Cantam)".
"""
from __future__ import annotations

import re

from yt_dlp.utils import sanitize_filename

# Palavras que, sozinhas dentro de um parêntese, são só embalagem do vídeo.
_LIXO = {
    "official", "oficial", "audio", "áudio", "video", "vídeo", "videoclipe", "clipe", "clip",
    "music", "musical", "lyric", "lyrics", "letra", "legendado", "legendada", "tradução",
    "traducao", "visualizer", "visualiser", "hd", "hq", "4k", "full", "upgrade", "remaster",
    "remastered", "remasterizado", "remasterizada", "version", "versão", "versao", "mv", "m/v",
    "explicit", "high", "quality", "the", "with", "com", "e", "and", "&", "-",
}
_ANO = re.compile(r"^(19|20)\d\d$")
_GRUPO = re.compile(r"\s*[\(\[【]([^\)\]】]*)[\)\]】]")
_SEPARADOR = re.compile(r"\s+[-–—]\s+")
_CANAL_SUFIXOS = re.compile(r"(\s*-\s*topic|vevo|\s+official|\s+oficial|\s+tv)$", re.I)


def _so_lixo(texto: str) -> bool:
    palavras = re.findall(r"[\w/&-]+", texto.lower())
    return bool(palavras) and all(p in _LIXO or _ANO.match(p) for p in palavras)


def limpar(titulo: str) -> str:
    """Tira do título os parênteses e trechos depois de '|' que são só embalagem."""
    t = _GRUPO.sub(lambda m: "" if _so_lixo(m.group(1)) else m.group(0), titulo)
    partes = [p for p in t.split("|")]
    while len(partes) > 1 and _so_lixo(partes[-1]):
        partes.pop()
    t = "|".join(partes)
    t = re.sub(r"\s{2,}", " ", t).strip(" -–—|")
    return t or titulo.strip()


def _juntar_artistas(nomes: list[str]) -> str:
    nomes = [n.strip() for n in nomes if n and n.strip()]
    nomes = list(dict.fromkeys(nomes))  # sem repetir
    if len(nomes) <= 1:
        return nomes[0] if nomes else ""
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _limpar_canal(canal: str) -> str:
    anterior = None
    while canal != anterior:
        anterior = canal
        canal = _CANAL_SUFIXOS.sub("", canal).strip()
    return canal


def artista_e_nome(info: dict) -> tuple[str, str]:
    """(artista, nome) de um info_dict do yt-dlp."""
    titulo = (info.get("title") or "").strip()
    faixa = (info.get("track") or "").strip()
    # "artists" já vem em lista. O texto de "artist" não é dividido na vírgula: há bandas com
    # vírgula no nome ("Earth, Wind & Fire", "Tyler, The Creator").
    artistas = info.get("artists") or ([info["artist"]] if info.get("artist") else [])
    artista = _juntar_artistas(artistas)

    if faixa and artista:
        return artista, limpar(faixa)

    partes = _SEPARADOR.split(titulo, maxsplit=1)
    if len(partes) == 2 and partes[0].strip() and partes[1].strip():
        return partes[0].strip(), limpar(partes[1])

    canal = _limpar_canal(info.get("artist") or info.get("channel") or info.get("uploader") or "")
    return canal, limpar(faixa or titulo or "Sem nome")


def nome_do_arquivo(artista: str, nome: str) -> str:
    """Nome do MP3, sem extensão: "Artista - Nome", seguro para o Finder."""
    base = f"{artista} - {nome}" if artista else nome
    return sanitize_filename(base, restricted=False).strip() or "musica"
