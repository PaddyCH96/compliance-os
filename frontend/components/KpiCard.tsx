"use client";

import React from "react";

interface KpiCardProps {
  title: string;
  value: string;
  subtitle?: string;
  trend?: { value: number; positive: boolean };
  icon?: React.JSX.Element;
  color?: string;
}

export default function KpiCard({ title, value, subtitle, trend, color }: KpiCardProps) {
  return (
    <div className="kpi-card">
      <style>{`
        .kpi-card {
          background: var(--bg-surface);
          border: 1px solid var(--border);
          border-radius: var(--radius-xl);
          padding: var(--space-5) var(--space-6);
          box-shadow: var(--shadow-md);
          transition: transform var(--duration-normal) var(--ease-out),
                      box-shadow var(--duration-normal) var(--ease-out);
          animation: fadeInUp var(--duration-slow) var(--ease-out) both;
        }
        .kpi-card:hover {
          transform: translateY(-2px);
          box-shadow: var(--shadow-lg);
        }
        .kpi-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: var(--space-4);
        }
        .kpi-title {
          font-size: var(--text-xs);
          font-weight: var(--weight-medium);
          color: var(--text-tertiary);
          text-transform: uppercase;
          letter-spacing: 0.06em;
        }
        .kpi-icon-wrap {
          width: 32px;
          height: 32px;
          border-radius: var(--radius-md);
          display: flex;
          align-items: center;
          justify-content: center;
          background: ${color ? `rgba(${hexToRgb(color)}, 0.1)` : "var(--bg-elevated)"};
          color: ${color || "var(--text-secondary)"};
        }
        .kpi-value {
          font-size: var(--text-3xl);
          font-weight: var(--weight-bold);
          letter-spacing: -0.03em;
          line-height: 1.1;
          color: ${color || "var(--text-primary)"};
          margin-bottom: var(--space-1);
        }
        .kpi-footer {
          display: flex;
          align-items: center;
          gap: var(--space-3);
        }
        .kpi-trend {
          display: inline-flex;
          align-items: center;
          gap: 2px;
          font-size: var(--text-xs);
          font-weight: var(--weight-semibold);
          padding: 2px 6px;
          border-radius: var(--radius-full);
        }
        .kpi-trend.up { color: var(--accent-green); background: var(--severity-low-bg); }
        .kpi-trend.down { color: var(--accent-red); background: var(--severity-high-bg); }
        .kpi-subtitle {
          font-size: var(--text-xs);
          color: var(--text-tertiary);
        }
      `}</style>
      <div className="kpi-header">
        <span className="kpi-title">{title}</span>
        <div className="kpi-icon-wrap">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
          </svg>
        </div>
      </div>
      <div className="kpi-value">{value}</div>
      <div className="kpi-footer">
        {trend && (
          <span className={`kpi-trend ${trend.positive ? "up" : "down"}`}>
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              {trend.positive ? <polyline points="18 15 12 9 6 15" /> : <polyline points="6 9 12 15 18 9" />}
            </svg>
            {Math.abs(trend.value)}%
          </span>
        )}
        {subtitle && <span className="kpi-subtitle">{subtitle}</span>}
      </div>
    </div>
  );
}

function hexToRgb(hex: string): string {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
  if (result) {
    return `${parseInt(result[1], 16)}, ${parseInt(result[2], 16)}, ${parseInt(result[3], 16)}`;
  }
  return "75, 139, 255";
}
