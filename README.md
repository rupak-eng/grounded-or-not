# Grounded or not

Check which claims in a customer-support answer are explicitly backed by a policy. Each supported verdict includes the matching policy statement. Requires Python 3.10 or newer and uses only the standard library.

## Run it

```sh
python3 grounded.py --demo
```

The demo runs three original cases from `examples.json`. A meal-box answer is fully supported, an equipment-rental answer invents a deadline and fee, and a library answer mixes supported booking rules with an invented perk.

To check your own UTF-8 text files, use `python3 grounded.py policy.txt answer.txt`. In Python, call `check(reference, answer)` from `grounded`. Both interfaces return the claims in order with a verdict and evidence. The CLI prints JSON.

Run the tests with `python3 -m unittest -v`.

## How verdicts work

Sentence and list boundaries mark claim units. The checker skips sentences ending in a question mark. It indexes complete policy statements after normalizing whitespace, capitalization, typographic quotes, trailing periods or exclamation marks, and a small set of negative contractions. An equal normalized statement is `supported`, with the original policy wording as evidence. Any other claim is `unsupported` with `null` evidence. That verdict means the checker found no direct textual match. A contradiction, a claim absent from the policy, and a valid paraphrase may all receive it.

Complete-statement matching keeps word order, amounts, and conditions attached to the statement they qualify. For example, “Guests get a refund” receives `unsupported` when the policy grants refunds only if the train is canceled.

## A mixed answer in one sentence

Given the policy “Bookings require a library card.”, the answer “Bookings require a library card, and each booking includes free printing.” produces two verdicts.

| Claim | Verdict | Policy evidence |
| --- | --- | --- |
| Bookings require a library card | supported | Bookings require a library card. |
| each booking includes free printing. | unsupported | — |

The checker first tries the complete sentence. If that fails, it tries a semicolon or a comma followed by “and” or “but”. It splits only when each part has at least three words and a complete policy statement matches at least one part. Common scope words such as “if” and “unless” keep the sentence together. This limited rule catches an invented add-on while leaving many ambiguous sentences for review.

## Limitations and next step

The sentence splitter can misread abbreviations. It can also miss qualifications expressed in unusual wording. Paraphrases such as “fees are waived” and “there is no fee” need human review. The checker can also miss scope set in a different sentence or heading. For example, a policy headed “Wholesale only” might contain a sentence that appears verbatim in a retail answer.

With more time, I'd compare claims with whole policy paragraphs using a local entailment model and measure whether it improves paraphrase recall while preserving amounts, negation, and eligibility conditions.
