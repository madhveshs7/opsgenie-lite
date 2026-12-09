import React from 'react';
import { CheckCircle2, Circle, Loader2, AlertCircle } from 'lucide-react';

interface GraphWorkflowStepperProps {
  currentStage: string;
  progressPercentage: number;
  status: string;
  warnings?: string[];
}

const STAGES = [
  { id: 'load_incident', label: 'Load Incident', minProgress: 10 },
  { id: 'collect_telemetry', label: 'Collect Telemetry', minProgress: 20 },
  { id: 'correlate_alerts', label: 'Correlate Alerts', minProgress: 30 },
  { id: 'retrieve_historical', label: 'Retrieve Historical', minProgress: 42 },
  { id: 'execute_diagnostics', label: 'Execute Diagnostics', minProgress: 55 },
  { id: 'generate_hypotheses', label: 'Generate Hypotheses', minProgress: 68 },
  { id: 'validate_hypotheses', label: 'Validate Hypotheses', minProgress: 78 },
  { id: 'calculate_risk', label: 'Calculate Risk', minProgress: 88 },
  { id: 'validate_report', label: 'Validate Report', minProgress: 94 },
  { id: 'persist_report', label: 'Persist Report', minProgress: 98 },
  { id: 'mark_completed', label: 'Complete & Audit', minProgress: 100 },
];

export const GraphWorkflowStepper: React.FC<GraphWorkflowStepperProps> = ({
  currentStage,
  progressPercentage,
  status,
  warnings = [],
}) => {
  const isFailed = status === 'failed';
  const isCompleted = status === 'completed';

  return (
    <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-xl mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-widest text-blue-400">
              LangGraph State Transition Pipeline
            </span>
            {status === 'running' && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-400 bg-indigo-950/60 px-2 py-0.5 rounded border border-indigo-800">
                <Loader2 className="h-3 w-3 animate-spin" /> Active Graph Execution
              </span>
            )}
          </div>
          <h2 className="text-lg font-bold text-slate-100 mt-1">
            Stage: <span className="text-blue-400 capitalize">{currentStage.replace(/_/g, ' ')}</span>
          </h2>
        </div>

        {/* Progress Bar & Metric */}
        <div className="w-full sm:w-64">
          <div className="flex justify-between items-center text-xs font-semibold mb-1">
            <span className="text-slate-400">Progress</span>
            <span className="font-mono text-blue-400">{progressPercentage}%</span>
          </div>
          <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden border border-slate-700/60">
            <div
              className={`h-2 rounded-full transition-all duration-300 ${
                isFailed ? 'bg-rose-500' : isCompleted ? 'bg-emerald-500' : 'bg-gradient-to-r from-blue-500 to-indigo-500'
              }`}
              style={{ width: `${progressPercentage}%` }}
            />
          </div>
        </div>
      </div>

      {/* Stepper Nodes */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-11 gap-2 pt-2 border-t border-datacenter-border/40">
        {STAGES.map((st, idx) => {
          const isDone = isCompleted || progressPercentage >= st.minProgress;
          const isCurrent = !isCompleted && !isFailed && progressPercentage < st.minProgress && (idx === 0 || progressPercentage >= STAGES[idx - 1].minProgress);

          return (
            <div
              key={st.id}
              className={`flex flex-col items-center p-2 rounded-lg text-center transition-all border ${
                isCurrent
                  ? 'bg-blue-950/40 border-blue-500/60 shadow-lg shadow-blue-950/50'
                  : isDone
                  ? 'bg-datacenter-900/50 border-datacenter-border/40'
                  : 'bg-datacenter-900/20 border-datacenter-border/20 opacity-60'
              }`}
            >
              <div className="mb-1.5">
                {isDone ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : isCurrent ? (
                  <Loader2 className="h-4 w-4 text-blue-400 animate-spin" />
                ) : (
                  <Circle className="h-4 w-4 text-slate-600" />
                )}
              </div>
              <span className={`text-[10px] leading-tight font-medium ${isCurrent ? 'text-blue-300 font-bold' : isDone ? 'text-slate-200' : 'text-slate-500'}`}>
                {st.label}
              </span>
            </div>
          );
        })}
      </div>

      {warnings.length > 0 && (
        <div className="mt-4 pt-3 border-t border-datacenter-border/40 text-xs text-amber-300/90 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 text-amber-400 shrink-0" />
          <span>Workflow notice: {warnings.join(' | ')}</span>
        </div>
      )}
    </div>
  );
};
