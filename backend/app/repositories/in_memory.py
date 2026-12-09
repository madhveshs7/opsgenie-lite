import asyncio
from typing import List, Optional, Tuple, Dict, Any
from copy import deepcopy
from app.repositories.interfaces import (
    IIncidentRepository,
    IAlertRepository,
    IInvestigationRepository,
    IDatasetRepository,
    IChatRepository,
    IRepositoryContainer,
)
from app.schemas.incident_schema import Incident, IncidentFilter
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import InvestigationStatusResponse, InvestigationReport
from app.schemas.dataset_schema import DatasetRecord
from app.schemas.chat_schema import ChatSessionHistory


class InMemoryIncidentRepository(IIncidentRepository):
    def __init__(self):
        self._incidents: Dict[str, Incident] = {}
        self._lock = asyncio.Lock()

    async def get(self, incident_id: str) -> Optional[Incident]:
        async with self._lock:
            inc = self._incidents.get(incident_id)
            return deepcopy(inc) if inc else None

    async def list(self, filter_params: IncidentFilter) -> Tuple[List[Incident], int]:
        async with self._lock:
            results = list(self._incidents.values())
            
            # Filter historical vs live incidents
            if filter_params.is_historical is not None:
                results = [i for i in results if i.is_historical == filter_params.is_historical]
                
            if filter_params.severity:
                results = [i for i in results if i.severity.lower() == filter_params.severity.lower()]
                
            if filter_params.status:
                results = [i for i in results if i.status.lower() == filter_params.status.lower()]
                
            if filter_params.service:
                results = [i for i in results if filter_params.service.lower() in i.service.lower()]
                
            if filter_params.host:
                results = [i for i in results if filter_params.host.lower() in i.host.lower()]
                
            if filter_params.category:
                results = [i for i in results if i.category.lower() == filter_params.category.lower()]
                
            if filter_params.data_center:
                results = [i for i in results if filter_params.data_center.lower() in i.data_center.lower()]
                
            if filter_params.search:
                q = filter_params.search.lower()
                results = [
                    i for i in results
                    if q in i.title.lower() or q in i.description.lower() or q in i.id.lower() or any(q in t.lower() for t in i.tags)
                ]

            # Sort by created_at desc
            results.sort(key=lambda x: x.created_at, reverse=True)
            total = len(results)
            
            # Pagination
            start = (filter_params.page - 1) * filter_params.page_size
            end = start + filter_params.page_size
            paginated = results[start:end]
            
            return [deepcopy(i) for i in paginated], total

    async def create(self, incident: Incident) -> Incident:
        async with self._lock:
            self._incidents[incident.id] = deepcopy(incident)
            return deepcopy(incident)

    async def update(self, incident: Incident) -> Incident:
        async with self._lock:
            self._incidents[incident.id] = deepcopy(incident)
            return deepcopy(incident)

    async def get_historical_candidates(self, exclude_incident_id: str) -> List[Incident]:
        async with self._lock:
            candidates = [
                deepcopy(i) for i in self._incidents.values()
                if i.id != exclude_incident_id and (i.is_historical or i.status in ["Resolved", "Closed"])
            ]
            return candidates

    async def clear(self) -> None:
        async with self._lock:
            self._incidents.clear()


class InMemoryAlertRepository(IAlertRepository):
    def __init__(self):
        self._alerts: Dict[str, Alert] = {}
        self._lock = asyncio.Lock()

    async def get(self, alert_id: str) -> Optional[Alert]:
        async with self._lock:
            alt = self._alerts.get(alert_id)
            return deepcopy(alt) if alt else None

    async def list(self, limit: int = 100, host: Optional[str] = None, severity: Optional[str] = None) -> List[Alert]:
        async with self._lock:
            results = list(self._alerts.values())
            if host:
                results = [a for a in results if a.host.lower() == host.lower()]
            if severity:
                results = [a for a in results if a.severity.lower() == severity.lower()]
            results.sort(key=lambda x: x.timestamp, reverse=True)
            return [deepcopy(a) for a in results[:limit]]

    async def create(self, alert: Alert) -> Alert:
        async with self._lock:
            self._alerts[alert.id] = deepcopy(alert)
            return deepcopy(alert)

    async def get_by_ids(self, alert_ids: List[str]) -> List[Alert]:
        async with self._lock:
            return [deepcopy(self._alerts[aid]) for aid in alert_ids if aid in self._alerts]

    async def get_time_window_alerts(
        self,
        start_time_iso: str,
        end_time_iso: str,
        host: Optional[str] = None,
        component: Optional[str] = None
    ) -> List[Alert]:
        async with self._lock:
            results = []
            for alt in self._alerts.values():
                if host and alt.host.lower() != host.lower():
                    continue
                if component and alt.component.lower() != component.lower():
                    continue
                # Time window inclusion
                if start_time_iso <= alt.timestamp <= end_time_iso:
                    results.append(deepcopy(alt))
            results.sort(key=lambda x: x.timestamp, reverse=True)
            return results

    async def clear(self) -> None:
        async with self._lock:
            self._alerts.clear()


class InMemoryInvestigationRepository(IInvestigationRepository):
    def __init__(self):
        self._investigations: Dict[str, InvestigationStatusResponse] = {}
        self._reports: Dict[str, InvestigationReport] = {}
        # incident_id -> list of investigation_ids in chronological order
        self._incident_investigations: Dict[str, List[str]] = {}
        self._lock = asyncio.Lock()

    async def get(self, investigation_id: str) -> Optional[InvestigationStatusResponse]:
        async with self._lock:
            rec = self._investigations.get(investigation_id)
            if not rec:
                return None
            res = deepcopy(rec)
            if investigation_id in self._reports:
                res.report = deepcopy(self._reports[investigation_id])
                res.report_available = True
            return res

    async def get_latest_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        async with self._lock:
            inv_ids = self._incident_investigations.get(incident_id, [])
            if not inv_ids:
                return None
            latest_id = inv_ids[-1]
            rec = self._investigations.get(latest_id)
            if not rec:
                return None
            res = deepcopy(rec)
            if latest_id in self._reports:
                res.report = deepcopy(self._reports[latest_id])
                res.report_available = True
            return res

    async def list_by_incident(self, incident_id: str) -> List[InvestigationStatusResponse]:
        async with self._lock:
            inv_ids = self._incident_investigations.get(incident_id, [])
            results = []
            for iid in inv_ids:
                rec = self._investigations.get(iid)
                if rec:
                    r = deepcopy(rec)
                    if iid in self._reports:
                        r.report = deepcopy(self._reports[iid])
                        r.report_available = True
                    results.append(r)
            return results

    async def get_active_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        async with self._lock:
            inv_ids = self._incident_investigations.get(incident_id, [])
            for iid in reversed(inv_ids):
                rec = self._investigations.get(iid)
                if rec and rec.status in ["queued", "running"]:
                    res = deepcopy(rec)
                    return res
            return None

    async def create(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        async with self._lock:
            self._investigations[record.investigation_id] = deepcopy(record)
            if record.incident_id not in self._incident_investigations:
                self._incident_investigations[record.incident_id] = []
            self._incident_investigations[record.incident_id].append(record.investigation_id)
            return deepcopy(record)

    async def update(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        async with self._lock:
            self._investigations[record.investigation_id] = deepcopy(record)
            return deepcopy(record)

    async def save_report(self, investigation_id: str, report: InvestigationReport) -> InvestigationReport:
        async with self._lock:
            if investigation_id not in self._investigations:
                raise ValueError(f"Investigation {investigation_id} does not exist.")
            self._reports[investigation_id] = deepcopy(report)
            self._investigations[investigation_id].report_available = True
            self._investigations[investigation_id].report = deepcopy(report)
            return deepcopy(report)


class InMemoryDatasetRepository(IDatasetRepository):
    def __init__(self):
        self._datasets: Dict[str, DatasetRecord] = {}
        self._lock = asyncio.Lock()

    async def get(self, dataset_id: str) -> Optional[DatasetRecord]:
        async with self._lock:
            ds = self._datasets.get(dataset_id)
            return deepcopy(ds) if ds else None

    async def list(self) -> List[DatasetRecord]:
        async with self._lock:
            items = [deepcopy(d) for d in self._datasets.values()]
            items.sort(key=lambda d: d.created_at, reverse=True)
            return items

    async def save(self, dataset: DatasetRecord) -> DatasetRecord:
        async with self._lock:
            self._datasets[dataset.dataset_id] = deepcopy(dataset)
            return deepcopy(dataset)

    async def delete(self, dataset_id: str) -> bool:
        async with self._lock:
            return self._datasets.pop(dataset_id, None) is not None


class InMemoryChatRepository(IChatRepository):
    def __init__(self):
        self._sessions: Dict[str, ChatSessionHistory] = {}
        self._lock = asyncio.Lock()

    async def get_session(self, session_id: str) -> Optional[ChatSessionHistory]:
        async with self._lock:
            sess = self._sessions.get(session_id)
            return deepcopy(sess) if sess else None

    async def save_session(self, session: ChatSessionHistory) -> ChatSessionHistory:
        async with self._lock:
            self._sessions[session.session_id] = deepcopy(session)
            return deepcopy(session)

    async def delete_session(self, session_id: str) -> bool:
        async with self._lock:
            return self._sessions.pop(session_id, None) is not None


class InMemoryRepositoryContainer(IRepositoryContainer):
    def __init__(self):
        self.incidents = InMemoryIncidentRepository()
        self.alerts = InMemoryAlertRepository()
        self.investigations = InMemoryInvestigationRepository()
        self.datasets = InMemoryDatasetRepository()
        self.chats = InMemoryChatRepository()

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "healthy",
            "mode": "in_memory",
            "connected": True,
            "incident_count": len(self.incidents._incidents),
            "alert_count": len(self.alerts._alerts),
            "investigation_count": len(self.investigations._investigations),
            "dataset_count": len(self.datasets._datasets),
        }
