import pytest
from httpx import AsyncClient
from app.core.config import settings


@pytest.mark.asyncio
async def test_24_list_datasets_and_samples(client: AsyncClient):
    """Dataset endpoints expose the default seeded dataset and curated samples."""
    ds_resp = await client.get("/api/v1/datasets")
    assert ds_resp.status_code == 200
    datasets = ds_resp.json()
    assert len(datasets) >= 1
    assert any(d["dataset_id"] == "ds-default-synthetic" for d in datasets)

    samples_resp = await client.get("/api/v1/datasets/samples")
    assert samples_resp.status_code == 200
    samples = samples_resp.json()
    assert len(samples) == 3


@pytest.mark.asyncio
async def test_25_ingest_csv_dataset_and_analyze_problems(client: AsyncClient):
    """CSV ingestion normalizes columns, computes health score, and surfaces problem clusters."""
    csv_payload = "\n".join([
        "id,title,service,host,severity,category,cpu_utilization_pct,p99_latency_ms",
        "csv-inc-1,Checkout CPU Saturation,checkout-api,web-01,Critical,Compute,98.4,1500",
        "csv-inc-2,Checkout Timeout Storm,checkout-api,web-01,Critical,Application,92.1,4200",
        "csv-inc-3,Missing Telemetry Node,billing-job,batch-02,Medium,Application,,",
    ])
    resp = await client.post(
        "/api/v1/datasets/ingest",
        json={
            "name": "Custom CSV Outage",
            "format": "csv",
            "raw_content": csv_payload,
            "mode": "merge",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    dataset = data["dataset"]
    analysis = data["analysis"]

    assert dataset["incident_count"] == 3
    assert analysis["summary"]["active_incidents"] == 3
    assert analysis["summary"]["riskiest_service"] == "checkout-api"
    assert analysis["summary"]["riskiest_host"] == "web-01"
    assert len(analysis["problems"]) >= 2
    assert any("web-01" in p["affected_hosts"] for p in analysis["problems"])


@pytest.mark.asyncio
async def test_26_load_sample_dataset_replace_mode(client: AsyncClient):
    """Sample dataset loader replaces active pool and computes full analysis."""
    resp = await client.post("/api/v1/datasets/samples/ecommerce-blackfriday-spike/load?mode=replace")
    assert resp.status_code == 201
    data = resp.json()
    assert data["dataset"]["source_type"] == "sample"
    assert data["analysis"]["summary"]["total_incidents"] == 7
    assert data["analysis"]["summary"]["total_alerts"] == 8
    assert len(data["analysis"]["problems"]) > 0


@pytest.mark.asyncio
async def test_27_chatbot_problem_discovery_and_incident_followup(client: AsyncClient):
    """Chatbot answers dataset problem queries and maintains session context for follow-ups."""
    chat1 = await client.post(
        "/api/v1/chat",
        json={"message": "What are the top problems in this dataset?"},
    )
    assert chat1.status_code == 200
    body1 = chat1.json()
    assert body1["intent"] == "dataset_problems"
    assert len(body1["problems_highlighted"]) > 0
    assert "session_id" in body1

    session_id = body1["session_id"]
    chat2 = await client.post(
        "/api/v1/chat",
        json={
            "session_id": session_id,
            "message": "Analyze root cause and how do I fix inc-cpu-101?",
        },
    )
    assert chat2.status_code == 200
    body2 = chat2.json()
    assert body2["intent"] == "incident_detail"
    assert body2["incident_id"] == "inc-cpu-101"
    assert "Risk Score" in body2["reply"]

    hist = await client.get(f"/api/v1/chat/sessions/{session_id}")
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) == 4


@pytest.mark.asyncio
async def test_28_create_incident_endpoint(client: AsyncClient):
    """POST /api/v1/incidents creates a new incident in the active pool."""
    resp = await client.post(
        "/api/v1/incidents",
        json={
            "title": "Synthetic Disk IOPS Spike",
            "description": "High disk IOPS wait on storage node",
            "service": "ledger-db",
            "component": "nvme0",
            "host": "dc1-db-09.prod",
            "rack": "Rack-D04",
            "data_center": "DC1-US-East",
            "severity": "High",
            "category": "Storage",
            "source": "Prometheus",
            "metrics": {"disk_usage_pct": 91.5},
        },
    )
    assert resp.status_code == 201
    created = resp.json()
    assert created["service"] == "ledger-db"
    assert created["metrics"]["disk_usage_pct"] == 91.5


@pytest.mark.asyncio
async def test_29_serverless_inline_investigation_execution(client: AsyncClient, monkeypatch):
    """Serverless inline mode completes the 12-stage graph before returning."""
    monkeypatch.setattr(settings, "RUN_INVESTIGATIONS_INLINE", True)
    resp = await client.post(
        "/api/v1/incidents/inc-cpu-101/investigate",
        json={"force_refresh": True},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"

    inv_resp = await client.get(f"/api/v1/investigations/{body['investigation_id']}")
    assert inv_resp.status_code == 200
    inv_data = inv_resp.json()
    assert inv_data["status"] == "completed"
    assert inv_data["report_available"] is True
    assert inv_data["report"] is not None
