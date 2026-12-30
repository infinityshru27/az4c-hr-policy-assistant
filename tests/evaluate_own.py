
"""Evaluate the HR assistant against our 20-question test set."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from assistant.qa import answer

QUESTIONS_FILE = ROOT / "tests" / "own_questions.json"
RESULTS_FILE = ROOT / "tests" / "own_results.json"


def normalize(text):
    """Normalize text for case-insensitive fact matching."""
    return re.sub(r"\s+", " ", text.lower()).strip()


def evaluate():
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    results = []

    print(f"Evaluating {len(questions)} questions...\n", flush=True)

    for index, item in enumerate(questions, start=1):
        question = item["question"]

        print(f"[{index}/{len(questions)}] {question}", flush=True)

        try:
            response = answer(question)
        except Exception as error:
            response = {
                "answer": f"Evaluation error: {error}",
                "section": None,
            }

        answer_text = response.get("answer", "")
        actual_section = response.get("section")
        should_refuse = item["should_refuse"]

        section_correct = actual_section == item["expected_section"]

        actually_refused = "please ask hr" in answer_text.lower()
        refusal_correct = actually_refused == should_refuse

        expected_facts = item["expected_facts"]

        if should_refuse:
            fact_correct = refusal_correct
            matched_facts = []
        else:
            normalized_answer = normalize(answer_text)
            matched_facts = [
                fact
                for fact in expected_facts
                if normalize(fact) in normalized_answer
            ]
            fact_correct = len(matched_facts) == len(expected_facts)

        result = {
            "question": question,
            "expected_section": item["expected_section"],
            "actual_section": actual_section,
            "answer": answer_text,
            "expected_facts": expected_facts,
            "matched_facts": matched_facts,
            "should_refuse": should_refuse,
            "section_correct": section_correct,
            "refusal_correct": refusal_correct,
            "fact_correct": fact_correct,
        }

        results.append(result)

        print(f"   Answer: {answer_text}")
        print(f"   Section correct: {section_correct}")
        print(f"   Refusal correct: {refusal_correct}")
        print(f"   Fact correct: {fact_correct}\n")

        RESULTS_FILE.write_text(
            json.dumps(results, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    supported_results = [
        r for r in results if not r["should_refuse"]
    ]

    refusal_results = [
        r for r in results if r["should_refuse"]
    ]

    def accuracy(items, key):
        return sum(r[key] for r in items) / len(items) * 100

    print("=" * 50)
    print("EVALUATION FINISHED")
    print(f"Results saved to: {RESULTS_FILE}")
    print("=" * 50)

    print(
        f"Section accuracy: {accuracy(results, 'section_correct'):.1f}%"
    )
    print(
        f"Supported-answer fact accuracy: "
        f"{accuracy(supported_results, 'fact_correct'):.1f}%"
    )
    print(
        f"Unsupported-question refusal accuracy: "
        f"{accuracy(refusal_results, 'refusal_correct'):.1f}%"
    )


if __name__ == "__main__":
    evaluate()
