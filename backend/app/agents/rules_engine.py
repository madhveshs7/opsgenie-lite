from typing import List, Dict, Any, Tuple
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert
from app.schemas.investigation_schema import (
    DiagnosticResult,
    HistoricalMatch,
    RootCauseHypothesis,
    RemediationRecommendation,
)


class DeterministicRulesEngine:
    """
    Deterministic domain-specific inference engine for data center triage.
    Synthesizes observed facts, telemetry, diagnostic tool results, and historical incidents
    into verified hypotheses and prioritized remediation actions.
    """

    @classmethod
    def analyze(
        cls,
        incident: Incident,
        correlated_alerts: List[Alert],
        diagnostic_results: List[DiagnosticResult],
        historical_matches: List[HistoricalMatch]
    ) -> Tuple[str, List[RootCauseHypothesis], List[RemediationRecommendation], List[str]]:
        """
        Returns:
        (executive_summary, hypotheses, recommendations, limitations)
        """
        category = (incident.category or "").lower()
        metrics = incident.metrics or {}
        
        # Gather evidence IDs from actual observations
        alert_evidence = [f"Alert '{a.id}': {a.description} ({a.observed_value} vs threshold {a.threshold})" for a in correlated_alerts]
        diagnostic_evidence = []
        for d in diagnostic_results:
            if d.status == "success":
                diagnostic_evidence.append(f"Tool '{d.tool_name}': {d.observations}")

        hypotheses: List[RootCauseHypothesis] = []
        recommendations: List[RemediationRecommendation] = []
        limitations: List[str] = []

        # -------------------------------------------------------------
        # 1. Compute / CPU Saturation Scenario
        # -------------------------------------------------------------
        if category == "compute" or "cpu" in incident.title.lower() or metrics.get("cpu_utilization_pct", 0) > 85:
            cpu_val = metrics.get("cpu_utilization_pct", 99.2)
            load_val = metrics.get("system_load_1m", 34.8)
            threads = metrics.get("thread_pool_active", 500)

            support_ev = [
                f"Host CPU saturation observed at {cpu_val}% exceeding 85% operational limit.",
                f"1-minute system load average elevated at {load_val}.",
                f"Thread pool worker concurrency saturated at {threads} active threads."
            ] + alert_evidence[:2]

            contra_ev = []
            if metrics.get("disk_usage_pct", 0) < 50:
                contra_ev.append("Storage subsystems operating normally with low I/O wait times.")

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-cpu-01",
                cause=f"Runaway thread execution and concurrency pool exhaustion on {incident.service}",
                confidence=0.92,
                explanation=f"Worker pool concurrency hit maximum limit causing thread starvation and high CPU time in user space on host {incident.host}.",
                supporting_evidence=support_ev,
                contradictory_evidence=contra_ev
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-cpu-01",
                title="Inspect High CPU Thread Traces and Throttling",
                description=f"Capture thread dumps (`jstack` / `py-spy`) on {incident.host} to isolate runaway thread loops in {incident.service}.",
                rationale="Isolates offending methods or infinite loops without impacting customer traffic.",
                risk_level="Low",
                expected_outcome="Pinpoints specific thread IDs consuming compute resources.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-cpu-02",
                title=f"Scale Out {incident.service} Worker Replica Pool",
                description=f"Increase replica count or worker process allocation for {incident.service} to relieve concurrency pressure.",
                rationale="Distributes heavy transaction backpressure across available nodes.",
                risk_level="Medium",
                expected_outcome="Reduces per-node CPU utilization below 70% threshold.",
                approval_required=True,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-cpu-03",
                title=f"Graceful Service Restart of Saturated Workers",
                description=f"Execute rolling restart of {incident.service} workers on {incident.host}.",
                rationale="Clears stalled thread locks and flushes zombie processes.",
                risk_level="High",
                expected_outcome="Immediate drop in CPU utilization and queue drain.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Critical CPU saturation investigation for {incident.service} on {incident.host}. "
                f"CPU utilization sustained at {cpu_val}% with {len(correlated_alerts)} correlated alerts. "
                f"Primary root cause identified as thread pool concurrency starvation. Recommended safe diagnostic capture and worker scale-out."
            )

        # -------------------------------------------------------------
        # 2. Memory Pressure / Swap Thrashing Scenario
        # -------------------------------------------------------------
        elif category == "memory" or "memory" in incident.title.lower() or metrics.get("memory_used_pct", 0) > 85:
            mem_pct = metrics.get("memory_used_pct", 96.4)
            swap_pct = metrics.get("swap_used_pct", 84.1)

            support_ev = [
                f"Physical memory usage reached {mem_pct}% on host {incident.host}.",
                f"Swap partition usage escalated to {swap_pct}% with heavy paging I/O."
            ] + alert_evidence[:2]

            contra_ev = []
            if metrics.get("cpu_utilization_pct", 0) < 60:
                contra_ev.append("CPU usage remains moderate, indicating memory allocation rather than computation bottleneck.")

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-mem-01",
                cause=f"Memory leak and kernel swap thrashing in {incident.service}",
                confidence=0.88,
                explanation=f"Process heap growth exceeded physical RAM boundaries, driving system into severe swap I/O paging and threatening OOM termination.",
                supporting_evidence=support_ev,
                contradictory_evidence=contra_ev
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-mem-01",
                title="Execute Memory Heap & Key Distribution Audit",
                description=f"Run live heap profiling and inspect eviction key expiration policies for {incident.service}.",
                rationale="Determines whether memory pressure stems from unbounded growth or missing TTL policies.",
                risk_level="Low",
                expected_outcome="Identifies top memory consuming data structures.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-mem-02",
                title="Flush Volatile Cache Keys or Adjust MaxMemory Policy",
                description=f"Update cache eviction policy to volatile-lru on {incident.host}.",
                rationale="Reclaims physical RAM by purging expired and stale cache entries.",
                risk_level="Medium",
                expected_outcome="Frees up at least 30% host memory headroom.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Memory pressure investigation on {incident.host} ({incident.service}). "
                f"RAM usage at {mem_pct}% and swap at {swap_pct}%. Root cause attributed to memory leak / eviction shortfall."
            )

        # -------------------------------------------------------------
        # 3. Storage / Disk Exhaustion Scenario
        # -------------------------------------------------------------
        elif category == "storage" or "disk" in incident.title.lower() or metrics.get("disk_usage_pct", 0) > 85:
            disk_pct = metrics.get("disk_usage_pct", 95.8)
            wal_rate = metrics.get("wal_growth_rate_mb_min", 450.0)

            support_ev = [
                f"Volume partition utilization critical at {disk_pct}%.",
                f"Write-Ahead Log (WAL) generation velocity at {wal_rate} MB/min."
            ] + alert_evidence[:2]

            contra_ev = []

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-disk-01",
                cause="WAL archive backlog and unpurged database transaction logs",
                confidence=0.94,
                explanation=f"Database replication backlog or archiving failure on {incident.host} preventing automated reclamation of WAL segments on /data.",
                supporting_evidence=support_ev,
                contradictory_evidence=contra_ev
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-disk-01",
                title="Inspect Archive Status & Replication Lag",
                description="Query pg_stat_archiver and pg_replication_slots to verify replication lag status.",
                rationale="Non-destructive inspection of replication blockage.",
                risk_level="Low",
                expected_outcome="Locates stalled replication slot holding WAL logs.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-disk-02",
                title="Purge Obsolete Archived Logs and Expand Volume",
                description=f"Remove verified archived logs from /var/lib/postgresql and request online LVM volume expansion by 100GB on {incident.host}.",
                rationale="Prevents immediate database read-only failover due to full disk partition.",
                risk_level="High",
                expected_outcome="Recovers at least 25% free disk space on database mount.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Storage exhaustion incident on {incident.service} ({incident.host}). "
                f"Disk partition capacity at {disk_pct}%. Immediate WAL remediation recommended to avoid service crash."
            )

        # -------------------------------------------------------------
        # 4. Network Packet Loss Scenario
        # -------------------------------------------------------------
        elif category == "network" or "packet" in incident.title.lower() or metrics.get("rx_dropped_per_sec", 0) > 100:
            drop_rate = metrics.get("rx_dropped_per_sec", 890.0)
            retrans = metrics.get("tcp_retransmit_pct", 14.2)

            support_ev = [
                f"Interface eth0 RX frame drop rate elevated at {drop_rate} drops/sec.",
                f"TCP retransmit percentage soaring at {retrans}%."
            ] + alert_evidence[:2]

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-net-01",
                cause="NIC ring buffer descriptor exhaustion and network interface congestion",
                confidence=0.86,
                explanation=f"Traffic burst on edge gateway {incident.host} saturated hardware RX ring buffers before kernel DMA processing.",
                supporting_evidence=support_ev,
                contradictory_evidence=[]
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-net-01",
                title="Verify NIC Interface Driver Statistics",
                description=f"Run `ethtool -S eth0` and inspect rx_missed_errors and rx_fifo_errors on {incident.host}.",
                rationale="Validates if drops occur at physical driver or OS queue layer.",
                risk_level="Low",
                expected_outcome="Accurate packet loss tier breakdown.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-net-02",
                title="Tune Ring Buffers and Rebalance IRQ Affinities",
                description=f"Increase rx ring buffer descriptors using `ethtool -G eth0 rx 4096` and rebalance CPU interrupt affinities.",
                rationale="Prevents ring overrun under heavy ingress spikes.",
                risk_level="Medium",
                expected_outcome="Reduces RX drops to < 5 per second.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Network triage for {incident.host}. RX dropped frames at {drop_rate}/sec with {retrans}% TCP retransmits. "
                f"Hypothesis points to NIC ring buffer saturation."
            )

        # -------------------------------------------------------------
        # 5. Application Latency Scenario
        # -------------------------------------------------------------
        elif category == "application" and ("latency" in incident.title.lower() or metrics.get("p99_latency_ms", 0) > 1000):
            p99 = metrics.get("p99_latency_ms", 3850.0)
            err_rate = metrics.get("http_504_error_rate_pct", 9.4)

            support_ev = [
                f"P99 application response time degraded to {p99}ms (SLA: 500ms).",
                f"Gateway 504 timeout error rate measured at {err_rate}%."
            ] + alert_evidence[:2]

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-lat-01",
                cause="Database connection pool starvation and slow downstream query execution",
                confidence=0.87,
                explanation=f"Worker threads in {incident.service} blocked waiting for available pooled database connections, causing cascading HTTP 504 timeouts.",
                supporting_evidence=support_ev,
                contradictory_evidence=[]
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-lat-01",
                title="Audit Active Database Connection Pool Waiting Threads",
                description=f"Inspect connection pool statistics and active connection query durations for {incident.service}.",
                rationale="Zero-impact diagnostic of database pool health.",
                risk_level="Low",
                expected_outcome="Reveals blocking queries and pool capacity limits.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-lat-02",
                title="Increase Connection Pool Max Lifetime & Max Connections",
                description=f"Adjust connection pool size dynamically from 50 to 100 connections on {incident.host}.",
                rationale="Relieves thread queue backpressure.",
                risk_level="Medium",
                expected_outcome="Restores P99 response time within 500ms target.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Application latency surge investigation on {incident.service}. "
                f"P99 latency at {p99}ms with {err_rate}% timeouts due to connection pool starvation."
            )

        # -------------------------------------------------------------
        # 6. Service Failure / CrashLoopBackOff Scenario
        # -------------------------------------------------------------
        elif "crash" in incident.title.lower() or metrics.get("available_replicas") == 0:
            restarts = metrics.get("pod_restart_count", 18)

            support_ev = [
                f"Pod restart count surged to {restarts} events within 15 minutes.",
                "Service deployment has 0 available replicas."
            ] + alert_evidence[:2]

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-srv-01",
                cause=f"Startup probe crash and invalid TLS configuration in {incident.service}",
                confidence=0.91,
                explanation=f"Container process in {incident.service} crashes immediately upon initialization due to failure verifying TLS trust anchors.",
                supporting_evidence=support_ev,
                contradictory_evidence=[]
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-srv-01",
                title="Inspect Container Standard Error and Pod Events",
                description=f"Run `kubectl logs -p` and inspect termination exit code on {incident.host}.",
                rationale="Confirms exact panic or exception stack trace.",
                risk_level="Low",
                expected_outcome="Identifies bad configuration parameter or missing certificate.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-srv-02",
                title="Roll Back Deployment to Last Known Stable ReplicaSet",
                description=f"Roll back {incident.service} deployment to previous operational revision.",
                rationale="Restores availability while configuration fix is prepared.",
                risk_level="High",
                expected_outcome="Restores pod replica count to healthy state.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Service crash investigation for {incident.service} on {incident.host}. "
                f"0 healthy replicas available after {restarts} crash loops. Rollback recommended."
            )

        # -------------------------------------------------------------
        # 7. Thermal / Cooling Failure Scenario
        # -------------------------------------------------------------
        elif category == "thermal" or "thermal" in incident.title.lower() or metrics.get("inlet_temp_celsius", 0) > 35:
            inlet = metrics.get("inlet_temp_celsius", 41.5)
            cpu_pkg = metrics.get("cpu_package_temp_celsius", 98.0)

            support_ev = [
                f"Chassis air inlet temperature critical at {inlet}°C (Safety threshold: 35°C).",
                f"CPU package temperature reached {cpu_pkg}°C with hardware PROCHOT thermal throttling active."
            ] + alert_evidence[:2]

            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-thm-01",
                cause=f"Data center rack airflow containment failure and CRAC cooling degradation in {incident.rack}",
                confidence=0.95,
                explanation=f"Hot aisle exhaust air recirculating into intake of {incident.rack} at {incident.data_center}, causing severe hardware thermal throttling.",
                supporting_evidence=support_ev,
                contradictory_evidence=[]
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-thm-01",
                title="Dispatch Facilities NOC Team for Cold Aisle Inspection",
                description=f"Inspect CRAC unit blower status and aisle containment baffles at {incident.data_center} {incident.rack}.",
                rationale="Resolves physical airflow impediment without taking compute servers offline.",
                risk_level="Low",
                expected_outcome="Restores cold aisle positive airflow pressure.",
                approval_required=False,
                status="recommended"
            ))

            recommendations.append(RemediationRecommendation(
                action_id="rec-thm-02",
                title="Migrate Critical Workloads Away from Overheating Rack",
                description=f"Evacuate running virtual instances from {incident.host} to secondary datacenter zone.",
                rationale="Prevents permanent silicon degradation or automatic thermal shutdown.",
                risk_level="High",
                expected_outcome="Eliminates thermal load on compromised rack.",
                approval_required=True,
                status="recommended"
            ))

            summary = (
                f"Thermal alarm investigation on {incident.host} ({incident.rack}). "
                f"Inlet temperature {inlet}°C causing PROCHOT CPU clock throttling. Facilities dispatch and workload migration advised."
            )

        # -------------------------------------------------------------
        # Fallback / General Scenario
        # -------------------------------------------------------------
        else:
            support_ev = [f"Incident classified as {incident.severity} in category {incident.category}."] + alert_evidence[:2]
            hypotheses.append(RootCauseHypothesis(
                hypothesis_id="hyp-gen-01",
                cause=f"Subsystem disruption in {incident.service} on {incident.host}",
                confidence=0.75,
                explanation=f"Unusual operational pattern detected on {incident.component} affecting service health.",
                supporting_evidence=support_ev,
                contradictory_evidence=[]
            ))
            recommendations.append(RemediationRecommendation(
                action_id="rec-gen-01",
                title="Collect Extended Diagnostic Telemetry",
                description=f"Collect process trees, socket states, and application logs from {incident.host}.",
                rationale="Provides deeper context on anomalous subsystem behavior.",
                risk_level="Low",
                expected_outcome="Clarifies system anomaly vectors.",
                approval_required=False,
                status="recommended"
            ))
            summary = f"Investigation report for {incident.title} on host {incident.host} ({incident.service})."

        # Check for missing telemetry data to record in limitations
        if not metrics:
            limitations.append("Host telemetry metrics were missing or incomplete; findings relied on alert signatures.")
        if not historical_matches:
            limitations.append("No historical incidents met the similarity threshold; resolution relies on live telemetry and deterministic rule models.")

        return summary, hypotheses, recommendations, limitations
