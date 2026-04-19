# RAG 检索问答

目标：脑筋急转弯是题库型任务，很多时候最可靠的方式不是让模型凭空生成，而是先从题库检索到相同或相似题目，再返回标准答案。

## 1. 知识库

当前知识库使用：

```text
F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_clean.jsonl
```

它来自数据管线清洗后的题库，包含：

```text
question
answer
explanation
source
quality_score
```

## 2. 单题检索

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\rag_retriever.py ask --kb F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_clean.jsonl --question "什么瓜不能吃？"
```

脚本会输出：

```text
答案是...
[matched_question] ...
[source] ...
```

## 3. RAG 自动评估

```powershell
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\rag_retriever.py eval --kb F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\riddles_clean.jsonl --eval F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\data\eval_riddles.jsonl --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\rag_eval.jsonl
```

如果评估题来自同一个 `riddles_clean.jsonl`，RAG 通常应该接近 100% 命中。这个结果不是模型泛化能力，而是检索题库能力。

## 4. RAG 和 SFT 怎么配合

建议路线：

```text
RAG：负责查到标准答案，解决“答对”。
SFT：负责学会稳定输出格式和解释风格，解决“答得像人”。
```

脑筋急转弯项目里，RAG 会比单纯微调更适合做实际可用系统。

后续可以做成：

```text
用户问题
  -> RAG 找相似题
  -> 如果相似度高，直接返回标准答案
  -> 如果相似度低，再让 Qwen 生成猜测答案
```

## 5. 当前结果

使用当前 500 条试跑生成的知识库：

```text
data/riddles_clean.jsonl
```

对当前评估集：

```text
data/eval_riddles.jsonl
```

RAG 检索结果：

```text
RAG accuracy: 50/50 = 100.00%
```

结果文件：

```text
eval_results/rag_eval.jsonl
```

注意：这个 100% 表示“评估题存在于知识库中时，检索能找回正确答案”。它不代表模型具备泛化推理能力。对于知识库没有覆盖的问题，例如当前 500 条知识库里没有的题，RAG 会提示相似度不足。
