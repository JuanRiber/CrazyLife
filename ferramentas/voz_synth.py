"""Dá lugar próprio à voz e ao sintetizador numa música preparada antes deles existirem.

As notas de guitarra, baixo, teclado e bateria ficam como estão (inclusive as que vieram de tablatura ou de chart):
só entram as listas novas de voz e de sintetizador, as faixas voz.mp3 e sintetizador.mp3, e a lista "instrumentos".

Uso:  .venv/bin/python ferramentas/voz_synth.py <pasta-da-musica> [...]   (sem nome: todas que ainda não têm)
Separa a música de novo com o Demucs (alguns minutos por música; uma de cada vez, por causa da memória).
O notas.json anterior fica em notas.antes-voz-synth.json.

Música sem piano, em que a voz tocava no lugar do teclado (fontes.teclado "vocals"): as notas desse lugar passam para
a voz (sem as que eram de outros instrumentos, nos trechos sem canto), e o teclado fica desativado. O mesmo com o
sintetizador quando ele tocava no lugar do teclado (fontes.teclado "other"). Depois disso, as ferramentas que tratam
a voz no lugar do teclado (aplicar_tab_banda.py, pistas_som.py) não mexem mais na voz dessa música.
Sintetizador só entra se a faixa "other" do Demucs não estiver tocando no lugar da guitarra.
"""
import conferir_notas  # noqa: F401 — confere o notas.json quando a ferramenta termina (veja conferir_notas.py)
import json
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "ferramentas"))
import librosa
import preparar as P


def transcrever(caminho, batidas, voz):
    """Notas de voz ou de sintetizador, do mesmo jeito que o preparar.py faz."""
    fx = P.Faixa(librosa.load(str(caminho), sr=P.SR, mono=True)[0])
    ns = P.notas_teclado(caminho, fx)
    if voz:
        P.duracoes(ns, P.basic_pitch(caminho, False)[1])
    ns = P.limpar(ns)
    if voz:
        P.sustentar(ns)
    P.niveis(ns, batidas)
    return [[round(n["t"], 3), n["l"], n["n"], round(n["s"], 3), n["l2"], n.get("d", 0.0) if voz else 0.0] for n in ns]


def fazer(pasta):
    arq = pasta / "notas.json"
    J = json.loads(arq.read_text(encoding="utf-8"))
    if J.get("instrumentos"):
        print(f"{pasta.name}: já tem voz e sintetizador nos seus lugares.")
        return False
    fontes = J.get("fontes") or {}
    g, t = fontes.get("guitarra", "guitar"), fontes.get("teclado", "piano")
    mover = {"vocals": "voz", "other": "synth"}.get(t)   # o lugar do teclado tocava a voz (ou o sintetizador): passa para o lugar dele
    print(f"\n♪ {J.get('titulo', pasta.name)}")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # A música inteira de novo, somando as faixas que já existem (o arquivo original pode não estar mais aqui).
        ent = [pasta / f for f in J["faixas"] if (pasta / f).exists()]
        mix = td / f"{pasta.name}.wav"
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        for e in ent:
            cmd += ["-i", str(e)]
        cmd += ["-filter_complex", f"amix=inputs={len(ent)}:normalize=0", "-ar", "44100", str(mix)]
        subprocess.run(cmd, check=True)
        sep = P.separar(mix, td)
        E = {k: P.Faixa(librosa.load(str(sep / f"{k}.wav"), sr=P.SR, mono=True)[0]).energia for k in ("guitar", "piano", "other", "vocals")}
        top = max(E["guitar"], E["piano"], E["other"]) or 1e-9
        novos = []
        if mover == "voz" or E["vocals"] >= P.PRESENCA * top:
            novos.append("voz")
        if mover == "synth" or (g != "other" and E["other"] >= P.PRESENCA * top):
            novos.append("synth")
        base = ["gtr", "bass", "drums"] + (["keys"] if t == "piano" else [])
        if not novos:
            print("  Quase não tem voz nem sintetizador; nada a acrescentar.")
        # Faixas do Demucs que já tocam em algum lugar; o que sobrar continua no resto.mp3.
        usados = {"bass", "drums", "other" if g == "other" else "guitar"} | ({"piano"} if t == "piano" or mover else set())
        usados |= {"vocals" if k == "voz" else "other" for k in novos}
        sobra = [k for k in ("vocals", "other", "guitar", "piano") if k not in usados]
        notas = {}
        for k in novos:
            stem = "vocals" if k == "voz" else "other"
            if k == mover:
                # As notas que já estavam no lugar do teclado (com o que a tablatura ou as ferramentas fizeram nelas).
                # Na voz, o preparo antigo completava os trechos sem canto com outros instrumentos: essas saem.
                notas[k] = J["notas"][2]
                if k == "voz":
                    fx = P.Faixa(librosa.load(str(sep / "vocals.wav"), sr=P.SR, mono=True)[0])
                    notas[k] = [n for n in notas[k] if fx.viva(n[0])]
                print(f"  {'Voz' if k == 'voz' else 'Sintetizador'}: {len(notas[k])} notas vindas do lugar do teclado ({len(J['notas'][2]) - len(notas[k])} de outros instrumentos saíram).")
                continue
            print(f"  Transcrevendo {'a voz' if k == 'voz' else 'o sintetizador'} (Basic Pitch)…")
            notas[k] = transcrever(sep / f"{stem}.wav", J["batidas"], k == "voz")
        if not (pasta / "notas.antes-voz-synth.json").exists():
            shutil.copy(arq, pasta / "notas.antes-voz-synth.json")
        print("  Gravando…")
        faixas = [f for f in J["faixas"] if f != "resto.mp3"]
        if sobra:
            P.mp3([sep / f"{k}.wav" for k in sobra], pasta / "resto.mp3")
            faixas.append("resto.mp3")
        elif (pasta / "resto.mp3").exists():
            (pasta / "resto.mp3").unlink()
        for k in novos:
            P.mp3([sep / f"{'vocals' if k == 'voz' else 'other'}.wav"], pasta / P.FAIXA[k])
            faixas.append(P.FAIXA[k])
        if mover:
            P.mp3([sep / "piano.wav"], pasta / "teclado.mp3")   # o lugar do teclado volta a ser só o piano (quase nada, aqui)
    J["faixas"] = faixas
    J["notas"] = (J["notas"] + [[], []])[:4] + [notas.get("voz", []), notas.get("synth", [])]
    if mover:
        J["notas"][2] = []
        J.setdefault("fontes", {})["teclado"] = "nenhum"
    J["instrumentos"] = [k for k in P.INSTRUMENTOS if k in base or k in novos]
    arq.write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  Pronto: {', '.join(J['instrumentos'])}" + "".join(f"; {k} {len(notas[k])} notas" for k in novos))
    return True


if __name__ == "__main__":
    pastas = [P.MUSICAS / a for a in sys.argv[1:]] or sorted(p for p in P.MUSICAS.iterdir() if (p / "notas.json").exists())
    mudou = False
    for pasta in pastas:
        mudou = fazer(pasta) or mudou
    if mudou:
        import nomes
        nomes.atualizar()   # leva os instrumentos de cada música para o lista.json
        print("\nLista do jogo atualizada.")
