import React, { useEffect, useState } from 'react';
import {
  Database,
  Upload,
  Sparkles,
  AlertTriangle,
  Activity,
  Trash2,
  MessageSquare,
  ArrowRight,
  CheckCircle2,
  FileSpreadsheet,
  Download,
  RefreshCw,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { api } from '../services/api';
import {
  DatasetRecord,
  DatasetAnalysisReport,
  SampleDatasetInfo,
} from '../types/api';
import { SeverityBadge } from '../components/SeverityBadge';

interface DatasetsViewProps {
  selectedDatasetId: string | null;
  onSelectDataset: (datasetId: string) => void;
  onAskChatbot: (prompt: string, datasetId?: string) => void;
  onLaunchInvestigation: (incidentId: string) => void;
}

export const DatasetsView: React.FC<DatasetsViewProps> = ({
  selectedDatasetId,
  onSelectDataset,
  onAskChatbot,
  onLaunchInvestigation,
}) => {
  const [datasets, setDatasets] = useState<DatasetRecord[]>([]);
  const [samples, setSamples] = useState<SampleDatasetInfo[]>([]);
  const [analysis, setAnalysis] = useState<DatasetAnalysisReport | null>(null);
  const [activeId, setActiveId] = useState<string>(selectedDatasetId || 'ds-default-synthetic');
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Ingest form state
  const [dsName, setDsName] = useState('');
  const [dsFormat, setDsFormat] = useState<'csv' | 'json' | 'jsonl'>('csv');
  const [dsMode, setDsMode] = useState<'replace' | 'merge'>('replace');
  const [rawContent, setRawContent] = useState('');

  const loadAll = async (targetId?: string) => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const [dsList, sampleList] = await Promise.all([
        api.getDatasets(),
        api.getSampleDatasets(),
      ]);
      setDatasets(dsList);
      setSamples(sampleList);

      const resolvedId =
        targetId ||
        (dsList.some((d) => d.dataset_id === activeId) ? activeId : dsList[0]?.dataset_id || 'active');
      setActiveId(resolvedId);
      onSelectDataset(resolvedId);

      const rep = await api.getDatasetAnalysis(resolvedId);
      setAnalysis(rep);
    } catch (e: any) {
      setErrorMsg(e.message || 'Failed to load datasets.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll(selectedDatasetId || undefined);
  }, []);

  const handleSelectDataset = async (datasetId: string) => {
    setActiveId(datasetId);
    onSelectDataset(datasetId);
    try {
      setLoading(true);
      const rep = await api.getDatasetAnalysis(datasetId);
      setAnalysis(rep);
    } catch (e: any) {
      setErrorMsg(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setRawContent(text);
    if (!dsName) {
      setDsName(file.name.replace(/\.(csv|json|jsonl)$/i, ''));
    }
    const lower = file.name.toLowerCase();
    if (lower.endsWith('.csv')) setDsFormat('csv');
    else if (lower.endsWith('.jsonl')) setDsFormat('jsonl');
    else setDsFormat('json');
  };

  const handleIngestSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawContent.trim()) {
      setErrorMsg('Please upload a CSV/JSON/JSONL file or paste dataset content first.');
      return;
    }
    try {
      setIngesting(true);
      setErrorMsg(null);
      setSuccessMsg(null);
      const res = await api.ingestDataset({
        name: dsName.trim() || `Uploaded ${dsFormat.toUpperCase()} Dataset`,
        format: dsFormat,
        raw_content: rawContent,
        mode: dsMode,
      });
      setSuccessMsg(
        `Loaded "${res.dataset.name}" (${res.dataset.incident_count} incidents, ${res.analysis.problems.length} problems found).`
      );
      setDsName('');
      setRawContent('');
      await loadAll(res.dataset.dataset_id);
    } catch (e: any) {
      setErrorMsg(e.message || 'Failed to ingest dataset.');
    } finally {
      setIngesting(false);
    }
  };

  const handleLoadSample = async (sampleId: string) => {
    try {
      setIngesting(true);
      setErrorMsg(null);
      setSuccessMsg(null);
      const res = await api.loadSampleDataset(sampleId, dsMode);
      setSuccessMsg(
        `Loaded sample "${res.dataset.name}" (${res.dataset.incident_count} incidents, Health Score ${res.analysis.summary.health_score}/100).`
      );
      await loadAll(res.dataset.dataset_id);
    } catch (e: any) {
      setErrorMsg(e.message);
    } finally {
      setIngesting(false);
    }
  };

  const handleDelete = async (datasetId: string) => {
    try {
      await api.deleteDataset(datasetId);
      setSuccessMsg(`Deleted dataset ${datasetId}.`);
      await loadAll('ds-default-synthetic');
    } catch (e: any) {
      setErrorMsg(e.message);
    }
  };

  const handleDownloadAnalysis = () => {
    if (!analysis) return;
    const blob = new Blob([JSON.stringify(analysis, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${analysis.dataset_id}-analysis.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const categoryChartData = analysis
    ? Object.entries(analysis.distributions.category || {}).map(([name, count]) => ({ name, count }))
    : [];
  const serviceChartData = analysis
    ? Object.entries(analysis.distributions.service || {}).map(([name, count]) => ({ name, count }))
    : [];

  const healthColor =
    (analysis?.summary.health_score ?? 100) >= 75
      ? 'text-emerald-400 border-emerald-800 bg-emerald-950/30'
      : (analysis?.summary.health_score ?? 100) >= 45
      ? 'text-amber-400 border-amber-800 bg-amber-950/30'
      : 'text-rose-400 border-rose-800 bg-rose-950/30';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight flex items-center gap-2">
            <Database className="h-6 w-6 text-blue-400" />
            Dataset Studio & Problem Analyzer
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Upload CSV/JSON/JSONL operational datasets or load curated scenarios to uncover hotspots, metric anomalies, and ranked problems.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {analysis && (
            <>
              <button
                onClick={() => onAskChatbot('What are the top problems in this dataset?', analysis.dataset_id)}
                className="px-3.5 py-2 rounded-lg bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 text-white text-xs font-bold flex items-center gap-1.5 shadow-lg shadow-blue-500/20"
              >
                <MessageSquare className="h-3.5 w-3.5" />
                Ask Problem Chatbot
              </button>
              <button
                onClick={handleDownloadAnalysis}
                className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 text-xs font-semibold flex items-center gap-1.5"
              >
                <Download className="h-3.5 w-3.5" />
                Export JSON
              </button>
            </>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{errorMsg}</span>
        </div>
      )}

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/40 border border-emerald-800 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Ingestion & Sample Datasets Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Upload / Paste Custom Dataset */}
        <form
          onSubmit={handleIngestSubmit}
          className="lg:col-span-7 bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-white flex items-center gap-2">
              <Upload className="h-4 w-4 text-blue-400" />
              Ingest Custom Dataset (CSV / JSON / JSONL)
            </h2>
            <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs text-slate-200 font-semibold flex items-center gap-1.5">
              <FileSpreadsheet className="h-3.5 w-3.5 text-blue-400" />
              Choose File
              <input
                type="file"
                accept=".csv,.json,.jsonl,.txt"
                onChange={handleFileUpload}
                className="hidden"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <input
              type="text"
              placeholder="Dataset Name (e.g. Prod API Outage)"
              value={dsName}
              onChange={(e) => setDsName(e.target.value)}
              className="sm:col-span-1 bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
            <select
              value={dsFormat}
              onChange={(e) => setDsFormat(e.target.value as any)}
              className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-blue-500"
            >
              <option value="csv">Format: CSV</option>
              <option value="json">Format: JSON</option>
              <option value="jsonl">Format: JSONL</option>
            </select>
            <select
              value={dsMode}
              onChange={(e) => setDsMode(e.target.value as any)}
              className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-slate-200 focus:outline-none focus:border-blue-500"
            >
              <option value="replace">Mode: Replace Active Pool</option>
              <option value="merge">Mode: Merge Into Pool</option>
            </select>
          </div>

          <textarea
            rows={5}
            value={rawContent}
            onChange={(e) => setRawContent(e.target.value)}
            placeholder={`Paste CSV or JSON rows here, e.g.:\nid,title,service,host,severity,category,cpu_utilization_pct,p99_latency_ms\ninc-10,API Timeout,checkout-api,web-01,Critical,Application,94.5,3200`}
            className="w-full bg-datacenter-900 border border-datacenter-border rounded-lg p-3 text-xs font-mono text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />

          <div className="flex items-center justify-between">
            <span className="text-[11px] text-slate-400">
              Supports auto-mapping of columns like cpu, memory, disk, latency, severity, service, host.
            </span>
            <button
              type="submit"
              disabled={ingesting}
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-bold flex items-center gap-1.5"
            >
              {ingesting ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
              Ingest & Analyze
            </button>
          </div>
        </form>

        {/* 1-Click Sample Datasets & Registered Datasets */}
        <div className="lg:col-span-5 bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg space-y-4">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-indigo-400" />
            1-Click Sample Datasets
          </h2>
          <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
            {samples.map((s) => (
              <div
                key={s.sample_id}
                className="p-3 rounded-lg bg-datacenter-900/70 border border-datacenter-border/60 flex items-start justify-between gap-3"
              >
                <div>
                  <div className="text-xs font-bold text-slate-100">{s.name}</div>
                  <p className="text-[11px] text-slate-400 mt-0.5">{s.description}</p>
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-blue-300">
                      {s.incident_count} incidents / {s.alert_count} alerts
                    </span>
                  </div>
                </div>
                <button
                  onClick={() => handleLoadSample(s.sample_id)}
                  disabled={ingesting}
                  className="shrink-0 px-2.5 py-1.5 rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-[11px] font-bold"
                >
                  Load
                </button>
              </div>
            ))}
          </div>

          <div className="pt-3 border-t border-datacenter-border">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
              Loaded Datasets ({datasets.length})
            </h3>
            <div className="space-y-1.5 max-h-36 overflow-y-auto">
              {datasets.map((ds) => (
                <div
                  key={ds.dataset_id}
                  onClick={() => handleSelectDataset(ds.dataset_id)}
                  className={`p-2 rounded-lg border text-xs cursor-pointer flex items-center justify-between transition-colors ${
                    activeId === ds.dataset_id
                      ? 'bg-blue-950/40 border-blue-600 text-white'
                      : 'bg-datacenter-900/50 border-datacenter-border/50 text-slate-300 hover:border-slate-600'
                  }`}
                >
                  <div className="truncate pr-2">
                    <span className="font-semibold">{ds.name}</span>
                    <span className="ml-2 text-[10px] font-mono text-slate-400">
                      ({ds.incident_count} inc, {ds.alert_count} alt)
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    {ds.is_active_pool && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800">
                        Active
                      </span>
                    )}
                    {ds.dataset_id !== 'ds-default-synthetic' && (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(ds.dataset_id);
                        }}
                        className="p-1 text-slate-400 hover:text-rose-400"
                        title="Delete dataset"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Analysis Output */}
      {loading ? (
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-10 text-center text-xs text-slate-400">
          Analyzing dataset patterns, anomalies, and problem clusters...
        </div>
      ) : analysis ? (
        <div className="space-y-6">
          {/* Summary KPI Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <div className={`border rounded-xl p-4 shadow-lg ${healthColor}`}>
              <span className="text-[11px] font-bold uppercase tracking-wider block">Health Score</span>
              <div className="text-3xl font-extrabold font-mono mt-1">{analysis.summary.health_score}/100</div>
              <span className="text-[11px] opacity-80">{analysis.problems.length} problem cluster(s)</span>
            </div>

            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-lg">
              <span className="text-[11px] text-slate-400 font-semibold uppercase block">Incidents & Alerts</span>
              <div className="text-2xl font-extrabold font-mono text-white mt-1">
                {analysis.summary.active_incidents}{' '}
                <span className="text-xs font-normal text-slate-400">active / {analysis.summary.historical_incidents} hist</span>
              </div>
              <span className="text-[11px] text-indigo-400 font-mono">{analysis.summary.total_alerts} correlated alerts</span>
            </div>

            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-lg">
              <span className="text-[11px] text-slate-400 font-semibold uppercase block">Riskiest Service</span>
              <div className="text-base font-bold font-mono text-rose-400 mt-2 truncate">
                {analysis.summary.riskiest_service || 'None'}
              </div>
              <span className="text-[11px] text-slate-400">{analysis.summary.unique_services} unique services</span>
            </div>

            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-lg">
              <span className="text-[11px] text-slate-400 font-semibold uppercase block">Riskiest Host</span>
              <div className="text-sm font-bold font-mono text-amber-400 mt-2 truncate">
                {analysis.summary.riskiest_host || 'None'}
              </div>
              <span className="text-[11px] text-slate-400">{analysis.summary.unique_hosts} unique hosts</span>
            </div>

            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-lg">
              <span className="text-[11px] text-slate-400 font-semibold uppercase block">Resolution Coverage</span>
              <div className="text-2xl font-extrabold font-mono text-blue-400 mt-1">
                {analysis.summary.resolution_coverage_pct}%
              </div>
              <span className="text-[11px] text-slate-400">Matched to historical fixes</span>
            </div>
          </div>

          {/* Ranked Detected Problems */}
          <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg space-y-4">
            <div className="flex items-center justify-between border-b border-datacenter-border pb-3">
              <div>
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-rose-400" />
                  Detected Problems in "{analysis.dataset_name}" ({analysis.problems.length})
                </h2>
                <p className="text-xs text-slate-400">
                  Automatically clustered and ranked by operational impact score.
                </p>
              </div>
            </div>

            {analysis.problems.length === 0 ? (
              <div className="text-xs text-slate-400 py-6 text-center">
                No critical problem clusters detected in this dataset.
              </div>
            ) : (
              <div className="space-y-3">
                {analysis.problems.map((prob) => (
                  <div
                    key={prob.problem_id}
                    className="p-4 rounded-xl bg-datacenter-900/70 border border-datacenter-border hover:border-slate-600 transition-colors space-y-2.5"
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <SeverityBadge severity={prob.severity} size="sm" />
                        <span className="font-mono text-xs text-blue-400 font-bold">Impact {prob.impact_score}/100</span>
                        <h3 className="text-sm font-bold text-white">{prob.title}</h3>
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={() =>
                            onAskChatbot(
                              `Explain problem "${prob.title}" and how to fix it.`,
                              analysis.dataset_id
                            )
                          }
                          className="px-2.5 py-1 rounded bg-indigo-950/70 hover:bg-indigo-900 border border-indigo-700 text-indigo-300 text-[11px] font-semibold flex items-center gap-1"
                        >
                          <MessageSquare className="h-3 w-3" />
                          Ask Chatbot
                        </button>
                        {prob.affected_incident_ids[0] && (
                          <button
                            onClick={() => onLaunchInvestigation(prob.affected_incident_ids[0])}
                            className="px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold flex items-center gap-1"
                          >
                            Investigate {prob.affected_incident_ids[0]}
                            <ArrowRight className="h-3 w-3" />
                          </button>
                        )}
                      </div>
                    </div>

                    <p className="text-xs text-slate-300">
                      <span className="font-semibold text-slate-200">Pattern:</span> {prob.root_cause_pattern}
                    </p>
                    <p className="text-xs text-emerald-300/90">
                      <span className="font-semibold text-emerald-300">Recommended Fix:</span> {prob.recommended_action}
                    </p>

                    {prob.evidence.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {prob.evidence.slice(0, 4).map((ev, idx) => (
                          <span
                            key={idx}
                            className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-400"
                          >
                            {ev}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Charts + Metric Stats */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
              <h3 className="text-sm font-bold text-white mb-1">Incidents by Category</h3>
              <p className="text-xs text-slate-400 mb-4">Domain distribution across dataset</p>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categoryChartData}>
                    <XAxis dataKey="name" stroke="#64748B" fontSize={11} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={11} tickLine={false} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0B0F19', borderColor: '#232F48', borderRadius: '8px', fontSize: '12px' }}
                    />
                    <Bar dataKey="count" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
              <h3 className="text-sm font-bold text-white mb-1">Incidents by Service</h3>
              <p className="text-xs text-slate-400 mb-4">Service failure concentration</p>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={serviceChartData}>
                    <XAxis dataKey="name" stroke="#64748B" fontSize={10} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={11} tickLine={false} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0B0F19', borderColor: '#232F48', borderRadius: '8px', fontSize: '12px' }}
                    />
                    <Bar dataKey="count" fill="#6366F1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Metric Statistics Table */}
          {analysis.metric_statistics.length > 0 && (
            <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
              <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
                <Activity className="h-4 w-4 text-blue-400" />
                Telemetry Metric Statistics & Anomaly Counts
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-datacenter-900/80 text-slate-400 uppercase text-[11px] border-b border-datacenter-border">
                    <tr>
                      <th className="py-2.5 px-3">Metric</th>
                      <th className="py-2.5 px-3">Samples</th>
                      <th className="py-2.5 px-3">Min</th>
                      <th className="py-2.5 px-3">Avg</th>
                      <th className="py-2.5 px-3">Max</th>
                      <th className="py-2.5 px-3">Threshold</th>
                      <th className="py-2.5 px-3">Anomalies</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-datacenter-border/40 font-mono">
                    {analysis.metric_statistics.map((m) => (
                      <tr key={m.metric_name} className="hover:bg-datacenter-900/40">
                        <td className="py-2.5 px-3 text-blue-400 font-semibold">{m.metric_name}</td>
                        <td className="py-2.5 px-3 text-slate-300">{m.count}</td>
                        <td className="py-2.5 px-3 text-slate-300">{m.min_value}</td>
                        <td className="py-2.5 px-3 text-slate-200">{m.avg_value}</td>
                        <td className="py-2.5 px-3 text-amber-300 font-bold">{m.max_value}</td>
                        <td className="py-2.5 px-3 text-slate-400">{m.threshold_hint ?? 'Auto'}</td>
                        <td className="py-2.5 px-3">
                          <span
                            className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                              m.anomaly_count > 0
                                ? 'bg-rose-950 text-rose-400 border border-rose-800'
                                : 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                            }`}
                          >
                            {m.anomaly_count}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
};
