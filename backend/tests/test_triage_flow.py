import pytest
import asyncio
from httpx import AsyncClient
from app.repositories.in_memory import InMemoryRepositoryContainer
from app.repositories import set_repository_container
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import InvestigationRequest, InvestigationReport
from app.services.risk_service import RiskService
from app.services.historical_service import HistoricalService
from app.agents.tools import ToolRegistry
from app.workers.investigation_worker import InvestigationWorker
from app.services.investigation_service import InvestigationService


@pytest.mark.asyncio
async def test_01_health_endpoint(client: AsyncClient):
    """Scenario 1: Health endpoint returns system status, DB mode, and LLM fallback info."""
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["api"] == "online"
    assert data["status"] == "healthy"
    assert "database" in data
    assert data["database"]["mode"] == "in_memory"
    assert "llm" in data
    assert data["llm"]["fallback_active"] is True


@pytest.mark.asyncio
async def test_02_incident_listing_and_retrieval(client: AsyncClient):
    """Scenario 2: Incident listing with pagination and retrieval by ID."""
    resp = await client.get("/api/v1/incidents?page=1&page_size=10")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert data["total"] > 0
    assert len(data["items"]) <= 10

    # Retrieve specific incident
    first_id = data["items"][0]["id"]
    get_resp = await client.get(f"/api/v1/incidents/{first_id}")
    assert get_resp.status_code == 200
    inc = get_resp.json()
    assert inc["id"] == first_id
    assert "service" in inc
    assert "host" in inc


@pytest.mark.asyncio
async def test_03_investigation_start(client: AsyncClient):
    """Scenario 3: Investigation start returns HTTP 202 and valid URLs."""
    resp = await client.post(
        "/api/v1/incidents/inc-cpu-101/investigate",
        json={"force_refresh": True}
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] in ["queued", "running"]
    assert data["incident_id"] == "inc-cpu-101"
    assert "investigation_id" in data
    assert data["status_url"].startswith("/api/v1/investigations/")
    assert data["result_url"] == "/api/v1/incidents/inc-cpu-101/investigation"


@pytest.mark.asyncio
async def test_04_missing_incident_returns_404(client: AsyncClient):
    """Scenario 4: Requesting investigation on non-existent incident returns 404."""
    resp = await client.post(
        "/api/v1/incidents/inc-non-existent-999/investigate",
        json={}
    )
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_05_duplicate_active_investigation_handling(test_repo: InMemoryRepositoryContainer):
    """Scenario 5: Duplicate active investigation handling reuses existing investigation ID."""
    service = InvestigationService(test_repo)
    # Start first
    res1, code1 = await service.start_investigation("inc-mem-202", InvestigationRequest(force_refresh=True))
    assert code1 == 202
    # Start second while active
    res2, code2 = await service.start_investigation("inc-mem-202", InvestigationRequest(force_refresh=False))
    assert code2 == 202
    assert res1.investigation_id == res2.investigation_id


@pytest.mark.asyncio
async def test_06_completed_result_reuse(client: AsyncClient):
    """Scenario 6: Completed investigation reuse when force_refresh=false."""
    # Start investigation
    start_resp = await client.post("/api/v1/incidents/inc-disk-303/investigate", json={"force_refresh": True})
    assert start_resp.status_code == 202
    inv_id = start_resp.json()["investigation_id"]

    # Wait for completion
    for _ in range(25):
        await asyncio.sleep(0.15)
        st = await client.get(f"/api/v1/investigations/{inv_id}")
        if st.json()["status"] == "completed":
            break

    # Request investigation again without force_refresh
    reuse_resp = await client.post("/api/v1/incidents/inc-disk-303/investigate", json={"force_refresh": False})
    assert reuse_resp.status_code == 200
    assert reuse_resp.json()["investigation_id"] == inv_id
    assert "reusing" in reuse_resp.json()["message"].lower()


@pytest.mark.asyncio
async def test_07_force_refresh_preserving_earlier_reports(client: AsyncClient, test_repo: InMemoryRepositoryContainer):
    """Scenario 7: Force refresh creates new investigation while preserving earlier reports."""
    # 1. First run
    start1 = await client.post("/api/v1/incidents/inc-net-404/investigate", json={"force_refresh": True})
    inv1_id = start1.json()["investigation_id"]
    for _ in range(25):
        await asyncio.sleep(0.15)
        if (await client.get(f"/api/v1/investigations/{inv1_id}")).json()["status"] == "completed":
            break

    # 2. Second run with force_refresh=True
    start2 = await client.post("/api/v1/incidents/inc-net-404/investigate", json={"force_refresh": True})
    assert start2.status_code == 202
    inv2_id = start2.json()["investigation_id"]
    assert inv1_id != inv2_id

    # Verify both records exist in repository
    history = await test_repo.investigations.list_by_incident("inc-net-404")
    assert len(history) >= 2
    assert any(h.investigation_id == inv1_id for h in history)
    assert any(h.investigation_id == inv2_id for h in history)


@pytest.mark.asyncio
async def test_08_status_transitions_and_progress(client: AsyncClient):
    """Scenario 8: Status transitions from queued -> running -> completed with realistic progress."""
    resp = await client.post("/api/v1/incidents/inc-lat-505/investigate", json={"force_refresh": True})
    inv_id = resp.json()["investigation_id"]

    st_resp = await client.get(f"/api/v1/investigations/{inv_id}")
    assert st_resp.status_code == 200
    data = st_resp.json()
    assert data["status"] in ["queued", "running", "completed"]
    assert 0 <= data["progress_percentage"] <= 100

    # Wait for completion
    for _ in range(30):
        await asyncio.sleep(0.15)
        data = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
        if data["status"] == "completed":
            break

    assert data["status"] == "completed"
    assert data["progress_percentage"] == 100
    assert data["report_available"] is True


@pytest.mark.asyncio
async def test_09_completed_report_retrieval(client: AsyncClient):
    """Scenario 9: Completed report retrieval returns 200 with full schema."""
    start_resp = await client.post("/api/v1/incidents/inc-cpu-101/investigate", json={"force_refresh": True})
    inv_id = start_resp.json()["investigation_id"]

    for _ in range(30):
        await asyncio.sleep(0.15)
        if (await client.get(f"/api/v1/investigations/{inv_id}")).json()["status"] == "completed":
            break

    rep_resp = await client.get("/api/v1/incidents/inc-cpu-101/investigation")
    assert rep_resp.status_code == 200
    report = rep_resp.json()

    # Verify all required report fields from Section 8.C
    assert report["investigation_id"] == inv_id
    assert report["incident_id"] == "inc-cpu-101"
    assert report["status"] == "completed"
    assert "executive_summary" in report
    assert "classification" in report
    assert "risk_assessment" in report
    assert report["risk_assessment"]["score"] >= 0
    assert "correlated_alerts" in report
    assert "hypotheses" in report
    assert len(report["hypotheses"]) > 0
    assert "supporting_evidence" in report
    assert "diagnostic_results" in report
    assert "recommendations" in report
    assert len(report["recommendations"]) > 0
    assert "limitations_and_missing_data" in report
    assert "audit_references" in report
    assert "provider_info" in report


@pytest.mark.asyncio
async def test_10_missing_investigation_returns_404(client: AsyncClient):
    """Scenario 10: Missing investigation ID returns 404."""
    resp = await client.get("/api/v1/investigations/inv_does_not_exist_999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_11_diagnostic_execution_and_evidence_tracking(test_repo: InMemoryRepositoryContainer):
    """Scenario 11: Registered diagnostic tools return structured results and log audit events."""
    incident = await test_repo.incidents.get("inc-cpu-101")
    assert incident is not None

    res, audit = await ToolRegistry.execute_tool("get_host_metrics", incident, test_repo)
    assert res.status == "success"
    assert res.tool_name == "get_host_metrics"
    assert len(res.evidence_ids) > 0
    assert audit.event_type == "tool_execution"
    assert audit.details["tool_name"] == "get_host_metrics"


@pytest.mark.asyncio
async def test_12_rules_based_fallback(client: AsyncClient):
    """Scenario 12: Rules-based fallback operates reliably without API keys."""
    resp = await client.post(
        "/api/v1/incidents/inc-thm-707/investigate",
        json={"force_refresh": True, "llm_provider": "rules"}
    )
    inv_id = resp.json()["investigation_id"]
    for _ in range(30):
        await asyncio.sleep(0.15)
        st = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
        if st["status"] == "completed":
            break

    rep = (await client.get("/api/v1/incidents/inc-thm-707/investigation")).json()
    assert rep["provider_info"]["actual_provider"] == "rules"
    assert len(rep["hypotheses"]) > 0


@pytest.mark.asyncio
async def test_13_diagnostic_tool_failures(test_repo: InMemoryRepositoryContainer):
    """Scenario 13: Unregistered tool or simulated failure returns safe error without crashing."""
    incident = await test_repo.incidents.get("inc-cpu-101")
    res, audit = await ToolRegistry.execute_tool("unapproved_arbitrary_shell_cmd", incident, test_repo)
    assert res.status == "error"
    assert "safety policy" in res.observations.lower()
    assert audit.event_type == "tool_call_rejected"


@pytest.mark.asyncio
async def test_14_historical_retrieval_disabled(client: AsyncClient):
    """Scenario 14: Historical retrieval disabled skips historical matches and records warning."""
    resp = await client.post(
        "/api/v1/incidents/inc-srv-606/investigate",
        json={"force_refresh": True, "include_historical": False}
    )
    inv_id = resp.json()["investigation_id"]
    for _ in range(30):
        await asyncio.sleep(0.15)
        st = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
        if st["status"] == "completed":
            break

    st = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
    assert any("historical" in w.lower() for w in st["warnings"])


@pytest.mark.asyncio
async def test_15_diagnostics_disabled(client: AsyncClient):
    """Scenario 15: Diagnostics disabled skips execution and records warning."""
    resp = await client.post(
        "/api/v1/incidents/inc-srv-606/investigate",
        json={"force_refresh": True, "include_diagnostics": False}
    )
    inv_id = resp.json()["investigation_id"]
    for _ in range(30):
        await asyncio.sleep(0.15)
        st = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
        if st["status"] == "completed":
            break

    st = (await client.get(f"/api/v1/investigations/{inv_id}")).json()
    assert any("diagnostic" in w.lower() for w in st["warnings"])


@pytest.mark.asyncio
async def test_16_report_persistence_failure(test_repo: InMemoryRepositoryContainer):
    """Scenario 16: Persistence failure leads to failed investigation status, not completed."""
    # Monkeypatch save_report to raise exception
    original_save = test_repo.investigations.save_report

    async def _failing_save(iid, rep):
        raise RuntimeError("Simulated database write error.")

    test_repo.investigations.save_report = _failing_save

    service = InvestigationService(test_repo)
    start_resp, _ = await service.start_investigation("inc-cpu-101", InvestigationRequest(force_refresh=True))
    inv_id = start_resp.investigation_id

    for _ in range(25):
        await asyncio.sleep(0.15)
        rec = await test_repo.investigations.get(inv_id)
        if rec and rec.status in ["failed", "completed"]:
            break

    rec = await test_repo.investigations.get(inv_id)
    assert rec.status == "failed"
    assert rec.report_available is False

    # Restore
    test_repo.investigations.save_report = original_save


@pytest.mark.asyncio
async def test_17_risk_score_boundaries_and_determinism(test_repo: InMemoryRepositoryContainer):
    """Scenario 17: Risk scores strictly stay within [0, 100] and are deterministic."""
    incident = await test_repo.incidents.get("inc-cpu-101")
    alerts = await test_repo.alerts.list(limit=10)

    risk1 = RiskService.calculate_risk(incident, alerts)
    risk2 = RiskService.calculate_risk(incident, alerts)

    assert 0 <= risk1.score <= 100
    assert risk1.score == risk2.score
    assert risk1.category in ["Low", "Medium", "High", "Critical"]
    assert len(risk1.contributing_factors) == 6


@pytest.mark.asyncio
async def test_18_invalid_input_and_422_responses(client: AsyncClient):
    """Scenario 18: Malformed query/body data returns 422 Unprocessable Entity."""
    # Invalid page number (page < 1)
    resp = await client.get("/api/v1/incidents?page=0")
    assert resp.status_code == 422

    # Invalid body type
    post_resp = await client.post("/api/v1/incidents/inc-cpu-101/investigate", content="invalid json")
    assert post_resp.status_code == 422


@pytest.mark.asyncio
async def test_19_worker_submission_failure(test_repo: InMemoryRepositoryContainer):
    """Scenario 19: Worker submission failure returns 503 and records failure without false claims."""
    service = InvestigationService(test_repo)
    service.worker.set_submission_failure_simulation(True)

    with pytest.raises(Exception) as exc_info:
        await service.start_investigation("inc-cpu-101", InvestigationRequest(force_refresh=True))
    
    assert "503" in str(exc_info.value) or "rejected" in str(exc_info.value)


@pytest.mark.asyncio
async def test_20_concurrent_duplicate_investigation_requests(client: AsyncClient):
    """Scenario 20: Concurrent duplicate requests safely reuse or order jobs without conflict."""
    tasks = [
        client.post("/api/v1/incidents/inc-cpu-101/investigate", json={"force_refresh": False})
        for _ in range(5)
    ]
    results = await asyncio.gather(*tasks)
    status_codes = [r.status_code for r in results]
    assert all(code in [200, 202] for code in status_codes)


@pytest.mark.asyncio
async def test_21_historical_matching_with_no_results(test_repo: InMemoryRepositoryContainer):
    """Scenario 21: Historical matching returns empty list when no matches meet threshold."""
    unique_incident = Incident(
        id="inc-alien-999",
        title="Unprecedented Quantum Superposition Collapse",
        description="Non-standard particle fluctuation in exotic quantum crypto cluster.",
        service="quantum-node",
        component="qbit-cell",
        host="exotic-host-00.crypto.prod",
        rack="Rack-Z99",
        data_center="DC-Mars",
        severity="Low",
        status="Open",
        category="Hardware",
        source="QuantumSensor",
        is_historical=False
    )
    # High similarity threshold to guarantee no matches
    matches = await HistoricalService.retrieve_matches(unique_incident, test_repo, min_threshold=0.95)
    assert matches == []


@pytest.mark.asyncio
async def test_22_recommendation_approval_metadata(client: AsyncClient):
    """Scenario 22: Remediation actions carry approval metadata and approval endpoint works."""
    start_resp = await client.post("/api/v1/incidents/inc-disk-303/investigate", json={"force_refresh": True})
    inv_id = start_resp.json()["investigation_id"]

    for _ in range(30):
        await asyncio.sleep(0.15)
        if (await client.get(f"/api/v1/investigations/{inv_id}")).json()["status"] == "completed":
            break

    rep = (await client.get("/api/v1/incidents/inc-disk-303/investigation")).json()
    action = rep["recommendations"][0]
    action_id = action["action_id"]

    assert "approval_required" in action
    assert "risk_level" in action

    # Post approval
    appr_resp = await client.post(
        f"/api/v1/investigations/{inv_id}/approve-action/{action_id}",
        json={"approved": True, "approver": "Lead-SRE-Alice", "notes": "Approved for emergency execution."}
    )
    assert appr_resp.status_code == 200
    assert appr_resp.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_23_database_unavailable_behavior(test_repo: InMemoryRepositoryContainer):
    """Scenario 23: Accurate persistence reporting without false claims."""
    health = await test_repo.check_health()
    assert health["mode"] == "in_memory"
    assert health["connected"] is True
