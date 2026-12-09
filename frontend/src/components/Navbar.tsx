import React from 'react';
import { ShieldAlert, Activity, LayoutDashboard, Cpu, Database, MessageSquare } from 'lucide-react';
import { SystemHealth } from '../types/api';

type AppView = 'overview' | 'incidents' | 'investigation' | 'datasets' | 'chat';

interface NavbarProps {
  currentView: AppView;
  onViewChange: (view: AppView) => void;
  health: SystemHealth | null;
  onOpenHealthModal: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentView,
  onViewChange,
  health,
  onOpenHealthModal,
}) => {
  return (
    <header className="sticky top-0 z-40 bg-datacenter-900/90 backdrop-blur-md border-b border-datacenter-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo & Title */}
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-blue-500/20 border border-blue-400/30">
              <ShieldAlert className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-base font-extrabold tracking-tight text-white">OpsGenie<span className="text-blue-400 font-light">-Lite</span></span>
                <span className="text-[10px] font-mono uppercase bg-blue-950/80 text-blue-400 border border-blue-800/80 px-1.5 py-0.2 rounded font-semibold">
                  v1.0
                </span>
              </div>
              <p className="text-[10px] text-slate-400 tracking-wide">Autonomous Data Center Incident Triage</p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="hidden md:flex items-center gap-1 bg-datacenter-card border border-datacenter-border p-1 rounded-xl">
            <button
              onClick={() => onViewChange('overview')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                currentView === 'overview'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <LayoutDashboard className="h-3.5 w-3.5" />
              Operations Overview
            </button>

            <button
              onClick={() => onViewChange('incidents')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                currentView === 'incidents'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <ShieldAlert className="h-3.5 w-3.5" />
              Incident Explorer
            </button>

            <button
              onClick={() => onViewChange('investigation')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                currentView === 'investigation'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              Investigation Workspace
            </button>

            <button
              onClick={() => onViewChange('datasets')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                currentView === 'datasets'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Database className="h-3.5 w-3.5" />
              Dataset Analyzer
            </button>

            <button
              onClick={() => onViewChange('chat')}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                currentView === 'chat'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Problem Chatbot
            </button>
          </nav>

          {/* System Status Indicators */}
          <div className="flex items-center gap-3">
            {health ? (
              <button
                onClick={onOpenHealthModal}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-datacenter-card border border-datacenter-border hover:border-slate-600 transition-all text-xs"
              >
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                </span>
                <span className="text-slate-300 font-medium hidden sm:inline">System Healthy</span>

                {/* Sub-badges */}
                <div className="hidden lg:flex items-center gap-1.5 pl-2 border-l border-datacenter-border">
                  <span className="text-[10px] text-slate-400 font-mono flex items-center gap-1">
                    <Database className="h-3 w-3 text-blue-400" />
                    {health.database.mode}
                  </span>
                  <span className="text-[10px] text-slate-400 font-mono flex items-center gap-1">
                    <Cpu className="h-3 w-3 text-indigo-400" />
                    {health.llm.fallback_active ? 'rules' : health.llm.configured_provider}
                  </span>
                </div>
              </button>
            ) : (
              <div className="flex items-center gap-2 text-xs text-amber-400 bg-amber-950/40 px-3 py-1.5 rounded-lg border border-amber-800">
                <span className="h-2 w-2 rounded-full bg-amber-400 animate-pulse"></span>
                <span>Connecting...</span>
              </div>
            )}
          </div>
        </div>

        {/* Mobile Navigation bar */}
        <div className="flex md:hidden items-center justify-around py-2 border-t border-datacenter-border">
          <button
            onClick={() => onViewChange('overview')}
            className={`text-xs font-semibold px-2 py-1 rounded ${
              currentView === 'overview' ? 'text-blue-400 font-bold' : 'text-slate-400'
            }`}
          >
            Overview
          </button>
          <button
            onClick={() => onViewChange('incidents')}
            className={`text-xs font-semibold px-2 py-1 rounded ${
              currentView === 'incidents' ? 'text-blue-400 font-bold' : 'text-slate-400'
            }`}
          >
            Incidents
          </button>
          <button
            onClick={() => onViewChange('investigation')}
            className={`text-xs font-semibold px-2 py-1 rounded ${
              currentView === 'investigation' ? 'text-blue-400 font-bold' : 'text-slate-400'
            }`}
          >
            Investigation
          </button>
          <button
            onClick={() => onViewChange('datasets')}
            className={`text-xs font-semibold px-2 py-1 rounded ${
              currentView === 'datasets' ? 'text-blue-400 font-bold' : 'text-slate-400'
            }`}
          >
            Datasets
          </button>
          <button
            onClick={() => onViewChange('chat')}
            className={`text-xs font-semibold px-2 py-1 rounded ${
              currentView === 'chat' ? 'text-blue-400 font-bold' : 'text-slate-400'
            }`}
          >
            Chatbot
          </button>
        </div>
      </div>
    </header>
  );
};
