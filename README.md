# BioAI-Drive

BioAI-Drive is a small end-to-end demo for an intelligent mobile storage system focused on life-science research data. It includes both a CLI pipeline and a Streamlit dashboard for competition-style presentation.

It covers:

- recursive file scanning and type recognition
- automatic file archiving into standard categories
- FASTA parsing and protein/K-site statistics
- lysine-centered PTM candidate extraction
- deterministic demo PTM prediction
- sensitive table detection and demo encryption output
- Markdown project summary generation

## Quick Start

```bash
cd /data/ranran/my_ptm/BioAI-Drive/bioai-drive
python3 bioai_drive.py init-demo
python3 bioai_drive.py run --input BioAI_Drive_Demo_Messy --output output
```

## Web Dashboard

Install dependencies, then start the dashboard:

```bash
cd /data/ranran/my_ptm/BioAI-Drive/bioai-drive
python3 -m pip install -r requirements.txt
streamlit run app.py
```

Or use the packaged launcher:

```bash
cd /data/ranran/my_ptm/BioAI-Drive/bioai-drive
bash launch_dashboard.sh
```

The dashboard provides:

- run controls for Clean, Messy, or custom input directories
- metric cards for scanned files, FASTA proteins, K sites, PTM windows, positive predictions, and sensitive files
- file type distribution chart
- classified archive browser
- FASTA summary and PTM score distribution
- sensitive-data risk panel
- Markdown report preview and downloadable outputs

## Directory Layout

```text
BioAI_Drive_Demo_Clean/
├── 01_sequence_data/
├── 02_structure_data/
├── 03_experiment_tables/
├── 04_model_files/
├── 05_documents/
└── 06_sensitive_data/

BioAI_Drive_Demo_Messy/
output/
```

## Main Outputs

- `output/file_scan_results.csv`
- `output/classified_files/`
- `output/fasta_summary.csv`
- `output/ptm_prediction_results.csv`
- `output/sensitive_file_report.csv`
- `output/encrypted_files/`
- `output/project_summary.md`
- `output/run_summary.json`

## Presentation Guide

Use [DEMO_GUIDE.md](/data/ranran/my_ptm/BioAI-Drive/bioai-drive/DEMO_GUIDE.md) as the speaking flow for a live demo or video recording.

## Model Note

The current PTM predictor is a deterministic heuristic placeholder for demo display. Replace `demo_ptm_score()` in `bioai_drive.py` with a real BLOSSOM-Kcr, DeepMM-Kcr, or multi-PTM model interface when real weights and feature encoders are ready.

## Security Note

`encrypted_files/` uses base64 demo encoding so judges can inspect the pipeline behavior. Use authenticated encryption such as AES-GCM before handling real patient, clinical, or restricted sample data.
