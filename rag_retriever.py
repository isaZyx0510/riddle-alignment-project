import argparse
import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path


def normalize(text: str) -> str:
    text = text.strip()
    text = text.replace("\u3000", " ")
    text = re.sub(r"\s+", "", text)
    text = text.replace("?", "？")
    text = text.replace("!", "！")
    text = text.replace(",", "，")
    text = text.replace(":", "：")
    text = text.replace(";", "；")
    return text


def char_ngrams(text: str, n: int) -> set[str]:
    text = normalize(text)
    if len(text) <= n:
        return {text} if text else set()
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def answer_text(answer: str, explanation: str = "") -> str:
    answer = answer.strip()
    explanation = explanation.strip()
    if explanation:
        if explanation.startswith("因为"):
            return f"答案是{answer}。{explanation}"
        return f"答案是{answer}。因为{explanation}"
    return f"答案是{answer}。"


@dataclass
class Hit:
    question: str
    answer: str
    explanation: str
    score: float
    source: str

    @property
    def response(self) -> str:
        return answer_text(self.answer, self.explanation)


class RiddleRetriever:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.index = []
        for row in rows:
            question = row.get("question", "")
            self.index.append(
                {
                    "row": row,
                    "question_norm": normalize(question),
                    "bigrams": char_ngrams(question, 2),
                    "trigrams": char_ngrams(question, 3),
                }
            )

    @classmethod
    def from_jsonl(cls, path: Path) -> "RiddleRetriever":
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return cls(rows)

    def search(self, query: str, top_k: int = 5) -> list[Hit]:
        query_norm = normalize(query)
        q_bigrams = char_ngrams(query, 2)
        q_trigrams = char_ngrams(query, 3)
        scored = []

        for item in self.index:
            exact = 1.0 if item["question_norm"] == query_norm else 0.0
            seq = SequenceMatcher(None, query_norm, item["question_norm"]).ratio()
            bi = jaccard(q_bigrams, item["bigrams"])
            tri = jaccard(q_trigrams, item["trigrams"])
            score = max(exact, 0.45 * seq + 0.30 * bi + 0.25 * tri)
            row = item["row"]
            scored.append(
                Hit(
                    question=row.get("question", ""),
                    answer=row.get("answer", ""),
                    explanation=row.get("explanation", ""),
                    score=score,
                    source=row.get("source", ""),
                )
            )

        return sorted(scored, key=lambda hit: hit.score, reverse=True)[:top_k]


def run_ask(args: argparse.Namespace) -> None:
    retriever = RiddleRetriever.from_jsonl(Path(args.kb))
    hits = retriever.search(args.question, top_k=args.top_k)
    best = hits[0]
    if best.score < args.threshold:
        print(f"没有找到足够相似的题目。best_score={best.score:.3f}")
        return

    print(best.response)
    print(f"\n[retrieved_score={best.score:.3f}]")
    print(f"[matched_question] {best.question}")
    print(f"[source] {best.source}")
    if args.top_k > 1:
        print("\nTop hits:")
        for i, hit in enumerate(hits, 1):
            print(f"{i}. {hit.score:.3f} | {hit.question} -> {hit.answer}")


def run_eval(args: argparse.Namespace) -> None:
    retriever = RiddleRetriever.from_jsonl(Path(args.kb))
    eval_rows = [json.loads(line) for line in Path(args.eval).read_text(encoding="utf-8").splitlines() if line.strip()]
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    correct = 0
    records = []
    for row in eval_rows:
        question = row["question"]
        expected = row["answer"]
        best = retriever.search(question, top_k=1)[0]
        predicted = best.answer
        score = int(expected and expected in predicted)
        correct += score
        records.append(
            {
                "question": question,
                "expected": expected,
                "predicted": predicted,
                "response": best.response,
                "matched_question": best.question,
                "retrieval_score": best.score,
                "source": best.source,
                "auto_score": score,
            }
        )

    with output_path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    total = len(eval_rows)
    print(f"RAG accuracy: {correct}/{total} = {correct / total:.2%}" if total else "No eval rows.")
    print(f"Saved results to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Simple RAG retriever for Chinese brainteasers.")
    sub = parser.add_subparsers(required=True)

    ask = sub.add_parser("ask", help="Retrieve an answer for one question.")
    ask.add_argument("--kb", required=True, help="Knowledge base JSONL, usually data/riddles_clean.jsonl.")
    ask.add_argument("--question", required=True)
    ask.add_argument("--top-k", type=int, default=3)
    ask.add_argument("--threshold", type=float, default=0.55)
    ask.set_defaults(func=run_ask)

    ev = sub.add_parser("eval", help="Evaluate retrieval against eval_riddles.jsonl.")
    ev.add_argument("--kb", required=True)
    ev.add_argument("--eval", required=True)
    ev.add_argument("--output", required=True)
    ev.set_defaults(func=run_eval)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
