import React, { useState } from 'react';
import { MessageSquare, X, Send, Bot, Maximize2, ArrowRight } from 'lucide-react';
import { api } from '../services/api';
import { ChatTurn } from '../types/api';

interface FloatingChatbotProps {
  selectedDatasetId: string | null;
  onExpandToFullChat: () => void;
  onLaunchInvestigation: (incidentId: string) => void;
}

export const FloatingChatbot: React.FC<FloatingChatbotProps> = ({
  selectedDatasetId,
  onExpandToFullChat,
  onLaunchInvestigation,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const quickSend = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setInput('');
    setMessages((prev) => [
      ...prev,
      {
        role: 'user',
        content: trimmed,
        timestamp: new Date().toISOString(),
        evidence_refs: [],
        problems_highlighted: [],
      },
    ]);
    try {
      setSending(true);
      const res = await api.sendChatMessage({
        message: trimmed,
        session_id: sessionId,
        dataset_id: selectedDatasetId,
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          timestamp: res.timestamp,
          intent: res.intent,
          evidence_refs: res.evidence_refs,
          problems_highlighted: res.problems_highlighted,
        },
      ]);
    } catch (e: any) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Error: ${e.message || 'Unable to reach chatbot API.'}`,
          timestamp: new Date().toISOString(),
          evidence_refs: [],
          problems_highlighted: [],
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-5 right-5 z-50 px-4 py-3 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-xs font-bold shadow-2xl shadow-blue-500/30 flex items-center gap-2 border border-blue-400/30 transition-transform hover:scale-105"
      >
        <MessageSquare className="h-4 w-4" />
        <span>Problem Chatbot</span>
      </button>
    );
  }

  return (
    <div className="fixed bottom-5 right-5 z-50 w-96 max-w-[calc(100vw-2rem)] h-[480px] bg-datacenter-card border border-datacenter-border rounded-2xl shadow-2xl flex flex-col overflow-hidden">
      <div className="px-4 py-3 bg-datacenter-900 border-b border-datacenter-border flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bot className="h-4 w-4 text-blue-400" />
          <span className="text-xs font-bold text-white">OpsGenie Problem-Finder</span>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            onClick={() => {
              setIsOpen(false);
              onExpandToFullChat();
            }}
            className="p-1 text-slate-400 hover:text-white"
            title="Open full Chatbot view"
          >
            <Maximize2 className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => setIsOpen(false)}
            className="p-1 text-slate-400 hover:text-white"
            title="Minimize"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3 text-xs">
        {messages.length === 0 && (
          <div className="space-y-2 pt-2">
            <p className="text-slate-400 text-[11px]">
              Quickly inspect problems across your active dataset:
            </p>
            {[
              'What are the top problems in this dataset?',
              'Which host and service have the most failures?',
              'Show me all metric anomalies.',
            ].map((q) => (
              <button
                key={q}
                onClick={() => quickSend(q)}
                className="w-full text-left px-3 py-2 rounded-lg bg-datacenter-900 hover:bg-slate-800 border border-datacenter-border text-blue-300 text-[11px]"
              >
                {q}
              </button>
            ))}
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            className={`p-2.5 rounded-xl whitespace-pre-wrap leading-relaxed ${
              m.role === 'user'
                ? 'bg-blue-600 text-white ml-8'
                : 'bg-datacenter-900 border border-datacenter-border text-slate-200 mr-4'
            }`}
          >
            {m.content}
            {m.problems_highlighted?.slice(0, 2).map((p) =>
              p.affected_incident_ids[0] ? (
                <button
                  key={p.problem_id}
                  onClick={() => onLaunchInvestigation(p.affected_incident_ids[0])}
                  className="mt-2 w-full px-2 py-1 rounded bg-blue-950/70 hover:bg-blue-900 border border-blue-700 text-blue-300 text-[11px] font-semibold flex items-center justify-between"
                >
                  <span className="truncate">Investigate {p.affected_incident_ids[0]}</span>
                  <ArrowRight className="h-3 w-3 shrink-0" />
                </button>
              ) : null
            )}
          </div>
        ))}
        {sending && <div className="text-[11px] text-slate-400">Analyzing...</div>}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          quickSend(input);
        }}
        className="p-2.5 border-t border-datacenter-border bg-datacenter-900/70 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about problems or incidents..."
          className="flex-1 bg-datacenter-900 border border-datacenter-border rounded-lg px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none focus:border-blue-500"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="p-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white"
        >
          <Send className="h-3.5 w-3.5" />
        </button>
      </form>
    </div>
  );
};
