from typing import List, Dict, Any, Optional
from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident
from app.schemas.investigation_schema import HistoricalMatch
from app.core.config import settings


class HistoricalService:
    """
    Deterministic Historical Incident Retrieval Service.
    Calculates transparent similarity scores across category, service, host, and symptoms.
    Never manufactures artificial matches.
    """

    @classmethod
    async def retrieve_matches(
        cls,
        current_incident: Incident,
        repo: IRepositoryContainer,
        min_threshold: Optional[float] = None
    ) -> List[HistoricalMatch]:
        threshold = min_threshold if min_threshold is not None else settings.HISTORICAL_SIMILARITY_THRESHOLD
        candidates = await repo.incidents.get_historical_candidates(exclude_incident_id=current_incident.id)
        
        matches: List[HistoricalMatch] = []

        curr_category = (current_incident.category or "").lower()
        curr_service = (current_incident.service or "").lower()
        curr_host = (current_incident.host or "").lower()
        curr_tags = set(t.lower() for t in (current_incident.tags or []))
        curr_text = f"{current_incident.title} {current_incident.description}".lower()

        for cand in candidates:
            # Exclude current incident
            if cand.id == current_incident.id:
                continue

            matched_fields: List[str] = []
            supporting_evidence: List[str] = []
            score = 0.0

            cand_category = (cand.category or "").lower()
            cand_service = (cand.service or "").lower()
            cand_host = (cand.host or "").lower()
            cand_tags = set(t.lower() for t in (cand.tags or []))
            cand_text = f"{cand.title} {cand.description}".lower()

            # 1. Category Match (Weight: 0.35)
            if curr_category and cand_category and curr_category == cand_category:
                score += 0.35
                matched_fields.append("category")
                supporting_evidence.append(f"Identical triage category: {cand.category}")

            # 2. Service Match (Weight: 0.30)
            if curr_service and cand_service and curr_service == cand_service:
                score += 0.30
                matched_fields.append("service")
                supporting_evidence.append(f"Matching operational service: {cand.service}")
            elif curr_service and cand_service and (curr_service in cand_service or cand_service in curr_service):
                score += 0.15
                matched_fields.append("service_family")
                supporting_evidence.append(f"Related service family: {cand.service}")

            # 3. Host / Rack / DC Match (Weight: 0.15)
            if curr_host and cand_host and curr_host == cand_host:
                score += 0.15
                matched_fields.append("host")
                supporting_evidence.append(f"Occurred on identical host hardware: {cand.host}")
            elif current_incident.rack and cand.rack and current_incident.rack.lower() == cand.rack.lower():
                score += 0.10
                matched_fields.append("rack")
                supporting_evidence.append(f"Occurred in identical server rack: {cand.rack}")
            elif current_incident.data_center and cand.data_center and current_incident.data_center.lower() == cand.data_center.lower():
                score += 0.05
                matched_fields.append("data_center")
                supporting_evidence.append(f"Located in same data center facility: {cand.data_center}")

            # 4. Keyword / Symptom / Tag Overlap (Weight: 0.20)
            tag_overlap = curr_tags.intersection(cand_tags) - {"synthetic", "production"}
            common_keywords = []
            for kw in ["cpu", "memory", "swap", "disk", "wal", "packet", "latency", "thermal", "cooling", "oom", "crashloop"]:
                if kw in curr_text and kw in cand_text:
                    common_keywords.append(kw)

            keyword_score = min(0.20, (len(tag_overlap) * 0.08) + (len(common_keywords) * 0.06))
            if keyword_score > 0:
                score += keyword_score
                if tag_overlap:
                    matched_fields.append("tags")
                    supporting_evidence.append(f"Overlapping tags: {', '.join(sorted(tag_overlap))}")
                if common_keywords:
                    matched_fields.append("symptom_keywords")
                    supporting_evidence.append(f"Shared symptom signatures: {', '.join(sorted(set(common_keywords)))}")

            # Round similarity
            score = round(score, 3)

            # Check threshold
            if score >= threshold:
                matches.append(HistoricalMatch(
                    incident_id=cand.id,
                    title=cand.title,
                    similarity_score=score,
                    matched_fields=matched_fields,
                    supporting_evidence=supporting_evidence,
                    resolution_summary=cand.resolution_summary
                ))

        # Sort descending by similarity score
        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        return matches
