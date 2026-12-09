from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict, Any
from app.schemas.incident_schema import Incident, IncidentCreate, IncidentFilter
from app.schemas.alert_schema import Alert, AlertCreate
from app.schemas.investigation_schema import InvestigationStatusResponse, InvestigationReport
from app.schemas.dataset_schema import DatasetRecord
from app.schemas.chat_schema import ChatSessionHistory


class IIncidentRepository(ABC):
    @abstractmethod
    async def get(self, incident_id: str) -> Optional[Incident]:
        pass

    @abstractmethod
    async def list(self, filter_params: IncidentFilter) -> Tuple[List[Incident], int]:
        pass

    @abstractmethod
    async def create(self, incident: Incident) -> Incident:
        pass

    @abstractmethod
    async def update(self, incident: Incident) -> Incident:
        pass

    @abstractmethod
    async def get_historical_candidates(self, exclude_incident_id: str) -> List[Incident]:
        pass

    @abstractmethod
    async def clear(self) -> None:
        pass


class IAlertRepository(ABC):
    @abstractmethod
    async def get(self, alert_id: str) -> Optional[Alert]:
        pass

    @abstractmethod
    async def list(self, limit: int = 100, host: Optional[str] = None, severity: Optional[str] = None) -> List[Alert]:
        pass

    @abstractmethod
    async def create(self, alert: Alert) -> Alert:
        pass

    @abstractmethod
    async def get_by_ids(self, alert_ids: List[str]) -> List[Alert]:
        pass

    @abstractmethod
    async def get_time_window_alerts(
        self,
        start_time_iso: str,
        end_time_iso: str,
        host: Optional[str] = None,
        component: Optional[str] = None
    ) -> List[Alert]:
        pass

    @abstractmethod
    async def clear(self) -> None:
        pass


class IInvestigationRepository(ABC):
    @abstractmethod
    async def get(self, investigation_id: str) -> Optional[InvestigationStatusResponse]:
        pass

    @abstractmethod
    async def get_latest_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        pass

    @abstractmethod
    async def list_by_incident(self, incident_id: str) -> List[InvestigationStatusResponse]:
        pass

    @abstractmethod
    async def get_active_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        pass

    @abstractmethod
    async def create(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        pass

    @abstractmethod
    async def update(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        pass

    @abstractmethod
    async def save_report(self, investigation_id: str, report: InvestigationReport) -> InvestigationReport:
        pass


class IDatasetRepository(ABC):
    @abstractmethod
    async def get(self, dataset_id: str) -> Optional[DatasetRecord]:
        pass

    @abstractmethod
    async def list(self) -> List[DatasetRecord]:
        pass

    @abstractmethod
    async def save(self, dataset: DatasetRecord) -> DatasetRecord:
        pass

    @abstractmethod
    async def delete(self, dataset_id: str) -> bool:
        pass


class IChatRepository(ABC):
    @abstractmethod
    async def get_session(self, session_id: str) -> Optional[ChatSessionHistory]:
        pass

    @abstractmethod
    async def save_session(self, session: ChatSessionHistory) -> ChatSessionHistory:
        pass

    @abstractmethod
    async def delete_session(self, session_id: str) -> bool:
        pass


class IRepositoryContainer(ABC):
    incidents: IIncidentRepository
    alerts: IAlertRepository
    investigations: IInvestigationRepository
    datasets: IDatasetRepository
    chats: IChatRepository

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        pass
