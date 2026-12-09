import React, { useEffect, useState } from 'react';
import { Incident } from '../types/api';
import { api } from '../services/api';
import { SeverityBadge } from '../components/SeverityBadge';
import { StatusBadge } from '../components/StatusBadge';
import {
  Search,
  Filter,
  Play,
  RotateCcw,
  X,
  Server,
  Layers,
  MapPin,
  ChevronLeft,
  ChevronRight,
  SlidersHorizontal,
} from 'lucide-react';

interface IncidentsViewProps {
  onLaunchInvestigation: (incidentId: string, options?: any) => void;
  selectedIncidentId?: string | null;
}

export const IncidentsView: React.FC<IncidentsViewProps> = ({
  onLaunchInvestigation,
  selectedIncidentId,
}) => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);

  // Filters
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [status, setStatus] = useState('');
  const [category, setCategory] = useState('');

  // Selected Incident for Drawer
  const [activeIncident, setActiveIncident] = useState<Incident | null>(null);

  // Investigation Launch Options Modal
  const [showLaunchModal, setShowLaunchModal] = useState(false);
  const [forceRefresh, setForceRefresh] = useState(false);
  const [includeHistorical, setIncludeHistorical] = useState(true);
  const [includeDiagnostics, setIncludeDiagnostics] = useState(true);
  const [llmProvider, setLlmProvider] = useState('rules');

  const fetchIncidents = async () => {
    try {
      setLoading(true);
      const res = await api.getIncidents({
        search: search || undefined,
        severity: severity || undefined,
        status: status || undefined,
        category: category || undefined,
        is_historical: false,
        page,
        page_size: 10,
      });
      setIncidents(res.items);
      setTotal(res.total);

      // Auto-select if selectedIncidentId passed
      if (selectedIncidentId) {
        const found = res.items.find((i) => i.id === selectedIncidentId);
        if (found) setActiveIncident(found);
      }
    } catch (e) {
      console.error('Error fetching incidents:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidents();
  }, [page, severity, status, category]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchIncidents();
  };

  const handleOpenLaunchModal = (inc: Incident) => {
    setActiveIncident(inc);
    setShowLaunchModal(true);
  };

  const handleConfirmLaunch = () => {
    if (!activeIncident) return;
    onLaunchInvestigation(activeIncident.id, {
      force_refresh: forceRefresh,
      include_historical: includeHistorical,
      include_diagnostics: includeDiagnostics,
      llm_provider: llmProvider,
    });
    setShowLaunchModal(false);
  };

  return (
    <div className="space-y-6">
      {/* View Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">Incident Explorer</h1>
          <p className="text-xs text-slate-400 mt-1">
            Query, filter, and inspect data center operational anomalies and infrastructure telemetry.
          </p>
        </div>
        <div className="text-xs text-slate-400 font-mono">
          Showing {incidents.length} of {total} incidents
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-lg flex flex-col md:flex-row gap-3 items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="relative w-full md:w-96">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search title, host, service, or tags..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-datacenter-900 border border-datacenter-border rounded-lg pl-9 pr-4 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
        </form>

        <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
          {/* Severity filter */}
          <select
            value={severity}
            onChange={(e) => {
              setSeverity(e.target.value);
              setPage(1);
            }}
            className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          {/* Status filter */}
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
          >
            <option value="">All Statuses</option>
            <option value="Open">Open</option>
            <option value="Investigating">Investigating</option>
            <option value="Resolved">Resolved</option>
            <option value="Closed">Closed</option>
          </select>

          {/* Category filter */}
          <select
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setPage(1);
            }}
            className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
          >
            <option value="">All Categories</option>
            <option value="Compute">Compute</option>
            <option value="Memory">Memory</option>
            <option value="Storage">Storage</option>
            <option value="Network">Network</option>
            <option value="Application">Application</option>
            <option value="Thermal">Thermal</option>
          </select>

          {(severity || status || category || search) && (
            <button
              onClick={() => {
                setSeverity('');
                setStatus('');
                setCategory('');
                setSearch('');
                setPage(1);
              }}
              className="p-2 text-slate-400 hover:text-slate-200 bg-datacenter-900 border border-datacenter-border rounded-lg transition-colors text-xs flex items-center gap-1"
              title="Reset filters"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Incidents Table */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl shadow-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-datacenter-900/80 text-slate-400 uppercase tracking-wider text-[11px] border-b border-datacenter-border">
              <tr>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Incident ID</th>
                <th className="py-3 px-4">Title & Description</th>
                <th className="py-3 px-4">Service</th>
                <th className="py-3 px-4">Target Host</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-datacenter-border/40 text-slate-200">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-400">
                    Loading incident pool...
                  </td>
                </tr>
              ) : incidents.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-400">
                    No incidents matching selected filter criteria.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr
                    key={inc.id}
                    onClick={() => setActiveIncident(inc)}
                    className={`hover:bg-datacenter-900/50 cursor-pointer transition-colors ${
                      activeIncident?.id === inc.id ? 'bg-blue-950/30 border-l-2 border-l-blue-500' : ''
                    }`}
                  >
                    <td className="py-3 px-4">
                      <SeverityBadge severity={inc.severity} size="sm" />
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-blue-400">
                      {inc.id}
                    </td>
                    <td className="py-3 px-4 max-w-xs truncate">
                      <div className="font-semibold text-slate-100">{inc.title}</div>
                      <div className="text-[11px] text-slate-400 truncate">{inc.description}</div>
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-300">
                      {inc.service}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400 text-[11px]">
                      {inc.host}
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 text-[11px]">
                        {inc.category}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleOpenLaunchModal(inc);
                        }}
                        className="px-2.5 py-1 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold shadow-sm transition-all"
                      >
                        Investigate
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between px-4 py-3 border-t border-datacenter-border bg-datacenter-900/40 text-xs text-slate-400">
          <div>Page {page} of {Math.max(1, Math.ceil(total / 10))}</div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="p-1 rounded bg-slate-800 text-slate-300 disabled:opacity-40 hover:bg-slate-700"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              onClick={() => setPage((p) => p + 1)}
              disabled={page >= Math.ceil(total / 10)}
              className="p-1 rounded bg-slate-800 text-slate-300 disabled:opacity-40 hover:bg-slate-700"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Incident Detail Drawer / Panel */}
      {activeIncident && (
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-6 shadow-xl">
          <div className="flex items-start justify-between pb-4 border-b border-datacenter-border mb-4">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <SeverityBadge severity={activeIncident.severity} />
                <span className="font-mono text-xs text-blue-400 font-bold">{activeIncident.id}</span>
                <StatusBadge status={activeIncident.status} />
              </div>
              <h3 className="text-lg font-bold text-white">{activeIncident.title}</h3>
              <p className="text-xs text-slate-400 mt-1">{activeIncident.description}</p>
            </div>
            <button
              onClick={() => handleOpenLaunchModal(activeIncident)}
              className="px-4 py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold rounded-lg shadow-lg shadow-blue-500/20 flex items-center gap-2"
            >
              <Play className="h-3.5 w-3.5" />
              Launch Investigation Graph
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs mb-6">
            <div className="bg-datacenter-900/60 p-3 rounded-lg border border-datacenter-border/40">
              <span className="text-slate-400 block mb-1 flex items-center gap-1.5">
                <Server className="h-3.5 w-3.5 text-blue-400" /> Host & Facility
              </span>
              <div className="font-mono text-slate-200 font-semibold">{activeIncident.host}</div>
              <div className="text-slate-400 mt-0.5">{activeIncident.rack} • {activeIncident.data_center}</div>
            </div>

            <div className="bg-datacenter-900/60 p-3 rounded-lg border border-datacenter-border/40">
              <span className="text-slate-400 block mb-1 flex items-center gap-1.5">
                <Layers className="h-3.5 w-3.5 text-indigo-400" /> Service & Component
              </span>
              <div className="text-slate-200 font-semibold">{activeIncident.service}</div>
              <div className="text-slate-400 mt-0.5">{activeIncident.component}</div>
            </div>

            <div className="bg-datacenter-900/60 p-3 rounded-lg border border-datacenter-border/40">
              <span className="text-slate-400 block mb-1 flex items-center gap-1.5">
                <MapPin className="h-3.5 w-3.5 text-purple-400" /> Source & Timeline
              </span>
              <div className="text-slate-200 font-semibold">{activeIncident.source}</div>
              <div className="text-slate-400 mt-0.5">Created: {activeIncident.created_at}</div>
            </div>
          </div>

          {/* Captured Telemetry metrics */}
          {activeIncident.metrics && Object.keys(activeIncident.metrics).length > 0 && (
            <div className="bg-datacenter-900/40 p-4 rounded-lg border border-datacenter-border/40 mb-4">
              <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">
                Active Telemetry Counters
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {Object.entries(activeIncident.metrics).map(([metric, val]) => (
                  <div key={metric} className="bg-slate-900 p-2.5 rounded border border-slate-800">
                    <span className="text-[10px] text-slate-400 block truncate">{metric}</span>
                    <span className="text-sm font-mono font-bold text-slate-100">{String(val)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Tags */}
          {activeIncident.tags && activeIncident.tags.length > 0 && (
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="text-[10px] text-slate-500 font-semibold uppercase">Tags:</span>
              {activeIncident.tags.map((tag) => (
                <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                  #{tag}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Launch Options Modal */}
      {showLaunchModal && activeIncident && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="bg-datacenter-card border border-datacenter-border rounded-xl w-full max-w-md shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-datacenter-border mb-4">
              <div className="flex items-center gap-2">
                <SlidersHorizontal className="h-5 w-5 text-blue-400" />
                <h3 className="text-base font-bold text-white">Investigation Options</h3>
              </div>
              <button
                onClick={() => setShowLaunchModal(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <p className="text-xs text-slate-300 mb-4">
              Configure graph execution parameters for incident <span className="font-mono font-bold text-blue-400">{activeIncident.id}</span>.
            </p>

            <div className="space-y-3 mb-6 text-xs">
              <label className="flex items-center justify-between p-3 rounded-lg bg-datacenter-900/60 border border-datacenter-border cursor-pointer">
                <div>
                  <span className="font-semibold text-slate-200 block">Force Refresh</span>
                  <span className="text-slate-400 text-[11px]">Generate new report even if previous completed report exists</span>
                </div>
                <input
                  type="checkbox"
                  checked={forceRefresh}
                  onChange={(e) => setForceRefresh(e.target.checked)}
                  className="rounded bg-slate-800 border-slate-700 text-blue-500 focus:ring-0"
                />
              </label>

              <label className="flex items-center justify-between p-3 rounded-lg bg-datacenter-900/60 border border-datacenter-border cursor-pointer">
                <div>
                  <span className="font-semibold text-slate-200 block">Include Historical Retrieval</span>
                  <span className="text-slate-400 text-[11px]">Search similarity database for past resolutions</span>
                </div>
                <input
                  type="checkbox"
                  checked={includeHistorical}
                  onChange={(e) => setIncludeHistorical(e.target.checked)}
                  className="rounded bg-slate-800 border-slate-700 text-blue-500 focus:ring-0"
                />
              </label>

              <label className="flex items-center justify-between p-3 rounded-lg bg-datacenter-900/60 border border-datacenter-border cursor-pointer">
                <div>
                  <span className="font-semibold text-slate-200 block">Execute Diagnostic Tools</span>
                  <span className="text-slate-400 text-[11px]">Run registered safe diagnostic tools (disk, CPU, network, topology)</span>
                </div>
                <input
                  type="checkbox"
                  checked={includeDiagnostics}
                  onChange={(e) => setIncludeDiagnostics(e.target.checked)}
                  className="rounded bg-slate-800 border-slate-700 text-blue-500 focus:ring-0"
                />
              </label>

              <div className="p-3 rounded-lg bg-datacenter-900/60 border border-datacenter-border">
                <span className="font-semibold text-slate-200 block mb-1">AI Inference Provider</span>
                <select
                  value={llmProvider}
                  onChange={(e) => setLlmProvider(e.target.value)}
                  className="w-full bg-slate-800 border border-slate-700 rounded px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none"
                >
                  <option value="rules">Deterministic Rules Engine (Local Fallback)</option>
                  <option value="openai">OpenAI (Requires API Key)</option>
                  <option value="gemini">Google Gemini (Requires API Key)</option>
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-datacenter-border">
              <button
                onClick={() => setShowLaunchModal(false)}
                className="px-4 py-2 text-xs font-semibold rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmLaunch}
                className="px-4 py-2 text-xs font-bold rounded-lg bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-500/20"
              >
                Launch Investigation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
