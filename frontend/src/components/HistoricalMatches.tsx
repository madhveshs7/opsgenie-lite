import React from 'react';
import { HistoricalMatch } from '../types/api';
import { History, Sparkles, CheckCheck } from 'lucide-react';

interface HistoricalMatchesProps {
  matches: HistoricalMatch[];
}

export const HistoricalMatches: React.FC<HistoricalMatchesProps> = ({ matches }) => {
  if (!matches || matches.length === 0) {
    return (
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 text-center text-xs text-slate-400">
        No past incidents exceeded the deterministic similarity threshold.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <History className="h-5 w-5 text-purple-400" />
          <h3 className="text-base font-semibold text-slate-100">Historical Incident Retrieval</h3>
        </div>
        <span className="text-[11px] text-slate-400">
          Ranked by deterministic multi-attribute similarity
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {matches.map((m) => {
          const scorePct = Math.round(m.similarity_score * 100);

          return (
            <div
              key={m.incident_id}
              className="bg-datacenter-card border border-datacenter-border rounded-xl p-4 shadow-md flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-purple-950/60 text-purple-300 border border-purple-800">
                    {m.incident_id}
                  </span>
                  <div className="flex items-center gap-1.5 text-xs font-mono font-bold text-purple-300 bg-purple-950/40 px-2 py-0.5 rounded border border-purple-800/60">
                    <Sparkles className="h-3 w-3 text-purple-400" />
                    {scorePct}% Similarity
                  </div>
                </div>

                <h4 className="text-sm font-bold text-slate-100 mb-2">{m.title}</h4>

                {/* Matched Fields Badges */}
                <div className="flex flex-wrap gap-1.5 mb-3">
                  {m.matched_fields.map((f, i) => (
                    <span
                      key={i}
                      className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 font-medium"
                    >
                      {f}
                    </span>
                  ))}
                </div>

                {/* Evidence */}
                {m.supporting_evidence.length > 0 && (
                  <div className="space-y-1 mb-3">
                    {m.supporting_evidence.map((ev, idx) => (
                      <div key={idx} className="text-xs text-slate-400 flex items-start gap-1.5">
                        <CheckCheck className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                        <span>{ev}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Historical Resolution Summary */}
              {m.resolution_summary && (
                <div className="bg-datacenter-900/60 border border-datacenter-border/40 rounded-lg p-2.5 mt-2">
                  <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
                    Previous Verified Resolution
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed italic">
                    "{m.resolution_summary}"
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
