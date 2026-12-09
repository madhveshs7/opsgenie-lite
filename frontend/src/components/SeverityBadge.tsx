import React from 'react';

interface SeverityBadgeProps {
  severity: string;
  size?: 'sm' | 'md';
}

export const SeverityBadge: React.FC<SeverityBadgeProps> = ({ severity, size = 'md' }) => {
  const sev = (severity || 'low').toLowerCase();

  const styles: Record<string, string> = {
    critical: 'bg-rose-950/80 text-rose-300 border-rose-800/80 shadow-rose-950/40',
    high: 'bg-amber-950/80 text-amber-300 border-amber-800/80 shadow-amber-950/40',
    medium: 'bg-yellow-950/80 text-yellow-300 border-yellow-800/80 shadow-yellow-950/40',
    low: 'bg-emerald-950/80 text-emerald-300 border-emerald-800/80 shadow-emerald-950/40',
  };

  const currentStyle = styles[sev] || styles.low;
  const padding = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs font-semibold';

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md border shadow-sm ${padding} ${currentStyle}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${sev === 'critical' ? 'bg-rose-400 animate-pulse' : 'bg-current'}`} />
      {severity}
    </span>
  );
};
