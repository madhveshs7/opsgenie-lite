import {
  Incident,
  Alert,
  InvestigationStartResponse,
  InvestigationStatusResponse,
  InvestigationReport,
  SystemHealth,
  IncidentsListResponse,
  DatasetRecord,
  DatasetIngestRequest,
  DatasetAnalysisReport,
  SampleDatasetInfo,
  ChatMessageRequest,
  ChatMessageResponse,
} from '../types/api';

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? '/api/v1' : 'http://127.0.0.1:8000/api/v1');

export const api = {
  async getHealth(): Promise<SystemHealth> {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error(`Health check failed: HTTP ${res.status}`);
    return res.json();
  },

  async getIncidents(params: {
    severity?: string;
    status?: string;
    category?: string;
    service?: string;
    host?: string;
    search?: string;
    is_historical?: boolean;
    page?: number;
    page_size?: number;
  } = {}): Promise<IncidentsListResponse> {
    const query = new URLSearchParams();
    if (params.severity) query.append('severity', params.severity);
    if (params.status) query.append('status', params.status);
    if (params.category) query.append('category', params.category);
    if (params.service) query.append('service', params.service);
    if (params.host) query.append('host', params.host);
    if (params.search) query.append('search', params.search);
    if (params.is_historical !== undefined) query.append('is_historical', String(params.is_historical));
    if (params.page) query.append('page', String(params.page));
    if (params.page_size) query.append('page_size', String(params.page_size));

    const res = await fetch(`${API_BASE}/incidents?${query.toString()}`);
    if (!res.ok) throw new Error(`Failed to list incidents: HTTP ${res.status}`);
    return res.json();
  },

  async getIncident(id: string): Promise<Incident> {
    const res = await fetch(`${API_BASE}/incidents/${encodeURIComponent(id)}`);
    if (!res.ok) throw new Error(`Incident ${id} not found: HTTP ${res.status}`);
    return res.json();
  },

  async startInvestigation(
    incidentId: string,
    options: {
      force_refresh?: boolean;
      llm_provider?: string | null;
      include_historical?: boolean;
      include_diagnostics?: boolean;
    } = {}
  ): Promise<InvestigationStartResponse> {
    const res = await fetch(`${API_BASE}/incidents/${encodeURIComponent(incidentId)}/investigate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        force_refresh: options.force_refresh ?? false,
        llm_provider: options.llm_provider || null,
        include_historical: options.include_historical ?? true,
        include_diagnostics: options.include_diagnostics ?? true,
      }),
    });
    if (!res.ok && res.status !== 202 && res.status !== 200) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to start investigation: HTTP ${res.status}`);
    }
    return res.json();
  },

  async getInvestigationStatus(investigationId: string): Promise<InvestigationStatusResponse> {
    const res = await fetch(`${API_BASE}/investigations/${encodeURIComponent(investigationId)}`);
    if (!res.ok) throw new Error(`Investigation ${investigationId} not found: HTTP ${res.status}`);
    return res.json();
  },

  async getIncidentReport(incidentId: string): Promise<InvestigationReport | { status: string; current_stage: string; progress_percentage: number }> {
    const res = await fetch(`${API_BASE}/incidents/${encodeURIComponent(incidentId)}/investigation`);
    if (res.status === 202) {
      const data = await res.json();
      return data.detail || data;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail?.message || err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  async approveAction(
    investigationId: string,
    actionId: string,
    approved: boolean,
    approver: string = 'NOC-Commander',
    notes?: string
  ): Promise<any> {
    const res = await fetch(
      `${API_BASE}/investigations/${encodeURIComponent(investigationId)}/approve-action/${encodeURIComponent(actionId)}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved, approver, notes }),
      }
    );
    if (!res.ok) throw new Error(`Failed to update approval: HTTP ${res.status}`);
    return res.json();
  },

  async getAlerts(params: { host?: string; severity?: string; limit?: number } = {}): Promise<Alert[]> {
    const query = new URLSearchParams();
    if (params.host) query.append('host', params.host);
    if (params.severity) query.append('severity', params.severity);
    if (params.limit) query.append('limit', String(params.limit));

    const res = await fetch(`${API_BASE}/alerts?${query.toString()}`);
    if (!res.ok) throw new Error(`Failed to list alerts: HTTP ${res.status}`);
    return res.json();
  },

  async getDatasets(): Promise<DatasetRecord[]> {
    const res = await fetch(`${API_BASE}/datasets`);
    if (!res.ok) throw new Error(`Failed to list datasets: HTTP ${res.status}`);
    return res.json();
  },

  async getSampleDatasets(): Promise<SampleDatasetInfo[]> {
    const res = await fetch(`${API_BASE}/datasets/samples`);
    if (!res.ok) throw new Error(`Failed to list sample datasets: HTTP ${res.status}`);
    return res.json();
  },

  async loadSampleDataset(
    sampleId: string,
    mode: 'merge' | 'replace' = 'replace'
  ): Promise<{ dataset: DatasetRecord; analysis: DatasetAnalysisReport }> {
    const res = await fetch(`${API_BASE}/datasets/samples/${encodeURIComponent(sampleId)}/load?mode=${mode}`, {
      method: 'POST',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to load sample dataset: HTTP ${res.status}`);
    }
    return res.json();
  },

  async ingestDataset(
    payload: DatasetIngestRequest
  ): Promise<{ dataset: DatasetRecord; analysis: DatasetAnalysisReport }> {
    const res = await fetch(`${API_BASE}/datasets/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to ingest dataset: HTTP ${res.status}`);
    }
    return res.json();
  },

  async getDatasetAnalysis(datasetId: string): Promise<DatasetAnalysisReport> {
    const res = await fetch(`${API_BASE}/datasets/${encodeURIComponent(datasetId)}/analysis`);
    if (!res.ok) throw new Error(`Failed to analyze dataset: HTTP ${res.status}`);
    return res.json();
  },

  async deleteDataset(datasetId: string): Promise<{ deleted: boolean; dataset_id: string }> {
    const res = await fetch(`${API_BASE}/datasets/${encodeURIComponent(datasetId)}`, {
      method: 'DELETE',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to delete dataset: HTTP ${res.status}`);
    }
    return res.json();
  },

  async sendChatMessage(payload: ChatMessageRequest): Promise<ChatMessageResponse> {
    const res = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Chat request failed: HTTP ${res.status}`);
    }
    return res.json();
  },

  async getChatPrompts(params: { dataset_id?: string; incident_id?: string } = {}): Promise<string[]> {
    const query = new URLSearchParams();
    if (params.dataset_id) query.append('dataset_id', params.dataset_id);
    if (params.incident_id) query.append('incident_id', params.incident_id);
    const res = await fetch(`${API_BASE}/chat/prompts?${query.toString()}`);
    if (!res.ok) throw new Error(`Failed to load chat prompts: HTTP ${res.status}`);
    return res.json();
  },

  async clearChatSession(sessionId: string): Promise<void> {
    await fetch(`${API_BASE}/chat/sessions/${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
    });
  },
};
