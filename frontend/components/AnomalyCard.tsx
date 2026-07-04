"use client";

import type { Anomaly } from "@/types";

interface AnomalyCardProps {
  anomaly: Anomaly;
}

const SEVERITY_CONFIG: Record<string, { bg: string; color: string; label: string }> = {
  low: { bg: "var(--severity-low-bg)", color: "var(--severity-low-text)", label: "Low" },
  medium: { bg: "var(--severity-medium-bg)", color: "var(--severity-medium-text)", label: "Medium" },
  high: { bg: "var(--severity-high-bg)", color: "var(--severity-high-text)", label: "High" },
  critical: { bg: "var(--severity-critical-bg)", color: "var(--severity-critical-text)", label: "Critical" },
};

export default function AnomalyCard({ anomaly }: AnomalyCardProps) {
  const severity = SEVERITY_CONFIG[anomaly.severity] || SEVERITY_CONFIG.medium;

  return (
    <div className={`anomaly-card ${anomaly.resolved ? "resolved" : ""}`}>
      <style>{`
        .anomaly-card {
          display: flex;
          gap: var(--space-4);
          padding: var(--space-4) var(--space-5);
          border-radius: var(--radius-lg);
          background: var(--bg-surface);
          border: 1px solid var(--border);
          transition: all var(--duration-normal) var(--ease-out);
          animation: fadeInUp var(--duration-slow) var(--ease-out) both;
          position: relative;
          overflow: hidden;
        }
        .anomaly-card::before {
          content: '';
          position: absolute;
          left: 0;
          top: 0;
          bottom: 0;
          width: 3px;
          background: ${severity.color};
          border-radius: 0 2px 2px 0;
        }
        .anomaly-card:hover {
          transform: translateY(-1px);
          box-shadow: var(--shadow-md);
          border-color: var(--border-hover);
        }
        .anomaly-card.resolved { opacity: 0.5; }
        .anomaly-card.resolved:hover { opacity: 0.7; }
        .anomaly-severity {
          flex-shrink: 0;
          width: 28px;
          height: 28px;
          border-radius: var(--radius-md);
          display: flex;
          align-items: center;
          justify-content: center;
          background: ${severity.bg};
          color: ${severity.color};
        }
        .anomaly-content { flex: 1; min-width: 0; }
        .anomaly-header {
          display: flex;
          align-items: center;
          gap: var(--space-2);
          margin-bottom: var(--space-1);
        }
        .anomaly-badge {
          font-size: 0.625rem;
          font-weight: var(--weight-semibold);
          padding: 1px 6px;
          border-radius: var(--radius-full);
          background: ${severity.bg};
          color: ${severity.color};
        }
        .anomaly-desc {
          font-size: var(--text-sm);
          color: var(--text-secondary);
          line-height: 1.5;
        }
        .anomaly-card.resolved .anomaly-desc {
          text-decoration: line-through;
          color: var(--text-tertiary);
        }
        .anomaly-time {
          font-size: 0.625rem;
          color: var(--text-tertiary);
          margin-top: var(--space-2);
        }
      `}</style>

      <div className="anomaly-severity">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
          <line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
        </svg>
      </div>

      <div className="anomaly-content">
        <div className="anomaly-header">
          <span className="anomaly-badge">{severity.label}</span>
          {anomaly.resolved && <span style={{ fontSize: "0.625rem", color: "var(--accent-green)" }}>Resolved</span>}
        </div>
        <div className="anomaly-desc">{anomaly.description}</div>
        <div className="anomaly-time">
          {new Date(anomaly.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
        </div>
      </div>
    </div>
  );
}
