"""Tudo o que o DOWNloader sabe sobre o CrazyLife (Quarteto Elétrico).

O jogo é encontrado nesta ordem:
1. a variável de ambiente CRAZYLIFE_DIR;
2. a pasta acima desta, se for o jogo (quando o DOWNloader fica em CrazyLife/baixador/);
3. ~/Documents/CrazyLife.

Sem jogo, o DOWNloader funciona sozinho: salva em ~/Downloads/MP3 e não prepara nada.

As regras abaixo copiam as do preparar.py do jogo (slug, extensões e onde ele procura
músicas novas). Os testes conferem que o slug continua igual ao dele.
"""
from __future__ import annotations

import fcntl
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

AQUI = Path(__file__).resolve().parent
# Onde ficam o log do preparo, a trava da fila e o registro de vídeos baixados.
DADOS = Path(os.environ.get("DOWNLOADER_DADOS") or AQUI).expanduser()
PASTA_SOZINHO = Path.home() / "Downloads" / "MP3"
EXT = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".aif", ".aiff"}  # igual ao preparar.py
_ID_YOUTUBE = re.compile(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([A-Za-z0-9_-]{11})")


def _e_jogo(p: Path) -> bool:
    return (p / "preparar.py").is_file() and (p / "musicas").is_dir()


def raiz() -> Optional[Path]:
    """Pasta do jogo, ou None se não houver jogo neste Mac."""
    env = os.environ.get("CRAZYLIFE_DIR")
    if env:
        p = Path(env).expanduser()
        return p if _e_jogo(p) else None
    for p in (AQUI.parent, Path.home() / "Documents" / "CrazyLife"):
        if _e_jogo(p):
            return p
    return None


def pasta_destino(jogo: Optional[Path]) -> Path:
    return jogo / "MP3" if jogo else PASTA_SOZINHO


def slug(s: str) -> str:
    """Nome da pasta da música em musicas/ (cópia exata do slug() do preparar.py)."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or "musica"


def id_do_video(url: str) -> Optional[str]:
    m = _ID_YOUTUBE.search(url or "")
    return m.group(1) if m else None


# ---------------------------------------------------------------- estado das músicas

def pastas_feitas(jogo: Path) -> set[str]:
    """Pastas em musicas/: o preparar.py considera estas músicas já preparadas."""
    m = jogo / "musicas"
    return {p.name for p in m.iterdir() if p.is_dir()} if m.is_dir() else set()


def no_jogo(jogo: Path) -> set[str]:
    """Pastas que aparecem na lista do jogo (musicas/lista.json)."""
    arq = jogo / "musicas" / "lista.json"
    try:
        return {m["pasta"] for m in json.loads(arq.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def arquivos_de_musica(jogo: Path) -> list[Path]:
    """Os arquivos que o preparar.py olha: entrada/, MP3/ e a própria pasta do jogo."""
    saida = []
    for d in (jogo / "entrada", jogo / "MP3", jogo):
        if d.is_dir():
            saida += [p for p in sorted(d.iterdir()) if p.is_file() and p.suffix.lower() in EXT]
    return saida


def pendentes(jogo: Path) -> list[Path]:
    """Arquivos que o próximo preparar.py vai preparar (mesma regra dele)."""
    feitas = pastas_feitas(jogo)
    return [p for p in arquivos_de_musica(jogo) if slug(p.stem) not in feitas]


# ---------------------------------------------------------------- vídeos já baixados

_cache_tags: dict[Path, tuple[float, Optional[str]]] = {}


def _id_nas_tags(arq: Path) -> Optional[str]:
    """O yt-dlp grava o link do vídeo na tag purl do MP3."""
    try:
        mtime = arq.stat().st_mtime
    except OSError:
        return None
    guardado = _cache_tags.get(arq)
    if guardado and guardado[0] == mtime:
        return guardado[1]
    vid = None
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format_tags=purl,comment",
             "-of", "json", str(arq)],
            capture_output=True, text=True, timeout=10)
        tags = (json.loads(r.stdout or "{}").get("format") or {}).get("tags") or {}
        vid = id_do_video(tags.get("purl") or tags.get("comment") or "")
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    _cache_tags[arq] = (mtime, vid)
    return vid


def videos_conhecidos(jogo: Optional[Path], registro: Path) -> dict[str, set[str]]:
    """{id do vídeo: pastas de música} juntando as tags dos arquivos e o registro do DOWNloader.
    Guarda todas as pastas que cada fonte conhece: se uma fonte estiver desatualizada, a outra ainda vale."""
    ids: dict[str, set[str]] = {}
    for p in arquivos_de_musica(jogo) if jogo else []:
        vid = _id_nas_tags(p)
        if vid:
            ids.setdefault(vid, set()).add(slug(p.stem))
    registrados = ler_json(registro, {})
    if isinstance(registrados, dict):
        for vid, pasta in registrados.items():
            ids.setdefault(vid, set()).add(pasta)
    return ids


# ---------------------------------------------------------------- arquivos JSON

def ler_json(arq: Path, padrao):
    """Para ler e mostrar: arquivo ausente ou quebrado vira o padrão."""
    try:
        return json.loads(arq.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


class ArquivoComErro(Exception):
    pass


def _ler_para_regravar(arq: Path) -> dict:
    """Para ler e depois regravar: só o arquivo ausente vira {}. Um arquivo com erro de formato
    para tudo, para não ser regravado vazio (apagaria os nomes conferidos à mão)."""
    try:
        texto = arq.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return {}
    try:
        dados = json.loads(texto)
    except ValueError as e:
        raise ArquivoComErro(f"{arq} está com erro de formato ({e}). Corrija à mão; nada foi gravado.") from None
    if not isinstance(dados, dict):
        raise ArquivoComErro(f"{arq} não está no formato esperado. Nada foi gravado.")
    return dados


def _gravar_atomico(arq: Path, texto: str) -> None:
    """Grava num arquivo temporário e troca de uma vez: quem lê nunca vê o arquivo pela metade.
    Mantém a permissão que o arquivo já tinha (o temporário nasce só para o dono)."""
    try:
        modo = arq.stat().st_mode & 0o777
    except FileNotFoundError:
        modo = 0o644
    fd, tmp = tempfile.mkstemp(dir=arq.parent, prefix=f".{arq.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.chmod(tmp, modo)
        os.replace(tmp, arq)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


@contextmanager
def trava(arq: Path) -> Iterator[None]:
    """Trava entre processos (a tela e a linha de comando podem gravar ao mesmo tempo)."""
    # A trava fica na pasta de dados do DOWNloader, para não deixar arquivos na pasta do jogo.
    DADOS.mkdir(parents=True, exist_ok=True)
    caminho = DADOS / f".{arq.parent.name}-{arq.name}.trava"
    with open(caminho, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def gravar_registro(registro: Path, vid: str, pasta: str) -> None:
    with trava(registro):
        dados = _ler_para_regravar(registro)
        dados[vid] = pasta
        _gravar_atomico(registro, json.dumps(dados, ensure_ascii=False, indent=1) + "\n")


# ---------------------------------------------------------------- nomes.json do jogo

def _texto_nomes(nomes: dict) -> str:
    # Mesmo formato do arquivo escrito à mão: uma música por linha.
    linhas = [f" {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}"
              for k, v in nomes.items()]
    return "{\n" + ",\n".join(linhas) + "\n}\n"


def gravar_nome(jogo: Path, pasta: str, artista: str, nome: str, *, substituir: bool) -> bool:
    """Põe a música em musicas/nomes.json. Sem substituir=True, não mexe em nome que já existe
    (os nomes de lá são conferidos à mão). Devolve True se gravou."""
    arq = jogo / "musicas" / "nomes.json"
    with trava(arq):
        nomes = _ler_para_regravar(arq)
        novo = [artista, nome]
        if pasta in nomes and (not substituir or nomes[pasta] == novo):
            return False
        nomes[pasta] = novo
        _gravar_atomico(arq, _texto_nomes(nomes))
        return True


def nome_salvo(jogo: Path, pasta: str) -> Optional[list[str]]:
    return ler_json(jogo / "musicas" / "nomes.json", {}).get(pasta)


def atualizar_lista(jogo: Path) -> bool:
    """Roda o ferramentas/nomes.py do jogo, que leva o nomes.json para o lista.json.
    Só deve rodar com o preparo parado: os dois gravam o lista.json."""
    arq = jogo / "ferramentas" / "nomes.py"
    if not arq.is_file():
        return False
    spec = importlib.util.spec_from_file_location("crazylife_nomes", arq)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with trava(jogo / "musicas" / "lista.json"):
        mod.atualizar()
    return True
