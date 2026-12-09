import React from 'react';

interface StatusBadgeProps {
  status: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const st = (status || 'open').toLowerCase();

  const styles: Record<string, string> = {
    open: 'bg-rose-950/40 text-rose-400 border-rose-800/50',
    investigating: 'bg-blue-950/40 text-blue-400 border-blue-800/50',
    mitigated: 'bg-purple-950/40 text-purple-400 border-purple-800/50',
    resolved: 'bg-emerald-950/40 text-emerald-400 border-emerald-800/50',
    closed: 'bg-slate-900 text-slate-400 border-slate-800',
    queued: 'bg-amber-950/40 text-amber-400 border-amber-800/50',
    running: 'bg-indigo-950/40 text-indigo-400 border-indigo-800/50',
    completed: 'bg-emerald-950/40 text-emerald-400 border-emerald-800/50',
    failed: 'bg-red-950/40 text-red-400 border-red-800/50',
  };

  const current = styles[st] || 'bg-slate-800 text-slate-300 border-slate-700';

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${current}`}>
      {status}
    </span>
  );
};
