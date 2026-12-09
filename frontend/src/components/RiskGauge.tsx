import React from 'react';
import { RiskAssessment } from '../types/api';
import { AlertTriangle, ShieldCheck, AlertCircle, Info } from 'lucide-react';

interface RiskGaugeProps {
  risk: RiskAssessment;
}

export const RiskGauge: React.FC<RiskGaugeProps> = ({ risk }) => {
  const score = risk.score;

  // Colors based on score
  let strokeColor = '#10B981'; // emerald
  let textColor = 'text-emerald-400';
  let bgColor = 'bg-emerald-950/20';
  let borderColor = 'border-emerald-800/40';

  if (score >= 85) {
    strokeColor = '#F43F5E'; // rose/red
    textColor = 'text-rose-400';
    bgColor = 'bg-rose-950/20';
    borderColor = 'border-rose-800/40';
  } else if (score >= 60) {
    strokeColor = '#F97316'; // orange
    textColor = 'text-orange-400';
    bgColor = 'bg-orange-950/20';
    borderColor = 'border-orange-800/40';
  } else if (score >= 30) {
    strokeColor = '#EAB308'; // yellow
    textColor = 'text-yellow-400';
    bgColor = 'bg-yellow-950/20';
    borderColor = 'border-yellow-800/40';
  }

  // SVG Gauge calculations
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-6 shadow-xl">
      <div className="flex items-center justify-between pb-4 border-b border-datacenter-border/60 mb-6">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-5 w-5 text-amber-400" />
          <h3 className="text-base font-semibold text-slate-100">Deterministic Operational Risk Assessment</h3>
        </div>
        <span className={`text-xs px-2.5 py-1 rounded-full font-bold uppercase tracking-wider border ${bgColor} ${textColor} ${borderColor}`}>
          {risk.category} RISK
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
        {/* Gauge Visual */}
        <div className="flex flex-col items-center justify-center p-4">
          <div className="relative w-36 h-36 flex items-center justify-center">
            <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
              <circle
                cx="70"
                cy="70"
                r={radius}
                className="stroke-slate-800"
                strokeWidth="12"
                fill="transparent"
              />
              <circle
                cx="70"
                cy="70"
                r={radius}
                stroke={strokeColor}
                strokeWidth="12"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: 'stroke-dashoffset 0.8s ease-in-out' }}
              />
            </svg>
            <div className="absolute flex flex-col items-center justify-center">
              <span className={`text-4xl font-extrabold ${textColor}`}>{score}</span>
              <span className="text-[11px] font-medium text-slate-400 uppercase tracking-widest mt-0.5">/ 100</span>
            </div>
          </div>
          <p className="text-xs text-slate-400 text-center mt-3 max-w-[200px]">
            Weighted synthesis of severity, blast radius & telemetry.
          </p>
        </div>

        {/* Contributing Factors breakdown */}
        <div className="md:col-span-2 space-y-3">
          <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Contributing Risk Factors (Documented Weights)
          </h4>
          {risk.contributing_factors.map((factor, idx) => (
            <div key={idx} className="bg-datacenter-900/60 border border-datacenter-border/40 rounded-lg p-2.5">
              <div className="flex justify-between items-center text-xs mb-1">
                <span className="font-medium text-slate-200">{factor.factor}</span>
                <div className="flex items-center gap-2">
                  <span className="text-slate-400 text-[11px]">Weight {(factor.weight * 100).toFixed(0)}%</span>
                  <span className="font-mono font-semibold text-slate-100">+{factor.weighted_score} pts</span>
                </div>
              </div>
              <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                <div
                  className="bg-blue-500 h-1.5 rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, factor.score)}%` }}
                />
              </div>
              <p className="text-[11px] text-slate-400 mt-1">{factor.explanation}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Explanation Banner */}
      <div className="mt-6 pt-4 border-t border-datacenter-border/60 text-xs text-slate-300 flex items-start gap-2 bg-datacenter-900/40 p-3 rounded-lg">
        <Info className="h-4 w-4 text-blue-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-slate-200">Executive Rationale: </span>
          {risk.explanation}
        </div>
      </div>

      {risk.missing_inputs && risk.missing_inputs.length > 0 && (
        <div className="mt-3 text-xs text-amber-300/90 bg-amber-950/20 border border-amber-800/40 p-2.5 rounded-lg flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 text-amber-400" />
          <span>Note: {risk.missing_inputs.join(' ')}</span>
        </div>
      )}
    </div>
  );
};
