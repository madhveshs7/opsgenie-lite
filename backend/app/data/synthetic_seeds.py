from typing import List, Tuple
from app.schemas.incident_schema import Incident
from app.schemas.alert_schema import Alert


def get_synthetic_dataset() -> Tuple[List[Incident], List[Alert]]:
    """
    Returns deterministic synthetic incidents and correlated alerts.
    All data is clearly labeled and reproducible.
    """
    incidents = [
        # 1. CPU Saturation
        Incident(
            id="inc-cpu-101",
            title="Critical CPU Saturation on Core Payment Service",
            description="Payment gateway container nodes experiencing continuous 99% CPU utilization causing transaction processing backpressure.",
            service="payment-gateway",
            component="worker-pool",
            host="dc1-comp-04.us-east.prod",
            rack="Rack-A12",
            data_center="DC1-US-East",
            severity="Critical",
            status="Open",
            category="Compute",
            source="Prometheus-Alertmanager",
            created_at="2026-10-14T09:15:00Z",
            updated_at="2026-10-14T09:20:00Z",
            related_alert_ids=["alt-cpu-101", "alt-cpu-102", "alt-cpu-103"],
            metrics={
                "cpu_utilization_pct": 99.2,
                "system_load_1m": 34.8,
                "thread_pool_active": 500,
                "thread_pool_capacity": 500
            },
            evidence=[
                {"id": "ev-cpu-1", "source": "node_exporter", "description": "CPU user space spike above 90%", "metric_value": 99.2},
                {"id": "ev-cpu-2", "source": "app_metrics", "description": "Worker threads at 100% capacity", "metric_value": 500.0}
            ],
            tags=["payment", "cpu", "production", "p0", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-1"},
            is_historical=False
        ),

        # 2. Memory Pressure
        Incident(
            id="inc-mem-202",
            title="Memory Leak and High Swap Activity on Redis Cache Cluster",
            description="Persistent memory escalation on Redis session node dc1-cache-02 leading to kernel swap thrashing and degraded read latencies.",
            service="cache-layer",
            component="redis-server",
            host="dc1-cache-02.us-east.prod",
            rack="Rack-A14",
            data_center="DC1-US-East",
            severity="High",
            status="Investigating",
            category="Memory",
            source="Datadog-Agent",
            created_at="2026-10-14T08:45:00Z",
            updated_at="2026-10-14T09:05:00Z",
            related_alert_ids=["alt-mem-201", "alt-mem-202", "alt-mem-203"],
            metrics={
                "memory_used_pct": 96.4,
                "swap_used_pct": 84.1,
                "swap_in_rate_pages_sec": 4200,
                "oom_kills_detected": 1
            },
            evidence=[
                {"id": "ev-mem-1", "source": "system_memory", "description": "RAM consumption at 96.4%", "metric_value": 96.4},
                {"id": "ev-mem-2", "source": "vmstat", "description": "Swap thrashing 4200 pages/sec", "metric_value": 4200.0}
            ],
            tags=["cache", "memory", "swap", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-2"},
            is_historical=False
        ),

        # 3. Disk Exhaustion
        Incident(
            id="inc-disk-303",
            title="Root & Data Volume Disk Exhaustion Imminent on Database Primary",
            description="Rapid disk consumption on PostgreSQL master volume /var/lib/postgresql due to excessive unarchived WAL segments.",
            service="postgres-primary",
            component="storage-subsystem",
            host="dc2-db-01.us-west.prod",
            rack="Rack-B03",
            data_center="DC2-US-West",
            severity="Critical",
            status="Open",
            category="Storage",
            source="Zabbix-DC2",
            created_at="2026-10-14T10:00:00Z",
            updated_at="2026-10-14T10:12:00Z",
            related_alert_ids=["alt-disk-301", "alt-disk-302", "alt-disk-303"],
            metrics={
                "disk_usage_pct": 95.8,
                "disk_free_gb": 12.4,
                "wal_growth_rate_mb_min": 450.0,
                "estimated_time_to_full_minutes": 27
            },
            evidence=[
                {"id": "ev-disk-1", "source": "df_check", "description": "Mount /data usage reached 95.8%", "metric_value": 95.8},
                {"id": "ev-disk-2", "source": "pg_stat_archiver", "description": "Archiving lag backlog 1420 files", "metric_value": 1420.0}
            ],
            tags=["database", "storage", "disk-full", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-1"},
            is_historical=False
        ),

        # 4. Network Packet Loss
        Incident(
            id="inc-net-404",
            title="Network Interface Packet Drops and Retransmission Spikes",
            description="Upstream edge gateway dropping RX frames with soaring TCP retransmissions impacting ingress customer traffic.",
            service="edge-api-gateway",
            component="nic-eth0",
            host="dc1-edge-gw-01.us-east.prod",
            rack="Rack-N01",
            data_center="DC1-US-East",
            severity="High",
            status="Open",
            category="Network",
            source="Network-Telemetry",
            created_at="2026-10-14T09:40:00Z",
            updated_at="2026-10-14T09:55:00Z",
            related_alert_ids=["alt-net-401", "alt-net-402", "alt-net-403"],
            metrics={
                "rx_dropped_per_sec": 890.0,
                "tcp_retransmit_pct": 14.2,
                "rtt_latency_ms": 145.0
            },
            evidence=[
                {"id": "ev-net-1", "source": "ethtool", "description": "eth0 rx_fifo_errors incrementing rapidly", "metric_value": 890.0},
                {"id": "ev-net-2", "source": "tcp_snmp", "description": "TCP retransmission rate at 14.2%", "metric_value": 14.2}
            ],
            tags=["network", "gateway", "packet-loss", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-1"},
            is_historical=False
        ),

        # 5. Application Latency
        Incident(
            id="inc-lat-505",
            title="Upstream Inventory Query Application Latency Surge",
            description="Product inventory catalog microservice response time exceeding P99 SLA due to database connection pool starvation.",
            service="inventory-api",
            component="http-handler",
            host="dc1-app-09.us-east.prod",
            rack="Rack-A08",
            data_center="DC1-US-East",
            severity="Medium",
            status="Open",
            category="Application",
            source="APM-Telemetry",
            created_at="2026-10-14T08:30:00Z",
            updated_at="2026-10-14T08:50:00Z",
            related_alert_ids=["alt-lat-501", "alt-lat-502", "alt-lat-503"],
            metrics={
                "p99_latency_ms": 3850.0,
                "http_504_error_rate_pct": 9.4,
                "db_conn_pool_waiting_threads": 88
            },
            evidence=[
                {"id": "ev-lat-1", "source": "apm_agent", "description": "P99 latency spiked to 3850ms", "metric_value": 3850.0},
                {"id": "ev-lat-2", "source": "hikari_pool", "description": "88 threads blocked waiting for JDBC connection", "metric_value": 88.0}
            ],
            tags=["application", "latency", "inventory", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-2"},
            is_historical=False
        ),

        # 6. Service Failures (CrashLoopBackOff)
        Incident(
            id="inc-srv-606",
            title="Authentication Worker Service CrashLoopBackOff",
            description="OIDC authentication proxy service pods failing health checks repeatedly due to invalid certificate authority bundle.",
            service="auth-worker",
            component="k8s-pod",
            host="dc2-k8s-node-14.us-west.prod",
            rack="Rack-K02",
            data_center="DC2-US-West",
            severity="High",
            status="Open",
            category="Application",
            source="Kubernetes-Events",
            created_at="2026-10-14T07:15:00Z",
            updated_at="2026-10-14T07:35:00Z",
            related_alert_ids=["alt-srv-601", "alt-srv-602", "alt-srv-603"],
            metrics={
                "pod_restart_count": 18,
                "readiness_probe_failures": 42,
                "available_replicas": 0
            },
            evidence=[
                {"id": "ev-srv-1", "source": "kubelet", "description": "Liveness probe failed: HTTP 500 internal server error", "metric_value": 42.0},
                {"id": "ev-srv-2", "source": "container_runtime", "description": "Exit code 1: SSL certificate verify failed", "metric_value": 1.0}
            ],
            tags=["kubernetes", "auth", "crashloop", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-1"},
            is_historical=False
        ),

        # 7. Abnormal Equipment Temperature
        Incident(
            id="inc-thm-707",
            title="Rack High Thermal Alarm and CPU Throttling",
            description="Server chassis blade intake air temperature surpassed 41°C following CRAC fan controller degradation, triggering thermal clock throttling.",
            service="compute-cluster",
            component="chassis-sensors",
            host="dc2-blade-08.us-west.prod",
            rack="Rack-H04",
            data_center="DC2-US-West",
            severity="Critical",
            status="Open",
            category="Thermal",
            source="IPMI-BMS-Sensors",
            created_at="2026-10-14T10:05:00Z",
            updated_at="2026-10-14T10:15:00Z",
            related_alert_ids=["alt-thm-701", "alt-thm-702", "alt-thm-703"],
            metrics={
                "inlet_temp_celsius": 41.5,
                "cpu_package_temp_celsius": 98.0,
                "thermal_throttling_events": 164,
                "fan_rpm_pct": 100.0
            },
            evidence=[
                {"id": "ev-thm-1", "source": "ipmi_temp", "description": "Chassis intake temperature 41.5 C (Threshold 35 C)", "metric_value": 41.5},
                {"id": "ev-thm-2", "source": "intel_rapl", "description": "PROCHOT assert flag active - CPU frequency curtailed to 800MHz", "metric_value": 800.0}
            ],
            tags=["hardware", "thermal", "datacenter-facility", "cooling", "synthetic"],
            metadata={"environment": "production", "synthetic": True, "tier": "tier-1"},
            is_historical=False
        ),

        # HISTORICAL INCIDENTS FOR SIMILARITY RETRIEVAL
        Incident(
            id="hist-cpu-901",
            title="Historical: CPU Spike on Payment Gateway during Batch Billing Run",
            description="Monthly subscription recurring batch triggered unbound thread concurrency spike on payment worker cluster.",
            service="payment-gateway",
            component="worker-pool",
            host="dc1-comp-01.us-east.prod",
            rack="Rack-A12",
            data_center="DC1-US-East",
            severity="Critical",
            status="Resolved",
            category="Compute",
            source="Prometheus",
            created_at="2026-08-01T04:00:00Z",
            updated_at="2026-08-01T05:20:00Z",
            related_alert_ids=[],
            metrics={"cpu_utilization_pct": 98.5},
            evidence=[],
            tags=["payment", "cpu", "historical"],
            metadata={"synthetic": True},
            is_historical=True,
            resolution_summary="Throttled batch job queue concurrency from 100 to 25 workers. Restarted stalled thread pool tasks. Verified response latency returned to normal."
        ),
        Incident(
            id="hist-mem-902",
            title="Historical: Redis Cache Cluster Memory Leak from Missing TTL",
            description="Application release deployed an unexpiring session key structure that saturated Redis host memory and triggered high swap usage.",
            service="cache-layer",
            component="redis-server",
            host="dc1-cache-01.us-east.prod",
            rack="Rack-A14",
            data_center="DC1-US-East",
            severity="High",
            status="Resolved",
            category="Memory",
            source="Datadog",
            created_at="2026-07-15T14:00:00Z",
            updated_at="2026-07-15T15:45:00Z",
            related_alert_ids=[],
            metrics={"memory_used_pct": 97.0, "swap_used_pct": 82.0},
            evidence=[],
            tags=["cache", "memory", "historical"],
            metadata={"synthetic": True},
            is_historical=True,
            resolution_summary="Applied volatile-lru eviction policy and deployed emergency patch adding 24-hour TTL on session objects."
        ),
        Incident(
            id="hist-disk-903",
            title="Historical: PostgreSQL Disk Full caused by Stale Replication Slot",
            description="Dead standby database replication slot prevented PostgreSQL primary from recycling WAL archive files, filling the partition.",
            service="postgres-primary",
            component="storage-subsystem",
            host="dc2-db-01.us-west.prod",
            rack="Rack-B03",
            data_center="DC2-US-West",
            severity="Critical",
            status="Resolved",
            category="Storage",
            source="Zabbix",
            created_at="2026-06-20T11:00:00Z",
            updated_at="2026-06-20T12:30:00Z",
            related_alert_ids=[],
            metrics={"disk_usage_pct": 98.1},
            evidence=[],
            tags=["database", "storage", "wal", "historical"],
            metadata={"synthetic": True},
            is_historical=True,
            resolution_summary="Dropped inactive replication slot 'standby_dr_slot', allowed WAL checkpoint to purge 45GB of stale files, disk dropped to 42%."
        ),
        Incident(
            id="hist-net-904",
            title="Historical: API Gateway Packet Drops from Undersized Ring Buffer",
            description="Kernel network driver buffer overflow under heavy ingress load causing extensive packet drops on eth0.",
            service="edge-api-gateway",
            component="nic-eth0",
            host="dc1-edge-gw-02.us-east.prod",
            rack="Rack-N01",
            data_center="DC1-US-East",
            severity="High",
            status="Resolved",
            category="Network",
            source="Network-Telemetry",
            created_at="2026-05-10T16:00:00Z",
            updated_at="2026-05-10T17:15:00Z",
            related_alert_ids=[],
            metrics={"rx_dropped_per_sec": 750.0},
            evidence=[],
            tags=["network", "gateway", "historical"],
            metadata={"synthetic": True},
            is_historical=True,
            resolution_summary="Tuned ethtool rx ring buffer from 1024 to 4096 descriptors and pinned network IRQs to designated CPU cores."
        ),
        Incident(
            id="hist-thm-905",
            title="Historical: Rack Overheating due to CRAC Air Deflector Jam",
            description="Mechanical baffle failure in cold-aisle containment duct caused hot exhaust recirculating into Rack-H04 intake.",
            service="compute-cluster",
            component="chassis-sensors",
            host="dc2-blade-04.us-west.prod",
            rack="Rack-H04",
            data_center="DC2-US-West",
            severity="Critical",
            status="Resolved",
            category="Thermal",
            source="IPMI",
            created_at="2026-04-18T09:00:00Z",
            updated_at="2026-04-18T10:30:00Z",
            related_alert_ids=[],
            metrics={"inlet_temp_celsius": 42.0},
            evidence=[],
            tags=["hardware", "thermal", "cooling", "historical"],
            metadata={"synthetic": True},
            is_historical=True,
            resolution_summary="Facility engineers manually freed jammed containment baffle, restored cold aisle positive pressure, intake temperatures stabilized at 21 C."
        ),
    ]

    alerts = [
        # CPU Alerts for inc-cpu-101
        Alert(
            id="alt-cpu-101",
            source_system="Prometheus-DC1",
            metric_name="node_cpu_utilization_ratio",
            host="dc1-comp-04.us-east.prod",
            component="worker-pool",
            observed_value=99.2,
            threshold=85.0,
            severity="Critical",
            timestamp="2026-10-14T09:12:00Z",
            description="CPU usage sustained > 99% for 5 minutes",
            correlation_id="corr-cpu-dc1",
            incident_id="inc-cpu-101"
        ),
        Alert(
            id="alt-cpu-102",
            source_system="Prometheus-DC1",
            metric_name="node_load15",
            host="dc1-comp-04.us-east.prod",
            component="worker-pool",
            observed_value=34.8,
            threshold=16.0,
            severity="High",
            timestamp="2026-10-14T09:13:30Z",
            description="System 15m load average exceeds double available core capacity",
            correlation_id="corr-cpu-dc1",
            incident_id="inc-cpu-101"
        ),
        Alert(
            id="alt-cpu-103",
            source_system="AppMetrics-Core",
            metric_name="jvm_threads_blocked_count",
            host="dc1-comp-04.us-east.prod",
            component="payment-gateway",
            observed_value=500.0,
            threshold=400.0,
            severity="Critical",
            timestamp="2026-10-14T09:14:45Z",
            description="Payment gateway worker thread pool 100% saturated",
            correlation_id="corr-cpu-dc1",
            incident_id="inc-cpu-101"
        ),

        # Memory Alerts for inc-mem-202
        Alert(
            id="alt-mem-201",
            source_system="Datadog-Agent",
            metric_name="system.mem.used_pct",
            host="dc1-cache-02.us-east.prod",
            component="redis-server",
            observed_value=96.4,
            threshold=90.0,
            severity="High",
            timestamp="2026-10-14T08:42:00Z",
            description="RAM memory utilization breached 95%",
            correlation_id="corr-mem-dc1",
            incident_id="inc-mem-202"
        ),
        Alert(
            id="alt-mem-202",
            source_system="Datadog-Agent",
            metric_name="system.swap.io_ops",
            host="dc1-cache-02.us-east.prod",
            component="redis-server",
            observed_value=4200.0,
            threshold=500.0,
            severity="Critical",
            timestamp="2026-10-14T08:44:00Z",
            description="Extreme kernel swap activity detected (4200 pages/s)",
            correlation_id="corr-mem-dc1",
            incident_id="inc-mem-202"
        ),
        Alert(
            id="alt-mem-203",
            source_system="Kernel-Audit",
            metric_name="kernel.oom_killer.events",
            host="dc1-cache-02.us-east.prod",
            component="redis-server",
            observed_value=1.0,
            threshold=0.0,
            severity="Critical",
            timestamp="2026-10-14T08:46:10Z",
            description="Kernel OOM killer invoked on auxiliary cache sidecar process",
            correlation_id="corr-mem-dc1",
            incident_id="inc-mem-202"
        ),

        # Disk Alerts for inc-disk-303
        Alert(
            id="alt-disk-301",
            source_system="Zabbix-DC2",
            metric_name="vfs.fs.size.pused",
            host="dc2-db-01.us-west.prod",
            component="storage-subsystem",
            observed_value=95.8,
            threshold=90.0,
            severity="Critical",
            timestamp="2026-10-14T09:56:00Z",
            description="/var/lib/postgresql volume capacity exceeded 95%",
            correlation_id="corr-disk-dc2",
            incident_id="inc-disk-303"
        ),
        Alert(
            id="alt-disk-302",
            source_system="Zabbix-DC2",
            metric_name="pg.wal.archive_status_ready_files",
            host="dc2-db-01.us-west.prod",
            component="storage-subsystem",
            observed_value=1420.0,
            threshold=100.0,
            severity="Critical",
            timestamp="2026-10-14T09:58:30Z",
            description="PostgreSQL WAL archive command backlog exceeds 1400 unarchived files",
            correlation_id="corr-disk-dc2",
            incident_id="inc-disk-303"
        ),
        Alert(
            id="alt-disk-303",
            source_system="Zabbix-DC2",
            metric_name="vfs.fs.inode.pused",
            host="dc2-db-01.us-west.prod",
            component="storage-subsystem",
            observed_value=91.4,
            threshold=85.0,
            severity="High",
            timestamp="2026-10-14T09:59:00Z",
            description="Data partition inode utilization exceeds 90%",
            correlation_id="corr-disk-dc2",
            incident_id="inc-disk-303"
        ),

        # Network Alerts for inc-net-404
        Alert(
            id="alt-net-401",
            source_system="Network-Telemetry",
            metric_name="net.if.rx_dropped",
            host="dc1-edge-gw-01.us-east.prod",
            component="nic-eth0",
            observed_value=890.0,
            threshold=50.0,
            severity="High",
            timestamp="2026-10-14T09:38:00Z",
            description="Ethernet eth0 RX frame drop rate 890 drops/sec",
            correlation_id="corr-net-dc1",
            incident_id="inc-net-404"
        ),
        Alert(
            id="alt-net-402",
            source_system="Network-Telemetry",
            metric_name="tcp.retransmit_ratio",
            host="dc1-edge-gw-01.us-east.prod",
            component="nic-eth0",
            observed_value=14.2,
            threshold=3.0,
            severity="Critical",
            timestamp="2026-10-14T09:39:15Z",
            description="TCP retransmit ratio surged to 14.2% (> 3% SLA)",
            correlation_id="corr-net-dc1",
            incident_id="inc-net-404"
        ),
        Alert(
            id="alt-net-403",
            source_system="Network-Telemetry",
            metric_name="bgp.peer_state_flaps",
            host="dc1-edge-gw-01.us-east.prod",
            component="edge-api-gateway",
            observed_value=3.0,
            threshold=1.0,
            severity="High",
            timestamp="2026-10-14T09:41:00Z",
            description="Edge BGP peer route flap detected",
            correlation_id="corr-net-dc1",
            incident_id="inc-net-404"
        ),

        # Latency Alerts for inc-lat-505
        Alert(
            id="alt-lat-501",
            source_system="APM-Telemetry",
            metric_name="http.server.duration.p99",
            host="dc1-app-09.us-east.prod",
            component="http-handler",
            observed_value=3850.0,
            threshold=500.0,
            severity="High",
            timestamp="2026-10-14T08:28:00Z",
            description="P99 HTTP response latency spiked to 3850ms",
            correlation_id="corr-lat-dc1",
            incident_id="inc-lat-505"
        ),
        Alert(
            id="alt-lat-502",
            source_system="APM-Telemetry",
            metric_name="http.server.504_error_rate",
            host="dc1-app-09.us-east.prod",
            component="http-handler",
            observed_value=9.4,
            threshold=1.0,
            severity="Medium",
            timestamp="2026-10-14T08:29:30Z",
            description="Gateway timeout 504 errors reached 9.4% of total requests",
            correlation_id="corr-lat-dc1",
            incident_id="inc-lat-505"
        ),
        Alert(
            id="alt-lat-503",
            source_system="AppMetrics-Core",
            metric_name="db.connection_pool.waiting_threads",
            host="dc1-app-09.us-east.prod",
            component="inventory-api",
            observed_value=88.0,
            threshold=20.0,
            severity="High",
            timestamp="2026-10-14T08:30:15Z",
            description="88 application threads blocked waiting for database connections",
            correlation_id="corr-lat-dc1",
            incident_id="inc-lat-505"
        ),

        # Service Crash Alerts for inc-srv-606
        Alert(
            id="alt-srv-601",
            source_system="Kubernetes-Events",
            metric_name="k8s.pod.restart_count",
            host="dc2-k8s-node-14.us-west.prod",
            component="k8s-pod",
            observed_value=18.0,
            threshold=5.0,
            severity="High",
            timestamp="2026-10-14T07:12:00Z",
            description="auth-worker pod restarted 18 times in 15 minutes",
            correlation_id="corr-srv-dc2",
            incident_id="inc-srv-606"
        ),
        Alert(
            id="alt-srv-602",
            source_system="Kubernetes-Events",
            metric_name="k8s.pod.readiness_probe_failures",
            host="dc2-k8s-node-14.us-west.prod",
            component="k8s-pod",
            observed_value=42.0,
            threshold=3.0,
            severity="High",
            timestamp="2026-10-14T07:14:00Z",
            description="Readiness probe failed consecutive checks with HTTP 500",
            correlation_id="corr-srv-dc2",
            incident_id="inc-srv-606"
        ),
        Alert(
            id="alt-srv-603",
            source_system="Kubernetes-Events",
            metric_name="k8s.deployment.available_replicas",
            host="dc2-k8s-node-14.us-west.prod",
            component="auth-worker",
            observed_value=0.0,
            threshold=1.0,
            severity="Critical",
            timestamp="2026-10-14T07:16:00Z",
            description="Zero available replicas for deployment auth-worker",
            correlation_id="corr-srv-dc2",
            incident_id="inc-srv-606"
        ),

        # Thermal Alerts for inc-thm-707
        Alert(
            id="alt-thm-701",
            source_system="IPMI-BMS-Sensors",
            metric_name="sensor.inlet_temp_celsius",
            host="dc2-blade-08.us-west.prod",
            component="chassis-sensors",
            observed_value=41.5,
            threshold=35.0,
            severity="Critical",
            timestamp="2026-10-14T10:02:00Z",
            description="Rack-H04 chassis inlet temperature 41.5 C exceeded critical 35 C ceiling",
            correlation_id="corr-thm-dc2",
            incident_id="inc-thm-707"
        ),
        Alert(
            id="alt-thm-702",
            source_system="IPMI-BMS-Sensors",
            metric_name="sensor.cpu_package_temp_celsius",
            host="dc2-blade-08.us-west.prod",
            component="chassis-sensors",
            observed_value=98.0,
            threshold=85.0,
            severity="Critical",
            timestamp="2026-10-14T10:04:15Z",
            description="CPU die package temperature 98 C; PROCHOT thermal clock throttling activated",
            correlation_id="corr-thm-dc2",
            incident_id="inc-thm-707"
        ),
        Alert(
            id="alt-thm-703",
            source_system="IPMI-BMS-Sensors",
            metric_name="sensor.chassis_fan_rpm_pct",
            host="dc2-blade-08.us-west.prod",
            component="chassis-sensors",
            observed_value=100.0,
            threshold=90.0,
            severity="High",
            timestamp="2026-10-14T10:06:00Z",
            description="Chassis cooling fans pegged at 100% duty cycle with no thermal abatement",
            correlation_id="corr-thm-dc2",
            incident_id="inc-thm-707"
        ),
    ]

    return incidents, alerts
