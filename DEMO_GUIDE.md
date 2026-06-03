# BioAI-Drive Demo Guide

## 展示主线

1. 打开 Streamlit Dashboard，选择 `Messy 演示目录`。
2. 点击 `运行 BioAI-Drive 分析`。
3. 在总览页展示文件类型分布和运行摘要。
4. 在文件智能分类页展示混乱文件被归档到标准目录。
5. 在蛋白与 PTM 页展示 FASTA 统计、K 位点窗口和预测分数。
6. 在敏感数据安全页展示 `sample_info.csv` 的高风险提示。
7. 在项目报告页展示自动生成的 Markdown 报告。
8. 在演示资产页下载扫描结果、FASTA 统计、PTM 预测和项目报告。

## 推荐讲解词

BioAI-Drive 面向生命科学实验室常见的移动硬盘和便携 SSD 场景。科研人员把序列、结构、实验表格、模型权重、文档和样本信息混放在一个目录里，系统会自动扫描、识别、归档，并对蛋白 FASTA 进一步做 K 位点分析和 PTM 预测。对可能包含患者或样本隐私的表格，系统会给出风险提示并生成隔离输出。

## 当前 Demo 边界

- PTM 模型是可解释的占位打分函数，不是真实 BLOSSOM-Kcr。
- 结构特征文件是占位文件，用于展示结构数据分类和索引关系。
- `encrypted_files/` 使用 base64 演示编码，不应用于真实敏感数据。

## 下一步升级

- 接入真实 BLOSSOM-Kcr / DeepMM-Kcr 权重。
- 将 BLOSUM62、AAindex、结构特征编码接入 `predict_ptm()`。
- 加入项目级 HTML 报告和批量移动硬盘扫描入口。
