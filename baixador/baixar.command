#!/bin/zsh
# Dê dois cliques neste arquivo no Finder para abrir o DOWNloader.
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v ffmpeg >/dev/null; then
  echo "Falta o ffmpeg. Instale com:  brew install ffmpeg"; read; exit 1
fi

if [ ! -x .venv/bin/python ]; then
  PY=$(command -v python3.12 || command -v python3.13 || command -v python3.11 || command -v python3.10)
  if [ -z "$PY" ]; then
    echo "Falta o Python 3.10 ou mais novo. Instale com:  brew install python@3.12"; read; exit 1
  fi
  echo "Preparando o DOWNloader (só na primeira vez)…"
  "$PY" -m venv .venv || { read; exit 1; }
fi
# Mantém o yt-dlp em dia: os sites mudam e versões velhas param de baixar.
.venv/bin/python -m pip install -q --disable-pip-version-check --upgrade -r requirements.txt \
  || echo "Não consegui atualizar o yt-dlp (sem internet?). Seguindo com a versão instalada."
exec .venv/bin/python app.py
