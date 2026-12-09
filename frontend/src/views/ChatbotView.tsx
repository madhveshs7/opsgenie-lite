import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Send,
  Bot,
  User,
  Sparkles,
  Trash2,
  ArrowRight,
  Database,
  AlertTriangle,
} from 'lucide-react';
import { api } from '../services/api';
import {
  ChatTurn,
  DatasetRecord,
  Incident,
} from '../types/api';
import { SeverityBadge } from '../components/SeverityBadge';

interface ChatbotViewProps {
  selectedDatasetId: string | null;
  initialPrompt?: string | null;
  onConsumeInitialPrompt?: () => void;
  onLaunchInvestigation: (incidentId: string) => void;
}

export const ChatbotView: React.FC<ChatbotViewProps> = ({
  selectedDatasetId,
  initialPrompt,
  onConsumeInitialPrompt,
  onLaunchInvestigation,
}) => {
  const [datasets, setDatasets] = useState<DatasetRecord[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [datasetId, setDatasetId] = useState<string>(selectedDatasetId || 'active');
  const [incidentId, setIncidentId] = useState<string>('');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatTurn[]>([]);
  const [prompts, setPrompts] = useState<string[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const [dsList, incRes, promptList] = await Promise.all([
          api.getDatasets(),
          api.getIncidents({ is_historical: false, page_size: 50 }),
          api.getChatPrompts({ dataset_id: selectedDatasetId || undefined }),
        ]);
        setDatasets(dsList);
        setIncidents(incRes.items);
        setPrompts(promptList);
        if (selectedDatasetId) setDatasetId(selectedDatasetId);
      } catch (e) {
        console.error('Failed to initialize chatbot context:', e);
      }
    };
    init();
  }, [selectedDatasetId]);

  const sendMessage = useCallback(async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    setErrorMsg(null);
    setInput('');
    const userTurn: ChatTurn = {
      role: 'user',
      content: trimmed,
      timestamp: new Date().toISOString(),
      evidence_refs: [],
      problems_highlighted: [],
    };
    setMessages((prev) => [...prev, userTurn]);

    try {
      setSending(true);
      const res = await api.sendChatMessage({
        message: trimmed,
        session_id: sessionId,
        dataset_id: datasetId === 'active' ? null : datasetId,
        incident_id: incidentId || null,
      });
      setSessionId(res.session_id);
      if (res.suggested_followups.length > 0) {
        setPrompts(res.suggested_followups);
      }
      const assistantTurn: ChatTurn = {
        role: 'assistant',
        content: res.reply,
        timestamp: res.timestamp,
        intent: res.intent,
        evidence_refs: res.evidence_refs,
        problems_highlighted: res.problems_highlighted,
      };
      setMessages((prev) => [...prev, assistantTurn]);
    } catch (e: any) {
      setErrorMsg(e.message || 'Chatbot request failed.');
    } finally {
      setSending(false);
    }
  }, [datasetId, incidentId, sending, sessionId]);

  useEffect(() => {
    if (initialPrompt) {
      sendMessage(initialPrompt);
      onConsumeInitialPrompt?.();
    }
  }, [initialPrompt, onConsumeInitialPrompt, sendMessage]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleClear = async () => {
    if (sessionId) {
      await api.clearChatSession(sessionId).catch(() => {});
    }
    setSessionId(null);
    setMessages([]);
  };

  return (
    <div className="space-y-4">
      {/* Header & Context Controls */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl p-5 shadow-lg flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-extrabold text-white flex items-center gap-2">
            <Bot className="h-5 w-5 text-blue-400" />
            AI Problem-Finder & Dataset Chatbot
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Ask natural-language questions to immediately surface problems, hotspots, anomalies, root causes, and remediations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="flex items-center gap-1.5 bg-datacenter-900 border border-datacenter-border rounded-lg px-2.5 py-1.5">
            <Database className="h-3.5 w-3.5 text-blue-400" />
            <select
              value={datasetId}
              onChange={(e) => setDatasetId(e.target.value)}
              className="bg-transparent text-slate-200 focus:outline-none"
            >
              <option value="active" className="bg-slate-900">Active Operational Pool</option>
              {datasets.map((d) => (
                <option key={d.dataset_id} value={d.dataset_id} className="bg-slate-900">
                  {d.name} ({d.incident_count})
                </option>
              ))}
            </select>
          </div>

          <select
            value={incidentId}
            onChange={(e) => setIncidentId(e.target.value)}
            className="bg-datacenter-900 border border-datacenter-border rounded-lg px-3 py-1.5 text-slate-200 focus:outline-none"
          >
            <option value="">All Incidents (Dataset Scope)</option>
            {incidents.map((i) => (
              <option key={i.id} value={i.id}>
                Focus: {i.id} ({i.service})
              </option>
            ))}
          </select>

          <button
            onClick={handleClear}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 flex items-center gap-1"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear
          </button>
        </div>
      </div>

      {/* Starter / Follow-up Prompt Chips */}
      <div className="flex flex-wrap gap-2">
        {prompts.map((p, idx) => (
          <button
            key={idx}
            onClick={() => sendMessage(p)}
            disabled={sending}
            className="text-xs px-3 py-1.5 rounded-full bg-blue-950/50 hover:bg-blue-900/60 border border-blue-800/80 text-blue-300 transition-colors flex items-center gap-1.5"
          >
            <Sparkles className="h-3 w-3 text-blue-400" />
            {p}
          </button>
        ))}
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Chat Conversation Window */}
      <div className="bg-datacenter-card border border-datacenter-border rounded-xl shadow-lg flex flex-col h-[520px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto">
              <Bot className="h-12 w-12 text-blue-400 mb-3 opacity-80" />
              <h3 className="text-base font-bold text-white">Ready to Analyze Your Dataset & Incidents</h3>
              <p className="text-xs text-slate-400 mt-1">
                Click any suggested prompt above or type a question like "What are the top problems in this dataset?" or "How do I fix inc-cpu-101?".
              </p>
            </div>
          )}

          {messages.map((turn, idx) => (
            <div
              key={idx}
              className={`flex gap-3 ${turn.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {turn.role === 'assistant' && (
                <div className="h-8 w-8 rounded-lg bg-blue-600/20 border border-blue-700 flex items-center justify-center shrink-0 mt-0.5">
                  <Bot className="h-4 w-4 text-blue-400" />
                </div>
              )}

              <div
                className={`max-w-3xl rounded-xl p-4 text-xs space-y-3 ${
                  turn.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-datacenter-900/90 border border-datacenter-border text-slate-200'
                }`}
              >
                <div className="whitespace-pre-wrap leading-relaxed font-sans">{turn.content}</div>

                {/* Inline Highlighted Problems */}
                {turn.problems_highlighted && turn.problems_highlighted.length > 0 && (
                  <div className="space-y-2 pt-2 border-t border-datacenter-border/60">
                    <span className="text-[10px] uppercase tracking-wider font-bold text-slate-400 block">
                      Highlighted Problems
                    </span>
                    {turn.problems_highlighted.map((p) => (
                      <div
                        key={p.problem_id}
                        className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                      >
                        <div className="flex items-center gap-2">
                          <SeverityBadge severity={p.severity} size="sm" />
                          <span className="font-semibold text-slate-100">{p.title}</span>
                          <span className="font-mono text-[11px] text-amber-400">Impact {p.impact_score}</span>
                        </div>
                        {p.affected_incident_ids[0] && (
                          <button
                            onClick={() => onLaunchInvestigation(p.affected_incident_ids[0])}
                            className="shrink-0 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold flex items-center gap-1"
                          >
                            Investigate {p.affected_incident_ids[0]}
                            <ArrowRight className="h-3 w-3" />
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Inline Evidence References */}
                {turn.evidence_refs && turn.evidence_refs.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-2 border-t border-datacenter-border/60">
                    {turn.evidence_refs.map((ref, rIdx) => (
                      <button
                        key={rIdx}
                        onClick={() => {
                          if (ref.ref_type === 'incident') onLaunchInvestigation(ref.id);
                        }}
                        className={`text-[11px] font-mono px-2 py-0.5 rounded border ${
                          ref.ref_type === 'incident'
                            ? 'bg-blue-950/60 border-blue-700 text-blue-300 hover:bg-blue-900/60 cursor-pointer'
                            : 'bg-slate-900 border-slate-800 text-slate-400 cursor-default'
                        }`}
                        title={ref.detail}
                      >
                        [{ref.ref_type}] {ref.id}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {turn.role === 'user' && (
                <div className="h-8 w-8 rounded-lg bg-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                  <User className="h-4 w-4 text-slate-200" />
                </div>
              )}
            </div>
          ))}

          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Bot className="h-4 w-4 text-blue-400 animate-pulse" />
              <span>Analyzing dataset & triage evidence...</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="p-3 border-t border-datacenter-border bg-datacenter-900/60 flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about dataset problems, failing hosts, metric anomalies, or how to fix an incident..."
            className="flex-1 bg-datacenter-900 border border-datacenter-border rounded-lg px-3.5 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-bold flex items-center gap-1.5"
          >
            <Send className="h-3.5 w-3.5" />
            Send
          </button>
        </form>
      </div>
    </div>
  );
};
