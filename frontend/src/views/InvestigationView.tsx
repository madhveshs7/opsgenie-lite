import React, { useEffect, useState, useRef } from 'react';
import {
  Incident,
  InvestigationStatusResponse,
  InvestigationReport,
} from '../types/api';
import { api } from '../services/api';
import { SeverityBadge } from '../components/SeverityBadge';
import { StatusBadge } from '../components/StatusBadge';
import { GraphWorkflowStepper } from '../components/GraphWorkflowStepper';
import { RiskGauge } from '../components/RiskGauge';
import { HypothesisList } from '../components/HypothesisList';
import { RecommendationList } from '../components/RecommendationList';
import { DiagnosticCards } from '../components/DiagnosticCards';
import { HistoricalMatches } from '../components/HistoricalMatches';
import {
  Activity,
  RefreshCw,
  Play,
  RotateCcw,
  Bell,
  Cpu,
  Layers,
  FileText,
  AlertTriangle,
  History,
  CheckCircle,
  Clock,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

interface InvestigationViewProps {
  initialIncidentId?: string | null;
}

export const InvestigationView: React.FC<InvestigationViewProps> = ({
  initialIncidentId,
}) => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string>(
    initialIncidentId || 'inc-cpu-101'
  );

  const [investigationStatus, setInvestigationStatus] = useState<InvestigationStatusResponse | null>(null);
  const [report, setReport] = useState<InvestigationReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [isPolling, setIsPolling] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Accordion toggles
  const [showCorrelatedAlerts, setShowCorrelatedAlerts] = useState(true);
  const [showAuditLogs, setShowAuditLogs] = useState(false);

  const pollTimerRef = useRef<any>(null);

  // Load available incidents for dropdown
  useEffect(() => {
    const loadIncidents = async () => {
      try {
        const res = await api.getIncidents({ is_historical: false, page_size: 50 });
        setIncidents(res.items);
        if (!selectedIncidentId && res.items.length > 0) {
          setSelectedIncidentId(res.items[0].id);
        }
      } catch (err) {
        console.error('Failed to load incident selector options:', err);
      }
    };
    loadIncidents();
  }, []);

  // Update selected incident if prop changes
  useEffect(() => {
    if (initialIncidentId) {
      setSelectedIncidentId(initialIncidentId);
    }
  }, [initialIncidentId]);

  // Load report or status when selectedIncidentId changes
  useEffect(() => {
    if (selectedIncidentId) {
      loadInvestigation(selectedIncidentId);
    }
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, [selectedIncidentId]);

  const loadInvestigation = async (incId: string) => {
    setErrorMsg(null);
    setLoading(true);
    try {
      // 1. Try to fetch completed report
      const repRes = await api.getIncidentReport(incId);

      // If report already completed
      if ('risk_assessment' in repRes) {
        setReport(repRes as InvestigationReport);
        setInvestigationStatus({
          investigation_id: repRes.investigation_id,
          incident_id: repRes.incident_id,
          status: 'completed',
          current_stage: 'completed',
          progress_percentage: 100,
          created_at: repRes.created_at,
          updated_at: repRes.completed_at,
          completed_at: repRes.completed_at,
          tool_calls: [],
          errors: [],
          warnings: [],
          report_available: true,
          report: repRes as InvestigationReport,
        });
        setIsPolling(false);
      } else {
        // Status 202: in progress
        const interim = repRes as any;
        setReport(null);
        startPolling(interim.investigation_id);
      }
    } catch (e: any) {
      // No investigation exists yet or error
      setReport(null);
      setInvestigationStatus(null);
      if (!e.message.includes('404')) {
        setErrorMsg(e.message);
      }
    } finally {
      setLoading(false);
    }
  };

  const startInvestigation = async (force: boolean = false) => {
    if (!selectedIncidentId) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const resp = await api.startInvestigation(selectedIncidentId, {
        force_refresh: force,
        include_historical: true,
        include_diagnostics: true,
        llm_provider: 'rules',
      });
      startPolling(resp.investigation_id);
    } catch (e: any) {
      setErrorMsg(e.message);
    } finally {
      setLoading(false);
    }
  };

  const startPolling = (invId: string) => {
    if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    setIsPolling(true);

    const check = async () => {
      try {
        const st = await api.getInvestigationStatus(invId);
        setInvestigationStatus(st);

        if (st.status === 'completed' && st.report) {
          setReport(st.report);
          setIsPolling(false);
          if (pollTimerRef.current) clearInterval(pollTimerRef.current);
        } else if (st.status === 'failed') {
          setIsPolling(false);
          setErrorMsg(st.errors?.join(' ') || 'Investigation graph failed.');
          if (pollTimerRef.current) clearInterval(pollTimerRef.current);
        }
      } catch (err) {
        console.error('Polling check failed:', err);
      }
    };

    check();
    pollTimerRef.current = setInterval(check, 1200);
  };

  const selectedIncident = incidents.find((i) => i.id === selectedIncidentId);

  return (
    <div className="space-y-6">
      {/* Workspace Header & Incident Selector */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Activity className="h-5 w-5 text-blue-400" />
            <h1 className="text-xl font-extrabold text-white">Investigation Workspace</h1>
          </div>
          <p className="text-xs text-slate-400">
            Agentic multi-stage reasoning engine: telemetry correlation, diagnostic audit, and deterministic risk scoring.
          </p>
        </div>

        {/* Incident Select & Action Buttons */}
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedIncidentId}
            onChange={(e) => setSelectedIncidentId(e.target.value)}
            className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500 font-medium"
          >
            {incidents.map((i) => (
              <option key={i.id} value={i.id}>
                [{i.severity}] {i.id}: {i.service} ({i.category})
              </option>
            ))}
          </select>

          <button
            onClick={() => startInvestigation(false)}
            disabled={loading || isPolling}
            className="px-3.5 py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold shadow-lg shadow-blue-500/20 flex items-center gap-1.5 transition-all"
          >
            {loading ? (
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Play className="h-3.5 w-3.5" />
            )}
            Run Investigation
          </button>

          <button
            onClick={() => startInvestigation(true)}
            disabled={loading || isPolling}
            className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 rounded-lg text-xs font-semibold border border-slate-700 flex items-center gap-1.5 transition-all"
            title="Force refresh generates a new report without deleting earlier reports"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Force Refresh
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Target Incident Summary Card */}
      {selectedIncident && (
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <SeverityBadge severity={selectedIncident.severity} />
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-blue-400">{selectedIncident.id}</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-xs font-bold text-slate-200">{selectedIncident.service}</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-xs text-slate-400">{selectedIncident.host} ({selectedIncident.rack})</span>
                </div>
                <h3 className="text-sm font-semibold text-slate-100 mt-0.5">{selectedIncident.title}</h3>
              </div>
            </div>
            <StatusBadge status={selectedIncident.status} />
          </div>
        </div>
      )}

      {/* LangGraph Live Stepper */}
      {investigationStatus && (
        <GraphWorkflowStepper
          currentStage={investigationStatus.current_stage}
          progressPercentage={investigationStatus.progress_percentage}
          status={investigationStatus.status}
          warnings={investigationStatus.warnings}
        />
      )}

      {/* When completed, show full report panels */}
      {report && (
        <div className="space-y-6">
          {/* Executive Summary Banner */}
          <div className="bg-gradient-to-r from-blue-950/40 to-indigo-950/40 border border-blue-900/60 rounded-xl p-6 shadow-xl relative">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-blue-400" />
                <h2 className="text-base font-bold text-white">Investigation Executive Summary</h2>
              </div>
              <span className="text-[11px] font-mono text-slate-400">
                Completed: {new Date(report.completed_at).toLocaleTimeString()}
              </span>
            </div>
            <p className="text-xs text-slate-200 leading-relaxed font-sans">{report.executive_summary}</p>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-4 border-t border-blue-900/40 text-xs">
              <div>
                <span className="text-slate-400 block text-[10px] uppercase">Incident Category</span>
                <span className="font-semibold text-slate-100">{report.classification.category}</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase">Infrastructure Tier</span>
                <span className="font-semibold text-slate-100">{report.classification.service}</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase">Correlated Alerts</span>
                <span className="font-semibold text-slate-100">{report.correlated_alerts.length} alerts</span>
              </div>
              <div>
                <span className="text-slate-400 block text-[10px] uppercase">Inference Provider</span>
                <span className="font-semibold text-slate-100 font-mono">
                  {report.provider_info.actual_provider || 'rules'} ({report.provider_info.model || 'local'})
                </span>
              </div>
            </div>
          </div>

          {/* Operational Risk Gauge */}
          <RiskGauge risk={report.risk_assessment} />

          {/* Root-Cause Hypotheses */}
          <HypothesisList hypotheses={report.hypotheses} />

          {/* Prioritized Remediation Recommendations */}
          <RecommendationList
            investigationId={report.investigation_id}
            recommendations={report.recommendations}
            onActionUpdated={() => loadInvestigation(selectedIncidentId)}
          />

          {/* Diagnostic Tool Executions */}
          <DiagnosticCards diagnostics={report.diagnostic_results} />

          {/* Historical Incident Matches */}
          <HistoricalMatches matches={report.historical_matches} />

          {/* Correlated Alerts Accordion */}
          <div className="bg-datacenter-card border border-datacenter-border rounded-xl shadow-lg overflow-hidden">
            <button
              onClick={() => setShowCorrelatedAlerts(!showCorrelatedAlerts)}
              className="w-full flex items-center justify-between p-4 text-left hover:bg-datacenter-900/40 transition-colors"
            >
              <div className="flex items-center gap-2">
                <Bell className="h-4 w-4 text-indigo-400" />
                <h3 className="text-sm font-bold text-slate-100">
                  Correlated Active Alerts ({report.correlated_alerts.length})
                </h3>
              </div>
              {showCorrelatedAlerts ? (
                <ChevronUp className="h-4 w-4 text-slate-400" />
              ) : (
                <ChevronDown className="h-4 w-4 text-slate-400" />
              )}
            </button>

            {showCorrelatedAlerts && (
              <div className="p-4 border-t border-datacenter-border">
                <div className="space-y-2">
                  {report.correlated_alerts.map((alt) => (
                    <div
                      key={alt.id}
                      className="bg-datacenter-900/60 border border-datacenter-border/40 rounded-lg p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                    >
                      <div className="flex items-center gap-3">
                        <SeverityBadge severity={alt.severity} size="sm" />
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs font-bold text-blue-400">{alt.id}</span>
                            <span className="text-[11px] text-slate-400">• {alt.source_system}</span>
                            <span className="text-[11px] text-slate-400 font-mono">• {alt.metric_name}</span>
                          </div>
                          <p className="text-xs text-slate-200 mt-0.5">{alt.description}</p>
                        </div>
                      </div>
                      <div className="text-right shrink-0">
                        <div className="text-xs font-mono font-bold text-slate-200">
                          {alt.observed_value} <span className="text-slate-500 font-normal">/ threshold {alt.threshold}</span>
                        </div>
                        <div className="text-[10px] text-slate-400 font-mono">{alt.timestamp}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Audit Trail & Limitations Accordion */}
          <div className="bg-datacenter-card border border-datacenter-border rounded-xl shadow-lg overflow-hidden">
            <button
              onClick={() => setShowAuditLogs(!showAuditLogs)}
              className="w-full flex items-center justify-between p-4 text-left hover:bg-datacenter-900/40 transition-colors"
            >
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-slate-400" />
                <h3 className="text-sm font-bold text-slate-100">
                  Audit Events & Investigation Limitations ({report.audit_references.length} events)
                </h3>
              </div>
              {showAuditLogs ? (
                <ChevronUp className="h-4 w-4 text-slate-400" />
              ) : (
                <ChevronDown className="h-4 w-4 text-slate-400" />
              )}
            </button>

            {showAuditLogs && (
              <div className="p-4 border-t border-datacenter-border space-y-4">
                {report.limitations_and_missing_data.length > 0 && (
                  <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800">
                    <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-1">
                      Identified Limitations & Missing Inputs
                    </span>
                    <ul className="list-disc list-inside text-xs text-slate-300 space-y-1">
                      {report.limitations_and_missing_data.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="space-y-1.5 max-h-60 overflow-y-auto">
                  {report.audit_references.map((aud, idx) => (
                    <div
                      key={idx}
                      className="text-xs font-mono bg-datacenter-900/70 p-2 rounded border border-datacenter-border/40 flex items-center justify-between text-slate-300"
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-blue-400 font-bold">[{aud.event_type}]</span>
                        <span className="text-slate-400">{aud.actor}:</span>
                        <span>{JSON.stringify(aud.details)}</span>
                      </div>
                      <span className="text-[10px] text-slate-500 shrink-0 ml-2">{aud.timestamp}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Empty State when no investigation run yet */}
      {!investigationStatus && !report && !loading && (
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-12 text-center shadow-lg">
          <Activity className="h-10 w-10 text-slate-500 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-100">No Investigation Found for Incident</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto mt-1 mb-6">
            Click "Run Investigation" to trigger the LangGraph orchestration engine, correlate telemetry, evaluate risk, and generate remediation actions.
          </p>
          <button
            onClick={() => startInvestigation(false)}
            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-bold shadow-lg shadow-blue-500/20"
          >
            Launch Investigation Graph Now
          </button>
        </div>
      )}
    </div>
  );
};
