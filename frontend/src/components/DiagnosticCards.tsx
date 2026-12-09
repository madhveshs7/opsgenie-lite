import React from 'react';
import { DiagnosticResult } from '../types/api';
import { Stethoscope, CheckCircle2, AlertTriangle, HelpCircle } from 'lucide-react';

interface DiagnosticCardsProps {
  diagnostics: DiagnosticResult[];
}

export const DiagnosticCards: React.FC<DiagnosticCardsProps> = ({ diagnostics }) => {
  if (!diagnostics || diagnostics.length === 0) {
    return null;
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Stethoscope className="h-5 w-5 text-teal-400" />
        <h3 className="text-base font-semibold text-slate-100">Registered Diagnostic Tool Executions</h3>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {diagnostics.map((diag, index) => {
          const isSuccess = diag.status === 'success';
          const isUnavailable = diag.status === 'unavailable';

          return (
            <div
              key={index}
              className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-md flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-mono text-xs font-semibold text-teal-300">
                    {diag.tool_name}()
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded border uppercase ${
                      isSuccess
                        ? 'bg-emerald-950/60 text-emerald-300 border-emerald-800'
                        : isUnavailable
                        ? 'bg-slate-800 text-slate-400 border-slate-700'
                        : 'bg-rose-950/60 text-rose-300 border-rose-800'
                    }`}
                  >
                    {isSuccess ? (
                      <CheckCircle2 className="h-3 w-3" />
                    ) : isUnavailable ? (
                      <HelpCircle className="h-3 w-3" />
                    ) : (
                      <AlertTriangle className="h-3 w-3" />
                    )}
                    {diag.status}
                  </span>
                </div>

                <p className="text-xs text-slate-300 mb-3">{diag.observations}</p>
              </div>

              {diag.relevant_metrics && Object.keys(diag.relevant_metrics).length > 0 && (
                <div className="bg-datacenter-900/60 border border-datacenter-border/40 rounded-lg p-2 mt-auto">
                  <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
                    Captured Telemetry
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
                    {Object.entries(diag.relevant_metrics).map(([key, val]) => (
                      <div key={key} className="text-slate-300 truncate">
                        <span className="text-slate-500">{key}:</span> {String(val)}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
