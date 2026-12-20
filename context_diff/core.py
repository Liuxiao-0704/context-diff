"""Diff engine for agent instruction files."""

from __future__ import annotations

import difflib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Reuse context-lint's token estimator if available; else local fallback.
try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "context-lint"))
    from context_lint.analyzer import estimate_tokens, _finding  # noqa: F401
except Exception:  # pragma: no cover - standalone fallback
    def estimate_tokens(text: str) -> int:
        cjk = len(re.findall(r"[\u3400-\u9fff]", text))
        words = len(re.findall(r"[A-Za-z]+", text))
        return cjk + int(words * 1.3)

LIST_ITEM = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+|•\s+)")


def _norm(line: str) -> str:
    t = line.strip().lower()
    t = re.sub(r"[\s`*_>#\-]+", " ", t)
    return re.sub(r"[^\w\u4e00-\u9fff ]", "", t).strip()


def rules_of(text: str) -> list[str]:
    """Extract meaningful rule lines (list items or directive sentences)."""
    out = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if LIST_ITEM.match(line) or len(line.strip()) > 8:
            n = _norm(line)
            if len(n) >= 4:
                out.append(n)
    return out


@dataclass
class DiffReport:
    old_path: str
    new_path: str
    old_tokens: int
    new_tokens: int
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    kept: int = 0
    dup_introduced: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)

    @property
    def token_delta(self) -> int:
        return self.new_tokens - self.old_tokens

    @property
    def dup_ratio(self) -> float:
        total = len(self.added) + self.kept
        return len(self.dup_introduced) / total if total else 0.0

    def as_dict(self) -> dict:
        return {
            "old": self.old_path,
            "new": self.new_path,
            "tokens": {"old": self.old_tokens, "new": self.new_tokens,
                       "delta": self.token_delta},
            "rules": {"added": len(self.added), "removed": len(self.removed),
                      "kept": self.kept},
            "new_duplicates": self.dup_introduced,
            "findings": self.findings,
        }


def compare(old_path: Path, new_path: Path, similarity: float = 0.72) -> DiffReport:
    old_text = old_path.read_text(encoding="utf-8", errors="replace")
    new_text = new_path.read_text(encoding="utf-8", errors="replace")
    rep = DiffReport(
        old_path=str(old_path),
        new_path=str(new_path),
        old_tokens=estimate_tokens(old_text),
        new_tokens=estimate_tokens(new_text),
    )
    old_rules = rules_of(old_text)
    new_rules = rules_of(new_text)
    old_set, new_set = set(old_rules), set(new_rules)

    rep.added = [r for r in new_rules if r not in old_set]
    rep.removed = [r for r in old_rules if r not in new_set]
    rep.kept = len(new_rules) - len(rep.added)

    # New rules that are near-duplicates of any kept rule = sloppy edit.
    for r in rep.added:
        for k in new_rules:
            if k == r:
                continue
            sm = difflib.SequenceMatcher(None, r, k, autojunk=False).ratio()
            if sm >= similarity:
                rep.dup_introduced.append(r)
                break

    # Human-readable findings
    if rep.token_delta > 0:
        pct = (rep.token_delta / rep.old_tokens * 100) if rep.old_tokens else 100
        rep.findings.append(
            f"tokens +{rep.token_delta} (+{pct:.0f}%) — instruction file grew"
        )
    elif rep.token_delta < 0:
        pct = (abs(rep.token_delta) / rep.old_tokens * 100) if rep.old_tokens else 0
        rep.findings.append(
            f"tokens {rep.token_delta} (-{pct:.0f}%) — leaner"
        )
    else:
        rep.findings.append("tokens unchanged")
    if rep.removed:
        rep.findings.append(f"{len(rep.removed)} rule(s) removed")
    if rep.added:
        rep.findings.append(f"{len(rep.added)} rule(s) added")
    if rep.dup_introduced:
        rep.findings.append(f"{len(rep.dup_introduced)} new near-duplicate rule(s) introduced")
    return rep
