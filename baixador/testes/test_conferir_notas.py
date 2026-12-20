"""A conferência do notas.json avisa quando uma ferramenta perde campos (ferramentas/conferir_notas.py)."""
from __future__ import annotations

import copy
import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = RAIZ.parent / "ferramentas" / "conferir_notas.py"
os.environ["QE_CONFERINDO"] = "1"          # nos testes, importar não liga a conferência do fim
_spec = importlib.util.spec_from_file_location("conferir_notas", ARQ)
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)


def _musica() -> dict:
    # [tempo, pista, nível, força, 2ª pista, cauda, efeitos, pista em 4, pista em 3, 3ª pista]
    gtr = [[i * 0.5, i % 5, i % 3, 0.7, (i + 1) % 5 if i % 4 == 0 else -1, 0.6 if i % 6 == 0 else 0.0,
            16 if i % 5 == 0 else 0, i % 4, i % 3, (i + 2) % 5 if i % 8 == 0 else -1] for i in range(200)]
    bat = [[i * 0.25, i % 5, i % 3, 0.8, -1, 0.0] for i in range(300)]
    return {"titulo": "Teste", "estilo": "classico", "tablatura": {"guitarra": "x"}, "batidas": [0.5, 1.0],
            "notas": [gtr, [], [], bat]}


def test_arquivo_igual_nao_diz_nada():
    J = _musica()
    assert C.comparar(J, copy.deepcopy(J)) == ([], [])


def test_pega_a_perda_de_18_12():
    """Regravar a guitarra sem o 9º e o 10º campo, como a limpeza de ecos fez."""
    J = _musica()
    D = copy.deepcopy(J)
    D["notas"][0] = [n[:8] for n in D["notas"][0]]
    info, atencao = C.comparar(J, D)
    assert len(atencao) == 2
    assert "9º campo" in atencao[0] and "10º campo" in atencao[1]
    assert all(a.startswith("guitarra") for a in atencao)


def test_campo_de_cima_que_some_pede_atencao():
    J = _musica()
    D = copy.deepcopy(J)
    del D["estilo"]
    D["novo"] = 1
    info, atencao = C.comparar(J, D)
    assert atencao == ['o campo "estilo" sumiu do arquivo']
    assert 'campo novo no arquivo: "novo"' in info


def test_mudanca_normal_e_so_informacao():
    """Trocar pistas e tirar poucas notas é o trabalho da ferramenta: informa, sem alarme."""
    J = _musica()
    D = copy.deepcopy(J)
    D["notas"][0] = [n for i, n in enumerate(D["notas"][0]) if i % 20 != 7]   # sai 1 em cada 20
    for n in D["notas"][0][:30]:
        n[1] = (n[1] + 1) % 5
    info, atencao = C.comparar(J, D)
    assert atencao == []
    assert any("200 notas → 190 (saíram 10, entraram 0)" in l for l in info)
    assert any("pista em 30" in l for l in info)
    assert not any(l.startswith("bateria") for l in info)


def test_instrumento_vazio_ou_muito_menor_pede_atencao():
    J = _musica()
    D = copy.deepcopy(J)
    D["notas"][3] = []
    D["notas"][0] = D["notas"][0][:100]
    _, atencao = C.comparar(J, D)
    assert any("bateria: ficou sem nenhuma nota" in a for a in atencao)
    assert any("guitarra: perdeu 100 das 200 notas" in a for a in atencao)


def test_relatorio_conta_os_pontos():
    J = _musica()
    D = copy.deepcopy(J)
    D["notas"][0] = [n[:6] for n in D["notas"][0]]
    saida = io.StringIO()
    assert C.relatorio({"m": (J, D)}, "t", saida) == 4      # efeitos, pista em 4, pista em 3, 3ª pista
    assert "ATENÇÃO" in saida.getvalue() and "git m restore" in saida.getvalue()
    saida = io.StringIO()
    assert C.relatorio({"m": (J, copy.deepcopy(J))}, "t", saida) == 0


FERRAMENTA = """
import json, os, sys
from pathlib import Path
musicas = Path(sys.argv[1])
os.environ["QE_CONFERINDO"] = "1"
sys.path.insert(0, {ferramentas!r})
import conferir_notas
conferir_notas.vigiar(musicas)
arq = musicas / "m" / "notas.json"
J = json.loads(arq.read_text())
if sys.argv[2] == "estraga":
    J["notas"][0] = [n[:8] for n in J["notas"][0]]
    arq.write_text(json.dumps(J))
elif sys.argv[2] == "reescreve":
    arq.write_text(json.dumps(J, indent=1))
print("ferramenta terminou")
"""


def _roda(tmp_path, modo: str) -> str:
    (tmp_path / "m").mkdir(exist_ok=True)
    (tmp_path / "m" / "notas.json").write_text(json.dumps(_musica()))
    r = subprocess.run([sys.executable, "-c", FERRAMENTA.format(ferramentas=str(ARQ.parent)), str(tmp_path), modo],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_no_fim_da_ferramenta_avisa(tmp_path):
    saida = _roda(tmp_path, "estraga")
    assert saida.index("ferramenta terminou") < saida.index("Conferência do notas.json")
    assert "ATENÇÃO  guitarra: pista em 3 pistas do Fácil (9º campo): 200 notas tinham, agora 0 têm" in saida


def test_ferramenta_que_nao_mexe_fica_quieta(tmp_path):
    assert "Conferência" not in _roda(tmp_path, "nada")


def test_so_a_forma_de_escrever_mudou(tmp_path):
    assert "o conteúdo é o mesmo" in _roda(tmp_path, "reescreve")
