import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import { OverviewView } from './views/OverviewView';
import { IncidentsView } from './views/IncidentsView';
import { InvestigationView } from './views/InvestigationView';
import { DatasetsView } from './views/DatasetsView';
import { ChatbotView } from './views/ChatbotView';
import { SystemHealthModal } from './components/SystemHealthModal';
import { FloatingChatbot } from './components/FloatingChatbot';
import { SystemHealth } from './types/api';
import { api } from './services/api';

type AppView = 'overview' | 'incidents' | 'investigation' | 'datasets' | 'chat';

export function App() {
  const [currentView, setCurrentView] = useState<AppView>('overview');
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>('inc-cpu-101');
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>('ds-default-synthetic');
  const [chatPromptSeed, setChatPromptSeed] = useState<string | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [isHealthModalOpen, setIsHealthModalOpen] = useState(false);

  // Poll system health
  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const h = await api.getHealth();
        setHealth(h);
      } catch (e) {
        console.error('Failed to fetch backend health:', e);
      }
    };
    fetchHealth();
    const interval = setInterval(fetchHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleLaunchInvestigation = async (incidentId: string, options?: any) => {
    setSelectedIncidentId(incidentId);
    if (options) {
      await api.startInvestigation(incidentId, options).catch((e) => {
        console.error('Failed to auto-launch investigation with options:', e);
      });
    }
    setCurrentView('investigation');
  };

  const handleSelectIncidentFromOverview = (incidentId: string) => {
    if (incidentId) {
      setSelectedIncidentId(incidentId);
    }
    setCurrentView('incidents');
  };

  const handleAskChatbot = (prompt: string, datasetId?: string) => {
    if (datasetId) {
      setSelectedDatasetId(datasetId);
    }
    setChatPromptSeed(prompt);
    setCurrentView('chat');
  };

  return (
    <div className="min-h-screen bg-[#080D1A] text-slate-100 flex flex-col font-sans selection:bg-blue-600 selection:text-white">
      {/* Top Navbar */}
      <Navbar
        currentView={currentView}
        onViewChange={setCurrentView}
        health={health}
        onOpenHealthModal={() => setIsHealthModalOpen(true)}
      />

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {currentView === 'overview' && (
          <OverviewView
            onSelectIncident={handleSelectIncidentFromOverview}
            onLaunchInvestigation={handleLaunchInvestigation}
          />
        )}

        {currentView === 'incidents' && (
          <IncidentsView
            selectedIncidentId={selectedIncidentId}
            onLaunchInvestigation={handleLaunchInvestigation}
          />
        )}

        {currentView === 'investigation' && (
          <InvestigationView initialIncidentId={selectedIncidentId} />
        )}

        {currentView === 'datasets' && (
          <DatasetsView
            selectedDatasetId={selectedDatasetId}
            onSelectDataset={setSelectedDatasetId}
            onAskChatbot={handleAskChatbot}
            onLaunchInvestigation={handleLaunchInvestigation}
          />
        )}

        {currentView === 'chat' && (
          <ChatbotView
            selectedDatasetId={selectedDatasetId}
            initialPrompt={chatPromptSeed}
            onConsumeInitialPrompt={() => setChatPromptSeed(null)}
            onLaunchInvestigation={handleLaunchInvestigation}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="bg-datacenter-900 border-t border-datacenter-border py-4 px-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>OpsGenie-Lite • Autonomous Data Center Incident Triage & Dataset Analytics</span>
          <span className="font-mono text-[11px]">
            Mode: {health?.database.mode || 'in_memory'} • Inference: {health?.llm.configured_provider || 'rules'}
          </span>
        </div>
      </footer>

      {/* Global Floating Problem-Finder Chatbot */}
      {currentView !== 'chat' && (
        <FloatingChatbot
          selectedDatasetId={selectedDatasetId}
          onExpandToFullChat={() => setCurrentView('chat')}
          onLaunchInvestigation={handleLaunchInvestigation}
        />
      )}

      {/* System Health Modal */}
      <SystemHealthModal
        health={health}
        isOpen={isHealthModalOpen}
        onClose={() => setIsHealthModalOpen(false)}
      />
    </div>
  );
}

export default App;
