"""Peças comuns dos testes: um CrazyLife de mentira, com um preparar.py rápido que imita o de verdade."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
JOGO_DE_VERDADE = Path.home() / "Documents" / "CrazyLife"

# Imita o preparar.py: prepara o que estiver em entrada/, MP3/ e na raiz, cria musicas/<slug>/
# e acrescenta a música no lista.json. FALHAR=<trecho> faz a música com esse trecho no nome falhar.
# NOVA_NO_MEIO=<nome> cria um MP3 novo durante a primeira rodada (como um download no meio do preparo).
PREPARAR_FALSO = textwrap.dedent('''
    import json, os, re, sys, time, unicodedata
    from pathlib import Path
    AQUI = Path(__file__).resolve().parent
    EXT = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".aif", ".aiff"}
    def slug(s):
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower() or "musica"
    feitos = {p.name for p in (AQUI / "musicas").iterdir() if p.is_dir()}
    if len(sys.argv) > 1:
        arqs = [Path(a) for a in sys.argv[1:]]
    else:
        arqs = [p for d in (AQUI / "entrada", AQUI / "MP3", AQUI) if d.is_dir() for p in sorted(d.iterdir())
                if p.is_file() and p.suffix.lower() in EXT and slug(p.stem) not in feitos]
    nova = os.environ.get("NOVA_NO_MEIO")
    marca = AQUI / ".nova-criada"
    if nova and not marca.exists():
        marca.touch()
        (AQUI / "MP3" / nova).write_bytes(b"x")
    falhar = os.environ.get("FALHAR")
    lista_arq = AQUI / "musicas" / "lista.json"
    for a in arqs:
        print(f"\\u266a {a.stem}")
        if falhar and falhar in a.stem:
            print("Traceback: falhou de mentira")
            sys.exit(1)
        pasta = AQUI / "musicas" / slug(a.stem)
        pasta.mkdir()
        (pasta / "notas.json").write_text("{}")
        lista = json.loads(lista_arq.read_text()) if lista_arq.exists() else []
        lista.append({"pasta": pasta.name, "titulo": a.stem, "duracao": 1.0, "bpm": 120.0})
        lista_arq.write_text(json.dumps(lista))
        time.sleep(0.05)
    print("Tudo pronto.")
''')

# Imita o ferramentas/nomes.py: leva o nomes.json para o lista.json.
NOMES_FALSO = textwrap.dedent('''
    import json
    from pathlib import Path
    MUSICAS = Path(__file__).resolve().parent.parent / "musicas"
    def atualizar():
        lista = json.loads((MUSICAS / "lista.json").read_text())
        nomes = json.loads((MUSICAS / "nomes.json").read_text()) if (MUSICAS / "nomes.json").exists() else {}
        for m in lista:
            if m["pasta"] in nomes:
                m["artista"], m["nome"] = nomes[m["pasta"]]
        (MUSICAS / "lista.json").write_text(json.dumps(lista, ensure_ascii=False))
        return lista
''')


@pytest.fixture
def jogo_falso(tmp_path: Path) -> Path:
    g = tmp_path / "CrazyLife"
    for d in ("musicas", "MP3", "entrada", "ferramentas", ".venv/bin"):
        (g / d).mkdir(parents=True)
    (g / "preparar.py").write_text(PREPARAR_FALSO)
    (g / "ferramentas" / "nomes.py").write_text(NOMES_FALSO)
    (g / "musicas" / "lista.json").write_text("[]")
    (g / ".venv" / "bin" / "python").symlink_to(sys.executable)
    return g


@pytest.fixture(scope="session", autouse=True)
def nao_mexe_nos_dados_de_verdade():
    """Nenhum teste pode mudar o registro ou o log de verdade do DOWNloader."""
    arqs = [RAIZ / "baixados.json", RAIZ / "preparo.log"]
    antes = {a: a.read_bytes() if a.exists() else None for a in arqs}
    nomes_antes = {p.name for p in RAIZ.iterdir()}
    yield
    for a, conteudo in antes.items():
        assert (a.read_bytes() if a.exists() else None) == conteudo, f"um teste mudou {a.name}"
    sobras = {p.name for p in RAIZ.iterdir()} - nomes_antes - {".pytest_cache", "__pycache__"}
    assert not sobras, f"testes deixaram arquivos na pasta do DOWNloader: {sobras}"


@pytest.fixture(autouse=True)
def dados(tmp_path: Path, monkeypatch) -> Path:
    """Pasta de dados do DOWNloader isolada (log, trava, registro), em todo teste."""
    d = tmp_path / "dados"
    d.mkdir()
    monkeypatch.setenv("DOWNLOADER_DADOS", str(d))
    import baixar_mp3
    import fila
    import jogo
    monkeypatch.setattr(jogo, "DADOS", d)
    monkeypatch.setattr(fila, "LOG", d / "preparo.log")
    monkeypatch.setattr(fila, "TRAVA", d / ".fila.trava")
    monkeypatch.setattr(fila, "PEDIDO", d / ".fila.pedido")
    monkeypatch.setattr(fila, "FALHAS", d / "falhas.json")
    monkeypatch.setattr(baixar_mp3, "REGISTRO", d / "baixados.json")
    return d


def gerar_audio(destino: Path, segundos: float = 2.0, tags: dict | None = None) -> Path:
    """Arquivo de áudio de teste (um lá de 440 Hz) feito com o ffmpeg."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={segundos}", "-ac", "2"]
    for k, v in (tags or {}).items():
        cmd += ["-metadata", f"{k}={v}"]
    subprocess.run(cmd + [str(destino)], check=True)
    return destino


def ffprobe(arq: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(arq)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


tem_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do ffmpeg")
precisa_rede = pytest.mark.skipif(os.environ.get("TESTE_REDE") != "1",
                                  reason="baixa do YouTube; rode com TESTE_REDE=1")
