#!/bin/bash
# Prepara as músicas novas das pastas entrada/ e MP3/.
cd "$(dirname "$0")"
mkdir -p entrada
.venv/bin/python preparar.py
echo
read -p "Aperte Enter para fechar."
