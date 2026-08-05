"""Optional LLM-as-judge.

Candidate model identities are NEVER sent to the judge: responses are
labeled A, B, C... (shuffled per case to blunt position bias). The judge
runs at temperature 0 and must return a JSON object, which is validated
with Pydantic (schemas.JudgeVerdict). Judging costs extra tokens, so it
is opt-in in the UI.
"""

from __future__ import annotations

import json
import random
from typing import Optional

from ..fireworks_client import FireworksClient
from ..schemas import JudgeVerdict, RequestConfig, TestCase

JUDGE_PROMPT = """You are an impartial judge grading AI assistant responses to the same task.

TASK GIVEN TO CANDIDATES (user prompt):
{user_prompt}

SYSTEM PROMPT GIVEN TO CANDIDATES:
{system_prompt}

REFERENCE / EXPECTED ANSWER (may be imperfect):
{expected_answer}

GRADING RUBRIC FROM THE TEST AUTHOR:
{rubric}

CANDIDATE RESPONSES (anonymized — grade the text, not the source):
{candidates}

Grade EACH candidate on these integer 0-10 dimensions:
correctness, relevance, completeness, instruction_following, clarity, overall_quality
plus a short "reason" (40 words max).

Respond with ONLY a JSON object of the form:
{{"A": {{"correctness": 8, "relevance": 9, "completeness": 7, "instruction_following": 9, "clarity": 8, "overall_quality": 8, "reason": "..."}}, "B": {{...}}}}
Use exactly these candidate labels: {labels}
"""

_DIMENSIONS = ("correctness", "relevance", "completeness",
               "instruction_following", "clarity", "overall_quality")


def _or_blank(v: Optional[str]) -> str:
    return v.strip() if v else "(none)"


async def judge_candidates(client: FireworksClient,
                           judge_model: str,
                           tc: TestCase,
                           candidates: dict[str, str],
                           max_tokens: int = 8192) -> dict[str, JudgeVerdict]:
    """Grade candidates for one test case in a single judge call.

    `candidates` maps an opaque key (e.g. a response id) to response text.
    Returns the same keys mapped to validated JudgeVerdicts.
    Raises ValueError if the judge output cannot be parsed/validated.
    """
    keys = list(candidates.keys())
    shuffled = keys[:]
    random.shuffle(shuffled)
    label_of = {key: chr(ord("A") + i) for i, key in enumerate(shuffled)}
    key_of = {v: k for k, v in label_of.items()}

    candidate_blocks = "\n\n".join(
        f"[Response {label_of[k]}]\n{candidates[k]}" for k in shuffled)
    prompt = JUDGE_PROMPT.format(
        user_prompt=tc.user_prompt,
        system_prompt=_or_blank(tc.system_prompt),
        expected_answer=_or_blank(tc.expected_answer),
        rubric=_or_blank(tc.rubric),
        candidates=candidate_blocks,
        labels=json.dumps(sorted(key_of)),
    )

    resp = await client.complete(
        judge_model,
        [{"role": "user", "content": prompt}],
        RequestConfig(temperature=0.0, max_tokens=max_tokens),
    )
    if not resp.ok or not resp.content:
        raise ValueError(f"judge request failed: {resp.error or 'empty content'}")

    try:
        data = json.loads(resp.content)
    except json.JSONDecodeError:
        # tolerate a fenced block around the JSON
        import re
        m = re.search(r"\{.*\}", resp.content, re.DOTALL)
        if not m:
            raise ValueError("judge returned no JSON object")
        data = json.loads(m.group(0))

    verdicts: dict[str, JudgeVerdict] = {}
    bad: list[str] = []
    for label, key in key_of.items():
        if label not in data:
            bad.append(label)
            continue
        try:
            verdicts[key] = JudgeVerdict.model_validate(data[label])
        except Exception:
            bad.append(label)
    if not verdicts:
        raise ValueError(f"judge JSON failed validation for all candidates: {data!r:.300}")
    return verdicts
