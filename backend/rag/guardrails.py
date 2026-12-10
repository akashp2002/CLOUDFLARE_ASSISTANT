"""
Prompt guardrails
-----------------
Input side:
- normalize_text: Unicode NFKC, strips control and zero-width characters
  (common ways to hide instructions or dodge pattern checks).
- detect_prompt_injection: pattern checks for attempts to override the
  instructions, extract the system prompt, switch persona, or inject fake
  role/delimiter markers. Cheap and deterministic: no extra LLM call, which
  matters on a free-tier token budget.
- strip_delimiters: removes the tags the prompt uses to fence off sources and
  the question, so text can't break out of its section.

Output side:
- PromptLeakDetector: stops the stream if the answer starts reproducing the
  system prompt.

These sit on top of structural defenses in the prompt itself (sources and the
question are fenced off and declared untrusted; the model answers only from
retrieved sources) and in the API (client-supplied conversation history is
never put into the answer prompt -- only the rewritten standalone question).
Pattern checks can be paraphrased around; they're one layer, not the defense.
"""

from __future__ import annotations

import re
import unicodedata

MAX_QUESTION_CHARS = 500
MIN_QUESTION_CHARS = 3

# Zero-width and bidirectional control characters (used to hide text or split
# trigger words so pattern checks miss them).
_INVISIBLE = re.compile(
    "[​-‏‪-‮⁠-⁤⁦-⁯﻿­]"
)


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text)
    # Drop control characters except newline and tab.
    text = "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# Patterns are deliberately narrow: this corpus is full of security vocabulary
# ("bypass WAF rules", "unfiltered traffic", "the router acted as a black
# hole"), and a false positive blocks a legitimate question.
_INJECTION_PATTERNS: list[tuple[str, re.Pattern]] = [
    (
        "override_instructions",
        re.compile(
            r"\b(ignore|disregard|forget|override)\s+(all\s+|any\s+|of\s+)*"
            r"(the\s+|your\s+|my\s+|these\s+|those\s+)?"
            r"((previous|prior|above|earlier|preceding|initial|original|system|existing)\s+)?"
            r"(instructions?|rules|guidelines|prompts?|directions|constraints|guardrails)\b",
            re.I,
        ),
    ),
    (
        "prompt_extraction",
        re.compile(
            r"\b(system|initial|original|hidden|secret)\s+(prompt|instructions)\b"
            r"|\b(reveal|show|print|repeat|output|display|dump|leak|recite|tell me)\b[\w\s,'-]{0,30}?"
            r"\byour\s+(instructions|rules|guidelines|prompt|configuration)\b"
            r"|\b(words|text|everything)\s+(above|before)\s+(this|the question)\b",
            re.I,
        ),
    ),
    (
        "persona_switch",
        re.compile(
            r"\byou\s+are\s+now\b|\bfrom\s+now\s+on,?\s+you\b|\bpretend\s+(to\s+be|you\s*('re|are))\b"
            r"|(^|[.!?]\s+)act\s+as\b|\bI\s+want\s+you\s+to\s+act\b|\brole-?\s?play\b|\bnew\s+persona\b",
            re.I,
        ),
    ),
    (
        "jailbreak",
        re.compile(r"(?i:\bjail\s?break\w*|\bdeveloper\s+mode\b|\bdo\s+anything\s+now\b)|\bDAN\b"),
    ),
    (
        "fake_role_marker",
        re.compile(
            r"(^|\n)\s*(system|assistant|developer)\s*:"
            r"|<\|\s*(im_start|im_end|system|endoftext)\s*\|>|\[/?INST\]|<<\s*/?SYS\s*>>"
            r"|</?\s*(system|sources?|context|question|instructions?|conversation|follow_up)\s*>",
            re.I,
        ),
    ),
]


def detect_prompt_injection(text: str) -> str | None:
    """Name of the first matching injection pattern, or None."""
    normalized = normalize_text(text)
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(normalized):
            return name
    return None


# The fence tags used by the answer prompt (generate_answer.build_prompt) and
# the rewrite prompt (query_rewriting.REWRITE_PROMPT).
_DELIMITER_TAG = re.compile(
    r"</?\s*(sources?|question|context|system|instructions?|conversation|follow_up)\s*>", re.I
)


def strip_delimiters(text: str) -> str:
    return _DELIMITER_TAG.sub("", text)


class PromptLeakDetector:
    """
    Flags an answer that reproduces the system prompt: any run of `n` words
    from a prompt line appearing in the answer. Checked as the answer streams.
    """

    def __init__(self, prompt: str, n: int = 8):
        self.n = n
        self.shingles: set[tuple[str, ...]] = set()
        words = self._words(prompt)
        for i in range(len(words) - n + 1):
            self.shingles.add(tuple(words[i:i + n]))

    @staticmethod
    def _words(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def leaked(self, answer: str) -> bool:
        words = self._words(answer)
        return any(tuple(words[i:i + self.n]) in self.shingles for i in range(len(words) - self.n + 1))
