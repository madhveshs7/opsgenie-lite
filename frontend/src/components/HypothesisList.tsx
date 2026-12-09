import React from 'react';
import { RootCauseHypothesis } from '../types/api';
import { Lightbulb, CheckCheck, XCircle, HelpCircle } from 'lucide-react';

interface HypothesisListProps {
  hypotheses: RootCauseHypothesis[];
}

export const HypothesisList: React.FC<HypothesisListProps> = ({ hypotheses }) => {
  if (!hypotheses || hypotheses.length === 0) {
    return (
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-6 text-center text-slate-400">
        No root cause hypotheses formulated for this incident yet.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Lightbulb className="h-5 w-5 text-yellow-400" />
          <h3 className="text-base font-semibold text-slate-100">Root-Cause Hypotheses</h3>
        </div>
        <span className="text-[11px] text-slate-400 flex items-center gap-1 italic">
          <HelpCircle className="h-3.5 w-3.5 text-slate-500" />
          Confidence reflects probabilistic uncertainty, not an absolute guarantee
        </span>
      </div>

      <div className="space-y-4">
        {hypotheses.map((hyp) => {
          const confidencePct = Math.round(hyp.confidence * 100);
          return (
            <div
              key={hyp.hypothesis_id}
              className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg relative overflow-hidden"
            >
              {/* Header with confidence meter */}
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 mb-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-blue-950/60 text-blue-400 border border-blue-800">
                      {hyp.hypothesis_id}
                    </span>
                    <span className="text-xs font-semibold text-slate-300">Formulated Hypothesis</span>
                  </div>
                  <h4 className="text-base font-bold text-slate-100">{hyp.cause}</h4>
                </div>

                <div className="flex items-center gap-3 bg-datacenter-900/80 px-3 py-1.5 rounded-lg border border-datacenter-border">
                  <div className="text-right">
                    <div className="text-[10px] text-slate-400 uppercase tracking-wider">Confidence</div>
                    <div className="text-base font-mono font-bold text-blue-400">{confidencePct}%</div>
                  </div>
                  <div className="w-12 bg-slate-800 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-blue-500 h-2 rounded-full"
                      style={{ width: `${confidencePct}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* Detailed Explanation */}
              <p className="text-xs text-slate-300 leading-relaxed bg-datacenter-900/40 p-3 rounded-lg border border-datacenter-border/40 mb-4">
                {hyp.explanation}
              </p>

              {/* Evidence columns */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Supporting Evidence */}
                <div>
                  <h5 className="text-[11px] font-semibold text-emerald-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <CheckCheck className="h-3.5 w-3.5 text-emerald-400" />
                    Observed Supporting Evidence ({hyp.supporting_evidence.length})
                  </h5>
                  <ul className="space-y-1.5">
                    {hyp.supporting_evidence.map((ev, i) => (
                      <li
                        key={i}
                        className="text-xs text-slate-300 bg-emerald-950/20 border border-emerald-900/40 rounded p-2 flex items-start gap-2"
                      >
                        <span className="text-emerald-400 font-bold">•</span>
                        <span>{ev}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Contradictory Evidence */}
                <div>
                  <h5 className="text-[11px] font-semibold text-rose-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                    <XCircle className="h-3.5 w-3.5 text-rose-400" />
                    Contradictory / Mitigating Evidence ({hyp.contradictory_evidence.length})
                  </h5>
                  {hyp.contradictory_evidence.length > 0 ? (
                    <ul className="space-y-1.5">
                      {hyp.contradictory_evidence.map((cev, j) => (
                        <li
                          key={j}
                          className="text-xs text-slate-300 bg-rose-950/20 border border-rose-900/40 rounded p-2 flex items-start gap-2"
                        >
                          <span className="text-rose-400 font-bold">•</span>
                          <span>{cev}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <div className="text-xs text-slate-500 bg-datacenter-900/30 border border-datacenter-border/20 rounded p-3 text-center">
                      No contradictory facts or counter-indicators observed.
                    </div>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
