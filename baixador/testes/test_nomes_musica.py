"""Nomes limpos. Os casos vêm das músicas que já estão no jogo, com o nome que foi conferido à mão."""
import pytest

from nomes_musica import artista_e_nome, limpar, nome_do_arquivo

CASOS = [
    # vídeos com título "Artista - Nome"
    ({"title": "Led Zeppelin - How Many More Times (Official Audio)", "channel": "Led Zeppelin"},
     ("Led Zeppelin", "How Many More Times")),
    ({"title": "Jorge & Mateus - Coisas De Quem Ama (Os Anjos Cantam) [Áudio Oficial]", "channel": "Jorge e Mateus"},
     ("Jorge & Mateus", "Coisas De Quem Ama (Os Anjos Cantam)")),
    ({"title": "Red Hot Chili Peppers - Californication (Official Music Video) [HD UPGRADE]"},
     ("Red Hot Chili Peppers", "Californication")),
    ({"title": "Saxon - Madame Guillotine (Official Video)"}, ("Saxon", "Madame Guillotine")),
    ({"title": "Aerosmith - Same Old Song And Dance (Audio)"}, ("Aerosmith", "Same Old Song And Dance")),
    ({"title": "Foghat - Slow Ride (Official Audio)"}, ("Foghat", "Slow Ride")),
    ({"title": "Bon Jovi - Livin' On A Prayer", "channel": "BonJoviVEVO"}, ("Bon Jovi", "Livin' On A Prayer")),
    # vídeos de canal "Topic" (YouTube Music): artista e faixa vêm separados
    ({"title": "Dreams (2004 Remaster)", "track": "Dreams (2004 Remaster)", "artists": ["Fleetwood Mac"]},
     ("Fleetwood Mac", "Dreams")),
    ({"title": "x", "track": "Jack the Stripper / Fairies Wear Boots (2012 Remaster)", "artists": ["Black Sabbath"]},
     ("Black Sabbath", "Jack the Stripper / Fairies Wear Boots")),
    ({"title": "Easy Lover", "track": "Easy Lover", "artists": ["Philip Bailey", "Phil Collins"]},
     ("Philip Bailey e Phil Collins", "Easy Lover")),
    ({"track": "Mighty Fire", "artist": "Climax Blues Band"}, ("Climax Blues Band", "Mighty Fire")),
    ({"track": "Lord of this World (2009 Remaster)", "artists": ["Black Sabbath"]}, ("Black Sabbath", "Lord of this World")),
    # o que muda a música fica
    ({"track": "One Thing Leads To Another (Extended Version)", "artists": ["The Fixx"]},
     ("The Fixx", "One Thing Leads To Another (Extended Version)")),
    ({"track": 'Promises, Promises (Tony Mansfield 12" Mix)', "artists": ["Naked Eyes"]},
     ("Naked Eyes", 'Promises, Promises (Tony Mansfield 12" Mix)')),
    ({"title": "Deep Purple - Highway Star (Live)"}, ("Deep Purple", "Highway Star (Live)")),
    # vários artistas num texto só
    # vírgula no texto do artista não divide: há bandas com vírgula no nome
    ({"track": "September", "artist": "Earth, Wind & Fire"}, ("Earth, Wind & Fire", "September")),
    ({"track": "September", "artists": ["Earth, Wind & Fire"]}, ("Earth, Wind & Fire", "September")),
    ({"track": "X", "artists": ["A", "B", "C", "A"]}, ("A, B e C", "X")),
    # sem separador: o canal vira o artista
    ({"title": "Some Song (Lyrics)", "channel": "BandVEVO"}, ("Band", "Some Song")),
    ({"title": "Another One", "channel": "The Band - Topic"}, ("The Band", "Another One")),
    ({"title": "Música Nova (Clipe Oficial)", "uploader": "Cantora Oficial"}, ("Cantora", "Música Nova")),
    # travessões diferentes
    ({"title": "Artista – Canção [Vídeo Oficial]"}, ("Artista", "Canção")),
]


@pytest.mark.parametrize("info,esperado", CASOS, ids=[" - ".join(e[1]) for e in CASOS])
def test_artista_e_nome(info, esperado):
    assert artista_e_nome(info) == esperado


@pytest.mark.parametrize("bruto,limpo", [
    ("Song (Remastered 2011)", "Song"),
    ("Song (2015 Remaster)", "Song"),
    ("Song (Remastered Version)", "Song"),
    ("Song (Single Version)", "Song (Single Version)"),
    ("Song (Radio Edit)", "Song (Radio Edit)"),
    ("Song (Ao Vivo)", "Song (Ao Vivo)"),
    ("Song | Official Video", "Song"),
    ("Song | Ao Vivo no Rock in Rio", "Song | Ao Vivo no Rock in Rio"),
    ("Song (Official Lyric Video) [4K]", "Song"),
    ("Song 【Official Music Video】", "Song"),
    ("Song (1976)", "Song"),
    ("(Official Audio)", "(Official Audio)"),  # se sobrar nada, fica o original
])
def test_limpar(bruto, limpo):
    assert limpar(bruto) == limpo


def test_nome_do_arquivo_e_seguro():
    nome = nome_do_arquivo("AC/DC", "Back: In Black?")
    assert "/" not in nome and ":" not in nome and "?" not in nome
    assert nome.startswith("AC")
    assert nome_do_arquivo("", "Só o nome") == "Só o nome"
    assert nome_do_arquivo("", "") == "musica"  # nunca vazio
