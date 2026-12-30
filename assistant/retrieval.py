
"""Section-aware parsing and retrieval for the employee handbook."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Section:
    number: str
    title: str
    content: str

    @property
    def searchable_text(self) -> str:
        return f"{self.number} {self.title}\n{self.content}"


def parse_sections(handbook: str) -> list[Section]:
    """Split the current handbook into numbered subsections.

    Excludes Appendix A because it contains superseded policies.
    Keeps complete section content, including tables.
    """

    # Remove the superseded-policy appendix and everything after it.
    # This prevents old policy text from being attached to section 25.3.
    handbook = re.split(
        r"(?im)^##\s+Appendix\s+A\s*:",
        handbook,
        maxsplit=1,
    )[0]

    sections = []
    current_number = None
    current_title = None
    current_lines = []

    def save_current():
        if current_number is not None:
            sections.append(
                Section(
                    number=current_number,
                    title=current_title,
                    content="\n".join(current_lines).strip(),
                )
            )

    for line in handbook.splitlines():
        heading = re.match(
            r"^###\s+(\d+\.\d+)\s+(.+?)\s*$",
            line,
        )

        if heading:
            save_current()
            current_number = heading.group(1)
            current_title = heading.group(2)
            current_lines = []
        elif current_number is not None:
            current_lines.append(line)

    save_current()
    return sections



def tokenize(text: str) -> set[str]:
    """Convert text into meaningful lowercase searchable words."""

    stop_words = {
        "a", "an", "the", "is", "are", "was", "were",
        "do", "does", "did", "from", "to", "in", "on",
        "at", "for", "of", "my", "your", "i", "we",
        "you", "me", "it", "this", "that", "there",
        "how", "what", "when", "where", "who", "which",
        "can", "could", "would", "should", "will", "be",
        "get", "have", "has", "had", "and", "or", "but",
        "about", "any", "all", "please", "tell", "explain",
        "office","free","company", "provide", "provides", "provided",
        "employees", "employee", "their",
        "each", "many", "every", 
    }

    words = set(re.findall(r"[a-z0-9]+", text.lower()))

    return words - stop_words


def retrieve_sections(
    question: str,
    sections: list[Section],
    limit: int = 4,
) -> list[Section]:
    """Rank handbook sections using keyword and heading relevance."""

    question_words = tokenize(question)

    synonyms = {
        "vacation": {"leave"},
        "leaves": {"leave"},
        "holiday": {"leave", "holidays"},
        "wfh": {"work", "home", "hybrid"},
        "remote": {"work", "home"},
        "salary": {"pay", "payroll"},
        "parents": {"parent"},
        "mother": {"maternity"},
        "father": {"paternity"},
        "quit": {"resignation", "notice"},
        "resign": {"resignation", "notice"},
        "laptop": {"computer", "memory"},
        "ram": {"memory"},
        "hotel": {"accommodation", "allowance"},
        "manager": {"g4"},
       
    }

    expanded_words = set(question_words)

    for word in question_words:
        expanded_words.update(synonyms.get(word, set()))

    normalized_question = " ".join(question.lower().split())
    scored = []

    for section in sections:
        title = section.title.lower()
        content = section.content.lower()

        title_words = tokenize(title)
        content_words = tokenize(content)

        title_matches = expanded_words & title_words
        content_matches = expanded_words & content_words

        all_matches = title_matches | content_matches

        score = 2 * len(content_matches)
        score += 5 * len(title_matches)

       # Generic policy words cannot establish relevance by themselves.
        generic_terms = {
            "pay", "payment", "expense", "expenses",
            "claim", "claims", "allowance", "insurance",
        }

        # Only specific title matches can qualify as unique.
        specific_title_matches = title_matches - generic_terms

        unique_title_match = (
            len(specific_title_matches) >= 1
            and sum(
                1
        for candidate in sections
        if specific_title_matches & tokenize(candidate.title)
    ) == 1
)

        specific_matches = all_matches - generic_terms

        # Accept a section when:
        # 1. A question has a unique title match, or
        # 2. At least two matching terms exist, including a specific term.
        if not unique_title_match and (
            len(all_matches) < 2 or not specific_matches
        ):
            continue

        # Give a strong bonus when the actual heading phrase
        # appears in the employee's question.
        normalized_title = " ".join(title.split())

        if normalized_title in normalized_question:
            score += 12

        # Exact grade references matter in allowance tables.
        grades = re.findall(r"\bg[1-4]\b", normalized_question)

        for grade in grades:
            if re.search(rf"\b{grade}\b", content):
                score += 6

        if score > 0:
            scored.append((score, section))

    scored.sort(key=lambda item: item[0], reverse=True)

    return [section for _, section in scored[:limit]]
