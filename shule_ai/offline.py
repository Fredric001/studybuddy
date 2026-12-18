"""Offline study helpers for Study Buddy when no AI API key is set.

These helpers do not call any AI service. They only reorganise the local
KICD subject lists and generate simple, verifiable maths practice.
The user interface labels these answers as offline mode.
"""
from __future__ import annotations

import random


GENERIC_TIPS = [
    "Read the topic notes aloud, then write the key words from memory.",
    "Do past-paper questions under a timer, then mark your own work.",
    "Make a short list of mistakes and review that list before the next test.",
    "Explain one topic to a friend or family member in your own words.",
    "Ask your teacher about any topic you cannot explain yet.",
]


def _topics(subjects_map: dict, subject: str) -> list[str]:
    if subject in subjects_map:
        return list(subjects_map[subject])
    lower = subject.strip().lower()
    for name, topics in subjects_map.items():
        if name.lower() == lower:
            return list(topics)
    return []


def revision_tips(level: str, subject: str, subjects_map: dict) -> str:
    """Five revision tips built from the local syllabus topics."""
    header = f"### Offline revision tips — {level}, {subject}"
    topics = _topics(subjects_map, subject) if subject != "(All subjects)" else []
    lines = [header, "", "These tips come from the local syllabus list, not from an AI model.", ""]
    if topics:
        lines.append("**Topics to revise:** " + ", ".join(topics))
        lines.append("")
    for index, tip in enumerate(GENERIC_TIPS, 1):
        lines.append(f"{index}. {tip}")
    if topics:
        lines.append("")
        lines.append(f"Start with **{topics[0]}**, then move through the rest of the list.")
    return "\n".join(lines)


def _math_questions(level: str) -> list[tuple[str, str]]:
    """Return (question, worked solution) pairs. Answers are calculated, not invented."""
    if level == "KCPE":
        questions = [
            ("Add 245 and 378.", "245 + 378 = 623."),
            ("What is 3/4 of 48?", "48 ÷ 4 = 12, then 12 × 3 = 36."),
            ("A book costs KSh 250. What is the cost of 4 books?", "250 × 4 = 1000, so KSh 1000."),
            ("Find the perimeter of a rectangle that is 9 cm by 5 cm.", "Perimeter = 2 × (9 + 5) = 2 × 14 = 28 cm."),
            ("What is 15% of 200?", "10% is 20 and 5% is 10, so 15% is 20 + 10 = 30."),
        ]
    else:
        questions = [
            ("Solve 2x + 5 = 17.", "Subtract 5: 2x = 12. Divide by 2: x = 6."),
            ("Expand (x + 3)(x − 2).", "x² − 2x + 3x − 6 = x² + x − 6."),
            ("Find the mean of 4, 7, 9 and 12.", "4 + 7 + 9 + 12 = 32. The mean is 32 ÷ 4 = 8."),
            ("Solve x² − 5x + 6 = 0.", "Factorise: (x − 2)(x − 3) = 0, so x = 2 or x = 3."),
            ("Evaluate log₁₀ 1000.", "10³ = 1000, so log₁₀ 1000 = 3."),
        ]
    random.shuffle(questions)
    return questions[:5]


def practice_questions(level: str, subject: str, subjects_map: dict) -> str:
    """Five practice questions with worked answers, from local content."""
    lines = [f"### Offline practice — {level}, {subject}", ""]
    lines.append("These questions are made locally (no AI model is used).")
    lines.append("")
    if subject == "Mathematics":
        questions = _math_questions(level)
        for index, (question, _answer) in enumerate(questions, 1):
            lines.append(f"{index}. {question}")
        lines.append("")
        lines.append("**Worked solutions**")
        for index, (question, answer) in enumerate(questions, 1):
            lines.append(f"{index}. {question} → {answer}")
        return "\n".join(lines)

    topics = _topics(subjects_map, subject)
    if topics:
        lines.append(f"**Topic checklist for {subject}:**")
        lines.append("")
        for index, topic in enumerate(topics[:5], 1):
            lines.append(f"{index}. Explain **{topic}** in your own words, then answer one past-paper question on it.")
        lines.append("")
        lines.append("Live AI practice with worked solutions needs a Gemini API key.")
    else:
        lines.append("Choose one subject in the sidebar to get local practice questions.")
    return "\n".join(lines)


def answer_question(level: str, subject: str, language: str, question: str, subjects_map: dict) -> str:
    """Honest offline reply: explain that no AI is connected and give local study help."""
    lines = [
        "### Offline study mode",
        "",
        "No AI API key is set, so I cannot generate a full tutor answer right now.",
        "You can still use the local syllabus list below.",
        "",
    ]
    topics = _topics(subjects_map, subject) if subject != "(All subjects)" else []
    if topics:
        lines.append(f"**{subject} ({level}) topics:** " + ", ".join(topics))
        lower_question = question.lower()
        matches = [topic for topic in topics if any(word in lower_question for word in topic.lower().split() if len(word) > 3)]
        if matches:
            lines.append("")
            lines.append("**Related topic:** " + ", ".join(matches))
            lines.append("Read your class notes on this topic, write the main steps, then try one practice question.")
        lines.append("")
    lines.append("Ask your teacher, then add a Gemini API key in the sidebar for full AI answers.")
    if language == "Kiswahili":
        lines.append("")
        lines.append("Hali hii ni ya masomo ya nje ya mtandao: hakuna ufunguo wa AI. Tumia orodha ya mada hapo juu.")
    return "\n".join(lines)
