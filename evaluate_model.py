import argparse
import json
from datetime import datetime
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def load_prompts(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_expected(path: Path | None) -> dict[str, list[str]]:
    if path is None:
        return {}
    expected: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        question = obj.get("question", "")
        answers = [obj.get("answer", "")]
        answers.extend(obj.get("acceptable_answers", []) or [])
        expected[question] = [a for a in answers if a]
    return expected


def score_answer(answer: str, expected_answers: list[str]) -> int | None:
    if not expected_answers:
        return None
    return int(any(expected in answer for expected in expected_answers))


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a fine-tuned chat model on fixed prompts.")
    parser.add_argument("--model-dir", required=True, help="Path to the trained model directory.")
    parser.add_argument("--prompts", required=True, help="Text file with one prompt per line.")
    parser.add_argument("--output", required=True, help="JSONL file where generations will be saved.")
    parser.add_argument("--expected", default=None, help="Optional eval JSONL with question/answer fields.")
    parser.add_argument("--max-new-tokens", type=int, default=100)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()

    model_dir = Path(args.model_dir)
    prompts_path = Path(args.prompts)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(model_dir)
    dtype = torch.float16 if args.device == "cuda" else torch.float32
    model = AutoModelForCausalLM.from_pretrained(model_dir, torch_dtype=dtype)
    model.to(args.device)
    model.eval()

    prompts = load_prompts(prompts_path)
    expected = load_expected(Path(args.expected) if args.expected else None)
    records = []
    scored = 0
    correct = 0

    for prompt in prompts:
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer([text], return_tensors="pt").to(model.device)

        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )

        generated_ids = output_ids[0][inputs["input_ids"].shape[1] :]
        answer = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
        score = score_answer(answer, expected.get(prompt, []))
        if score is not None:
            scored += 1
            correct += score
        records.append(
            {
                "prompt": prompt,
                "answer": answer,
                "expected_answers": expected.get(prompt, []),
                "auto_score": score,
                "model_dir": str(model_dir),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
        print(f"\nQ: {prompt}\nA: {answer}")
        if score is not None:
            print(f"Score: {score}")

    with output_path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\nSaved {len(records)} generations to {output_path}")
    if scored:
        print(f"Auto accuracy: {correct}/{scored} = {correct / scored:.2%}")


if __name__ == "__main__":
    main()
