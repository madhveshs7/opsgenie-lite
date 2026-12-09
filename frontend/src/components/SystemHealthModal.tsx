import React from 'react';
import { SystemHealth } from '../types/api';
import { X, Server, Database, Cpu, Mail, CheckCircle2, AlertTriangle } from 'lucide-react';

interface SystemHealthModalProps {
  health: SystemHealth | null;
  isOpen: boolean;
  onClose: () => void;
}

export const SystemHealthModal: React.FC<SystemHealthModalProps> = ({ health, isOpen, onClose }) => {
  if (!isOpen || !health) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl w-full max-w-lg shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-datacenter-border bg-datacenter-900/60">
          <div className="flex items-center gap-2.5">
            <Server className="h-5 w-5 text-blue-400" />
            <h3 className="text-base font-bold text-slate-100">System Health & Runtime Diagnostics</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition-colors"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          {/* API Status */}
          <div className="flex items-center justify-between p-3 rounded-lg bg-datacenter-900/40 border border-datacenter-border/40">
            <div className="flex items-center gap-3">
              <Server className="h-5 w-5 text-emerald-400" />
              <div>
                <div className="text-sm font-semibold text-slate-100">FastAPI REST Server</div>
                <div className="text-xs text-slate-400">Version {health.version} • Status: {health.api}</div>
              </div>
            </div>
            <span className="flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full bg-emerald-950/60 text-emerald-300 border border-emerald-800">
              <CheckCircle2 className="h-3.5 w-3.5" /> ONLINE
            </span>
          </div>

          {/* Database & Persistence */}
          <div className="p-3 rounded-lg bg-datacenter-900/40 border border-datacenter-border/40">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-3">
                <Database className="h-5 w-5 text-blue-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-100">Persistence Layer</div>
                  <div className="text-xs text-slate-400">
                    Mode: <span className="font-mono text-slate-200 uppercase">{health.database.mode}</span>
                  </div>
                </div>
              </div>
              <span
                className={`flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full border ${
                  health.database.connected
                    ? 'bg-blue-950/60 text-blue-300 border-blue-800'
                    : 'bg-rose-950/60 text-rose-300 border-rose-800'
                }`}
              >
                {health.database.connected ? 'CONNECTED' : 'DISCONNECTED'}
              </span>
            </div>

            <div className="grid grid-cols-3 gap-2 mt-2 pt-2 border-t border-datacenter-border/40 text-xs">
              <div className="bg-slate-900/80 p-2 rounded border border-slate-800 text-center">
                <div className="text-[10px] text-slate-400 uppercase">Incidents</div>
                <div className="font-mono font-bold text-slate-200 mt-0.5">
                  {health.database.incident_count ?? 'N/A'}
                </div>
              </div>
              <div className="bg-slate-900/80 p-2 rounded border border-slate-800 text-center">
                <div className="text-[10px] text-slate-400 uppercase">Alerts</div>
                <div className="font-mono font-bold text-slate-200 mt-0.5">
                  {health.database.alert_count ?? 'N/A'}
                </div>
              </div>
              <div className="bg-slate-900/80 p-2 rounded border border-slate-800 text-center">
                <div className="text-[10px] text-slate-400 uppercase">Reports</div>
                <div className="font-mono font-bold text-slate-200 mt-0.5">
                  {health.database.investigation_count ?? 'N/A'}
                </div>
              </div>
            </div>
          </div>

          {/* AI Inference Provider */}
          <div className="p-3 rounded-lg bg-datacenter-900/40 border border-datacenter-border/40">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Cpu className="h-5 w-5 text-indigo-400" />
                <div>
                  <div className="text-sm font-semibold text-slate-100">AI Inference Engine</div>
                  <div className="text-xs text-slate-400">
                    Provider: <span className="font-mono text-slate-200">{health.llm.configured_provider}</span> ({health.llm.model})
                  </div>
                </div>
              </div>
              <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-indigo-950/60 text-indigo-300 border border-indigo-800">
                {health.llm.fallback_active ? 'RULES FALLBACK ACTIVE' : 'LLM CONNECTED'}
              </span>
            </div>
            {health.llm.fallback_active && (
              <p className="text-[11px] text-slate-400 mt-2 bg-slate-900/50 p-2 rounded border border-slate-800">
                Fully operational using local deterministic rule engines. No external API key required.
              </p>
            )}
          </div>

          {/* Email Notifications */}
          <div className="flex items-center justify-between p-3 rounded-lg bg-datacenter-900/40 border border-datacenter-border/40">
            <div className="flex items-center gap-3">
              <Mail className="h-5 w-5 text-amber-400" />
              <div>
                <div className="text-sm font-semibold text-slate-100">SMTP Notifications</div>
                <div className="text-xs text-slate-400">
                  {health.notifications.smtp_enabled
                    ? `Dispatches to ${health.notifications.notification_email}`
                    : 'Disabled (unconfigured)'}
                </div>
              </div>
            </div>
            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${
                health.notifications.smtp_enabled
                  ? 'bg-emerald-950/60 text-emerald-300 border-emerald-800'
                  : 'bg-slate-800 text-slate-400 border-slate-700'
              }`}
            >
              {health.notifications.smtp_enabled ? 'ENABLED' : 'INACTIVE'}
            </span>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-datacenter-border bg-datacenter-900/60 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg transition-colors border border-slate-700"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
