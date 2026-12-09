import React, { useState } from 'react';
import { RemediationRecommendation } from '../types/api';
import { Wrench, CheckCircle, XCircle, ShieldAlert, ArrowRight, Loader2 } from 'lucide-react';
import { api } from '../services/api';

interface RecommendationListProps {
  investigationId: string;
  recommendations: RemediationRecommendation[];
  onActionUpdated?: () => void;
}

export const RecommendationList: React.FC<RecommendationListProps> = ({
  investigationId,
  recommendations,
  onActionUpdated,
}) => {
  const [loadingAction, setLoadingAction] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Record<string, string>>({});

  if (!recommendations || recommendations.length === 0) {
    return null;
  }

  const handleApproval = async (actionId: string, approved: boolean) => {
    try {
      setLoadingAction(actionId);
      await api.approveAction(investigationId, actionId, approved, 'Lead-SRE-Operator');
      setFeedback((prev) => ({
        ...prev,
        [actionId]: approved ? 'Action Approved' : 'Action Rejected',
      }));
      if (onActionUpdated) {
        onActionUpdated();
      }
    } catch (err: any) {
      alert(`Approval update failed: ${err.message}`);
    } finally {
      setLoadingAction(null);
    }
  };

  const riskStyles: Record<string, string> = {
    low: 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60',
    medium: 'bg-amber-950/40 text-amber-300 border-amber-800/60',
    high: 'bg-rose-950/40 text-rose-300 border-rose-800/60',
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Wrench className="h-5 w-5 text-indigo-400" />
          <h3 className="text-base font-semibold text-slate-100">Prioritized Remediation Actions</h3>
        </div>
        <span className="text-[11px] text-slate-400">
          Ranked by operational impact & safety requirements
        </span>
      </div>

      <div className="space-y-3">
        {recommendations.map((rec) => {
          const riskKey = (rec.risk_level || 'low').toLowerCase();
          const riskClass = riskStyles[riskKey] || riskStyles.low;
          const isLoading = loadingAction === rec.action_id;
          const statusText = feedback[rec.action_id] || rec.status;
          const isApproved = statusText.toLowerCase() === 'approved';
          const isRejected = statusText.toLowerCase() === 'rejected';

          return (
            <div
              key={rec.action_id}
              className={`bg-datacenter-card border rounded-xl p-5 shadow-lg transition-all ${
                isApproved
                  ? 'border-emerald-600/60 bg-emerald-950/10'
                  : isRejected
                  ? 'border-rose-800/40 bg-rose-950/10 opacity-75'
                  : 'border-datacenter-border hover:border-slate-600'
              }`}
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-2">
                <div>
                  <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                      {rec.action_id}
                    </span>
                    <span className={`text-[10px] font-semibold px-2 py-0.5 rounded border uppercase ${riskClass}`}>
                      {rec.risk_level} Risk
                    </span>
                    {rec.approval_required ? (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-700 flex items-center gap-1">
                        <ShieldAlert className="h-3 w-3 text-amber-400" /> Approval Required
                      </span>
                    ) : (
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                        Autonomous Non-Destructive
                      </span>
                    )}
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded capitalize ${
                        isApproved
                          ? 'bg-emerald-900/60 text-emerald-300 border border-emerald-700'
                          : isRejected
                          ? 'bg-rose-900/60 text-rose-300 border border-rose-700'
                          : 'bg-slate-800 text-slate-300 border border-slate-700'
                      }`}
                    >
                      {statusText}
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-slate-100">{rec.title}</h4>
                </div>

                {/* Interactive Approval Controls */}
                {rec.approval_required && (
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => handleApproval(rec.action_id, true)}
                      disabled={isLoading || isApproved}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
                        isApproved
                          ? 'bg-emerald-600 text-white cursor-default'
                          : 'bg-emerald-700/80 hover:bg-emerald-600 text-slate-100 border border-emerald-600/80 active:scale-95'
                      }`}
                    >
                      {isLoading ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <CheckCircle className="h-3.5 w-3.5" />
                      )}
                      {isApproved ? 'Approved' : 'Approve'}
                    </button>

                    <button
                      onClick={() => handleApproval(rec.action_id, false)}
                      disabled={isLoading || isRejected}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
                        isRejected
                          ? 'bg-rose-800 text-white cursor-default'
                          : 'bg-slate-800 hover:bg-rose-900/80 text-slate-300 hover:text-rose-200 border border-slate-700 active:scale-95'
                      }`}
                    >
                      <XCircle className="h-3.5 w-3.5" />
                      {isRejected ? 'Rejected' : 'Reject'}
                    </button>
                  </div>
                )}
              </div>

              <p className="text-xs text-slate-300 mt-2 mb-3">{rec.description}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs bg-datacenter-900/40 p-3 rounded-lg border border-datacenter-border/40">
                <div>
                  <span className="font-semibold text-slate-400 block mb-0.5">Rationale:</span>
                  <span className="text-slate-300">{rec.rationale}</span>
                </div>
                <div>
                  <span className="font-semibold text-slate-400 block mb-0.5">Expected Outcome:</span>
                  <span className="text-slate-300 flex items-center gap-1.5">
                    <ArrowRight className="h-3.5 w-3.5 text-blue-400 shrink-0" />
                    {rec.expected_outcome}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
