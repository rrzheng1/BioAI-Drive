#!/usr/bin/env python3
"""BioAI-Drive demo pipeline for life-science mobile storage data."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import shutil
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parent
CLEAN_DIR = ROOT / "BioAI_Drive_Demo_Clean"
MESSY_DIR = ROOT / "BioAI_Drive_Demo_Messy"

STANDARD_DIRS = {
    "sequence": "01_sequence_data",
    "structure": "02_structure_data",
    "table": "03_experiment_tables",
    "model": "04_model_files",
    "document": "05_documents",
    "sensitive": "06_sensitive_data",
}

SENSITIVE_FIELDS = {
    "patient_id",
    "patient",
    "sample_id",
    "sample",
    "age",
    "sex",
    "gender",
    "diagnosis",
    "tumor",
    "disease",
    "clinical",
    "phone",
    "email",
    "address",
}

FASTA_TEXT = """>KCR_DEMO_POS_001
EAFAGAVKANNSMSKKLMKSDKKIAVISTKL
>KCR_DEMO_POS_002
TTPSKIPRYKGQGKKKTSGQKAGDKKANDEA
>KCR_DEMO_POS_003
TTSWETVGCKKKNFAKENSENKENREKKSEK
>KCR_DEMO_POS_004
WQKAILQQILLLRMEKENQKLQASENDLLNK
>KCR_DEMO_POS_005
ANTCVECRKPIGADSKEVHYKNRFWHDTCFR
>KCR_DEMO_NEG_001
KNQEQLAAELAEFTAKIALLEEAKKKKEEEA
>KCR_DEMO_NEG_002
SRRMQNDTAENETTEKEEKSESRQERYEIEE
>KCR_DEMO_NEG_003
VLDLGCGKGGDLLKWKKGRINKLVCTDIADV
>KCR_DEMO_NEG_004
ESTLHLVLRLRGGAKKRKKKSYTTPKKNKHK
>KCR_DEMO_NEG_005
LQQRLEYIARAILSAKSSTAISSIAADGEFL
"""


@dataclass
class FileRecord:
    filename: str
    path: Path
    relative_path: str
    parent_dir: str
    suffix: str
    size_bytes: int
    file_type: str
    note: str


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_csv(path: Path, rows: Iterable[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def read_table_header(path: Path) -> list[str]:
    try:
        with path.open("r", newline="", encoding="utf-8") as handle:
            sample = handle.read(4096)
            handle.seek(0)
            delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
            if sample:
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
                    delimiter = dialect.delimiter
                except csv.Error:
                    pass
            reader = csv.reader(handle, delimiter=delimiter)
            return [h.strip() for h in next(reader, [])]
    except UnicodeDecodeError:
        return []


def parse_fasta(path: Path) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    protein_id: str | None = None
    seq_parts: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if protein_id is not None:
                    records.append((protein_id, "".join(seq_parts).upper()))
                protein_id = line[1:].split()[0]
                seq_parts = []
            else:
                seq_parts.append(line)
    if protein_id is not None:
        records.append((protein_id, "".join(seq_parts).upper()))
    return records


def classify_file(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    name = path.name.lower()
    if suffix in {".fa", ".fasta", ".faa", ".fas"}:
        return "sequence", "FASTA sequence file by extension"
    if suffix in {".pdb", ".cif", ".mmcif", ".npy"} or "structure" in name:
        return "structure", "structure or structure-feature file"
    if suffix in {".pt", ".pth", ".ckpt", ".onnx", ".pkl"}:
        return "model", "model checkpoint file"
    if suffix == ".json" and ("model" in name or "config" in name):
        return "model", "model configuration file"
    if suffix in {".csv", ".tsv", ".xlsx", ".xls"}:
        headers = {h.lower() for h in read_table_header(path)}
        hits = sorted(headers & SENSITIVE_FIELDS)
        if hits:
            return "sensitive", f"sensitive headers detected: {', '.join(hits)}"
        return "table", "experiment table"
    if suffix in {".txt", ".md", ".pdf", ".doc", ".docx"}:
        return "document", "document or notes file"
    return "others", "unmatched extension/content"


def scan_files(input_dir: Path) -> list[FileRecord]:
    records: list[FileRecord] = []
    for path in sorted(p for p in input_dir.rglob("*") if p.is_file()):
        file_type, note = classify_file(path)
        records.append(
            FileRecord(
                filename=path.name,
                path=path,
                relative_path=str(path.relative_to(input_dir)),
                parent_dir=path.parent.name,
                suffix=path.suffix.lower(),
                size_bytes=path.stat().st_size,
                file_type=file_type,
                note=note,
            )
        )
    return records


def unique_destination(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    idx = 1
    while True:
        candidate = path.with_name(f"{stem}_copy{idx}{suffix}")
        if not candidate.exists():
            return candidate
        idx += 1


def archive_files(records: list[FileRecord], output_dir: Path) -> None:
    classified = output_dir / "classified_files"
    for record in records:
        target_dir = classified / record.file_type
        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record.path, unique_destination(target_dir / record.filename))


def summarize_fasta(records: list[FileRecord], output_dir: Path) -> tuple[list[dict], dict[str, str]]:
    rows: list[dict] = []
    sequences: dict[str, str] = {}
    for record in records:
        if record.file_type != "sequence":
            continue
        for protein_id, sequence in parse_fasta(record.path):
            sequences[protein_id] = sequence
            rows.append(
                {
                    "source_file": record.relative_path,
                    "protein_id": protein_id,
                    "sequence_length": len(sequence),
                    "k_count": sequence.count("K"),
                }
            )
    write_csv(
        output_dir / "fasta_summary.csv",
        rows,
        ["source_file", "protein_id", "sequence_length", "k_count"],
    )
    return rows, sequences


def extract_window(sequence: str, index: int, window_size: int) -> str:
    half = window_size // 2
    padded = "X" * half + sequence + "X" * half
    start = index
    return padded[start : start + window_size]


def demo_ptm_score(window: str, protein_id: str, site_position: int) -> float:
    hydrophobic = set("AILMFWV")
    acidic = set("DE")
    basic = set("KRH")
    center = len(window) // 2
    left = window[max(0, center - 5) : center]
    right = window[center + 1 : center + 6]
    motif_bonus = 0.18 if "KK" in left + "K" + right else 0.0
    hydrophobic_bonus = sum(aa in hydrophobic for aa in left + right) * 0.018
    acidic_penalty = sum(aa in acidic for aa in left + right) * 0.012
    basic_bonus = sum(aa in basic for aa in left + right) * 0.01
    stable_noise = int(hashlib.sha1(f"{protein_id}:{site_position}".encode()).hexdigest()[:4], 16) / 65535
    score = 0.34 + motif_bonus + hydrophobic_bonus + basic_bonus - acidic_penalty + stable_noise * 0.18
    return max(0.01, min(0.99, round(score, 4)))


def predict_ptm(sequences: dict[str, str], output_dir: Path, window_size: int = 31) -> list[dict]:
    rows: list[dict] = []
    for protein_id, sequence in sequences.items():
        for idx, aa in enumerate(sequence):
            if aa != "K":
                continue
            window = extract_window(sequence, idx, window_size)
            score = demo_ptm_score(window, protein_id, idx + 1)
            rows.append(
                {
                    "protein_id": protein_id,
                    "site": f"K{idx + 1}",
                    "site_position": idx + 1,
                    "window_size": window_size,
                    "window_sequence": window,
                    "demo_model": "BioAI-Drive heuristic Kcr demo",
                    "score": score,
                    "prediction": "positive" if score >= 0.5 else "negative",
                }
            )
    write_csv(
        output_dir / "ptm_prediction_results.csv",
        rows,
        [
            "protein_id",
            "site",
            "site_position",
            "window_size",
            "window_sequence",
            "demo_model",
            "score",
            "prediction",
        ],
    )
    return rows


def detect_sensitive(records: list[FileRecord], output_dir: Path) -> list[dict]:
    rows: list[dict] = []
    encrypted_dir = output_dir / "encrypted_files"
    encrypted_dir.mkdir(parents=True, exist_ok=True)
    for record in records:
        if record.suffix not in {".csv", ".tsv", ".xlsx", ".xls"}:
            continue
        headers = read_table_header(record.path)
        hits = sorted({h.lower() for h in headers} & SENSITIVE_FIELDS)
        if not hits:
            continue
        risk = "high" if len(hits) >= 3 else "medium"
        encrypted_name = record.filename + ".b64"
        data = record.path.read_bytes()
        (encrypted_dir / encrypted_name).write_bytes(base64.b64encode(data))
        rows.append(
            {
                "file": record.relative_path,
                "risk_level": risk,
                "matched_fields": ";".join(hits),
                "action": f"copied to encrypted_files/{encrypted_name} with base64 demo encoding",
            }
        )
    write_csv(
        output_dir / "sensitive_file_report.csv",
        rows,
        ["file", "risk_level", "matched_fields", "action"],
    )
    return rows


def generate_report(
    records: list[FileRecord],
    fasta_rows: list[dict],
    ptm_rows: list[dict],
    sensitive_rows: list[dict],
    output_dir: Path,
) -> None:
    counts = Counter(r.file_type for r in records)
    total_size = sum(r.size_bytes for r in records)
    total_k = sum(int(r["k_count"]) for r in fasta_rows)
    positive_ptm = sum(1 for r in ptm_rows if r["prediction"] == "positive")
    lines = [
        "# BioAI-Drive Project Summary",
        "",
        "## Run Overview",
        "",
        f"- Total files scanned: {len(records)}",
        f"- Total size: {total_size} bytes",
        f"- FASTA proteins parsed: {len(fasta_rows)}",
        f"- Total K candidate sites: {total_k}",
        f"- PTM candidate windows predicted: {len(ptm_rows)}",
        f"- Positive demo predictions: {positive_ptm}",
        f"- Sensitive files detected: {len(sensitive_rows)}",
        "",
        "## File Type Distribution",
        "",
        "| File type | Count |",
        "| --- | ---: |",
    ]
    for file_type in ["sequence", "structure", "table", "model", "document", "sensitive", "others"]:
        lines.append(f"| {file_type} | {counts.get(file_type, 0)} |")
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- This is a small closed-loop demo dataset for scanning, classification, archival, FASTA parsing, K-site extraction, demo PTM prediction, sensitive-data detection, and report generation.",
            "- The PTM module is a deterministic heuristic placeholder. Replace `demo_ptm_score` with BLOSSOM-Kcr or another real model interface for production analysis.",
            "- `encrypted_files/` uses base64 only for demo visibility; replace it with authenticated encryption before handling real sensitive data.",
        ]
    )
    write_text(output_dir / "project_summary.md", "\n".join(lines) + "\n")


def save_run_summary(
    records: list[FileRecord],
    fasta_rows: list[dict],
    ptm_rows: list[dict],
    sensitive_rows: list[dict],
    output_dir: Path,
) -> dict:
    counts = Counter(r.file_type for r in records)
    positive_ptm = sum(1 for r in ptm_rows if r["prediction"] == "positive")
    summary = {
        "product": "BioAI-Drive",
        "mode": "competition_demo",
        "total_files": len(records),
        "total_size_bytes": sum(r.size_bytes for r in records),
        "file_type_counts": dict(counts),
        "fasta_proteins": len(fasta_rows),
        "total_k_sites": sum(int(r["k_count"]) for r in fasta_rows),
        "ptm_candidate_windows": len(ptm_rows),
        "ptm_positive_predictions": positive_ptm,
        "ptm_positive_rate": round(positive_ptm / len(ptm_rows), 4) if ptm_rows else 0.0,
        "sensitive_files": len(sensitive_rows),
        "sensitive_risk_levels": dict(Counter(r["risk_level"] for r in sensitive_rows)),
        "outputs": {
            "scan_results": "file_scan_results.csv",
            "classified_files": "classified_files/",
            "fasta_summary": "fasta_summary.csv",
            "ptm_predictions": "ptm_prediction_results.csv",
            "sensitive_report": "sensitive_file_report.csv",
            "report": "project_summary.md",
        },
    }
    write_text(output_dir / "run_summary.json", json.dumps(summary, indent=2) + "\n")
    return summary


def save_scan_results(records: list[FileRecord], output_dir: Path) -> None:
    write_csv(
        output_dir / "file_scan_results.csv",
        [
            {
                "filename": r.filename,
                "relative_path": r.relative_path,
                "parent_dir": r.parent_dir,
                "suffix": r.suffix,
                "size_bytes": r.size_bytes,
                "file_type": r.file_type,
                "note": r.note,
            }
            for r in records
        ],
        ["filename", "relative_path", "parent_dir", "suffix", "size_bytes", "file_type", "note"],
    )


def prepare_output_dir(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for dirname in ["classified_files", "encrypted_files"]:
        target = output_dir / dirname
        if target.exists():
            shutil.rmtree(target)
    for filename in [
        "file_scan_results.csv",
        "fasta_summary.csv",
        "ptm_prediction_results.csv",
        "sensitive_file_report.csv",
        "project_summary.md",
        "run_summary.json",
    ]:
        target = output_dir / filename
        if target.exists():
            target.unlink()


def run_pipeline(input_dir: Path, output_dir: Path, window_size: int = 31) -> None:
    prepare_output_dir(output_dir)
    records = scan_files(input_dir)
    save_scan_results(records, output_dir)
    archive_files(records, output_dir)
    fasta_rows, sequences = summarize_fasta(records, output_dir)
    ptm_rows = predict_ptm(sequences, output_dir, window_size)
    sensitive_rows = detect_sensitive(records, output_dir)
    generate_report(records, fasta_rows, ptm_rows, sensitive_rows, output_dir)
    save_run_summary(records, fasta_rows, ptm_rows, sensitive_rows, output_dir)
    print(f"BioAI-Drive pipeline complete: {output_dir}")


def create_demo_data() -> None:
    for dirname in STANDARD_DIRS.values():
        (CLEAN_DIR / dirname).mkdir(parents=True, exist_ok=True)
    write_text(CLEAN_DIR / "01_sequence_data" / "demo_proteins.fasta", FASTA_TEXT)
    write_text(
        CLEAN_DIR / "02_structure_data" / "structure_index.csv",
        "protein_id,feature_file,feature_type,note\n"
        "KCR_DEMO_POS_001,structure_features.npy,demo_vector,placeholder structure feature\n"
        "KCR_DEMO_NEG_001,structure_features.npy,demo_vector,placeholder structure feature\n",
    )
    (CLEAN_DIR / "02_structure_data" / "structure_features.npy").write_bytes(
        b"\x93NUMPY demo placeholder for BioAI-Drive structure features\n"
    )
    write_text(
        CLEAN_DIR / "03_experiment_tables" / "ptm_experiment_results.csv",
        "protein_id,site,label,experiment,confidence\n"
        "KCR_DEMO_POS_001,K8,1,curated_demo,0.91\n"
        "KCR_DEMO_POS_002,K5,1,curated_demo,0.88\n"
        "KCR_DEMO_NEG_001,K1,0,curated_demo,0.74\n",
    )
    write_text(
        CLEAN_DIR / "04_model_files" / "model_config.json",
        json.dumps(
            {
                "model_name": "BioAI-Drive demo Kcr predictor",
                "real_model_target": "BLOSSOM-Kcr or DeepMM-Kcr",
                "input": "31-aa lysine-centered sequence window",
                "features": ["BLOSUM62 placeholder", "optional structure feature"],
                "threshold": 0.5,
            },
            indent=2,
        )
        + "\n",
    )
    (CLEAN_DIR / "04_model_files" / "demo_model_weights.pt").write_bytes(
        b"BioAI-Drive demo checkpoint placeholder; replace with real model weights.\n"
    )
    write_text(
        CLEAN_DIR / "05_documents" / "experiment_notes.txt",
        "BioAI-Drive demo notes: small Kcr-oriented protein sequence dataset for end-to-end competition display.\n",
    )
    write_text(
        CLEAN_DIR / "05_documents" / "technical_brief.md",
        "# BioAI-Drive Technical Brief\n\nThis demo shows file scanning, classification, FASTA parsing, K-site extraction, PTM prediction, sensitive-data detection, and report generation.\n",
    )
    write_text(
        CLEAN_DIR / "06_sensitive_data" / "sample_info.csv",
        "patient_id,sample_id,age,sex,diagnosis,tumor_stage\n"
        "P-DEMO-001,S-DEMO-001,57,F,lung_cancer,II\n"
        "P-DEMO-002,S-DEMO-002,63,M,liver_cancer,III\n",
    )
    manifest_rows = []
    for path in sorted(p for p in CLEAN_DIR.rglob("*") if p.is_file()):
        file_type, note = classify_file(path)
        manifest_rows.append(
            {
                "relative_path": str(path.relative_to(CLEAN_DIR)),
                "file_type": file_type,
                "purpose": note,
                "description": "BioAI-Drive clean demo asset",
            }
        )
    write_csv(
        CLEAN_DIR / "manifest.csv",
        manifest_rows,
        ["relative_path", "file_type", "purpose", "description"],
    )

    MESSY_DIR.mkdir(parents=True, exist_ok=True)
    messy_map = {
        "demo_proteins.fasta": CLEAN_DIR / "01_sequence_data" / "demo_proteins.fasta",
        "final_result_new.csv": CLEAN_DIR / "03_experiment_tables" / "ptm_experiment_results.csv",
        "sample_info.csv": CLEAN_DIR / "06_sensitive_data" / "sample_info.csv",
        "structure_features.npy": CLEAN_DIR / "02_structure_data" / "structure_features.npy",
        "model_config.json": CLEAN_DIR / "04_model_files" / "model_config.json",
        "weights_final.pt": CLEAN_DIR / "04_model_files" / "demo_model_weights.pt",
        "notes.txt": CLEAN_DIR / "05_documents" / "experiment_notes.txt",
    }
    for target_name, source in messy_map.items():
        shutil.copy2(source, MESSY_DIR / target_name)
    write_text(MESSY_DIR / "random_readme.md", "Unsorted demo folder for BioAI-Drive classification display.\n")
    print(f"Demo data created under {ROOT}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="BioAI-Drive demo CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-demo", help="create clean and messy demo datasets")
    run = subparsers.add_parser("run", help="run the full BioAI-Drive pipeline")
    run.add_argument("--input", type=Path, default=MESSY_DIR, help="input directory to scan")
    run.add_argument("--output", type=Path, default=ROOT / "output", help="output directory")
    run.add_argument("--window-size", type=int, default=31, help="lysine-centered sequence window size")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.command == "init-demo":
        create_demo_data()
    elif args.command == "run":
        run_pipeline(args.input.resolve(), args.output.resolve(), args.window_size)


if __name__ == "__main__":
    main()
