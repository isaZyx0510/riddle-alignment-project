# 自动数据管线

目标：不要手写 `messages`，而是从书稿或公开数据集生成训练数据，并自动做质量检查。

## 1. 推荐数据流

```text
公开数据集 / 合法书稿
  -> data/riddles_raw.jsonl
  -> 自动清洗、去重、质量评分、冲突检测
  -> data/riddles_clean.jsonl
  -> data/sft_messages.jsonl
  -> data/eval_riddles.jsonl
  -> eval_prompts.txt
```

## 2. 从 Hugging Face 数据集导入

我找到了一个可直接用 `datasets` 加载的公开 Hugging Face 数据集：

```text
ShakaRover/ChineseDatasets
subset: brainteasers
rows: about 3.65k
columns: instruction, input, output
```

先导入前 500 条试验：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data_pipeline.py import-hf --dataset ShakaRover/ChineseDatasets --config brainteasers --split train --limit 500 --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_raw.jsonl
```

再生成训练数据和评估集：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data_pipeline.py build --inputs F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_raw.jsonl --project-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project --min-score 70 --eval-size 50
```

这会覆盖生成：

```text
data/sft_messages.jsonl
data/eval_riddles.jsonl
eval_prompts.txt
data/data_quality_report.md
```

## 3. 从书稿导入

把你合法获得的 TXT/Markdown 书稿放到：

```text
data/raw/book.txt
```

推荐格式之一：

```text
问题：什么瓜不能吃？
答案：傻瓜

问题：什么门永远关不上？
答案：球门
```

然后运行：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data_pipeline.py build --inputs F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\raw\book.txt --project-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project --min-score 70 --eval-size 50
```

## 4. 自动质量检查包含什么

当前脚本会做：

```text
JSONL/TXT 解析
中文标点和空格归一化
问题/答案字段检查
问题长度检查
答案长度检查
解释长度检查
坏表达检查：不确定、也可能、不太对、标准答案通常等
精确去重
同题不同答案冲突检测
质量分 quality_score
训练集/评估集拆分
messages 自动生成
```

质量报告在：

```text
data/data_quality_report.md
```

## 5. 自动评测

如果管线生成了 `data/eval_riddles.jsonl`，可以自动算答案命中率：

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\evaluate_model.py --model-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\outputs\qwen-0.5b-sft-test --prompts F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_prompts.txt --expected F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\eval_riddles.jsonl --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\qwen-0.5b-sft-test.jsonl
```

自动分数的规则很简单：

```text
如果模型回答里包含标准答案，记 1 分；否则 0 分。
```

这不完美，但足够做第一版 baseline。

## 6. 当前 500 条试跑结果

已完成一次 `ShakaRover/ChineseDatasets` 的 `brainteasers` 子集前 500 条试跑：

```text
Raw: 500
Kept after dedupe/quality: 432
Train messages: 382
Eval riddles: 50
```

生成文件：

```text
data/riddles_raw.jsonl
data/riddles_clean.jsonl
data/sft_messages.jsonl
data/eval_riddles.jsonl
data/data_quality_report.md
eval_prompts.txt
```

质量报告里主要问题：

```text
empty_answer: 66
not_question_like: 27
question_too_short: 1
uncertain_or_noisy_answer: 1
```

下一步建议先用这 382 条训练样本训练 Qwen 0.5B，并把：

```yaml
max_steps: 5
```

改成：

```yaml
max_steps: 100
```

训练结束后，用 `data/eval_riddles.jsonl` 自动评测命中率。
