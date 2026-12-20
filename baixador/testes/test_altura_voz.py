"""Altura da voz para cantar no microfone (ferramentas/altura_voz.py): como os quadros viram barras."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ferramentas"))
import altura_voz as A  # noqa: E402

P = 0.032


def quadros(notas):
    return [i * P for i in range(len(notas))], notas


def test_nota_segurada_vira_uma_barra():
    t, m = quadros([60.0] * 10)
    assert A.barras(t, m) == [[0.0, 0.32, 60.0]]


def test_salto_de_nota_abre_outra_barra():
    t, m = quadros([60.0] * 8 + [64.0] * 8)
    b = A.barras(t, m)
    assert [x[2] for x in b] == [60.0, 64.0]
    assert b[0][1] <= b[1][0] + 0.04


def test_pequena_oscilacao_fica_na_mesma_barra():
    t, m = quadros([60.0, 60.3, 59.8, 60.2, 60.1, 59.9, 60.4, 60.0])
    assert len(A.barras(t, m)) == 1


def test_trecho_sem_voz_nao_vira_barra():
    t, m = quadros([None] * 10 + [62.0] * 8 + [None] * 10)
    b = A.barras(t, m)
    assert len(b) == 1 and b[0][2] == 62.0 and 0.3 <= b[0][0] <= 0.34


def test_buraco_curto_nao_corta_a_barra():
    t, m = quadros([60.0] * 6 + [None] * 2 + [60.0] * 6)
    assert len(A.barras(t, m)) == 1


def test_silencio_longo_corta_a_barra():
    t, m = quadros([60.0] * 6 + [None] * 10 + [60.0] * 6)
    assert len(A.barras(t, m)) == 2


def test_barra_curta_demais_some():
    t, m = quadros([60.0] * 2 + [None] * 10 + [65.0] * 8)
    assert [x[2] for x in A.barras(t, m)] == [65.0]
