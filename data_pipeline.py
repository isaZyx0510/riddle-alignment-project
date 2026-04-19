import argparse
import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable


BAD_MARKERS = [
    "不确定",
    "不太对",
    "也可能",
    "可能是",
    "更常见",
    "标准答案通常",
    "不准确",
    "不算",
]


@dataclass
class Riddle:
    question: str
    answer: str
    explanation: str = ""
    category: str = "脑筋急转弯"
    source: str = ""
    quality_score: int = 100
    quality_flags: list[str] | None = None


def normalize_text(text: str) -> str:
    text = text.strip()
    text = text.replace("\u3000", " ")
    text = re.sub(r"\s+", " ", text)
    text = text.replace("?", "？")
    text = text.replace("!", "！")
    text = text.replace(",", "，")
    text = text.replace(":", "：")
    text = text.replace(";", "；")
    return text.strip()


def strip_prefix(text: str) -> str:
    text = normalize_text(text)
    text = re.sub(r"^(问题|题目|谜题|问|Q|q)\s*[:：]\s*", "", text)
    text = re.sub(r"^(答案|谜底|答|A|a)\s*[:：]\s*", "", text)
    return text.strip()


def split_answer_explanation(raw_answer: str) -> tuple[str, str]:
    raw_answer = strip_prefix(raw_answer)
    raw_answer = re.sub(r"^答案是\s*", "", raw_answer)
    raw_answer = re.sub(r"^答案[:：]\s*", "", raw_answer)

    for marker in ["。因为", "，因为", " 因为", "因为"]:
        if marker in raw_answer:
            left, right = raw_answer.split(marker, 1)
            answer = left.strip(" 。，“”\"'")
            explanation = "因为" + right.strip()
            return answer, explanation

    return raw_answer.strip(" 。，“”\"'"), ""


def make_assistant_answer(riddle: Riddle) -> str:
    answer = normalize_text(riddle.answer)
    explanation = normalize_text(riddle.explanation)
    if explanation:
        if explanation.startswith("因为"):
            return f"答案是{answer}。{explanation}"
        return f"答案是{answer}。因为{explanation}"
    return f"答案是{answer}。"


def parse_jsonl(path: Path) -> list[Riddle]:
    riddles = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        obj = json.loads(line)

        if "messages" in obj:
            messages = obj["messages"]
            user = next((m["content"] for m in messages if m.get("role") == "user"), "")
            assistant = next((m["content"] for m in reversed(messages) if m.get("role") == "assistant"), "")
            answer, explanation = split_answer_explanation(assistant)
            riddles.append(
                Riddle(
                    question=strip_prefix(user),
                    answer=answer,
                    explanation=explanation,
                    source=f"{path.name}:{line_no}",
                )
            )
        else:
            question = obj.get("question") or obj.get("input") or obj.get("prompt") or ""
            raw_answer = obj.get("answer") or obj.get("output") or obj.get("response") or ""
            answer, explanation = split_answer_explanation(raw_answer)
            riddles.append(
                Riddle(
                    question=strip_prefix(question),
                    answer=answer,
                    explanation=normalize_text(obj.get("explanation", explanation)),
                    category=obj.get("category", "脑筋急转弯"),
                    source=obj.get("source", f"{path.name}:{line_no}"),
                )
            )
    return riddles


def parse_text(path: Path) -> list[Riddle]:
    text = path.read_text(encoding="utf-8")
    lines = [normalize_text(line) for line in text.splitlines() if normalize_text(line)]
    riddles: list[Riddle] = []

    # Pattern: 谜题: ... 谜底: ...
    joined = "\n".join(lines)
    pair_pattern = re.compile(
        r"(?:问题|题目|谜题|问|Q)\s*[:：]\s*(?P<q>.+?)\n(?:答案|谜底|答|A)\s*[:：]\s*(?P<a>.+?)(?=\n(?:问题|题目|谜题|问|Q)\s*[:：]|\Z)",
        re.S,
    )
    for match in pair_pattern.finditer(joined):
        answer, explanation = split_answer_explanation(match.group("a"))
        riddles.append(
            Riddle(
                question=strip_prefix(match.group("q")),
                answer=answer,
                explanation=explanation,
                source=path.name,
            )
        )

    if riddles:
        return riddles

    # Fallback: alternating lines, question then answer.
    i = 0
    while i + 1 < len(lines):
        q = strip_prefix(lines[i])
        a = strip_prefix(lines[i + 1])
        if q and a:
            answer, explanation = split_answer_explanation(a)
            riddles.append(Riddle(question=q, answer=answer, explanation=explanation, source=path.name))
        i += 2

    return riddles


def load_riddles(paths: Iterable[Path]) -> list[Riddle]:
    riddles: list[Riddle] = []
    for path in paths:
        if path.suffix.lower() == ".jsonl":
            riddles.extend(parse_jsonl(path))
        elif path.suffix.lower() in [".txt", ".md"]:
            riddles.extend(parse_text(path))
    return riddles


def quality_check(riddle: Riddle) -> Riddle:
    flags: list[str] = []
    q = normalize_text(riddle.question)
    a = normalize_text(riddle.answer)
    e = normalize_text(riddle.explanation)

    if not q:
        flags.append("empty_question")
    if not a:
        flags.append("empty_answer")
    if len(q) < 4:
        flags.append("question_too_short")
    if len(q) > 120:
        flags.append("question_too_long")
    if len(a) > 60:
        flags.append("answer_too_long")
    if len(e) > 160:
        flags.append("explanation_too_long")
    if any(marker in a or marker in e for marker in BAD_MARKERS):
        flags.append("uncertain_or_noisy_answer")
    if "？" not in q and not re.search(r"(猜|什么|为什么|哪|谁|几|何)", q):
        flags.append("not_question_like")
    if q == a:
        flags.append("question_equals_answer")

    score = 100
    penalties = {
        "empty_question": 100,
        "empty_answer": 100,
        "question_too_short": 20,
        "question_too_long": 20,
        "answer_too_long": 25,
        "explanation_too_long": 15,
        "uncertain_or_noisy_answer": 35,
        "not_question_like": 10,
        "question_equals_answer": 80,
    }
    for flag in flags:
        score -= penalties.get(flag, 10)

    riddle.question = q
    riddle.answer = a
    riddle.explanation = e
    riddle.quality_score = max(score, 0)
    riddle.quality_flags = flags
    return riddle


def dedupe_and_find_conflicts(riddles: list[Riddle]) -> tuple[list[Riddle], dict[str, list[str]]]:
    by_question: dict[str, list[Riddle]] = defaultdict(list)
    for riddle in riddles:
        by_question[riddle.question].append(riddle)

    cleaned: list[Riddle] = []
    conflicts: dict[str, list[str]] = {}
    for question, group in by_question.items():
        answers = sorted({r.answer for r in group if r.answer})
        best = sorted(group, key=lambda r: (r.quality_score, len(r.explanation)), reverse=True)[0]
        cleaned.append(best)
        if len(answers) > 1:
            conflicts[question] = answers
    return cleaned, conflicts


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_report(path: Path, raw_count: int, clean: list[Riddle], conflicts: dict[str, list[str]], min_score: int) -> None:
    flag_counts: dict[str, int] = defaultdict(int)
    for riddle in clean:
        for flag in riddle.quality_flags or []:
            flag_counts[flag] += 1

    kept = [r for r in clean if r.quality_score >= min_score]
    lines = [
        "# 数据质量报告",
        "",
        f"- 原始样本数：{raw_count}",
        f"- 去重后样本数：{len(clean)}",
        f"- 质量阈值：{min_score}",
        f"- 保留样本数：{len(kept)}",
        f"- 冲突问题数：{len(conflicts)}",
        "",
        "## 质量标记统计",
        "",
    ]
    if flag_counts:
        for flag, count in sorted(flag_counts.items(), key=lambda x: (-x[1], x[0])):
            lines.append(f"- {flag}: {count}")
    else:
        lines.append("- 无")

    lines.extend(["", "## 答案冲突样例", ""])
    if conflicts:
        for question, answers in list(conflicts.items())[:20]:
            lines.append(f"- {question}: {' / '.join(answers)}")
    else:
        lines.append("- 无")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_messages(riddles: list[Riddle]) -> list[dict]:
    rows = []
    for riddle in riddles:
        rows.append(
            {
                "messages": [
                    {"role": "user", "content": riddle.question},
                    {"role": "assistant", "content": make_assistant_answer(riddle)},
                ]
            }
        )
    return rows


def import_hf(args: argparse.Namespace) -> None:
    from datasets import load_dataset

    ds = load_dataset(args.dataset, args.config, split=args.split)
    if args.limit:
        ds = ds.select(range(min(args.limit, len(ds))))

    rows = []
    for i, item in enumerate(ds):
        question = item.get(args.question_col, "")
        answer = item.get(args.answer_col, "")
        if not question or not answer:
            continue
        rows.append(
            {
                "question": normalize_text(str(question)),
                "answer": normalize_text(str(answer)),
                "category": "脑筋急转弯",
                "source": f"{args.dataset}/{args.config}/{args.split}:{i}",
            }
        )

    write_jsonl(Path(args.output), rows)
    print(f"Imported {len(rows)} rows to {args.output}")


def run_pipeline(args: argparse.Namespace) -> None:
    input_paths = [Path(p) for p in args.inputs]
    raw = load_riddles(input_paths)
    checked = [quality_check(r) for r in raw]
    deduped, conflicts = dedupe_and_find_conflicts(checked)
    kept = [r for r in deduped if r.quality_score >= args.min_score]
    random.Random(args.seed).shuffle(kept)

    eval_size = min(args.eval_size, max(len(kept) // 5, 0))
    eval_riddles = kept[:eval_size]
    train_riddles = kept[eval_size:]

    project_dir = Path(args.project_dir)
    write_jsonl(project_dir / "data" / "riddles_clean.jsonl", [asdict(r) for r in kept])
    write_jsonl(project_dir / "data" / "sft_messages.jsonl", build_messages(train_riddles))
    write_jsonl(project_dir / "data" / "eval_riddles.jsonl", [asdict(r) for r in eval_riddles])
    (project_dir / "eval_prompts.txt").write_text(
        "\n".join(r.question for r in eval_riddles) + ("\n" if eval_riddles else ""),
        encoding="utf-8",
    )
    write_report(project_dir / "data" / "data_quality_report.md", len(raw), deduped, conflicts, args.min_score)

    print(f"Raw: {len(raw)}")
    print(f"Kept after dedupe/quality: {len(kept)}")
    print(f"Train messages: {len(train_riddles)}")
    print(f"Eval riddles: {len(eval_riddles)}")
    print(f"Report: {project_dir / 'data' / 'data_quality_report.md'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build riddle SFT data from books or public datasets.")
    sub = parser.add_subparsers(required=True)

    hf = sub.add_parser("import-hf", help="Import a Hugging Face dataset into structured riddles JSONL.")
    hf.add_argument("--dataset", default="ShakaRover/ChineseDatasets")
    hf.add_argument("--config", default="brainteasers")
    hf.add_argument("--split", default="train")
    hf.add_argument("--question-col", default="input")
    hf.add_argument("--answer-col", default="output")
    hf.add_argument("--limit", type=int, default=0)
    hf.add_argument("--output", required=True)
    hf.set_defaults(func=import_hf)

    pipe = sub.add_parser("build", help="Clean, score, split, and build SFT/eval files.")
    pipe.add_argument("--project-dir", default=str(Path(__file__).parent))
    pipe.add_argument("--inputs", nargs="+", required=True)
    pipe.add_argument("--min-score", type=int, default=70)
    pipe.add_argument("--eval-size", type=int, default=50)
    pipe.add_argument("--seed", type=int, default=42)
    pipe.set_defaults(func=run_pipeline)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
