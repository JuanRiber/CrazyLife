"""O que o DOWNloader sabe do jogo: slug igual ao do preparar.py, músicas pendentes, nomes.json."""
import ast
import json

import pytest

import jogo as J
from conftest import JOGO_DE_VERDADE, gerar_audio, tem_ffmpeg

AMOSTRAS = ["Do It Again", "Jack the Stripper ⧸ Fairies Wear Boots (2012 Remaster)",
            "Promises, Promises (Tony Mansfield 12＂ Mix)", "Jorge & Mateus - Coisas De Quem Ama [Áudio Oficial]",
            "Reelin' In The Years", "Ação — Coração 🎸", "!!!", ""]


def _slug_do_preparar():
    fonte = (JOGO_DE_VERDADE / "preparar.py").read_text(encoding="utf-8")
    arvore = ast.parse(fonte)
    func = next(n for n in arvore.body if isinstance(n, ast.FunctionDef) and n.name == "slug")
    escopo = {}
    exec("import re, unicodedata\n" + ast.unparse(func), escopo)
    return escopo["slug"]


@pytest.mark.skipif(not (JOGO_DE_VERDADE / "preparar.py").exists(), reason="CrazyLife não está neste Mac")
@pytest.mark.parametrize("texto", AMOSTRAS)
def test_slug_igual_ao_do_preparar(texto):
    assert J.slug(texto) == _slug_do_preparar()(texto)


@pytest.mark.skipif(not (JOGO_DE_VERDADE / "preparar.py").exists(), reason="CrazyLife não está neste Mac")
def test_extensoes_iguais_as_do_preparar():
    fonte = (JOGO_DE_VERDADE / "preparar.py").read_text(encoding="utf-8")
    linha = next(l for l in fonte.splitlines() if l.startswith("EXT ="))
    assert ast.literal_eval(linha.split("=", 1)[1].strip()) == J.EXT


def test_raiz_pela_variavel(jogo_falso, monkeypatch, tmp_path):
    monkeypatch.setenv("CRAZYLIFE_DIR", str(jogo_falso))
    assert J.raiz() == jogo_falso
    monkeypatch.setenv("CRAZYLIFE_DIR", str(tmp_path / "nao-existe"))
    assert J.raiz() is None
    assert J.pasta_destino(None) == J.PASTA_SOZINHO
    assert J.pasta_destino(jogo_falso) == jogo_falso / "MP3"


@pytest.mark.parametrize("url,vid", [
    ("https://youtu.be/Kd8PBMnuJ-E?si=BQWdWnnAJUNLA1pE", "Kd8PBMnuJ-E"),
    ("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=PL1", "jNQXAC9IVRw"),
    ("https://music.youtube.com/watch?v=9YxK-swFREo", "9YxK-swFREo"),
    ("https://www.youtube.com/shorts/abcdefghijk", "abcdefghijk"),
    ("https://soundcloud.com/banda/musica", None),
])
def test_id_do_video(url, vid):
    assert J.id_do_video(url) == vid


def test_pendentes_seguem_a_regra_do_preparar(jogo_falso):
    (jogo_falso / "MP3" / "Nova.mp3").write_bytes(b"x")
    (jogo_falso / "entrada" / "Outra.flac").write_bytes(b"x")
    (jogo_falso / "MP3" / "Feita.mp3").write_bytes(b"x")
    (jogo_falso / "MP3" / "capa.jpg").write_bytes(b"x")
    (jogo_falso / "musicas" / "feita").mkdir()
    assert [p.name for p in J.pendentes(jogo_falso)] == ["Outra.flac", "Nova.mp3"]
    assert J.pastas_feitas(jogo_falso) == {"feita"}


def test_no_jogo_le_a_lista(jogo_falso):
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "a"}, {"pasta": "b"}]))
    assert J.no_jogo(jogo_falso) == {"a", "b"}
    (jogo_falso / "musicas" / "lista.json").write_text("quebrado")
    assert J.no_jogo(jogo_falso) == set()


def test_gravar_nome_nao_apaga_nome_feito_a_mao(jogo_falso):
    arq = jogo_falso / "musicas" / "nomes.json"
    arq.write_text('{\n "easy-lover": ["Philip Bailey e Phil Collins", "Easy Lover"]\n}\n')
    assert not J.gravar_nome(jogo_falso, "easy-lover", "Philip Bailey", "Easy Lover", substituir=False)
    assert J.gravar_nome(jogo_falso, "nova", "Banda", 'Canção "12" Mix', substituir=False)
    texto = arq.read_text(encoding="utf-8")
    assert texto == ('{\n "easy-lover": ["Philip Bailey e Phil Collins", "Easy Lover"],\n'
                     ' "nova": ["Banda", "Canção \\"12\\" Mix"]\n}\n')
    assert json.loads(texto)["nova"] == ["Banda", 'Canção "12" Mix']
    # corrigir de propósito (pela tela) substitui
    assert J.gravar_nome(jogo_falso, "easy-lover", "Philip Bailey", "Easy Lover", substituir=True)
    assert J.nome_salvo(jogo_falso, "easy-lover") == ["Philip Bailey", "Easy Lover"]


def test_gravar_nome_cria_o_arquivo(jogo_falso):
    assert J.gravar_nome(jogo_falso, "x", "A", "B", substituir=False)
    assert json.loads((jogo_falso / "musicas" / "nomes.json").read_text()) == {"x": ["A", "B"]}


def test_registro(tmp_path):
    reg = tmp_path / "baixados.json"
    J.gravar_registro(reg, "abc", "pasta-a")
    J.gravar_registro(reg, "def", "pasta-b")
    assert J.ler_json(reg, {}) == {"abc": "pasta-a", "def": "pasta-b"}


@tem_ffmpeg
def test_videos_conhecidos_le_a_tag_purl(jogo_falso, tmp_path):
    gerar_audio(jogo_falso / "MP3" / "Banda - Velha.mp3", 0.5,
                {"purl": "https://www.youtube.com/watch?v=AAAAAAAAAAA"})
    reg = tmp_path / "baixados.json"
    J.gravar_registro(reg, "BBBBBBBBBBB", "outra")
    assert J.videos_conhecidos(jogo_falso, reg) == {"AAAAAAAAAAA": {"banda-velha"}, "BBBBBBBBBBB": {"outra"}}


@tem_ffmpeg
def test_videos_conhecidos_guarda_as_duas_fontes_quando_discordam(jogo_falso, tmp_path):
    # O bug de 13/12: o registro dizia outra pasta e apagava a da tag, e a música que já
    # estava no jogo era baixada de novo. Agora as duas pastas contam.
    gerar_audio(jogo_falso / "MP3" / "Do It Again.mp3", 0.5,
                {"purl": "https://www.youtube.com/watch?v=yCgHTmv4YU8"})
    reg = tmp_path / "baixados.json"
    J.gravar_registro(reg, "yCgHTmv4YU8", "steely-dan-do-it-again")
    assert J.videos_conhecidos(jogo_falso, reg)["yCgHTmv4YU8"] == {"do-it-again", "steely-dan-do-it-again"}
    assert J.videos_conhecidos(None, reg) == {"yCgHTmv4YU8": {"steely-dan-do-it-again"}}


def test_atualizar_lista_usa_o_nomes_do_jogo(jogo_falso):
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "x", "titulo": "x"}]))
    J.gravar_nome(jogo_falso, "x", "Banda", "Nome", substituir=False)
    assert J.atualizar_lista(jogo_falso)
    assert json.loads((jogo_falso / "musicas" / "lista.json").read_text())[0]["nome"] == "Nome"


@pytest.mark.skipif(not (JOGO_DE_VERDADE / "ferramentas" / "nomes.py").exists(), reason="CrazyLife não está neste Mac")
def test_atualizar_lista_com_o_nomes_py_de_verdade(jogo_falso):
    (jogo_falso / "ferramentas" / "nomes.py").write_text(
        (JOGO_DE_VERDADE / "ferramentas" / "nomes.py").read_text(encoding="utf-8"))
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "x", "titulo": "x"}]))
    J.gravar_nome(jogo_falso, "x", "Banda", "Nome", substituir=False)
    J.atualizar_lista(jogo_falso)
    item = json.loads((jogo_falso / "musicas" / "lista.json").read_text(encoding="utf-8"))[0]
    assert (item["artista"], item["nome"]) == ("Banda", "Nome")


def test_gravar_mantem_a_permissao_do_arquivo(jogo_falso):
    arq = jogo_falso / "musicas" / "nomes.json"
    arq.write_text("{}")
    arq.chmod(0o644)
    J.gravar_nome(jogo_falso, "x", "A", "B", substituir=False)
    assert arq.stat().st_mode & 0o777 == 0o644
    novo = jogo_falso / "novo.json"
    J.gravar_registro(novo, "abc", "x")
    assert novo.stat().st_mode & 0o777 == 0o644


def test_travas_ficam_fora_do_jogo(jogo_falso, dados):
    J.gravar_nome(jogo_falso, "x", "A", "B", substituir=False)
    assert not [p for p in (jogo_falso / "musicas").iterdir() if p.name.startswith(".")]
    assert list(dados.glob(".*.trava"))


def test_nomes_com_erro_de_formato_nao_e_apagado(jogo_falso):
    # Uma vírgula sobrando ao editar à mão não pode fazer o arquivo ser regravado vazio.
    arq = jogo_falso / "musicas" / "nomes.json"
    quebrado = '{\n "a": ["Banda", "Nome"],\n}\n'
    arq.write_text(quebrado)
    with pytest.raises(J.ArquivoComErro):
        J.gravar_nome(jogo_falso, "b", "X", "Y", substituir=False)
    assert arq.read_text() == quebrado
    reg = jogo_falso / "reg.json"
    reg.write_text("[1, 2]")
    with pytest.raises(J.ArquivoComErro):
        J.gravar_registro(reg, "v", "p")
    assert reg.read_text() == "[1, 2]"


def test_nomes_com_bom_funciona(jogo_falso):
    arq = jogo_falso / "musicas" / "nomes.json"
    arq.write_bytes('\ufeff{"a": ["Banda", "Nome"]}'.encode("utf-8"))
    assert J.gravar_nome(jogo_falso, "b", "X", "Y", substituir=False)
    assert json.loads(arq.read_text(encoding="utf-8")) == {"a": ["Banda", "Nome"], "b": ["X", "Y"]}
