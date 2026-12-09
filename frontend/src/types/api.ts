export interface Incident {
  id: string;
  title: string;
  description: string;
  service: string;
  component: string;
  host: string;
  rack: string;
  data_center: string;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  status: 'Open' | 'Investigating' | 'Mitigated' | 'Resolved' | 'Closed';
  category: string;
  source: string;
  created_at: string;
  updated_at: string;
  related_alert_ids: string[];
  metrics: Record<string, any>;
  evidence: any[];
  tags: string[];
  metadata: Record<string, any>;
  is_historical: boolean;
  resolution_summary?: string;
}

export interface Alert {
  id: string;
  source_system: string;
  metric_name: string;
  host: string;
  component: string;
  observed_value: number;
  threshold: number;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  timestamp: string;
  description: string;
  correlation_id?: string;
  incident_id?: string;
  metadata?: Record<string, any>;
}

export interface ContributingRiskFactor {
  factor: string;
  score: number;
  weight: number;
  weighted_score: number;
  explanation: string;
}

export interface RiskAssessment {
  score: number;
  category: 'Critical' | 'High' | 'Medium' | 'Low';
  contributing_factors: ContributingRiskFactor[];
  explanation: string;
  missing_inputs: string[];
}

export interface RootCauseHypothesis {
  hypothesis_id: string;
  cause: string;
  confidence: number;
  explanation: string;
  supporting_evidence: string[];
  contradictory_evidence: string[];
}

export interface RemediationRecommendation {
  action_id: string;
  title: string;
  description: string;
  rationale: string;
  risk_level: 'Low' | 'Medium' | 'High';
  expected_outcome: string;
  approval_required: boolean;
  status: 'recommended' | 'approved' | 'rejected' | 'executed';
}

export interface HistoricalMatch {
  incident_id: string;
  title: string;
  similarity_score: number;
  matched_fields: string[];
  supporting_evidence: string[];
  resolution_summary?: string;
}

export interface DiagnosticResult {
  tool_name: string;
  status: 'success' | 'error' | 'unavailable';
  observations: string;
  evidence_ids: string[];
  relevant_metrics: Record<string, any>;
  timestamp: string;
  errors?: string;
}

export interface InvestigationReport {
  investigation_id: string;
  incident_id: string;
  status: string;
  created_at: string;
  completed_at: string;
  executive_summary: string;
  classification: Record<string, any>;
  risk_assessment: RiskAssessment;
  correlated_alerts: Alert[];
  hypotheses: RootCauseHypothesis[];
  supporting_evidence: any[];
  contradictory_evidence: any[];
  historical_matches: HistoricalMatch[];
  diagnostic_results: DiagnosticResult[];
  recommendations: RemediationRecommendation[];
  limitations_and_missing_data: string[];
  audit_references: any[];
  provider_info: Record<string, any>;
}

export interface InvestigationStatusResponse {
  investigation_id: string;
  incident_id: string;
  status: 'queued' | 'running' | 'awaiting_approval' | 'completed' | 'failed' | 'cancelled';
  current_stage: string;
  progress_percentage: number;
  created_at: string;
  started_at?: string;
  updated_at: string;
  completed_at?: string;
  tool_calls: any[];
  errors: string[];
  warnings: string[];
  report_available: boolean;
  report?: InvestigationReport;
}

export interface InvestigationStartResponse {
  investigation_id: string;
  incident_id: string;
  status: string;
  status_url: string;
  result_url: string;
  message: string;
}

export interface SystemHealth {
  status: string;
  api: string;
  version: string;
  database: {
    status: string;
    mode: string;
    connected: boolean;
    incident_count?: number;
    alert_count?: number;
    investigation_count?: number;
    database?: string;
    error?: string;
  };
  llm: {
    configured_provider: string;
    fallback_active: boolean;
    mode: string;
    model: string;
  };
  notifications: {
    smtp_enabled: boolean;
    notification_email?: string | null;
  };
  timestamp: string;
}

export interface IncidentsListResponse {
  items: Incident[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DatasetRecord {
  dataset_id: string;
  name: string;
  description: string;
  source_type: 'seed' | 'csv' | 'json' | 'jsonl' | 'sample';
  created_at: string;
  incident_count: number;
  alert_count: number;
  active_incident_count: number;
  historical_incident_count: number;
  incident_ids: string[];
  alert_ids: string[];
  columns_detected: string[];
  tags: string[];
  is_active_pool: boolean;
}

export interface DatasetIngestRequest {
  name: string;
  description?: string;
  format: 'json' | 'csv' | 'jsonl';
  raw_content?: string;
  records?: Record<string, any>[];
  alerts?: Record<string, any>[];
  mode?: 'merge' | 'replace';
  tags?: string[];
}

export interface DatasetProblem {
  problem_id: string;
  title: string;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  category: string;
  impact_score: number;
  affected_count: number;
  affected_incident_ids: string[];
  affected_services: string[];
  affected_hosts: string[];
  evidence: string[];
  root_cause_pattern: string;
  recommended_action: string;
}

export interface MetricSummary {
  metric_name: string;
  count: number;
  min_value: number;
  max_value: number;
  avg_value: number;
  anomaly_count: number;
  threshold_hint?: number | null;
}

export interface DatasetAnalysisSummary {
  total_incidents: number;
  active_incidents: number;
  historical_incidents: number;
  total_alerts: number;
  unique_hosts: number;
  unique_services: number;
  unique_data_centers: number;
  health_score: number;
  riskiest_service?: string | null;
  riskiest_host?: string | null;
  resolution_coverage_pct: number;
}

export interface DatasetAnalysisReport {
  dataset_id: string;
  dataset_name: string;
  analyzed_at: string;
  summary: DatasetAnalysisSummary;
  distributions: Record<string, Record<string, number>>;
  metric_statistics: MetricSummary[];
  problems: DatasetProblem[];
  anomalies: string[];
  recommendations: string[];
}

export interface SampleDatasetInfo {
  sample_id: string;
  name: string;
  description: string;
  incident_count: number;
  alert_count: number;
  focus_areas: string[];
}

export interface ChatEvidenceRef {
  ref_type: 'incident' | 'alert' | 'problem' | 'metric' | 'recommendation';
  id: string;
  label: string;
  detail: string;
}

export interface ChatMessageRequest {
  message: string;
  session_id?: string | null;
  dataset_id?: string | null;
  incident_id?: string | null;
  llm_provider?: string | null;
}

export interface ChatMessageResponse {
  session_id: string;
  reply: string;
  intent: string;
  dataset_id?: string | null;
  incident_id?: string | null;
  problems_highlighted: DatasetProblem[];
  evidence_refs: ChatEvidenceRef[];
  suggested_followups: string[];
  provider_info: Record<string, any>;
  timestamp: string;
}

export interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  intent?: string;
  evidence_refs: ChatEvidenceRef[];
  problems_highlighted: DatasetProblem[];
}
