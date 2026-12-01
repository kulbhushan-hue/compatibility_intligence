#!/usr/bin/env bash
set -e
[ -d .venv ] || python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
streamlit run app.py
