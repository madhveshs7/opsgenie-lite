import csv
import io
import json
import uuid
from collections import Counter, defaultdict
from typing import List, Dict, Any, Optional, Tuple
from fastapi import HTTPException, status

from app.repositories.interfaces import IRepositoryContainer
from app.schemas.incident_schema import Incident, IncidentFilter
from app.schemas.alert_schema import Alert
from app.schemas.dataset_schema import (
    DatasetRecord,
    DatasetIngestRequest,
    DatasetProblem,
    MetricSummary,
    DatasetAnalysisSummary,
    DatasetAnalysisReport,
    SampleDatasetInfo,
)
from app.schemas.common import current_utc_iso
from app.data.sample_datasets import SAMPLE_DATASETS
from app.core.logging import logger


# Known threshold baselines for automatic anomaly & problem detection
METRIC_THRESHOLDS: Dict[str, Tuple[float, str, str]] = {
    "cpu_utilization_pct": (85.0, "Compute", "CPU saturation above 85%"),
    "memory_used_pct": (85.0, "Memory", "RAM utilization above 85%"),
    "swap_used_pct": (60.0, "Memory", "High kernel swap usage above 60%"),
    "disk_usage_pct": (85.0, "Storage", "Disk partition capacity above 85%"),
    "wal_growth_rate_mb_min": (200.0, "Storage", "Rapid WAL growth above 200 MB/min"),
    "rx_dropped_per_sec": (50.0, "Network", "NIC RX packet drops exceeding 50/sec"),
    "tcp_retransmit_pct": (3.0, "Network", "TCP retransmission ratio above 3%"),
    "p99_latency_ms": (1000.0, "Application", "P99 latency breaching 1000ms SLA"),
    "http_504_error_rate_pct": (2.0, "Application", "HTTP 504 timeout error rate above 2%"),
    "inlet_temp_celsius": (35.0, "Thermal", "Rack inlet temperature exceeding 35°C"),
    "cpu_package_temp_celsius": (85.0, "Thermal", "CPU package temperature above 85°C"),
    "pod_restart_count": (5.0, "Application", "Pod restart loop (>5 restarts)"),
}


class DatasetService:
    """
    Manages dataset ingestion (CSV, JSON, JSONL, built-in samples) and computes
    comprehensive cross-incident analytics, anomaly detection, and ranked problem clusters.
    """

    DEFAULT_DATASET_ID = "ds-default-synthetic"

    def __init__(self, repo: IRepositoryContainer):
        self.repo = repo

    async def ensure_default_dataset(self) -> DatasetRecord:
        existing = await self.repo.datasets.get(self.DEFAULT_DATASET_ID)
        incidents, _ = await self.repo.incidents.list(IncidentFilter(is_historical=None, page=1, page_size=500))
        alerts = await self.repo.alerts.list(limit=500)

        if existing:
            return existing

        active_count = sum(1 for i in incidents if not i.is_historical)
        hist_count = sum(1 for i in incidents if i.is_historical)
        record = DatasetRecord(
            dataset_id=self.DEFAULT_DATASET_ID,
            name="OpsGenie-Lite Default Seed Dataset",
            description="Built-in deterministic data center incident and telemetry correlation dataset (7 active + 5 historical incidents, 21 alerts).",
            source_type="seed",
            incident_count=len(incidents),
            alert_count=len(alerts),
            active_incident_count=active_count,
            historical_incident_count=hist_count,
            incident_ids=[i.id for i in incidents],
            alert_ids=[a.id for a in alerts],
            columns_detected=["id", "title", "service", "component", "host", "rack", "data_center", "severity", "status", "category", "metrics"],
            tags=["default", "synthetic", "datacenter"],
            is_active_pool=True,
        )
        return await self.repo.datasets.save(record)

    async def list_datasets(self) -> List[DatasetRecord]:
        await self.ensure_default_dataset()
        return await self.repo.datasets.list()

    def list_sample_datasets(self) -> List[SampleDatasetInfo]:
        return [entry["info"] for entry in SAMPLE_DATASETS.values()]

    async def get_dataset(self, dataset_id: str) -> DatasetRecord:
        await self.ensure_default_dataset()
        ds = await self.repo.datasets.get(dataset_id)
        if not ds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found.",
            )
        return ds

    async def delete_dataset(self, dataset_id: str) -> Dict[str, Any]:
        if dataset_id == self.DEFAULT_DATASET_ID:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the built-in default dataset.",
            )
        deleted = await self.repo.datasets.delete(dataset_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found.",
            )
        return {"deleted": True, "dataset_id": dataset_id}

    async def load_sample_dataset(
        self,
        sample_id: str,
        mode: str = "replace"
    ) -> Tuple[DatasetRecord, DatasetAnalysisReport]:
        sample = SAMPLE_DATASETS.get(sample_id)
        if not sample:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sample dataset '{sample_id}' not found. Available: {list(SAMPLE_DATASETS.keys())}",
            )
        info: SampleDatasetInfo = sample["info"]
        req = DatasetIngestRequest(
            name=info.name,
            description=info.description,
            format="json",
            records=sample["incidents"],
            alerts=sample["alerts"],
            mode="replace" if mode == "replace" else "merge",
            tags=["sample"] + [f.lower() for f in info.focus_areas],
        )
        return await self.ingest_dataset(req, source_type_override="sample")

    async def ingest_dataset(
        self,
        req: DatasetIngestRequest,
        source_type_override: Optional[str] = None
    ) -> Tuple[DatasetRecord, DatasetAnalysisReport]:
        await self.ensure_default_dataset()

        raw_records, raw_alerts, detected_cols = self._parse_payload(req)
        if not raw_records:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Dataset contains no valid incident records.",
            )

        if req.mode == "replace":
            await self.repo.incidents.clear()
            await self.repo.alerts.clear()
            existing_all = await self.repo.datasets.list()
            for ds in existing_all:
                if ds.is_active_pool:
                    ds.is_active_pool = False
                    await self.repo.datasets.save(ds)

        dataset_id = f"ds-{uuid.uuid4().hex[:8]}"
        created_incidents: List[Incident] = []
        created_alerts: List[Alert] = []

        for idx, rec in enumerate(raw_records):
            inc = self._normalize_incident(rec, idx, dataset_id)
            await self.repo.incidents.create(inc)
            created_incidents.append(inc)

        for idx, alt_rec in enumerate(raw_alerts):
            alt = self._normalize_alert(alt_rec, idx, dataset_id)
            await self.repo.alerts.create(alt)
            created_alerts.append(alt)

        active_count = sum(1 for i in created_incidents if not i.is_historical)
        hist_count = sum(1 for i in created_incidents if i.is_historical)

        ds_record = DatasetRecord(
            dataset_id=dataset_id,
            name=req.name.strip(),
            description=req.description.strip() or f"Ingested {req.format.upper()} dataset with {len(created_incidents)} incidents.",
            source_type=source_type_override or req.format,
            incident_count=len(created_incidents),
            alert_count=len(created_alerts),
            active_incident_count=active_count,
            historical_incident_count=hist_count,
            incident_ids=[i.id for i in created_incidents],
            alert_ids=[a.id for a in created_alerts],
            columns_detected=detected_cols,
            tags=list(set(req.tags + [req.format])),
            is_active_pool=True,
        )
        await self.repo.datasets.save(ds_record)
        logger.info(
            f"Ingested dataset '{ds_record.name}' ({dataset_id}): "
            f"{len(created_incidents)} incidents, {len(created_alerts)} alerts (mode={req.mode})."
        )

        report = await self.analyze_dataset(dataset_id)
        return ds_record, report

    async def get_dataset_records(self, dataset_id: str) -> Dict[str, Any]:
        ds = await self.get_dataset(dataset_id)
        incidents, alerts = await self._load_dataset_entities(ds)
        return {
            "dataset": ds,
            "incidents": incidents,
            "alerts": alerts,
        }

    async def analyze_dataset(self, dataset_id: str) -> DatasetAnalysisReport:
        if dataset_id == "active":
            incidents, _ = await self.repo.incidents.list(IncidentFilter(is_historical=None, page=1, page_size=500))
            alerts = await self.repo.alerts.list(limit=500)
            ds_name = "Active Operational Pool"
        else:
            ds = await self.get_dataset(dataset_id)
            incidents, alerts = await self._load_dataset_entities(ds)
            ds_name = ds.name

        return self._compute_analysis_report(dataset_id, ds_name, incidents, alerts)

    async def _load_dataset_entities(self, ds: DatasetRecord) -> Tuple[List[Incident], List[Alert]]:
        all_incidents, _ = await self.repo.incidents.list(IncidentFilter(is_historical=None, page=1, page_size=1000))
        all_alerts = await self.repo.alerts.list(limit=1000)

        inc_id_set = set(ds.incident_ids)
        alt_id_set = set(ds.alert_ids)

        incidents = [i for i in all_incidents if i.id in inc_id_set] if inc_id_set else []
        alerts = [a for a in all_alerts if a.id in alt_id_set] if alt_id_set else []

        # Fallback to active pool if default seed was cleared/reloaded
        if not incidents and ds.is_active_pool:
            incidents = all_incidents
            alerts = all_alerts

        return incidents, alerts

    def _parse_payload(self, req: DatasetIngestRequest) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[str]]:
        records: List[Dict[str, Any]] = []
        alerts: List[Dict[str, Any]] = list(req.alerts or [])
        columns: List[str] = []

        if req.records is not None:
            records = [r for r in req.records if isinstance(r, dict)]
        elif req.raw_content:
            content = req.raw_content.strip()
            if not content:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="raw_content cannot be empty.",
                )
            if req.format == "csv":
                reader = csv.DictReader(io.StringIO(content))
                columns = list(reader.fieldnames or [])
                records = [dict(row) for row in reader if any(str(v or "").strip() for v in row.values())]
            elif req.format == "jsonl":
                for line_no, line in enumerate(content.splitlines(), start=1):
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        obj = json.loads(stripped)
                        if isinstance(obj, dict):
                            records.append(obj)
                    except json.JSONDecodeError as e:
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"Invalid JSONL on line {line_no}: {e}",
                        )
            else:
                try:
                    parsed = json.loads(content)
                except json.JSONDecodeError as e:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid JSON payload: {e}",
                    )
                if isinstance(parsed, list):
                    records = [r for r in parsed if isinstance(r, dict)]
                elif isinstance(parsed, dict):
                    if isinstance(parsed.get("incidents"), list):
                        records = [r for r in parsed["incidents"] if isinstance(r, dict)]
                    elif isinstance(parsed.get("records"), list):
                        records = [r for r in parsed["records"] if isinstance(r, dict)]
                    elif isinstance(parsed.get("data"), list):
                        records = [r for r in parsed["data"] if isinstance(r, dict)]
                    else:
                        records = [parsed]
                    if isinstance(parsed.get("alerts"), list) and not alerts:
                        alerts = [a for a in parsed["alerts"] if isinstance(a, dict)]

        if not columns and records:
            col_set = []
            for r in records[:20]:
                for k in r.keys():
                    if k not in col_set:
                        col_set.append(k)
            columns = col_set

        return records, alerts, columns

    def _normalize_incident(self, raw: Dict[str, Any], idx: int, dataset_id: str) -> Incident:
        def pick(*keys: str, default: Any = None) -> Any:
            lowered = {str(k).lower().strip(): v for k, v in raw.items()}
            for key in keys:
                if key in raw and raw[key] not in (None, ""):
                    return raw[key]
                if key.lower() in lowered and lowered[key.lower()] not in (None, ""):
                    return lowered[key.lower()]
            return default

        inc_id = str(pick("id", "incident_id", "ticket_id", default=f"{dataset_id}-inc-{idx + 1:03d}")).strip()
        title = str(pick("title", "summary", "name", "alert_name", "issue", default=f"Operational Incident {idx + 1}")).strip()
        description = str(pick("description", "details", "message", "body", default=title)).strip()
        service = str(pick("service", "app", "application", "microservice", default="core-service")).strip()
        component = str(pick("component", "subsystem", "module", default="runtime")).strip()
        host = str(pick("host", "hostname", "node", "server", default=f"host-{idx + 1:02d}.prod")).strip()
        rack = str(pick("rack", "zone", default="Rack-A01")).strip()
        data_center = str(pick("data_center", "datacenter", "region", "dc", default="DC1-US-East")).strip()

        raw_sev = str(pick("severity", "priority", "level", default="Medium")).strip().lower()
        sev_map = {
            "critical": "Critical", "p0": "Critical", "sev0": "Critical", "sev1": "Critical", "1": "Critical",
            "high": "High", "p1": "High", "sev2": "High", "2": "High",
            "medium": "Medium", "med": "Medium", "p2": "Medium", "sev3": "Medium", "3": "Medium", "warning": "Medium",
            "low": "Low", "p3": "Low", "sev4": "Low", "4": "Low", "info": "Low",
        }
        severity = sev_map.get(raw_sev, "Medium")

        raw_status = str(pick("status", "state", default="Open")).strip().lower()
        status_map = {
            "open": "Open", "new": "Open", "triggered": "Open", "firing": "Open",
            "investigating": "Investigating", "in_progress": "Investigating", "acknowledged": "Investigating",
            "mitigated": "Mitigated",
            "resolved": "Resolved", "fixed": "Resolved",
            "closed": "Closed",
        }
        inc_status = status_map.get(raw_status, "Open")

        category = str(pick("category", "type", "domain", default="")).strip()
        if not category:
            category = self._infer_category(title + " " + description)

        source = str(pick("source", "source_system", "monitor", default="Dataset-Import")).strip()
        created_at = str(pick("created_at", "timestamp", "time", default=current_utc_iso())).strip()
        updated_at = str(pick("updated_at", default=created_at)).strip()

        raw_hist = pick("is_historical", "historical", default=False)
        if isinstance(raw_hist, str):
            is_historical = raw_hist.strip().lower() in ("true", "1", "yes")
        else:
            is_historical = bool(raw_hist)

        resolution_summary = pick("resolution_summary", "resolution", "fix", default=None)
        if resolution_summary is not None:
            resolution_summary = str(resolution_summary)

        # Build metrics dictionary from explicit metrics dict + numeric alias columns
        metrics: Dict[str, Any] = {}
        raw_metrics = pick("metrics", default=None)
        if isinstance(raw_metrics, dict):
            metrics.update(raw_metrics)
        elif isinstance(raw_metrics, str) and raw_metrics.strip().startswith("{"):
            try:
                parsed_m = json.loads(raw_metrics)
                if isinstance(parsed_m, dict):
                    metrics.update(parsed_m)
            except Exception:
                pass

        alias_metric_map = {
            "cpu": "cpu_utilization_pct",
            "cpu_pct": "cpu_utilization_pct",
            "cpu_usage": "cpu_utilization_pct",
            "cpu_utilization": "cpu_utilization_pct",
            "cpu_utilization_pct": "cpu_utilization_pct",
            "memory": "memory_used_pct",
            "mem": "memory_used_pct",
            "mem_pct": "memory_used_pct",
            "memory_used_pct": "memory_used_pct",
            "swap": "swap_used_pct",
            "swap_used_pct": "swap_used_pct",
            "disk": "disk_usage_pct",
            "disk_pct": "disk_usage_pct",
            "disk_usage_pct": "disk_usage_pct",
            "latency": "p99_latency_ms",
            "p99_latency": "p99_latency_ms",
            "p99_latency_ms": "p99_latency_ms",
            "rx_dropped_per_sec": "rx_dropped_per_sec",
            "packet_drops": "rx_dropped_per_sec",
            "tcp_retransmit_pct": "tcp_retransmit_pct",
            "inlet_temp_celsius": "inlet_temp_celsius",
            "temperature": "inlet_temp_celsius",
            "pod_restart_count": "pod_restart_count",
            "available_replicas": "available_replicas",
        }
        known_non_metrics = {
            "id", "incident_id", "ticket_id", "title", "summary", "name", "alert_name", "issue",
            "description", "details", "message", "body", "service", "app", "application", "microservice",
            "component", "subsystem", "module", "host", "hostname", "node", "server", "rack", "zone",
            "data_center", "datacenter", "region", "dc", "severity", "priority", "level", "status", "state",
            "category", "type", "domain", "source", "source_system", "monitor", "created_at", "timestamp",
            "time", "updated_at", "is_historical", "historical", "resolution_summary", "resolution", "fix",
            "metrics", "evidence", "tags", "metadata", "related_alert_ids",
        }
        for k, v in raw.items():
            kl = str(k).lower().strip()
            if kl in alias_metric_map:
                num = self._try_float(v)
                if num is not None:
                    metrics[alias_metric_map[kl]] = num
            elif kl not in known_non_metrics:
                num = self._try_float(v)
                if num is not None:
                    metrics[kl] = num

        raw_tags = pick("tags", default=[])
        if isinstance(raw_tags, str):
            tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
        elif isinstance(raw_tags, list):
            tags = [str(t).strip() for t in raw_tags if str(t).strip()]
        else:
            tags = []
        if dataset_id not in tags:
            tags.append(dataset_id)

        raw_rel_alerts = pick("related_alert_ids", default=[])
        if isinstance(raw_rel_alerts, str):
            related_alert_ids = [a.strip() for a in raw_rel_alerts.split(",") if a.strip()]
        elif isinstance(raw_rel_alerts, list):
            related_alert_ids = [str(a).strip() for a in raw_rel_alerts if str(a).strip()]
        else:
            related_alert_ids = []

        raw_meta = pick("metadata", default={})
        metadata = dict(raw_meta) if isinstance(raw_meta, dict) else {}
        metadata["dataset_id"] = dataset_id
        metadata.setdefault("tier", "tier-1" if severity == "Critical" else "tier-2")

        raw_ev = pick("evidence", default=[])
        evidence = list(raw_ev) if isinstance(raw_ev, list) else []

        return Incident(
            id=inc_id,
            title=title,
            description=description,
            service=service,
            component=component,
            host=host,
            rack=rack,
            data_center=data_center,
            severity=severity,
            status=inc_status,
            category=category,
            source=source,
            created_at=created_at,
            updated_at=updated_at,
            related_alert_ids=related_alert_ids,
            metrics=metrics,
            evidence=evidence,
            tags=tags,
            metadata=metadata,
            is_historical=is_historical,
            resolution_summary=resolution_summary,
        )

    def _normalize_alert(self, raw: Dict[str, Any], idx: int, dataset_id: str) -> Alert:
        aid = str(raw.get("id") or f"{dataset_id}-alt-{idx + 1:03d}")
        obs = self._try_float(raw.get("observed_value"))
        thr = self._try_float(raw.get("threshold"))
        return Alert(
            id=aid,
            source_system=str(raw.get("source_system") or "Dataset-Import"),
            metric_name=str(raw.get("metric_name") or "custom.metric"),
            host=str(raw.get("host") or "unknown-host"),
            component=str(raw.get("component") or "runtime"),
            observed_value=obs if obs is not None else 0.0,
            threshold=thr if thr is not None else 0.0,
            severity=str(raw.get("severity") or "Medium").capitalize(),
            timestamp=str(raw.get("timestamp") or current_utc_iso()),
            description=str(raw.get("description") or "Imported alert"),
            correlation_id=raw.get("correlation_id"),
            incident_id=raw.get("incident_id"),
            metadata={"dataset_id": dataset_id},
        )

    @staticmethod
    def _try_float(val: Any) -> Optional[float]:
        if isinstance(val, bool) or val is None:
            return None
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            s = val.strip().rstrip("%")
            if not s:
                return None
            try:
                return float(s)
            except ValueError:
                return None
        return None

    @staticmethod
    def _infer_category(text: str) -> str:
        t = text.lower()
        if any(k in t for k in ("cpu", "thread", "load", "compute")):
            return "Compute"
        if any(k in t for k in ("memory", "ram", "swap", "oom", "heap")):
            return "Memory"
        if any(k in t for k in ("disk", "storage", "wal", "volume", "nvme", "etcd")):
            return "Storage"
        if any(k in t for k in ("network", "packet", "tcp", "dns", "bgp", "nic")):
            return "Network"
        if any(k in t for k in ("temp", "thermal", "cooling", "crac", "prochot")):
            return "Thermal"
        return "Application"

    def _compute_analysis_report(
        self,
        dataset_id: str,
        dataset_name: str,
        incidents: List[Incident],
        alerts: List[Alert],
    ) -> DatasetAnalysisReport:
        active_incs = [i for i in incidents if not i.is_historical]
        hist_incs = [i for i in incidents if i.is_historical]
        eval_pool = active_incs if active_incs else incidents

        sev_counts = Counter(i.severity for i in eval_pool)
        cat_counts = Counter(i.category for i in eval_pool)
        status_counts = Counter(i.status for i in eval_pool)
        service_counts = Counter(i.service for i in eval_pool)
        host_counts = Counter(i.host for i in eval_pool)
        dc_counts = Counter(i.data_center for i in eval_pool)

        # Weighted risk per service / host to identify riskiest entities
        sev_weight = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
        service_risk: Dict[str, int] = defaultdict(int)
        host_risk: Dict[str, int] = defaultdict(int)
        for inc in eval_pool:
            w = sev_weight.get(inc.severity, 1)
            service_risk[inc.service] += w
            host_risk[inc.host] += w

        riskiest_service = max(service_risk.items(), key=lambda x: x[1])[0] if service_risk else None
        riskiest_host = max(host_risk.items(), key=lambda x: x[1])[0] if host_risk else None

        # Metric statistics across incidents
        metric_values: Dict[str, List[float]] = defaultdict(list)
        for inc in eval_pool:
            for m_key, m_val in (inc.metrics or {}).items():
                num = self._try_float(m_val)
                if num is not None:
                    metric_values[m_key].append(num)

        metric_stats: List[MetricSummary] = []
        anomalies: List[str] = []
        for m_name, vals in sorted(metric_values.items()):
            avg_v = round(sum(vals) / len(vals), 2)
            min_v = round(min(vals), 2)
            max_v = round(max(vals), 2)
            thresh_info = METRIC_THRESHOLDS.get(m_name)
            threshold_hint = thresh_info[0] if thresh_info else None

            anomaly_count = 0
            if threshold_hint is not None:
                anomaly_count = sum(1 for v in vals if v > threshold_hint)
            elif len(vals) >= 3:
                mean = sum(vals) / len(vals)
                variance = sum((v - mean) ** 2 for v in vals) / len(vals)
                std = variance ** 0.5
                if std > 0:
                    anomaly_count = sum(1 for v in vals if abs(v - mean) > 1.8 * std)

            if anomaly_count > 0 and thresh_info:
                anomalies.append(
                    f"Metric '{m_name}' breached threshold ({threshold_hint}) in {anomaly_count} incident(s) (peak {max_v})."
                )

            metric_stats.append(
                MetricSummary(
                    metric_name=m_name,
                    count=len(vals),
                    min_value=min_v,
                    max_value=max_v,
                    avg_value=avg_v,
                    anomaly_count=anomaly_count,
                    threshold_hint=threshold_hint,
                )
            )

        # Problem Discovery Engine
        problems: List[DatasetProblem] = []
        p_idx = 1

        # 1. Critical unresolved P0 incidents
        critical_open = [
            i for i in eval_pool
            if i.severity == "Critical" and i.status in ("Open", "Investigating")
        ]
        if critical_open:
            problems.append(
                DatasetProblem(
                    problem_id=f"prob-{p_idx:03d}",
                    title=f"{len(critical_open)} Unresolved Critical (P0) Incident(s) Requiring Immediate Triage",
                    severity="Critical",
                    category="Critical-Outage",
                    impact_score=min(100, 75 + len(critical_open) * 5),
                    affected_count=len(critical_open),
                    affected_incident_ids=[i.id for i in critical_open],
                    affected_services=sorted({i.service for i in critical_open}),
                    affected_hosts=sorted({i.host for i in critical_open}),
                    evidence=[f"[{i.id}] {i.title} ({i.service} on {i.host})" for i in critical_open[:5]],
                    root_cause_pattern="Unmitigated tier-1 critical service degradation across production nodes.",
                    recommended_action="Run LangGraph investigation on each P0 incident and approve high-priority mitigations first.",
                )
            )
            p_idx += 1

        # 2. Category / Telemetry Bottleneck Clusters
        by_cat: Dict[str, List[Incident]] = defaultdict(list)
        for inc in eval_pool:
            by_cat[inc.category].append(inc)

        for cat, cat_incs in sorted(by_cat.items(), key=lambda x: len(x[1]), reverse=True):
            breached_notes: List[str] = []
            for inc in cat_incs:
                for mk, mv in (inc.metrics or {}).items():
                    num = self._try_float(mv)
                    if num is not None and mk in METRIC_THRESHOLDS and num > METRIC_THRESHOLDS[mk][0]:
                        breached_notes.append(f"{inc.id}: {mk}={num} (>{METRIC_THRESHOLDS[mk][0]})")
                    if mk == "available_replicas" and num == 0:
                        breached_notes.append(f"{inc.id}: available_replicas=0 (service down)")

            if len(cat_incs) >= 2 or breached_notes:
                max_sev = "Critical" if any(i.severity == "Critical" for i in cat_incs) else (
                    "High" if any(i.severity == "High" for i in cat_incs) else "Medium"
                )
                impact = min(98, 45 + len(cat_incs) * 12 + len(breached_notes) * 6)
                problems.append(
                    DatasetProblem(
                        problem_id=f"prob-{p_idx:03d}",
                        title=f"{cat} Bottleneck Cluster ({len(cat_incs)} incident(s))",
                        severity=max_sev,
                        category=cat,
                        impact_score=impact,
                        affected_count=len(cat_incs),
                        affected_incident_ids=[i.id for i in cat_incs],
                        affected_services=sorted({i.service for i in cat_incs}),
                        affected_hosts=sorted({i.host for i in cat_incs}),
                        evidence=breached_notes[:5] if breached_notes else [f"{i.id}: {i.title}" for i in cat_incs[:4]],
                        root_cause_pattern=f"Concentrated {cat.lower()} resource pressure or subsystem failure impacting {len({i.service for i in cat_incs})} service(s).",
                        recommended_action=f"Prioritize {cat.lower()} diagnostics and review historical resolutions for {', '.join(sorted({i.service for i in cat_incs})[:3])}.",
                    )
                )
                p_idx += 1

        # 3. Host Hotspots (hosts with >= 2 incidents or >= 2 alerts)
        alerts_by_host: Dict[str, List[Alert]] = defaultdict(list)
        for alt in alerts:
            alerts_by_host[alt.host].append(alt)

        for host, count in host_counts.items():
            host_incs = [i for i in eval_pool if i.host == host]
            host_alts = alerts_by_host.get(host, [])
            if count >= 2 or len(host_alts) >= 3:
                problems.append(
                    DatasetProblem(
                        problem_id=f"prob-{p_idx:03d}",
                        title=f"Host Concentration Hotspot: {host}",
                        severity="High" if any(i.severity in ("Critical", "High") for i in host_incs) else "Medium",
                        category="Host-Hotspot",
                        impact_score=min(95, 50 + count * 15 + len(host_alts) * 5),
                        affected_count=len(host_incs),
                        affected_incident_ids=[i.id for i in host_incs],
                        affected_services=sorted({i.service for i in host_incs}),
                        affected_hosts=[host],
                        evidence=[
                            f"{len(host_incs)} incident(s) and {len(host_alts)} correlated alert(s) on {host}",
                            *[f"{i.id} ({i.severity}): {i.title}" for i in host_incs[:3]],
                        ],
                        root_cause_pattern=f"Multiple co-located failures on host {host} suggest noisy-neighbor contention, hardware/thermal stress, or node-level exhaustion.",
                        recommended_action=f"Isolate or drain workloads from {host} and inspect host-level CPU/memory/thermal telemetry.",
                    )
                )
                p_idx += 1

        # 4. Telemetry & Historical Coverage Gaps
        missing_metrics_incs = [i for i in eval_pool if not i.metrics]
        if missing_metrics_incs:
            anomalies.append(
                f"{len(missing_metrics_incs)} incident(s) have empty telemetry metrics ({', '.join(i.id for i in missing_metrics_incs[:5])})."
            )
            problems.append(
                DatasetProblem(
                    problem_id=f"prob-{p_idx:03d}",
                    title=f"Telemetry Blindspot on {len(missing_metrics_incs)} Incident(s)",
                    severity="Medium",
                    category="Observability-Gap",
                    impact_score=48,
                    affected_count=len(missing_metrics_incs),
                    affected_incident_ids=[i.id for i in missing_metrics_incs],
                    affected_services=sorted({i.service for i in missing_metrics_incs}),
                    affected_hosts=sorted({i.host for i in missing_metrics_incs}),
                    evidence=[f"{i.id} ({i.service} on {i.host}) has 0 attached telemetry counters" for i in missing_metrics_incs[:4]],
                    root_cause_pattern="Telemetry collector gap or incomplete dataset fields reduce diagnostic confidence.",
                    recommended_action="Verify metric exporter agents on affected hosts or enrich dataset rows with CPU/memory/latency counters.",
                )
            )
            p_idx += 1

        # Rank problems by impact_score descending
        problems.sort(key=lambda p: p.impact_score, reverse=True)

        # Resolution coverage: % of active incidents whose service/category matches a historical resolution
        hist_services = {(h.service.lower(), h.category.lower()) for h in hist_incs}
        covered = sum(
            1 for i in eval_pool
            if (i.service.lower(), i.category.lower()) in hist_services or i.resolution_summary
        )
        resolution_coverage_pct = round((covered / len(eval_pool) * 100.0), 1) if eval_pool else 0.0

        # Overall health score (100 minus severity & anomaly penalties, bounded 5..100)
        penalty = (
            sev_counts.get("Critical", 0) * 12
            + sev_counts.get("High", 0) * 7
            + sev_counts.get("Medium", 0) * 3
            + min(20, len(anomalies) * 3)
        )
        health_score = max(5, min(100, 100 - penalty)) if eval_pool else 100

        recommendations: List[str] = []
        if critical_open:
            recommendations.append(
                f"Immediate Triage: Investigate {len(critical_open)} open Critical incident(s) starting with {critical_open[0].id} ({critical_open[0].service})."
            )
        if riskiest_service:
            recommendations.append(
                f"Service Hardening: '{riskiest_service}' carries the highest incident risk load; audit capacity, concurrency limits, and historical fixes."
            )
        if riskiest_host:
            recommendations.append(
                f"Host Inspection: '{riskiest_host}' is the highest-concentration host; inspect hardware health and co-located workload contention."
            )
        if resolution_coverage_pct < 70.0 and eval_pool:
            recommendations.append(
                f"Knowledge Base Gap: Only {resolution_coverage_pct}% of active incidents match historical resolutions; document post-mortems once resolved."
            )
        if not recommendations:
            recommendations.append("Dataset shows healthy operational baseline with no critical bottlenecks detected.")

        summary = DatasetAnalysisSummary(
            total_incidents=len(incidents),
            active_incidents=len(active_incs),
            historical_incidents=len(hist_incs),
            total_alerts=len(alerts),
            unique_hosts=len(host_counts),
            unique_services=len(service_counts),
            unique_data_centers=len(dc_counts),
            health_score=health_score,
            riskiest_service=riskiest_service,
            riskiest_host=riskiest_host,
            resolution_coverage_pct=resolution_coverage_pct,
        )

        return DatasetAnalysisReport(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            summary=summary,
            distributions={
                "severity": dict(sev_counts),
                "category": dict(cat_counts),
                "status": dict(status_counts),
                "service": dict(service_counts),
                "host": dict(host_counts),
                "data_center": dict(dc_counts),
            },
            metric_statistics=metric_stats,
            problems=problems,
            anomalies=anomalies,
            recommendations=recommendations,
        )
