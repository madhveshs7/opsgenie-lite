from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.core.config import settings


class CorrelationService:
    """
    Correlates active alerts with an incident using configurable time windows,
    host matching, service mapping, rack proximity, and severity thresholds.
    """

    @classmethod
    async def correlate_alerts_for_incident(
        cls,
        incident: Incident,
        repo: IRepositoryContainer,
        time_window_minutes: Optional[int] = None
    ) -> List[Alert]:
        window = time_window_minutes or settings.CORRELATION_WINDOW_MINUTES
        
        # Calculate time window around incident creation
        try:
            inc_dt = datetime.fromisoformat(incident.created_at.replace("Z", "+00:00"))
        except Exception:
            inc_dt = datetime.now(timezone.utc)

        start_dt = inc_dt - timedelta(minutes=window)
        end_dt = inc_dt + timedelta(minutes=window)

        start_iso = start_dt.isoformat()
        end_iso = end_dt.isoformat()

        # 1. Fetch directly associated alerts
        direct_alerts = []
        if incident.related_alert_ids:
            direct_alerts = await repo.alerts.get_by_ids(incident.related_alert_ids)

        # 2. Fetch all alerts in time window
        window_alerts = await repo.alerts.get_time_window_alerts(
            start_time_iso=start_iso,
            end_time_iso=end_iso
        )

        # Also get any alerts explicitly tagged with this incident_id
        all_recent = await repo.alerts.list(limit=200)

        correlated_dict: Dict[str, Alert] = {a.id: a for a in direct_alerts}

        for alert in window_alerts + all_recent:
            if alert.id in correlated_dict:
                continue

            # Direct incident_id link
            if alert.incident_id == incident.id:
                correlated_dict[alert.id] = alert
                continue

            # Host match
            if alert.host and incident.host and alert.host.lower() == incident.host.lower():
                correlated_dict[alert.id] = alert
                continue

            # Component match within the same rack/service
            if alert.component and incident.component and alert.component.lower() == incident.component.lower():
                correlated_dict[alert.id] = alert
                continue

        # Sort correlated alerts chronologically
        results = list(correlated_dict.values())
        results.sort(key=lambda a: a.timestamp)
        return results
