"""Check answer claims against explicit statements in a reference."""

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal


LIST_MARKER = r"[ \t]*(?:[-*•]|\d+[.)])[ \t]+"
BLOCK_BREAK = re.compile(rf"\n[ \t]*\n+|\n(?={LIST_MARKER})")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
TYPOGRAPHY = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})
NEGATIVE_CONTRACTIONS = {
    "can't": "cannot",
    "couldn't": "could not",
    "doesn't": "does not",
    "don't": "do not",
    "isn't": "is not",
    "aren't": "are not",
    "shouldn't": "should not",
    "won't": "will not",
}
CONTRACTION = re.compile(r"\b(?:" + "|".join(NEGATIVE_CONTRACTIONS) + r")\b")


@dataclass(frozen=True)
class Result:
    claim: str
    verdict: Literal["supported", "unsupported"]
    evidence: str | None


def statements(text: str) -> list[str]:
    """Take statements from paragraphs and plain-text list items in order."""
    statements_in_order = []
    for block in BLOCK_BREAK.split(text.replace("\r\n", "\n")):
        block = re.sub(rf"^{LIST_MARKER}", "", block)
        for sentence in SENTENCE_BREAK.split(block):
            sentence = sentence.strip()
            if not sentence.endswith("?") and any(character.isalnum() for character in sentence):
                statements_in_order.append(sentence)
    return statements_in_order


def normalized(statement: str) -> str:
    statement = " ".join(statement.translate(TYPOGRAPHY).casefold().split())
    statement = CONTRACTION.sub(lambda match: NEGATIVE_CONTRACTIONS[match[0]], statement)
    # Keep decimal points and other internal punctuation intact.
    return re.sub(r"[.!]$", "", statement)


CLAUSE_BREAK = re.compile(r";\s+|,\s+(?:and|but)\s+", re.IGNORECASE)
SCOPE_MARKER = re.compile(
    r"\b(if|unless|when|except|provided|subject to|only|either|whether)\b", re.IGNORECASE
)


def answer_claims(sentence: str, evidence: dict[str, str]) -> list[str]:
    """Split a compound answer only when a complete policy statement anchors the split."""
    if normalized(sentence) in evidence or SCOPE_MARKER.search(sentence):
        return [sentence]
    parts = CLAUSE_BREAK.split(sentence)
    if len(parts) > 1 and all(len(part.split()) >= 3 for part in parts):
        if any(normalized(part) in evidence for part in parts):
            return parts
    return [sentence]


def check(reference: str, answer: str) -> list[Result]:
    """Return one verdict per answer statement, with the first matching evidence."""
    evidence_by_statement: dict[str, str] = {}
    for statement in statements(reference):
        evidence_by_statement.setdefault(normalized(statement), statement)

    results = []
    claims = (claim for sentence in statements(answer)
             for claim in answer_claims(sentence, evidence_by_statement))
    for claim in claims:
        evidence = evidence_by_statement.get(normalized(claim))
        verdict = "supported" if evidence is not None else "unsupported"
        results.append(Result(claim, verdict, evidence))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?", type=Path, help="UTF-8 policy text file")
    parser.add_argument("answer", nargs="?", type=Path, help="UTF-8 answer text file")
    parser.add_argument("--demo", action="store_true", help="run the three example cases")
    args = parser.parse_args()

    if args.demo and (args.reference is not None or args.answer is not None):
        parser.error("--demo takes no file arguments")
    if not args.demo and (args.reference is None or args.answer is None):
        parser.error("provide a reference file and an answer file, or use --demo")

    try:
        if args.demo:
            cases_path = Path(__file__).with_name("examples.json")
            cases = json.loads(cases_path.read_text(encoding="utf-8"))
            output = {
                name: [asdict(result) for result in check(case["reference"], case["answer"])]
                for name, case in cases.items()
            }
        else:
            reference = args.reference.read_text(encoding="utf-8")
            answer = args.answer.read_text(encoding="utf-8")
            output = [asdict(result) for result in check(reference, answer)]
    except (OSError, UnicodeError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
