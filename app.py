#!/usr/bin/env python3
"""Streamlit dashboard for BioAI-Drive."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from bioai_drive import CLEAN_DIR, MESSY_DIR, ROOT, create_demo_data, run_pipeline


DEFAULT_OUTPUT = ROOT / "output"


st.set_page_config(
    page_title="BioAI-Drive",
    page_icon="BioAI",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_style() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bioai-ink: #172033;
            --bioai-muted: #667085;
            --bioai-line: #e6e8ee;
            --bioai-bg: #f7f9fc;
            --bioai-blue: #1f6feb;
            --bioai-green: #0f9f7a;
            --bioai-red: #c2413f;
        }
        .stApp {
            background: linear-gradient(180deg, #f7f9fc 0%, #ffffff 42%);
            color: var(--bioai-ink);
        }
        .block-container {
            padding-top: 1.25rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }
        [data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid var(--bioai-line);
        }
        .bioai-hero {
            border: 1px solid var(--bioai-line);
            border-radius: 8px;
            padding: 22px 24px;
            background:
                linear-gradient(120deg, rgba(31,111,235,.10), rgba(15,159,122,.08)),
                #ffffff;
            margin-bottom: 18px;
        }
        .bioai-hero h1 {
            font-size: 34px;
            line-height: 1.12;
            margin: 0 0 8px 0;
            letter-spacing: 0;
        }
        .bioai-hero p {
            color: var(--bioai-muted);
            font-size: 15px;
            margin: 0;
            max-width: 920px;
        }
        .bioai-stage {
            border: 1px solid var(--bioai-line);
            border-radius: 8px;
            background: #ffffff;
            padding: 14px 16px;
            min-height: 104px;
        }
        .bioai-stage b {
            display: block;
            margin-bottom: 5px;
            color: var(--bioai-ink);
        }
        .bioai-stage span {
            color: var(--bioai-muted);
            font-size: 13px;
        }
        .bioai-alert {
            border-left: 4px solid var(--bioai-red);
            background: #fff7f7;
            padding: 12px 14px;
            border-radius: 6px;
            color: #7f1d1d;
        }
        .bioai-ok {
            border-left: 4px solid var(--bioai-green);
            background: #f2fbf8;
            padding: 12px 14px;
            border-radius: 6px;
            color: #064e3b;
        }
        .small-muted {
            color: var(--bioai-muted);
            font-size: 13px;
        }
        div[data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid var(--bioai-line);
            border-radius: 8px;
            padding: 14px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def csv_df(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def load_summary(output_dir: Path) -> dict:
    path = output_dir / "run_summary.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def render_hero() -> None:
    st.markdown(
        """
        <div class="bioai-hero">
          <h1>BioAI-Drive 智能科研移动存储</h1>
          <p>
            面向生命科学数据的移动硬盘智能管家：自动扫描混乱文件、识别科研数据类型、
            解析 FASTA、提取 K 位点、生成 PTM 预测、提示敏感数据风险，并输出完整项目报告。
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pipeline_stages() -> None:
    stages = [
        ("01 扫描", "递归读取移动存储目录，记录文件元数据"),
        ("02 分类归档", "识别 sequence / structure / table / model / document / sensitive"),
        ("03 蛋白解析", "统计 FASTA 蛋白长度与 K 候选位点"),
        ("04 PTM 预测", "提取 31 aa K-centered windows 并输出分数"),
        ("05 数据安全", "检测患者、样本、诊断等敏感字段"),
        ("06 报告", "汇总为 Markdown 与可下载结果表"),
    ]
    cols = st.columns(6)
    for col, (title, text) in zip(cols, stages):
        col.markdown(
            f'<div class="bioai-stage"><b>{title}</b><span>{text}</span></div>',
            unsafe_allow_html=True,
        )


def render_metrics(summary: dict) -> None:
    cols = st.columns(6)
    cols[0].metric("扫描文件", summary.get("total_files", 0))
    cols[1].metric("FASTA 蛋白", summary.get("fasta_proteins", 0))
    cols[2].metric("K 候选位点", summary.get("total_k_sites", 0))
    cols[3].metric("PTM 窗口", summary.get("ptm_candidate_windows", 0))
    cols[4].metric("阳性预测", summary.get("ptm_positive_predictions", 0))
    cols[5].metric("敏感文件", summary.get("sensitive_files", 0))


def render_download(path: Path, label: str, mime: str = "text/csv") -> None:
    if path.exists():
        st.download_button(label, path.read_bytes(), file_name=path.name, mime=mime)


def main() -> None:
    inject_style()
    render_hero()

    with st.sidebar:
        st.subheader("运行控制")
        preset = st.radio("输入目录", ["Messy 演示目录", "Clean 标准目录", "自定义路径"], index=0)
        if preset == "Messy 演示目录":
            input_dir = MESSY_DIR
        elif preset == "Clean 标准目录":
            input_dir = CLEAN_DIR
        else:
            input_dir = Path(st.text_input("自定义目录路径", str(MESSY_DIR))).expanduser()
        output_dir = Path(st.text_input("输出目录", str(DEFAULT_OUTPUT))).expanduser()
        window_size = st.slider("K 位点窗口长度", min_value=15, max_value=51, value=31, step=2)

        init_clicked = st.button("初始化 Demo 数据", width="stretch")
        run_clicked = st.button("运行 BioAI-Drive 分析", type="primary", width="stretch")
        st.caption("网页调用同一个 `bioai_drive.py` 管线，CLI 和 Dashboard 的结果一致。")

    if init_clicked:
        create_demo_data()
        st.toast("Demo 数据已初始化")

    if run_clicked:
        with st.spinner("正在扫描、分类、解析 FASTA、预测 PTM 并生成报告..."):
            run_pipeline(input_dir.resolve(), output_dir.resolve(), window_size)
        st.success(f"分析完成：{output_dir}")

    summary = load_summary(output_dir)
    if not summary:
        st.info("还没有检测到运行摘要。点击侧边栏的“运行 BioAI-Drive 分析”开始。")
        return

    render_metrics(summary)
    render_pipeline_stages()

    scan_df = csv_df(output_dir / "file_scan_results.csv")
    fasta_df = csv_df(output_dir / "fasta_summary.csv")
    ptm_df = csv_df(output_dir / "ptm_prediction_results.csv")
    sensitive_df = csv_df(output_dir / "sensitive_file_report.csv")

    overview_tab, file_tab, ptm_tab, security_tab, report_tab, assets_tab = st.tabs(
        ["总览", "文件智能分类", "蛋白与 PTM", "敏感数据安全", "项目报告", "演示资产"]
    )

    with overview_tab:
        left, right = st.columns([1.2, 1])
        with left:
            st.subheader("文件类型分布")
            counts = summary.get("file_type_counts", {})
            if counts:
                count_df = pd.DataFrame(
                    [{"file_type": key, "count": value} for key, value in counts.items()]
                ).sort_values("count", ascending=False)
                st.bar_chart(count_df.set_index("file_type"))
            else:
                st.write("暂无文件类型数据")
        with right:
            st.subheader("运行摘要")
            st.json(summary, expanded=False)

    with file_tab:
        st.subheader("扫描结果")
        st.dataframe(scan_df, width="stretch", hide_index=True)
        if not scan_df.empty:
            st.subheader("归档状态")
            archive_rows = []
            for path in sorted((output_dir / "classified_files").rglob("*")):
                if path.is_file():
                    archive_rows.append(
                        {"category": path.parent.name, "file": path.name, "relative_path": str(path.relative_to(output_dir))}
                    )
            st.dataframe(pd.DataFrame(archive_rows), width="stretch", hide_index=True)

    with ptm_tab:
        top_left, top_right = st.columns([1, 1])
        with top_left:
            st.subheader("FASTA 蛋白统计")
            st.dataframe(fasta_df, width="stretch", hide_index=True)
        with top_right:
            st.subheader("PTM 分数分布")
            if not ptm_df.empty:
                histogram = ptm_df.assign(score_bin=(ptm_df["score"] * 10).astype(int) / 10)
                st.bar_chart(histogram.groupby("score_bin").size())
            else:
                st.write("暂无 PTM 预测结果")
        st.subheader("K 位点预测结果")
        st.dataframe(ptm_df, width="stretch", hide_index=True)

    with security_tab:
        if sensitive_df.empty:
            st.markdown('<div class="bioai-ok">未检测到敏感表头。</div>', unsafe_allow_html=True)
        else:
            st.markdown(
                '<div class="bioai-alert">检测到可能包含患者、样本或诊断字段的敏感文件，建议隔离或加密后再共享。</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(sensitive_df, width="stretch", hide_index=True)
            encrypted_files = sorted((output_dir / "encrypted_files").glob("*"))
            st.write(f"Demo 加密文件数量：{len(encrypted_files)}")

    with report_tab:
        report_path = output_dir / "project_summary.md"
        st.subheader("Markdown 报告预览")
        if report_path.exists():
            st.markdown(report_path.read_text(encoding="utf-8"))
        else:
            st.write("暂无报告")

    with assets_tab:
        st.subheader("结果下载")
        cols = st.columns(4)
        with cols[0]:
            render_download(output_dir / "file_scan_results.csv", "下载扫描结果")
        with cols[1]:
            render_download(output_dir / "fasta_summary.csv", "下载 FASTA 统计")
        with cols[2]:
            render_download(output_dir / "ptm_prediction_results.csv", "下载 PTM 结果")
        with cols[3]:
            render_download(output_dir / "project_summary.md", "下载项目报告", "text/markdown")
        st.subheader("演示路径")
        st.code(
            f"Clean: {CLEAN_DIR}\nMessy: {MESSY_DIR}\nOutput: {output_dir}",
            language="text",
        )


if __name__ == "__main__":
    main()
