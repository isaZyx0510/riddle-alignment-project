# 固定问题评测方法

目标：每次训练后，用同一批问题检查模型有没有进步。

## 1. 固定问题在哪里

问题文件：

```text
F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_prompts.txt
```

当前问题：

```text
什么东西越洗越脏？
什么门永远关不上？
什么东西打破了大家都叫好？
什么瓜不能吃？
什么东西有脚却不会走路？
什么东西越吃越饿？
```

你可以继续往这个文件里添加问题，每行一个。

如果你使用 `data_pipeline.py`，这个文件会从 `data/eval_riddles.jsonl` 自动生成，不建议手动改。

## 2. 运行评测

在 PowerShell 里运行：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
python F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\evaluate_model.py --model-dir F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\outputs\qwen-0.5b-sft-test --prompts F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_prompts.txt --output F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\qwen-0.5b-sft-test.jsonl
```

脚本会把每个问题的回答打印出来，也会保存到：

```text
F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\eval_results\qwen-0.5b-sft-test.jsonl
```

## 3. 怎么评价答案

建议用 0-2 分：

```text
2 分：答案正确，解释自然，格式稳定。
1 分：答案接近，但解释牵强或格式不稳定。
0 分：答案错误、胡编、跑题。
```

例如：

```text
问题：什么瓜不能吃？
好答案：答案是傻瓜。因为“傻瓜”不是水果，所以不能吃。
坏答案：答案是西瓜。因为西瓜吃多了不好。
```

## 4. 每轮训练后要记录什么

每轮记录四件事：

```text
训练样本数
max_steps
train_loss
固定问题总分
```

例如：

```text
第 1 轮：35 条，max_steps=5，train_loss=2.4177，固定题 1/12
第 2 轮：35 条，max_steps=50，train_loss=？，固定题 ?/12
```

这样你会知道模型是真的变好了，还是只是 loss 下降。
