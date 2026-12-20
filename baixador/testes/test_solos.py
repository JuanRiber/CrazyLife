"""Solos pela tablatura (ferramentas/solos.py): de quem é cada marca e onde o solo começa e acaba."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QE_CONFERINDO", "1")      # o teste não precisa da conferência do notas.json
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ferramentas"))
import solos as S  # noqa: E402


def test_de_quem_e_o_solo():
    assert S.instrumento("Guitar Solo") == 0
    assert S.instrumento("Solo") == 0
    assert S.instrumento("Sitar Solo") == 0
    assert S.instrumento("Bass Solo") == 1
    assert S.instrumento("Organ Solo") == 2
    assert S.instrumento("Drum Solo") == 3


def test_marca_que_nao_e_solo():
    assert S.instrumento("Pre-Solo") is None
    assert S.instrumento("Chorus") is None
    assert S.instrumento("Sax Solo") is None


def test_solo_vai_ate_a_marca_seguinte():
    m = {0: "Intro", 10: "Guitar Solo", 18: "Chorus"}
    assert S.trechos(m, 30) == [(10, 18, 0, "Guitar Solo")]


def test_ultimo_solo_vai_ate_o_fim():
    assert S.trechos({5: "Bass Solo"}, 20) == [(5, 20, 1, "Bass Solo")]


def test_solos_colados_do_mesmo_instrumento_viram_um():
    m = {10: "Guitar Solo 1", 14: "Guitar Solo 2", 20: "Verse"}
    assert S.trechos(m, 30) == [(10, 20, 0, "Guitar Solo 1")]


def test_solos_colados_de_instrumentos_diferentes_ficam_separados():
    m = {10: "Sitar Solo", 14: "Organ Solo", 20: "Verse"}
    assert [t[:3] for t in S.trechos(m, 30)] == [(10, 14, 0), (14, 20, 2)]


def test_marcas_pega_a_primeira_de_cada_compasso():
    tab = {"tracks": [{"measures": [{}, {"marker": "Solo"}]}, {"measures": [{"marker": "Intro"}, {"marker": "Outro nome"}]}]}
    assert S.marcas(tab) == {1: "Solo", 0: "Intro"}
