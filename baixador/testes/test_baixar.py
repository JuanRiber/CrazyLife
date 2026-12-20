"""Download de ponta a ponta sem internet (um arquivo local via file://) e as partes soltas."""
import json

import pytest

import baixar_mp3 as B
from conftest import ffprobe, gerar_audio, precisa_rede, tem_ffmpeg


def test_extrair_links_de_um_texto_colado():
    texto = """https://youtu.be/Y6C_nyZLQR8?si=z_2zvRScXELWx8sx
    https://youtu.be/tWLdAdjYx7k?si=6WYC9jDr2hr09LZ-
    baixa essa também: https://youtu.be/Y6C_nyZLQR8?si=z_2zvRScXELWx8sx, valeu!
    (https://www.youtube.com/watch?v=jNQXAC9IVRw)"""
    assert B.extrair_links(texto) == [
        "https://youtu.be/Y6C_nyZLQR8?si=z_2zvRScXELWx8sx",
        "https://youtu.be/tWLdAdjYx7k?si=6WYC9jDr2hr09LZ-",
        "https://www.youtube.com/watch?v=jNQXAC9IVRw",
    ]
    assert B.extrair_links("sem link aqui") == []


@pytest.mark.parametrize("bruto,trecho", [
    ("ERROR: [youtube] abcdefghijk: Video unavailable", "indisponível"),
    ("ERROR: [youtube] abc: Private video. Sign in if you've been granted access", "privado"),
    ("ERROR: [youtube] abc: Sign in to confirm your age. This video may be inappropriate", "idade"),
    ("ERROR: [generic] Unsupported URL: https://example.com", "não é suportado"),
    ("ERROR: Unable to download webpage: <urlopen error [Errno 8] nodename nor servname provided>", "internet"),
    ("ERROR: [youtube] abc: Sign in to confirm you're not a bot", "robô"),
    ("ERROR: alguma coisa nova", "atualizar o yt-dlp"),
])
def test_traduzir_erro(bruto, trecho):
    assert trecho in B.traduzir_erro(bruto)


def test_recusa_link_e_qualidade_invalidos(tmp_path):
    with pytest.raises(B.ErroDownload, match="http"):
        B.baixar("ftp://x", destino=tmp_path, jogo=None)
    with pytest.raises(B.ErroDownload, match="http"):
        B.baixar("file:///etc/passwd", destino=tmp_path, jogo=None)  # file:// só nos testes
    with pytest.raises(B.ErroDownload, match="Qualidade"):
        B.baixar("https://youtu.be/x", destino=tmp_path, jogo=None, qualidade="999")


@tem_ffmpeg
def test_de_ponta_a_ponta_no_jogo(jogo_falso, dados, tmp_path):
    origem = gerar_audio(tmp_path / "fonte" / "Banda Teste - Canção Teste (Official Audio).wav", 3)
    eventos = []
    rs = B.baixar(origem.as_uri(), jogo=jogo_falso, progresso=lambda e: eventos.append(e["status"]),
                  _permitir_arquivo=True)

    assert [(r.situacao, r.artista, r.nome, r.pasta) for r in rs] == [
        ("baixada", "Banda Teste", "Canção Teste", "banda-teste-cancao-teste")]
    mp3 = jogo_falso / "MP3" / "Banda Teste - Canção Teste.mp3"
    assert rs[0].arquivo == mp3 and mp3.exists()
    assert {"baixando", "convertendo", "pronta"} <= set(eventos)

    info = ffprobe(mp3)
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    assert audio["codec_name"] == "mp3"
    assert int(audio["bit_rate"]) == 320_000
    assert info["format"]["tags"]["artist"] == "Banda Teste"
    assert info["format"]["tags"]["title"] == "Canção Teste"

    nomes = json.loads((jogo_falso / "musicas" / "nomes.json").read_text(encoding="utf-8"))
    assert nomes == {"banda-teste-cancao-teste": ["Banda Teste", "Canção Teste"]}

    # de novo: já baixada, esperando o preparo
    rs2 = B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)
    assert [(r.situacao, r.motivo) for r in rs2] == [("repetida", "Já foi baixada e está esperando o preparo.")]

    # depois de preparada: já está no jogo
    (jogo_falso / "musicas" / "banda-teste-cancao-teste").mkdir()
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "banda-teste-cancao-teste"}]))
    rs3 = B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)
    assert rs3[0].motivo == "Já está no jogo."


@tem_ffmpeg
def test_nao_apaga_nome_conferido_a_mao(jogo_falso, dados, tmp_path):
    (jogo_falso / "musicas" / "nomes.json").write_text('{\n "banda-x-musica-y": ["Banda X", "Música Y (à mão)"]\n}\n')
    origem = gerar_audio(tmp_path / "fonte" / "Banda X - Música Y.wav", 1)
    B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)
    nomes = json.loads((jogo_falso / "musicas" / "nomes.json").read_text(encoding="utf-8"))
    assert nomes["banda-x-musica-y"] == ["Banda X", "Música Y (à mão)"]


@tem_ffmpeg
def test_sem_jogo_salva_na_pasta_escolhida(dados, tmp_path):
    origem = gerar_audio(tmp_path / "fonte" / "Só Um Nome.wav", 1)
    destino = tmp_path / "saida"
    rs = B.baixar(origem.as_uri(), destino=destino, jogo=None, qualidade="192", _permitir_arquivo=True)
    assert rs[0].arquivo.parent == destino
    assert int(next(s for s in ffprobe(rs[0].arquivo)["streams"])["bit_rate"]) == 192_000
    rs2 = B.baixar(origem.as_uri(), destino=destino, jogo=None, _permitir_arquivo=True)
    assert rs2[0].motivo == "Já estava baixada nesta pasta."


@tem_ffmpeg
def test_arquivo_que_nao_existe_da_erro_claro(dados, tmp_path):
    with pytest.raises(B.ErroDownload):
        B.baixar((tmp_path / "nao-existe.wav").as_uri(), destino=tmp_path, jogo=None, _permitir_arquivo=True)


@tem_ffmpeg
def test_registro_e_lido_na_hora_da_chamada(dados, tmp_path, monkeypatch):
    # O registro padrão tem de seguir B.REGISTRO trocado depois da importação.
    usados = []
    original = B.J.videos_conhecidos
    monkeypatch.setattr(B.J, "videos_conhecidos", lambda jogo, reg: usados.append(reg) or original(jogo, reg))
    origem = gerar_audio(tmp_path / "fonte" / "X.wav", 0.5)
    B.baixar(origem.as_uri(), destino=tmp_path / "saida", jogo=None, _permitir_arquivo=True)
    assert usados == [dados / "baixados.json"]


@tem_ffmpeg
def test_nada_pela_metade_na_pasta_do_jogo(jogo_falso, dados, tmp_path):
    # O preparo lê a pasta MP3 a qualquer momento: ela só pode receber o MP3 pronto.
    origem = gerar_audio(tmp_path / "fonte" / "Banda - Longa.wav", 4)
    vistos = []
    B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True,
             progresso=lambda e: vistos.append((e["status"], sorted(p.name for p in (jogo_falso / "MP3").iterdir()))))
    durante = [arqs for st, arqs in vistos if st in ("baixando", "convertendo")]
    assert durante and all(arqs == [] for arqs in durante)
    assert sorted(p.name for p in (jogo_falso / "MP3").iterdir()) == ["Banda - Longa.mp3"]
    assert not list((dados / "temporarios").iterdir())


@tem_ffmpeg
def test_outra_pasta_nao_mexe_no_jogo(jogo_falso, dados, tmp_path):
    origem = gerar_audio(tmp_path / "fonte" / "Banda - Fora.wav", 1)
    (jogo_falso / "musicas" / "banda-fora").mkdir()
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "banda-fora"}]))
    rs = B.baixar(origem.as_uri(), destino=tmp_path / "mesa", jogo=jogo_falso, _permitir_arquivo=True)
    assert rs[0].situacao == "baixada"  # escolheu outra pasta: não importa que esteja no jogo
    assert not (jogo_falso / "musicas" / "nomes.json").exists()


@tem_ffmpeg
def test_nomes_com_erro_vira_aviso_e_o_mp3_fica(jogo_falso, dados, tmp_path):
    arq = jogo_falso / "musicas" / "nomes.json"
    arq.write_text('{"a": ["x", "y"],}')
    origem = gerar_audio(tmp_path / "fonte" / "Banda - Aviso.wav", 1)
    rs = B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)
    assert rs[0].situacao == "baixada" and rs[0].arquivo.exists()
    assert "erro de formato" in rs[0].aviso
    assert arq.read_text() == '{"a": ["x", "y"],}'


def test_titulo_sem_letras_latinas_ganha_nome_unico():
    pp = B._Nomear(None)
    _, info = pp.run({"title": "Кино - Группа крови", "id": "abcdefghijk"})
    assert info["dl_arquivo"].endswith("[abcdefghijk]")
    assert info["dl_pasta"] == "abcdefghijk"
    _, info = pp.run({"title": "Banda - Nome", "id": "abcdefghijk"})
    assert info["dl_arquivo"] == "Banda - Nome"


@tem_ffmpeg
def test_mesma_musica_duas_vezes_ao_mesmo_tempo(jogo_falso, dados, tmp_path):
    import threading
    origem = gerar_audio(tmp_path / "fonte" / "Banda - Dupla.wav", 3)
    saidas = []

    def baixa():
        saidas.extend(B.baixar(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True))
    ts = [threading.Thread(target=baixa) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(r.situacao for r in saidas) == ["baixada", "repetida"]
    assert B._em_andamento == set()


def test_linha_de_comando_sem_links(capsys):
    assert B.main(["isso não é link"]) == 2
    assert "Nenhum link" in capsys.readouterr().err


@precisa_rede
@tem_ffmpeg
def test_youtube_de_verdade(jogo_falso, dados):
    """Um vídeo de canal Topic: artista e nome têm de vir dos campos de música."""
    rs = B.baixar("https://youtu.be/yCgHTmv4YU8", jogo=jogo_falso)
    assert (rs[0].artista, rs[0].nome) == ("Steely Dan", "Do It Again")
    assert rs[0].arquivo.name == "Steely Dan - Do It Again.mp3"
    assert B.baixar("https://www.youtube.com/watch?v=yCgHTmv4YU8", jogo=jogo_falso)[0].situacao == "repetida"


@tem_ffmpeg
def test_ver_link_sem_baixar(jogo_falso, dados, tmp_path):
    """A lista da tela: o nome que a música vai ter e se já está no jogo, sem baixar nada."""
    origem = gerar_audio(tmp_path / "fonte" / "Banda Teste - Canção Teste (Official Audio).wav", 2)
    v = B.ver_link(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)
    assert (v["playlist"], v["artista"], v["nome"], v["pasta"], v["motivo"]) == (
        False, "Banda Teste", "Canção Teste", "banda-teste-cancao-teste", None)
    assert not list((jogo_falso / "MP3").glob("*.mp3"))  # nada baixado

    (jogo_falso / "musicas" / "banda-teste-cancao-teste").mkdir()
    (jogo_falso / "musicas" / "lista.json").write_text(json.dumps([{"pasta": "banda-teste-cancao-teste"}]))
    assert B.ver_link(origem.as_uri(), jogo=jogo_falso, _permitir_arquivo=True)["motivo"] == "Já está no jogo."


def test_ver_link_recusa_e_traduz_erro(tmp_path):
    with pytest.raises(B.ErroDownload, match="http"):
        B.ver_link("file:///etc/passwd", jogo=None)
    with pytest.raises(B.ErroDownload):
        B.ver_link((tmp_path / "nao-existe.wav").as_uri(), jogo=None, _permitir_arquivo=True)
