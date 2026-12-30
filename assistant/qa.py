
"""HR assistant using handbook retrieval and a local or hosted LLM."""

from __future__ import annotations

import os
from pathlib import Path

from assistant.llm import chat
from assistant.retrieval import parse_sections, retrieve_sections

ROOT = Path(__file__).resolve().parents[1]


def handbook_path() -> Path:
    return Path(
        os.environ.get("HANDBOOK_PATH")
        or ROOT / "data" / "handbook.md"
    )


def load_handbook() -> str:
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found: run python data/generate.py --me <your email> first"
        )
    return path.read_text(encoding="utf-8")


def _ask_hr() -> dict:
    return {
        "answer": (
            "The current employee handbook does not provide enough "
            "information to answer this. Please ask HR."
        ),
        "section": None,
    }


def answer(question: str) -> dict:
    """Answer an employee question using current handbook evidence."""

    if not isinstance(question, str) or not question.strip():
        return _ask_hr()

    try:
        sections = parse_sections(load_handbook())

        if not sections:
            return _ask_hr()

        relevant_sections = retrieve_sections(
            question,
            sections,
            limit=2,
        )

        if not relevant_sections:
            return _ask_hr()

        # Retrieval determines the section, not the language model.
        best_section = relevant_sections[0]

        evidence = "\n\n".join(
            f"SECTION {section.number}: {section.title}\n"
            f"{section.content}"
            for section in relevant_sections
        )

        system_prompt = """
You are an employee HR policy assistant.

Answer the employee's question using ONLY the handbook evidence.

Rules:
1. Answer using ONLY the supplied handbook evidence.
2. Never invent policy details or use outside knowledge.
3. If evidence does not answer the question, reply:
   Please ask HR.
4. For multiple-part questions, answer only supported parts.
5. Use simple, clear English.
6. For yes/no questions, begin with a clear Yes or No
   whenever the evidence supports a definite answer.
7. Distinguish meeting end times from working hours.
   If the evidence says meetings end at a particular time,
   do not imply that employees stop working at that time.
   Include whether employees must remain working and reachable
   and whether the day is considered leave, if stated in the evidence.
8. Never give contradictory statements in the same answer.
9. If the policy distinguishes meeting hours from working
   hours, explain both accurately.
10. Include all directly relevant facts, conditions,
   limits, exceptions, and time periods.
11. Preserve important distinctions in the policy.
   For example, meeting end times are not necessarily
   the end of the employee's working day.
12. Do not omit relevant numerical details.
13. Do not add unrelated policy information.
14. Keep answers concise, preferably under 100 words.
15. Return only the answer text, without JSON or section numbers.
"""

        user_prompt = f"""
EMPLOYEE QUESTION:
{question}

HANDBOOK EVIDENCE:
{evidence}

ANSWER:
"""

        response = chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            max_tokens=120,
        )

        answer_text = response.strip()

        # Remove common answer prefixes if the model adds them.
        if answer_text.lower().startswith("answer:"):
            answer_text = answer_text[7:].strip()

        if not answer_text:
            return _ask_hr()

        # Unsupported answers must not cite a section.
        if "please ask hr" in answer_text.lower():
            return _ask_hr()

        if len(answer_text) > 799:
            answer_text = answer_text[:796].rstrip() + "..."

        return {
            "answer": answer_text,
            "section": f"{best_section.number} {best_section.title}",
        }

    except Exception:
        return _ask_hr()
