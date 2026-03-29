"""Memo quality self-evaluation using Gemini structured output.

Scores the generated memo on multiple dimensions to demonstrate
quality awareness and failure-mode thinking.
"""

import json
import logging

import google.generativeai as genai
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.models.reports import GeneratedReport

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-2.5-flash"


class MemoEvaluation(BaseModel):
    factual_grounding: int
    citation_coverage: int
    completeness: int
    analytical_depth: int
    professional_tone: int
    overall_score: float
    strengths: list[str]
    improvements: list[str]


EVAL_PROMPT = """You are a quality evaluator for AI-generated investor memos. Score this memo honestly.

Rate each dimension from 1 (poor) to 5 (excellent):

1. factual_grounding: Are claims backed by specific data points? Are numbers present and plausible?
2. citation_coverage: Are citation tags [SEC], [IR], [Website], [Market], [Model] used appropriately throughout?
3. completeness: Are all required sections present (Executive Summary, Overview, Financials, Scenarios, Advisory, Risks)?
4. analytical_depth: Does the analysis go beyond surface-level description? Are insights specific and actionable?
5. professional_tone: Is the writing concise, analytical, and appropriate for an investor audience?

Also provide:
- overall_score: arithmetic average of the 5 scores (to 1 decimal place)
- strengths: exactly 2 short sentences on what the memo does well
- improvements: exactly 2 short sentences on what could be improved

MEMO TO EVALUATE:
{memo_text}
"""


def evaluate_memo(report_id: int, db: Session) -> dict:
    """Evaluate a generated memo and store the scores."""
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report or not report.content_md:
        return {"error": "Report not found or has no content"}

    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(MODEL_NAME)

    try:
        response = model.generate_content(
            EVAL_PROMPT.format(memo_text=report.content_md[:12000]),
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
                response_schema=MemoEvaluation,
            ),
        )
        evaluation = MemoEvaluation.model_validate_json(response.text)
    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        return {"error": f"Evaluation failed: {e}"}

    eval_dict = evaluation.model_dump()
    report.evaluation_json = json.dumps(eval_dict)
    db.commit()

    return eval_dict
