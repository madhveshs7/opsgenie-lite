import React, { useEffect, useState } from 'react';
import { Incident, SystemHealth } from '../types/api';
import { api } from '../services/api';
import { SeverityBadge } from '../components/SeverityBadge';
import { StatusBadge } from '../components/StatusBadge';
import {
  ShieldAlert,
  AlertOctagon,
  Activity,
  Flame,
  ArrowRight,
  Server,
  Cpu,
  HardDrive,
  Network
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

interface OverviewViewProps {
  onSelectIncident: (incidentId: string) => void;
  onLaunchInvestigation: (incidentId: string) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  onSelectIncident,
  onLaunchInvestigation,
}) => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        const [incRes, healthRes] = await Promise.all([
          api.getIncidents({ is_historical: false, page_size: 50 }),
          api.getHealth(),
        ]);
        setIncidents(incRes.items);
        setHealth(healthRes);
      } catch (e) {
        console.error('Error loading overview data:', e);
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, []);

  const totalIncidents = incidents.length;
  const criticalCount = incidents.filter((i) => i.severity.toLowerCase() === 'critical').length;
  const highCount = incidents.filter((i) => i.severity.toLowerCase() === 'high').length;
  const openCount = incidents.filter((i) => ['open', 'investigating'].includes(i.status.toLowerCase())).length;

  // Chart data: Severity breakdown
  const severityData = [
    { name: 'Critical', value: criticalCount, color: '#F43F5E' },
    { name: 'High', value: highCount, color: '#F97316' },
    {
      name: 'Medium',
      value: incidents.filter((i) => i.severity.toLowerCase() === 'medium').length,
      color: '#EAB308',
    },
    {
      name: 'Low',
      value: incidents.filter((i) => i.severity.toLowerCase() === 'low').length,
      color: '#10B981',
    },
  ].filter((d) => d.value > 0);

  // Chart data: Category breakdown
  const categoryCounts: Record<string, number> = {};
  incidents.forEach((i) => {
    categoryCounts[i.category] = (categoryCounts[i.category] || 0) + 1;
  });
  const categoryData = Object.entries(categoryCounts).map(([cat, count]) => ({
    name: cat,
    count,
  }));

  return (
    <div className="space-y-6">
      {/* Welcome & Overview Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">Data Center NOC Overview</h1>
          <p className="text-xs text-slate-400 mt-1">
            Real-time telemetry triage, alert correlation, and automated incident investigation.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs px-3 py-1.5 rounded-lg bg-datacenter-card border border-datacenter-border text-slate-300 font-mono flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
            NOC Cluster Active: {health?.database.incident_count ?? totalIncidents} Incidents Seeded
          </span>
        </div>
      </div>

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Active Incidents</span>
            <Activity className="h-4 w-4 text-blue-400" />
          </div>
          <div className="text-3xl font-extrabold font-mono text-white">{totalIncidents}</div>
          <div className="text-[11px] text-slate-400 mt-1">Live synthetic & operational records</div>
        </div>

        <div className="bg-datacenter-card border border-rose-900/40 rounded-xl p-5 shadow-lg relative overflow-hidden">
          <div className="flex items-center justify-between text-rose-300 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Critical Severity (P0)</span>
            <AlertOctagon className="h-4 w-4 text-rose-400 animate-pulse" />
          </div>
          <div className="text-3xl font-extrabold font-mono text-rose-400">{criticalCount}</div>
          <div className="text-[11px] text-rose-300/70 mt-1">Immediate action required</div>
        </div>

        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Open & Investigating</span>
            <Flame className="h-4 w-4 text-amber-400" />
          </div>
          <div className="text-3xl font-extrabold font-mono text-amber-400">{openCount}</div>
          <div className="text-[11px] text-slate-400 mt-1">Pending resolution / mitigation</div>
        </div>

        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider">Correlated Alerts Seeded</span>
            <ShieldAlert className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="text-3xl font-extrabold font-mono text-indigo-400">{health?.database.alert_count ?? 21}</div>
          <div className="text-[11px] text-slate-400 mt-1">Host & container telemetry alerts</div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Severity Distribution Donut */}
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-100 mb-1">Severity Distribution</h3>
            <p className="text-xs text-slate-400 mb-4">Breakdown across active triage pool</p>
          </div>

          <div className="h-48 w-full flex items-center justify-center">
            {severityData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={severityData}
                    innerRadius={50}
                    outerRadius={75}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {severityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0B0F19', borderColor: '#232F48', borderRadius: '8px', fontSize: '12px' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-xs text-slate-500">No incident data available</div>
            )}
          </div>

          <div className="flex justify-around text-xs mt-2 pt-3 border-t border-datacenter-border/40">
            {severityData.map((item) => (
              <div key={item.name} className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                <span className="text-slate-300 font-medium">{item.name}:</span>
                <span className="text-slate-400 font-mono">{item.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Category Breakdown Bar Chart */}
        <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg lg:col-span-2 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-100 mb-1">Incidents by Infrastructure Category</h3>
            <p className="text-xs text-slate-400 mb-4">Compute, Storage, Network, Memory, Thermal, etc.</p>
          </div>

          <div className="h-52 w-full">
            {categoryData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <XAxis dataKey="name" stroke="#64748B" fontSize={11} tickLine={false} />
                  <YAxis stroke="#64748B" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0B0F19', borderColor: '#232F48', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Bar dataKey="count" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-xs text-slate-500 flex items-center justify-center h-full">No category data</div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Incident Feed */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg">
        <div className="flex items-center justify-between mb-4 pb-3 border-b border-datacenter-border/60">
          <div>
            <h3 className="text-base font-bold text-slate-100">Live Incident Stream</h3>
            <p className="text-xs text-slate-400">Select an incident to inspect or launch an agentic investigation.</p>
          </div>
          <button
            onClick={() => onSelectIncident('')}
            className="text-xs text-blue-400 hover:text-blue-300 font-semibold flex items-center gap-1"
          >
            View All in Explorer <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>

        {loading ? (
          <div className="text-center py-8 text-xs text-slate-400">Loading live incident records...</div>
        ) : (
          <div className="divide-y divide-datacenter-border/40">
            {incidents.slice(0, 6).map((inc) => (
              <div
                key={inc.id}
                className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-datacenter-900/40 px-2 rounded-lg transition-colors"
              >
                <div className="flex items-start gap-3">
                  <div className="pt-0.5">
                    <SeverityBadge severity={inc.severity} size="sm" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-blue-400">{inc.id}</span>
                      <span className="text-xs text-slate-400">•</span>
                      <span className="text-xs font-semibold text-slate-200">{inc.service}</span>
                      <span className="text-xs text-slate-400">•</span>
                      <span className="text-[11px] text-slate-400 font-mono">{inc.host}</span>
                    </div>
                    <h4 className="text-sm font-semibold text-slate-100 mt-0.5">{inc.title}</h4>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0 self-end sm:self-center">
                  <StatusBadge status={inc.status} />
                  <button
                    onClick={() => onLaunchInvestigation(inc.id)}
                    className="px-3 py-1 text-xs font-semibold rounded-lg bg-blue-600 hover:bg-blue-500 text-white shadow-sm transition-all flex items-center gap-1"
                  >
                    Investigate <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
