"use client";

import { useState, useRef, useEffect } from "react";
import type { CopilotMessage } from "@/types";

const SUGGESTIONS = [
  "Why did my compliance score drop?",
  "Which anomalies need attention?",
  "Summary of last month's filings",
  "Vendors missing GSTIN details",
];

export default function CopilotPanel() {
  const [messages, setMessages] = useState<CopilotMessage[]>([]);
  const [input, setInput] = useState("");
  const [open, setOpen] = useState(true);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = () => {
    if (!input.trim()) return;
    const userMsg: CopilotMessage = { role: "user", content: input, timestamp: new Date().toISOString() };
    const aiMsg: CopilotMessage = { role: "assistant", content: "Let me analyze your compliance data...", timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg, aiMsg]);
    setInput("");
  };

  if (!open) return null;

  return (
    <aside className="copilot">
      <style>{`
        .copilot {
          width: 320px;
          height: 100vh;
          background: var(--bg-surface);
          border-left: 1px solid var(--border);
          display: flex;
          flex-direction: column;
          flex-shrink: 0;
        }
        .copilot-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--space-5) var(--space-5);
          border-bottom: 1px solid var(--border);
        }
        .copilot-header-left {
          display: flex;
          align-items: center;
          gap: var(--space-3);
        }
        .copilot-ai-icon {
          width: 28px;
          height: 28px;
          border-radius: var(--radius-md);
          background: rgba(139, 92, 246, 0.12);
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--accent-purple);
        }
        .copilot-title {
          font-size: var(--text-sm);
          font-weight: var(--weight-semibold);
          color: var(--text-primary);
        }
        .copilot-status {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 0.625rem;
          color: var(--accent-green);
        }
        .copilot-status-dot {
          width: 5px;
          height: 5px;
          border-radius: 50%;
          background: var(--accent-green);
        }
        .copilot-close {
          background: none;
          border: none;
          color: var(--text-tertiary);
          padding: 4px;
          border-radius: var(--radius-sm);
          transition: color var(--duration-fast) var(--ease-out);
        }
        .copilot-close:hover { color: var(--text-primary); }
        .copilot-messages {
          flex: 1;
          overflow-y: auto;
          padding: var(--space-4);
          display: flex;
          flex-direction: column;
          gap: var(--space-3);
        }
        .copilot-empty {
          flex: 1;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: var(--space-8);
          text-align: center;
        }
        .copilot-empty-icon {
          width: 40px;
          height: 40px;
          border-radius: var(--radius-lg);
          background: rgba(139, 92, 246, 0.08);
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--accent-purple);
          margin-bottom: var(--space-4);
        }
        .copilot-empty-title {
          font-size: var(--text-sm);
          font-weight: var(--weight-semibold);
          color: var(--text-primary);
          margin-bottom: var(--space-2);
        }
        .copilot-empty-text {
          font-size: var(--text-xs);
          color: var(--text-tertiary);
          line-height: 1.5;
          margin-bottom: var(--space-6);
        }
        .copilot-suggestion {
          padding: var(--space-2) var(--space-3);
          border-radius: var(--radius-md);
          border: 1px solid var(--border);
          background: var(--bg-elevated);
          color: var(--text-secondary);
          font-size: var(--text-xs);
          cursor: pointer;
          transition: all var(--duration-fast) var(--ease-out);
          width: 100%;
          text-align: left;
        }
        .copilot-suggestion:hover {
          border-color: var(--accent-blue);
          color: var(--text-primary);
        }
        .copilot-msg {
          display: flex;
          gap: var(--space-2);
          max-width: 90%;
        }
        .copilot-msg.user { align-self: flex-end; flex-direction: row-reverse; }
        .copilot-msg.assistant { align-self: flex-start; }
        .copilot-msg-avatar {
          width: 24px;
          height: 24px;
          border-radius: var(--radius-full);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          font-size: 0.625rem;
          font-weight: var(--weight-semibold);
        }
        .copilot-msg.user .copilot-msg-avatar { background: var(--accent-blue); color: white; }
        .copilot-msg.assistant .copilot-msg-avatar { background: rgba(139, 92, 246, 0.15); color: var(--accent-purple); }
        .copilot-msg-bubble {
          padding: var(--space-2) var(--space-3);
          border-radius: var(--radius-md);
          font-size: var(--text-xs);
          line-height: 1.5;
        }
        .copilot-msg.user .copilot-msg-bubble { background: var(--accent-blue); color: white; }
        .copilot-msg.assistant .copilot-msg-bubble { background: var(--bg-elevated); color: var(--text-secondary); border: 1px solid var(--border-subtle); }
        .copilot-input-area {
          padding: var(--space-4);
          border-top: 1px solid var(--border);
          display: flex;
          gap: var(--space-2);
        }
        .copilot-input {
          flex: 1;
          padding: var(--space-2) var(--space-3);
          border-radius: var(--radius-md);
          border: 1px solid var(--border);
          background: var(--bg-elevated);
          color: var(--text-primary);
          font-size: var(--text-xs);
          outline: none;
          transition: border-color var(--duration-fast) var(--ease-out);
        }
        .copilot-input:focus { border-color: var(--accent-blue); }
        .copilot-input::placeholder { color: var(--text-tertiary); }
        .copilot-send {
          width: 32px;
          height: 32px;
          border-radius: var(--radius-md);
          border: none;
          background: var(--accent-blue);
          color: white;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          transition: opacity var(--duration-fast) var(--ease-out);
        }
        .copilot-send:hover { opacity: 0.9; }
        .copilot-send:disabled { opacity: 0.4; }
      `}</style>

      <div className="copilot-header">
        <div className="copilot-header-left">
          <div className="copilot-ai-icon">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 2a4 4 0 0 1 4 4c0 2-2 4-4 4s-4-2-4-4a4 4 0 0 1 4-4z" />
              <path d="M20 22v-4a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v4" />
            </svg>
          </div>
          <div>
            <div className="copilot-title">AI Copilot</div>
            <div className="copilot-status">
              <span className="copilot-status-dot" />
              Active
            </div>
          </div>
        </div>
        <button className="copilot-close" onClick={() => setOpen(false)}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
          </svg>
        </button>
      </div>

      {messages.length === 0 ? (
        <div className="copilot-empty">
          <div className="copilot-empty-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
          </div>
          <div className="copilot-empty-title">How can I help?</div>
          <div className="copilot-empty-text">Ask me anything about your compliance data</div>
          {SUGGESTIONS.map((s) => (
            <button key={s} className="copilot-suggestion" onClick={() => { setMessages([{ role: "assistant", content: s, timestamp: new Date().toISOString() }]); }}>
              {s}
            </button>
          ))}
        </div>
      ) : (
        <div className="copilot-messages">
          {messages.map((msg, i) => (
            <div key={i} className={`copilot-msg ${msg.role}`}>
              <div className="copilot-msg-avatar">{msg.role === "user" ? "U" : "AI"}</div>
              <div className="copilot-msg-bubble">{msg.content}</div>
            </div>
          ))}
          <div ref={endRef} />
        </div>
      )}

      <div className="copilot-input-area">
        <input
          className="copilot-input"
          placeholder="Ask about compliance..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
        />
        <button className="copilot-send" disabled={!input.trim()} onClick={handleSend}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </div>
    </aside>
  );
}
