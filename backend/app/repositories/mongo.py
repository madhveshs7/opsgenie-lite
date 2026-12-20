import asyncio
from typing import List, Optional, Tuple, Dict, Any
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
from app.core.logging import logger
import pymongo


class MongoIncidentRepository(IIncidentRepository):
    def __init__(self, db: pymongo.database.Database):
        self.collection = db["incidents"]

    async def get(self, incident_id: str) -> Optional[Incident]:
        doc = await asyncio.to_thread(self.collection.find_one, {"id": incident_id})
        if not doc:
            return None
        doc.pop("_id", None)
        return Incident(**doc)

    async def list(self, filter_params: IncidentFilter) -> Tuple[List[Incident], int]:
        query: Dict[str, Any] = {}
        if filter_params.is_historical is not None:
            query["is_historical"] = filter_params.is_historical
        if filter_params.severity:
            query["severity"] = {"$regex": f"^{filter_params.severity}$", "$options": "i"}
        if filter_params.status:
            query["status"] = {"$regex": f"^{filter_params.status}$", "$options": "i"}
        if filter_params.service:
            query["service"] = {"$regex": filter_params.service, "$options": "i"}
        if filter_params.host:
            query["host"] = {"$regex": filter_params.host, "$options": "i"}
        if filter_params.category:
            query["category"] = {"$regex": f"^{filter_params.category}$", "$options": "i"}
        if filter_params.data_center:
            query["data_center"] = {"$regex": filter_params.data_center, "$options": "i"}
        if filter_params.search:
            q = filter_params.search
            query["$or"] = [
                {"title": {"$regex": q, "$options": "i"}},
                {"description": {"$regex": q, "$options": "i"}},
                {"id": {"$regex": q, "$options": "i"}},
                {"tags": {"$in": [q]}},
            ]

        def _fetch():
            total = self.collection.count_documents(query)
            skip = (filter_params.page - 1) * filter_params.page_size
            cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(filter_params.page_size)
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(Incident(**d))
            return items, total

        return await asyncio.to_thread(_fetch)

    async def create(self, incident: Incident) -> Incident:
        data = incident.model_dump()
        await asyncio.to_thread(self.collection.replace_one, {"id": incident.id}, data, upsert=True)
        return incident

    async def update(self, incident: Incident) -> Incident:
        data = incident.model_dump()
        await asyncio.to_thread(self.collection.replace_one, {"id": incident.id}, data, upsert=True)
        return incident

    async def get_historical_candidates(self, exclude_incident_id: str) -> List[Incident]:
        def _fetch():
            query = {
                "id": {"$ne": exclude_incident_id},
                "$or": [{"is_historical": True}, {"status": {"$in": ["Resolved", "Closed"]}}],
            }
            cursor = self.collection.find(query)
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(Incident(**d))
            return items

        return await asyncio.to_thread(_fetch)

    async def clear(self) -> None:
        await asyncio.to_thread(self.collection.delete_many, {})


class MongoAlertRepository(IAlertRepository):
    def __init__(self, db: pymongo.database.Database):
        self.collection = db["alerts"]

    async def get(self, alert_id: str) -> Optional[Alert]:
        doc = await asyncio.to_thread(self.collection.find_one, {"id": alert_id})
        if not doc:
            return None
        doc.pop("_id", None)
        return Alert(**doc)

    async def list(self, limit: int = 100, host: Optional[str] = None, severity: Optional[str] = None) -> List[Alert]:
        def _fetch():
            query: Dict[str, Any] = {}
            if host:
                query["host"] = {"$regex": f"^{host}$", "$options": "i"}
            if severity:
                query["severity"] = {"$regex": f"^{severity}$", "$options": "i"}
            cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(Alert(**d))
            return items

        return await asyncio.to_thread(_fetch)

    async def create(self, alert: Alert) -> Alert:
        data = alert.model_dump()
        await asyncio.to_thread(self.collection.replace_one, {"id": alert.id}, data, upsert=True)
        return alert

    async def get_by_ids(self, alert_ids: List[str]) -> List[Alert]:
        def _fetch():
            cursor = self.collection.find({"id": {"$in": alert_ids}})
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(Alert(**d))
            return items

        return await asyncio.to_thread(_fetch)

    async def get_time_window_alerts(
        self,
        start_time_iso: str,
        end_time_iso: str,
        host: Optional[str] = None,
        component: Optional[str] = None
    ) -> List[Alert]:
        def _fetch():
            query: Dict[str, Any] = {
                "timestamp": {"$gte": start_time_iso, "$lte": end_time_iso}
            }
            if host:
                query["host"] = {"$regex": f"^{host}$", "$options": "i"}
            if component:
                query["component"] = {"$regex": f"^{component}$", "$options": "i"}
            cursor = self.collection.find(query).sort("timestamp", -1)
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(Alert(**d))
            return items

        return await asyncio.to_thread(_fetch)

    async def clear(self) -> None:
        await asyncio.to_thread(self.collection.delete_many, {})


class MongoInvestigationRepository(IInvestigationRepository):
    def __init__(self, db: pymongo.database.Database):
        self.investigations = db["investigations"]
        self.reports = db["investigation_reports"]

    async def get(self, investigation_id: str) -> Optional[InvestigationStatusResponse]:
        def _fetch():
            doc = self.investigations.find_one({"investigation_id": investigation_id})
            if not doc:
                return None
            doc.pop("_id", None)
            rep_doc = self.reports.find_one({"investigation_id": investigation_id})
            if rep_doc:
                rep_doc.pop("_id", None)
                doc["report"] = rep_doc
                doc["report_available"] = True
            return InvestigationStatusResponse(**doc)

        return await asyncio.to_thread(_fetch)

    async def get_latest_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        def _fetch():
            doc = self.investigations.find_one({"incident_id": incident_id}, sort=[("created_at", -1)])
            if not doc:
                return None
            doc.pop("_id", None)
            rep_doc = self.reports.find_one({"investigation_id": doc["investigation_id"]})
            if rep_doc:
                rep_doc.pop("_id", None)
                doc["report"] = rep_doc
                doc["report_available"] = True
            return InvestigationStatusResponse(**doc)

        return await asyncio.to_thread(_fetch)

    async def list_by_incident(self, incident_id: str) -> List[InvestigationStatusResponse]:
        def _fetch():
            cursor = self.investigations.find({"incident_id": incident_id}).sort("created_at", 1)
            items = []
            for doc in cursor:
                doc.pop("_id", None)
                rep_doc = self.reports.find_one({"investigation_id": doc["investigation_id"]})
                if rep_doc:
                    rep_doc.pop("_id", None)
                    doc["report"] = rep_doc
                    doc["report_available"] = True
                items.append(InvestigationStatusResponse(**doc))
            return items

        return await asyncio.to_thread(_fetch)

    async def get_active_by_incident(self, incident_id: str) -> Optional[InvestigationStatusResponse]:
        def _fetch():
            doc = self.investigations.find_one(
                {"incident_id": incident_id, "status": {"$in": ["queued", "running"]}},
                sort=[("created_at", -1)]
            )
            if not doc:
                return None
            doc.pop("_id", None)
            return InvestigationStatusResponse(**doc)

        return await asyncio.to_thread(_fetch)

    async def create(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        data = record.model_dump()
        data.pop("report", None)
        await asyncio.to_thread(
            self.investigations.replace_one,
            {"investigation_id": record.investigation_id},
            data,
            upsert=True
        )
        return record

    async def update(self, record: InvestigationStatusResponse) -> InvestigationStatusResponse:
        data = record.model_dump()
        data.pop("report", None)
        await asyncio.to_thread(
            self.investigations.replace_one,
            {"investigation_id": record.investigation_id},
            data,
            upsert=True
        )
        return record

    async def save_report(self, investigation_id: str, report: InvestigationReport) -> InvestigationReport:
        def _persist():
            rep_data = report.model_dump()
            self.reports.replace_one({"investigation_id": investigation_id}, rep_data, upsert=True)
            self.investigations.update_one(
                {"investigation_id": investigation_id},
                {"$set": {"report_available": True}}
            )

        await asyncio.to_thread(_persist)
        return report


class MongoDatasetRepository(IDatasetRepository):
    def __init__(self, db: pymongo.database.Database):
        self.collection = db["datasets"]

    async def get(self, dataset_id: str) -> Optional[DatasetRecord]:
        doc = await asyncio.to_thread(self.collection.find_one, {"dataset_id": dataset_id})
        if not doc:
            return None
        doc.pop("_id", None)
        return DatasetRecord(**doc)

    async def list(self) -> List[DatasetRecord]:
        def _fetch():
            cursor = self.collection.find({}).sort("created_at", -1)
            items = []
            for d in cursor:
                d.pop("_id", None)
                items.append(DatasetRecord(**d))
            return items

        return await asyncio.to_thread(_fetch)

    async def save(self, dataset: DatasetRecord) -> DatasetRecord:
        data = dataset.model_dump()
        await asyncio.to_thread(
            self.collection.replace_one, {"dataset_id": dataset.dataset_id}, data, upsert=True
        )
        return dataset

    async def delete(self, dataset_id: str) -> bool:
        res = await asyncio.to_thread(self.collection.delete_one, {"dataset_id": dataset_id})
        return res.deleted_count > 0


class MongoChatRepository(IChatRepository):
    def __init__(self, db: pymongo.database.Database):
        self.collection = db["chat_sessions"]

    async def get_session(self, session_id: str) -> Optional[ChatSessionHistory]:
        doc = await asyncio.to_thread(self.collection.find_one, {"session_id": session_id})
        if not doc:
            return None
        doc.pop("_id", None)
        return ChatSessionHistory(**doc)

    async def save_session(self, session: ChatSessionHistory) -> ChatSessionHistory:
        data = session.model_dump()
        await asyncio.to_thread(
            self.collection.replace_one, {"session_id": session.session_id}, data, upsert=True
        )
        return session

    async def delete_session(self, session_id: str) -> bool:
        res = await asyncio.to_thread(self.collection.delete_one, {"session_id": session_id})
        return res.deleted_count > 0


class MongoRepositoryContainer(IRepositoryContainer):
    def __init__(self, uri: str, db_name: str):
        self.client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        self.incidents = MongoIncidentRepository(self.db)
        self.alerts = MongoAlertRepository(self.db)
        self.investigations = MongoInvestigationRepository(self.db)
        self.datasets = MongoDatasetRepository(self.db)
        self.chats = MongoChatRepository(self.db)
        self._create_indexes()

    def _create_indexes(self):
        try:
            self.db["incidents"].create_index([("id", pymongo.ASCENDING)], unique=True)
            self.db["incidents"].create_index([("created_at", pymongo.DESCENDING)])
            self.db["incidents"].create_index([("status", pymongo.ASCENDING)])
            self.db["incidents"].create_index([("severity", pymongo.ASCENDING)])
            self.db["incidents"].create_index([("is_historical", pymongo.ASCENDING)])
            
            self.db["alerts"].create_index([("id", pymongo.ASCENDING)], unique=True)
            self.db["alerts"].create_index([("timestamp", pymongo.DESCENDING)])
            self.db["alerts"].create_index([("host", pymongo.ASCENDING)])

            self.db["investigations"].create_index([("investigation_id", pymongo.ASCENDING)], unique=True)
            self.db["investigations"].create_index([("incident_id", pymongo.ASCENDING)])
            self.db["investigations"].create_index([("status", pymongo.ASCENDING)])
            
            self.db["investigation_reports"].create_index([("investigation_id", pymongo.ASCENDING)], unique=True)
            self.db["datasets"].create_index([("dataset_id", pymongo.ASCENDING)], unique=True)
            self.db["chat_sessions"].create_index([("session_id", pymongo.ASCENDING)], unique=True)
        except Exception as e:
            logger.warning(f"Could not initialize Mongo indexes: {e}")

    async def check_health(self) -> Dict[str, Any]:
        try:
            def _ping_and_count():
                self.client.admin.command("ping")
                return {
                    "status": "healthy",
                    "mode": "mongodb",
                    "connected": True,
                    "database": self.db.name,
                    "incident_count": self.db["incidents"].count_documents({}),
                    "alert_count": self.db["alerts"].count_documents({}),
                    "investigation_count": self.db["investigations"].count_documents({}),
                    "dataset_count": self.db["datasets"].count_documents({}),
                }

            return await asyncio.to_thread(_ping_and_count)
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "mongodb",
                "connected": False,
                "error": str(e)
            }
