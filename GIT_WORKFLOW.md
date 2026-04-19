# GitHub 保存与协作流程

这个项目可以推到 GitHub，但建议只推：

- 代码：`*.py`
- 配置：`configs/*.yaml`
- 文档：`*.md`
- 小型结构化数据：例如 `data/riddles_clean.jsonl`、`data/sft_messages.jsonl`

不建议用普通 Git 推：

- `outputs/`
- `model.safetensors`
- `training_args.bin`
- Hugging Face 缓存
- 大型 PDF/EPUB/TXT 书稿

这些大文件更适合放 Hugging Face Hub、Git LFS、网盘，或只保留在本地。

## 第一次推到 GitHub

在 PowerShell 里：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project
git init
git add .
git commit -m "Initial riddle alignment project"
git branch -M main
git remote add origin https://github.com/你的用户名/你的仓库名.git
git push -u origin main
```

如果你用 SSH：

```powershell
git remote add origin git@github.com:你的用户名/你的仓库名.git
```

## 每次修改后怎么保存

你在本地改文件后：

```powershell
cd F:\HUAWEI_Theise\alignment-handbook-learning\my-alignment-project
git status
git add .
git commit -m "Update data pipeline and configs"
git push
```

## 需要每次重新拉下来吗？

同一台电脑上不需要。

你已经有本地目录了，每次就是：

```text
本地修改 -> commit -> push
```

只有这些情况才需要 `git pull`：

- 你在 GitHub 网页上改了文件。
- 你在另一台电脑上 push 了新改动。
- 其他人也在同一个仓库里提交了改动。

那你在本机开始工作前运行：

```powershell
git pull
```

## 换一台电脑怎么做

第一次到新电脑：

```powershell
git clone https://github.com/你的用户名/你的仓库名.git
cd 你的仓库名
```

之后也是：

```text
git pull -> 修改 -> commit -> push
```

## 模型权重怎么备份

如果你想保存训练好的模型，不建议普通 GitHub 仓库直接放 `model.safetensors`。

可选方案：

1. Hugging Face Hub：最适合模型和数据集。
2. Git LFS：可以保存大文件，但要注意 GitHub LFS 免费额度。
3. 本地硬盘/网盘：最简单。

现阶段建议：

```text
GitHub 保存项目代码、配置、数据管线
本地保存 outputs/
需要分享模型时再用 Hugging Face Hub
```
