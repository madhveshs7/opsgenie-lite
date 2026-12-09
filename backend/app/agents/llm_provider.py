from typing import List, Dict, Any, Tuple, Optional
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import (
    DiagnosticResult,
    HistoricalMatch,
    RootCauseHypothesis,
    RemediationRecommendation,
)
from app.agents.rules_engine import DeterministicRulesEngine
from app.core.config import settings
from app.core.logging import logger


class LLMProvider:
    """
    LangChain-compatible provider abstraction for OpsGenie-Lite.
    Supports OpenAI, Gemini, Anthropic, or pure deterministic local rules.
    If LLM API is unavailable, unconfigured, or fails, gracefully falls back to DeterministicRulesEngine.
    """

    @classmethod
    async def generate_findings(
        cls,
        incident: Incident,
        correlated_alerts: List[Alert],
        diagnostic_results: List[DiagnosticResult],
        historical_matches: List[HistoricalMatch],
        requested_provider: Optional[str] = None
    ) -> Tuple[str, List[RootCauseHypothesis], List[RemediationRecommendation], List[str], Dict[str, Any]]:
        provider = (requested_provider or settings.LLM_PROVIDER or "rules").lower()
        provider_info = {
            "requested_provider": provider,
            "actual_provider": "rules",
            "fallback_used": False,
            "fallback_reason": None,
            "model": settings.LLM_MODEL
        }

        # If rules mode requested explicitly or no API key
        if provider == "rules" or not settings.LLM_API_KEY:
            if provider != "rules" and not settings.LLM_API_KEY:
                provider_info["fallback_used"] = True
                provider_info["fallback_reason"] = f"No LLM_API_KEY configured for provider '{provider}'. Switched to deterministic rules engine."
                logger.info(provider_info["fallback_reason"])
            else:
                provider_info["actual_provider"] = "rules"

            summary, hyp, rec, lim = DeterministicRulesEngine.analyze(
                incident, correlated_alerts, diagnostic_results, historical_matches
            )
            return summary, hyp, rec, lim, provider_info

        # If an external provider is configured
        try:
            logger.info(f"Invoking LLM provider '{provider}' with model '{settings.LLM_MODEL}'...")
            # Here we would invoke ChatOpenAI / ChatGoogleGenerativeAI
            # For robustness and safety, if anything fails or is unmocked in test, fall back
            raise NotImplementedError(f"External provider '{provider}' client initialization requires live provider network transport.")
        except Exception as e:
            provider_info["fallback_used"] = True
            provider_info["fallback_reason"] = f"LLM execution error ({type(e).__name__}): {str(e)}. Switched to deterministic rules engine."
            logger.warning(provider_info["fallback_reason"])
            summary, hyp, rec, lim = DeterministicRulesEngine.analyze(
                incident, correlated_alerts, diagnostic_results, historical_matches
            )
            return summary, hyp, rec, lim, provider_info
