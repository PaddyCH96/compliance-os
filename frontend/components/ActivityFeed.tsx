"use client";

import React from "react";
import type { Activity } from "@/types";

interface ActivityFeedProps {
  activities: Activity[];
}

const ACTIVITY_ICONS: Record<string, React.JSX.Element> = {
  upload: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  ),
  anomaly: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
      <line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  ),
  reconcile: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="17 1 21 5 17 9" /><path d="M3 11V9a4 4 0 0 1 4-4h14" /><polyline points="7 23 3 19 7 15" /><path d="M21 13v2a4 4 0 0 1-4 4H3" />
    </svg>
  ),
  score: (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
    </svg>
  ),
};

export default function ActivityFeed({ activities }: ActivityFeedProps) {
  return (
    <div className="activity-feed-wrap">
      <style>{`
        .activity-feed-wrap {
          background: var(--bg-surface);
          border: 1px solid var(--border);
          border-radius: var(--radius-xl);
          box-shadow: var(--shadow-md);
        }
        .activity-header {
          padding: var(--space-5) var(--space-6);
          border-bottom: 1px solid var(--border);
        }
        .activity-title {
          font-size: var(--text-sm);
          font-weight: var(--weight-semibold);
          color: var(--text-primary);
        }
        .activity-list {
          padding: var(--space-3);
          display: flex;
          flex-direction: column;
          gap: var(--space-1);
          max-height: 320px;
          overflow-y: auto;
        }
        .activity-item {
          display: flex;
          gap: var(--space-3);
          padding: var(--space-3) var(--space-3);
          border-radius: var(--radius-md);
          transition: background var(--duration-fast) var(--ease-out);
        }
        .activity-item:hover { background: var(--bg-elevated); }
        .activity-icon-wrap {
          width: 28px;
          height: 28px;
          border-radius: var(--radius-md);
          background: var(--bg-elevated);
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--text-secondary);
          flex-shrink: 0;
        }
        .activity-content { flex: 1; min-width: 0; }
        .activity-desc {
          font-size: var(--text-xs);
          color: var(--text-secondary);
          line-height: 1.4;
        }
        .activity-time {
          font-size: 0.625rem;
          color: var(--text-tertiary);
          margin-top: 2px;
        }
        .activity-empty {
          padding: var(--space-10);
          text-align: center;
          color: var(--text-tertiary);
        }
        .activity-empty-icon { opacity: 0.3; margin-bottom: var(--space-2); }
        .activity-empty-text { font-size: var(--text-xs); }
      `}</style>

      <div className="activity-header">
        <span className="activity-title">Activity</span>
      </div>

      {activities.length === 0 ? (
        <div className="activity-empty">
          <div className="activity-empty-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
            </svg>
          </div>
          <div className="activity-empty-text">No recent activity</div>
        </div>
      ) : (
        <div className="activity-list">
          {activities.map((a, i) => (
            <div key={a.id || i} className="activity-item">
              <div className="activity-icon-wrap">
                {ACTIVITY_ICONS[a.type] || ACTIVITY_ICONS.upload}
              </div>
              <div className="activity-content">
                <div className="activity-desc">{a.description}</div>
                <div className="activity-time">
                  {new Date(a.timestamp).toLocaleDateString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
