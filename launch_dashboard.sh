#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
python3 bioai_drive.py init-demo
python3 bioai_drive.py run --input BioAI_Drive_Demo_Messy --output output
streamlit run app.py --server.port "${PORT:-8501}" --server.address 0.0.0.0
