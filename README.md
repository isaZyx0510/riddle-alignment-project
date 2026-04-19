# Riddle Alignment Project

一个基于 Hugging Face Alignment Handbook 的中文脑筋急转弯微调与检索项目。

这个项目的目标不是训练一个通用大模型，而是探索一个小型、可复现的脑筋急转弯问答系统：

- 用 SFT 让模型学习脑筋急转弯的回答格式和推理风格。
- 用数据管线自动导入、清洗、质检和生成训练数据。
- 用固定评估集检查模型是否真的变好。
- 用轻量 RAG 从题库中检索标准答案，作为可用系统的兜底能力。

## Project Structure

```text
my-alignment-project/
  configs/
    sft_qwen_0_5b.yaml        # Qwen2.5-0.5B-Instruct SFT 配置
    sft_tiny_gpt2.yaml        # tiny-gpt2 smoke test 配置
  data/
    raw/                      # 合法书稿或原始文本可放这里
    riddles_raw.jsonl         # 原始导入题库
    riddles_clean.jsonl       # 清洗、去重、评分后的题库
    sft_messages.jsonl        # 自动生成的 SFT messages
    eval_riddles.jsonl        # 固定评估集，含标准答案
    data_quality_report.md    # 自动质量报告
  eval_results/               # 自动评测结果，默认不提交
  outputs/                    # 训练输出和模型权重，默认不提交
  data_pipeline.py            # 数据导入、清洗、质检、拆分、生成 messages
  evaluate_model.py           # 加载微调模型并评测固定问题
  rag_retriever.py            # 轻量 RAG 检索器
  eval_prompts.txt            # 固定评估问题
```

## What Gets Tracked

本仓库适合提交：

- Python 脚本
- YAML 配置
- Markdown 文档
- 小型 JSONL 数据

不建议提交：

- `outputs/`
- `model.safetensors`
- `training_args.bin`
- Hugging Face 缓存
- 大型 PDF/EPUB/TXT 书稿
- 未授权书籍原文

这些内容已经在 `.gitignore` 中默认忽略。

## Environment

本项目依赖父目录中的 Alignment Handbook 环境。

推荐目录结构：

```text
alignment-handbook-learning/
  alignment-handbook/
  my-alignment-project/
```

激活环境：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
```

本机已验证的主要版本：

```text
Python 3.11.9
torch 2.6.0+cu126
transformers 4.53.3
datasets 4.8.4
trl 0.19.1
accelerate 1.13.0
peft 0.19.1
```

## Data Pipeline

### Import 500 Brainteasers

从 Hugging Face 数据集导入前 500 条脑筋急转弯：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data_pipeline.py import-hf --dataset ShakaRover/ChineseDatasets --config brainteasers --split train --limit 500 --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_raw.jsonl
```

### Clean And Build

自动清洗、去重、质量评分、拆分训练集和评估集：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data_pipeline.py build --inputs F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_raw.jsonl --project-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project --min-score 70 --eval-size 50
```

当前 500 条试跑结果：

```text
Raw: 500
Kept after dedupe/quality: 432
Train messages: 382
Eval riddles: 50
```

质量检查包括：

- JSONL/TXT 解析
- 中文标点和空格归一化
- 空问题/空答案检查
- 问题长度检查
- 答案长度检查
- 坏表达检查，例如“不确定”“也可能”“不太对”
- 精确去重
- 同题不同答案冲突检测
- 自动生成 `messages`
- 自动生成固定评估题

详细说明见：

```text
DATA_PIPELINE_GUIDE.md
```

## SFT Training

训练 Qwen2.5-0.5B-Instruct：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
$env:PYTHONPATH='F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook\src'

python scripts\sft.py --config F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\configs\sft_qwen_0_5b.yaml
```

当前配置使用：

```text
Qwen/Qwen2.5-0.5B-Instruct
```

这是 Qwen 官方已经训练好的小型指令模型。本项目在它的基础上继续做 SFT。

建议实验顺序：

1. 用 `max_steps=5` 做 smoke test。
2. 数据管线稳定后改成 `max_steps=100`。
3. 观察固定评估集命中率，而不是只看 train loss。

## Evaluation

使用固定问题评测微调模型：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\evaluate_model.py --model-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\outputs\qwen-0.5b-sft-test --prompts F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_prompts.txt --expected F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\eval_riddles.jsonl --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\qwen-0.5b-sft-test.jsonl
```

自动评分规则：

```text
如果模型回答中包含标准答案，记 1 分；否则 0 分。
```

这个评分很简单，但适合做第一版 baseline。

详细说明见：

```text
EVALUATION_GUIDE.md
```

## RAG Retrieval

脑筋急转弯是题库型任务。SFT 可以训练模型的回答风格，但如果目标是“答对题库里的题”，RAG 会更可靠。

单题检索：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\rag_retriever.py ask --kb F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_clean.jsonl --question "什么时候太阳会打从西边升起？"
```

RAG 评估：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\rag_retriever.py eval --kb F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_clean.jsonl --eval F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\eval_riddles.jsonl --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\rag_eval.jsonl
```

当前 500 条试跑知识库在评估集上：

```text
RAG accuracy: 50/50 = 100.00%
```

注意：这个结果表示评估题存在于知识库时，检索可以找回正确答案。它不代表模型具备泛化推理能力。

详细说明见：

```text
RAG_GUIDE.md
```

## Recommended Roadmap

```text
1. 导入 Hugging Face brainteasers 前 500 条，跑通数据管线。
2. 用 Qwen2.5-0.5B-Instruct 做 SFT smoke test。
3. 用固定评估集记录模型命中率。
4. 把 max_steps 提到 100 或 300，观察提升。
5. 导入完整 3.65k 条 brainteasers。
6. 比较纯 SFT、纯 RAG、SFT + RAG 的效果。
7. 后续可考虑 DPO，把模型错误回答作为 rejected，标准答案作为 chosen。
```

## GitHub Workflow

初始化后，日常提交：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project
git status
git add .
git commit -m "Update riddle alignment project"
git push
```

模型权重和训练输出不建议用普通 GitHub 仓库保存。需要分享模型时，优先考虑 Hugging Face Hub。

详细说明见：

```text
GIT_WORKFLOW.md
```

## Notes

- 请只使用你有权使用的数据。
- 如果从书籍中抽取数据，不要把未授权书籍原文上传到公开仓库。
- 小模型适合学习流程和快速实验，不适合期待强泛化能力。
- 对脑筋急转弯这种题库型任务，RAG 往往是实际可用系统的关键组件。
