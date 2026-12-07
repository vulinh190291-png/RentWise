"""Validate the versioned Learning SQL catalogues without connecting to MySQL."""
import ast
from collections import Counter
from pathlib import Path
import re
import sys

SQL = Path(__file__).resolve().parents[1] / "sql"
TOPICS = {"DEPOSIT_RETURN", "EARLY_TERMINATION", "REPAIR_RESPONSIBILITY", "COST_BEARING", "BREACH_LIABILITY"}
DIFFICULTIES = {"EASY", "MEDIUM", "HARD"}


def read_cases(path, table):
    text = path.read_text(encoding="utf-8")
    block = re.search(r"^INSERT INTO " + table + r"\s*\(id, topic, difficulty, clause_text, question, should_clarify, diagnosis_eligible, explanation, follow_up_question, active\) VALUES\n", text, re.M)
    if not block:
        raise ValueError(f"{path}: missing seed statement or incorrect column order")
    rows = []
    for line_number, line in enumerate(text[block.end():].splitlines(), text[:block.end()].count("\n") + 1):
        location = f"{path}:{line_number}"
        # The editorial SQL format uses one row per line and UTF-8 prose without SQL escape sequences.
        if not re.fullmatch(r"\(\d+, '[A-Z_]+', '[A-Z]+', '[^'\\]+', '[^'\\]+', (?:TRUE|FALSE), (?:TRUE|FALSE), '[^'\\]+', '[^'\\]+', (?:TRUE|FALSE)\)[,;]", line):
            raise ValueError(f"{location}: invalid training_case tuple, string or boolean")
        row = ast.literal_eval(re.sub(r"(?<=, )(TRUE|FALSE)(?=[,)])", lambda m: m[0].title(), line[:-1]))
        rows.append((location, row))
        if line.endswith(";"):
            return rows
    raise ValueError(f"{path}: unterminated seed")


def validate(fresh=SQL/"fresh"/"learning.sql", approved=SQL/"learning-approved-d1.sql"):
    ids, contexts = {}, {}
    counts = Counter()
    for training_only, path, table in ((False, fresh, "training_case"), (True, approved, "d1_approved")):
        batch = read_cases(path, table)
        for where, (id_, topic, diff, clause, question, answer, eligible, explain, followup, active) in batch:
            if id_ in ids:
                raise ValueError(f"{where}: duplicate case ID {id_} (also {ids[id_]})")
            context = "".join(clause.split())
            if context in contexts:
                raise ValueError(f"{where}: duplicate situation (also {contexts[context]})")
            if not context or topic not in TOPICS or diff not in DIFFICULTIES:
                raise ValueError(f"{where}: empty situation or unknown topic/difficulty")
            if eligible != (not training_only) or not active:
                raise ValueError(f"{where}: unexpected eligibility or publication status")
            if any(not s.strip() or len(s) > limit for s, limit in [(clause,1200),(question,500),(explain,1500),(followup,800)]):
                raise ValueError(f"{where}: empty text or column limit exceeded")
            if type(answer) is not bool or not question.endswith("？"):
                raise ValueError(f"{where}: missing question or invalid answer")
            ids[id_], contexts[context] = where, where
            counts[training_only, topic] += 1
        expected = range(1001,1031) if training_only else range(1,11)
        if {row[0] for _,row in batch} != set(expected):
            raise ValueError(f"{path}: expected stable IDs {expected.start}..{expected.stop-1}")
        if any(counts[training_only,topic] != (6 if training_only else 2) for topic in TOPICS):
            raise ValueError(f"{path}: unexpected per-topic count")


if __name__ == "__main__":
    try:
        validate()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
    print("Validated 10 diagnosis cases and 30 approved training-only cases across five topics.")
