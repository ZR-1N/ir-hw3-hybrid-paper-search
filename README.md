# 面向科研论文的混合式信息检索系统 / Hybrid Paper Search System

本项目是“信息检索系统原理”课程作业的 Demo 项目，目标是实现一个面向科研论文的轻量级混合式信息检索系统原型。系统以计算机视觉、图像超分辨率、扩散模型、Transformer、荧光显微镜超分辨率等相关论文为检索对象，重点展示信息检索系统中的数据采集、文本预处理、索引构建、关键词检索、语义检索、混合排序和检索评价流程。

This project is a demo system for an Information Retrieval course assignment. It implements a lightweight hybrid retrieval prototype for scientific paper search. The corpus mainly consists of papers related to computer vision, image super-resolution, diffusion models, Transformer-based super-resolution, and fluorescence microscopy super-resolution. The project focuses on the core information retrieval pipeline, including data collection, text preprocessing, indexing, keyword retrieval, semantic retrieval, hybrid ranking, and evaluation.

---

## 1. 项目简介 / Project Overview

传统关键词检索方法（如 BM25）具有较好的可解释性，适合处理查询词与文档词项高度重合的场景。然而，在科研论文检索中，用户查询和论文摘要之间经常存在同义表达、术语变体或语义相关但词项不完全匹配的问题。仅依赖关键词匹配可能导致相关论文召回不足。

为解决这一问题，本项目实现了一个混合式检索系统，结合了：

- BM25 关键词检索；
- Sentence Transformer 语义向量检索；
- FAISS 向量索引；
- RRF（Reciprocal Rank Fusion）混合排序；
- 字段感知重排序（Field-aware Reranking）；
- Precision@5、Recall@5 和 MRR 检索评价。

Traditional keyword retrieval methods such as BM25 are interpretable and effective when query terms directly match document terms. However, scientific paper search often involves semantic relevance without exact word overlap. To address this issue, this project combines sparse keyword retrieval and dense semantic retrieval into a hybrid retrieval pipeline.

---

## 2. 项目结构 / Project Structure

```text
ir_hw3_hybrid_paper_search/
├── data/
│   └── papers.json
├── notebooks/
│   └── hybrid_paper_search_demo.ipynb
├── outputs/
│   ├── retrieval_performance.png
│   ├── evaluation_details.csv
│   └── evaluation_summary.csv
├── scripts/
│   └── build_papers_dataset.py
├── requirements.txt
├── README.md
└── .gitignore
```

各部分说明：

```text
data/       存放论文元数据，例如 papers.json
notebooks/  存放 Jupyter Notebook Demo
outputs/    存放评价结果、可视化图像和导出的表格
scripts/    存放数据集构建脚本
```

---

## 3. 数据集说明 / Dataset

本项目使用 arXiv 论文元数据作为示例语料库。每篇论文包含以下字段：

```json
{
  "id": "paper_001",
  "arxiv_id": "2405.17261v2",
  "title": "Does Diffusion Beat GAN in Image Super Resolution?",
  "abstract": "...",
  "authors": ["..."],
  "year": 2024,
  "venue": "arXiv",
  "url": "http://arxiv.org/abs/2405.17261v2",
  "keywords": ["diffusion super-resolution"],
  "categories": ["cs.CV", "eess.IV"]
}
```

当前数据集共包含 59 篇论文，主题主要包括：

- diffusion super-resolution；
- transformer super-resolution；
- fluorescence microscopy super-resolution；
- diffusion image restoration；
- single image super-resolution。

需要说明的是，当前 `venue` 字段统一为 `arXiv`，表示数据来源为 arXiv 预印本平台，而不是正式会议或期刊名称。若系统进一步扩展，可以接入 Semantic Scholar、OpenAlex 或 Crossref 等数据源，以补全正式发表 venue 信息。

---

## 4. 系统流程 / System Pipeline

本系统的主要流程如下：

```text
论文元数据
    ↓
文本字段构建
    ↓
文本预处理与分词
    ↓
BM25 关键词索引 + FAISS 向量索引
    ↓
BM25 检索 + 向量语义检索
    ↓
RRF 混合排序
    ↓
字段感知重排序
    ↓
Top-k 检索结果展示
    ↓
Precision@5 / Recall@5 / MRR 评价
```

The overall retrieval pipeline includes document construction, preprocessing, sparse indexing, dense vector indexing, hybrid ranking, field-aware reranking, result display, and evaluation.

---

## 5. 核心模块 / Main Components

### 5.1 BM25 关键词检索 / BM25 Keyword Retrieval

BM25 被用作传统关键词检索基线。系统将每篇论文的标题、摘要、关键词和 arXiv 分类拼接为统一的检索文本，并进行小写化和正则分词，然后构建 BM25 索引。

BM25 is used as the sparse retrieval baseline. The title, abstract, keywords, and categories of each paper are concatenated as the searchable document text.

### 5.2 语义向量检索 / Semantic Vector Retrieval

系统使用 Sentence Transformer 将论文文本和用户查询编码为稠密向量，并使用 FAISS 建立向量索引。查询时，系统根据查询向量与论文向量之间的余弦相似度返回语义最相关的论文。

The system uses Sentence Transformer to encode documents and queries into dense vectors. FAISS is used for efficient vector similarity search.

默认向量模型：

```text
sentence-transformers/all-MiniLM-L6-v2
```

### 5.3 RRF 混合排序 / Hybrid Ranking with RRF

由于 BM25 分数和向量相似度分数的尺度不同，系统不直接相加二者分数，而是使用 RRF 进行排名融合。

RRF 的基本思想是：如果一篇文档在多个检索器中都排名靠前，那么它应该获得更高的最终排序。

```text
score(d) = Σ 1 / (k + rank_i(d))
```

RRF is adopted because it fuses rankings instead of raw scores, making it suitable for combining heterogeneous retrieval methods.

### 5.4 字段感知重排序 / Field-aware Reranking

实验发现，朴素 RRF 有时会把泛相关论文排到较高位置。为此，系统设计了字段感知重排序策略：

1. 从查询中去除停用词和领域通用词；
2. 提取具有区分度的重要查询词；
3. 检查重要词是否出现在论文标题或关键词字段中；
4. 对命中的论文给予小幅排序奖励；
5. 仅当查询中包含明确方法词或领域词时启用该策略。

例如，对于查询：

```text
transformer architecture for image super resolution
```

系统会识别出 `transformer` 是重要查询词，并提升标题或关键词中包含 `transformer` 的论文。

This strategy improves ranking quality for method-specific queries while avoiding over-reranking for generic queries.

---

## 6. 实验与评价 / Evaluation

系统构造了 5 个代表性测试查询，分别对应以下主题：

```text
diffusion super-resolution
transformer super-resolution
fluorescence microscopy super-resolution
diffusion image restoration
single image super-resolution
```

由于原型数据集规模较小，系统采用论文 `keywords` 字段作为弱相关标签。若论文的 `keywords` 字段包含对应主题，则认为该论文与查询相关。

评价指标包括：

- Precision@5；
- Recall@5；
- MRR。

The evaluation uses weak relevance labels derived from the keyword field. The metrics include Precision@5, Recall@5, and MRR.

当前平均实验结果如下：

```text
Method                 Precision@5    Recall@5    MRR
Vector                 0.92           0.3833      1.0000
Field-aware Hybrid     0.96           0.4000      0.9000
BM25                   0.72           0.3000      0.8667
Naive Hybrid           0.88           0.3667      0.8667
```

结果表明：

- 向量检索在 MRR 上表现最好，说明它能够稳定地将至少一个相关文档排在首位；
- 字段感知混合检索在 Precision@5 和 Recall@5 上表现最好，说明它能够在 Top-5 中返回更多相关论文；
- BM25 具有较好的可解释性，但容易受到领域通用词影响；
- 朴素 RRF 能够融合两类检索结果，但如果 BM25 排名存在噪声，也可能将泛相关文档提升。

---

## 7. 结果可视化 / Result Visualization

评价结果图保存在：

```text
outputs/retrieval_performance.png
```

详细评价表保存在：

```text
outputs/evaluation_details.csv
outputs/evaluation_summary.csv
```

---

## 8. 如何运行 / How to Run

### 8.1 创建 Conda 环境 / Create Conda Environment

```bash
conda create -n ir_hw3 python=3.10 -y
conda activate ir_hw3
```

### 8.2 安装依赖 / Install Dependencies

```bash
pip install -r requirements.txt
```

### 8.3 启动 Jupyter Notebook / Launch Jupyter Notebook

```bash
jupyter notebook
```

打开以下文件并依次运行所有 cell：

```text
notebooks/hybrid_paper_search_demo.ipynb
```

Open the notebook above and run all cells.

---

## 9. 主要依赖 / Dependencies

主要依赖包括：

```text
pandas
numpy
matplotlib
rank-bm25
sentence-transformers
faiss-cpu
scikit-learn
tqdm
```

Main dependencies include pandas, numpy, matplotlib, rank-bm25, sentence-transformers, faiss-cpu, scikit-learn, and tqdm.

---

## 10. 项目特点 / Highlights

本项目的主要特点包括：

1. 实现了完整的信息检索系统原型，而不是单纯调用大语言模型；
2. 同时包含关键词检索和语义检索；
3. 使用 RRF 融合不同检索器结果；
4. 针对论文检索场景设计了字段感知重排序；
5. 提供了量化评价指标和可视化结果；
6. 项目结构清晰，便于复现和展示。

Highlights:

1. A complete retrieval-oriented prototype rather than a pure LLM-based QA demo;
2. Both sparse and dense retrieval are implemented;
3. RRF is used for hybrid ranking;
4. Field-aware reranking is designed for scientific paper search;
5. Quantitative evaluation and visualization are provided;
6. The project is reproducible and easy to demonstrate.

---

## 11. 后续扩展 / Future Work

后续可以进一步扩展：

- 接入 Semantic Scholar、OpenAlex 或 Crossref，补全会议/期刊信息；
- 支持 PDF 全文解析，而不仅仅依赖标题和摘要；
- 引入更强的 embedding 模型或 reranker；
- 增加基于用户历史的个性化推荐；
- 将 Top-k 检索结果输入大语言模型，构建基于检索增强生成的论文问答模块。

需要强调的是，大语言模型问答模块应作为检索结果的组织和摘要生成层，而不是替代系统的核心检索与排序流程。

Future extensions may include full-text PDF parsing, stronger embedding models, cross-encoder reranking, personalized recommendation, and retrieval-augmented generation. However, the core system should remain focused on retrieval and ranking.

---

## 12. 说明 / Notes

本项目用于课程作业和学术演示。项目重点在于展示信息检索系统的核心流程，包括数据组织、索引构建、检索排序和效果评价。

This repository is intended for course assignment and academic demonstration purposes.
