# 我的 Alignment Handbook 项目

这个目录专门放你的数据、配置和训练输出。不要直接改官方 `recipes/`，除非你是在复现实验。

推荐目录结构：

```text
my-alignment-project/
  data/
    sft_messages.jsonl
    dpo_preferences.jsonl
  configs/
    sft_tiny_gpt2.yaml
    sft_qwen_0_5b.yaml
  outputs/
```

## 1. 先从 SFT 开始

SFT 数据写在：

```text
F:\HUAWEI_Theise\TDL_C\alignment-handbook-learning\my-alignment-project\data\sft_messages.jsonl
```

如果你不想手工维护 `messages`，优先看：

```text
F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\DATA_PIPELINE_GUIDE.md
```

如果你想直接检索题库里的正确答案，看：

```text
F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project\RAG_GUIDE.md
```

每一行是一条 JSON，格式是：

```json
{"messages":[{"role":"user","content":"你的问题"},{"role":"assistant","content":"你的理想回答"}]}
```

多轮对话也可以：

```json
{"messages":[{"role":"system","content":"你是一个通信系统方向的科研助手。"},{"role":"user","content":"解释 MIMO-OFDM 信道估计。"},{"role":"assistant","content":"MIMO-OFDM 信道估计的目标是..."},{"role":"user","content":"它和导频设计有什么关系？"},{"role":"assistant","content":"导频设计决定了接收端可观测到的信道信息..."}]}
```

## 2. 不要把这些东西写进训练数据

训练数据里尽量不要放：

- 空泛回答，比如“这是一个很复杂的问题”。
- 明显错误的公式和结论。
- 版权来源不清的大段复制文本。
- 带个人隐私、账号、密钥、未公开数据的信息。
- 你不希望模型模仿的语气。

SFT 的本质是“模仿示范答案”。你喂进去的答案风格，模型会学。

## 3. 推荐第一批数据规模

第一轮不要贪多：

- 先写 20-50 条高质量 `messages`。
- 每条回答控制在 100-500 中文字。
- 覆盖 3-5 个主题，例如：
  - MIMO-OFDM 基础概念
  - 导频设计
  - 稀疏信道估计
  - 干扰/低信噪比鲁棒性
  - 深度学习辅助信道估计

第一轮目标不是训练出强模型，而是跑通你的个人数据管线。

## 4. 运行 tiny smoke test

先用极小模型验证流程：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook
.\handbook\Scripts\Activate.ps1
$env:PYTHONPATH='F:\HUAWEI_Theise\alignment-handbook-learning\alignment-handbook\src'
python scripts\sft.py --config F:\HUAWEI_Theise\TDL_C\alignment-handbook-learning\my-alignment-project\configs\sft_tiny_gpt2.yaml
```

如果这一步成功，说明你的本地 JSONL 数据格式、配置、训练入口都通了。

## 5. 再换成真正的小模型

tiny-gpt2 只是工程测试。真正做中文/科研问答，可以再试：

```text
Qwen/Qwen2.5-0.5B-Instruct
```

对应配置是：

```text
F:\HUAWEI_Theise\TDL_C\alignment-handbook-learning\my-alignment-project\configs\sft_qwen_0_5b.yaml
```

注意：0.5B 已经比 tiny-gpt2 大很多。8GB 显存上建议先用很小的 `max_seq_length` 和 batch size。

## 6. DPO 放到第二阶段

等 SFT 跑通后，再准备偏好数据：

```text
F:\HUAWEI_Theise\TDL_C\alignment-handbook-learning\my-alignment-project\data\dpo_preferences.jsonl
```

格式是：

```json
{"chosen":[{"role":"user","content":"问题"},{"role":"assistant","content":"更好的回答"}],"rejected":[{"role":"user","content":"问题"},{"role":"assistant","content":"较差的回答"}]}
```

DPO 的作用不是教模型“知道什么”，而是教模型“更偏好哪种回答”。
