"use client";

interface ComplianceScoreProps {
  score: number;
  size?: number;
}

export default function ComplianceScore({ score, size = 160 }: ComplianceScoreProps) {
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;

  const color = clamped >= 75 ? "#22c55e" : clamped >= 50 ? "#f59e0b" : "#ef4444";
  const label = clamped >= 75 ? "Good" : clamped >= 50 ? "Fair" : "At Risk";

  return (
    <div className="compliance-score-wrap">
      <style>{`
        .compliance-score-wrap {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: var(--space-3);
        }
        .compliance-score-ring {
          position: relative;
          width: ${size}px;
          height: ${size}px;
        }
        .compliance-score-ring svg {
          transform: rotate(-90deg);
        }
        .compliance-score-value {
          position: absolute;
          inset: 0;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
        }
        .compliance-score-number {
          font-size: ${size > 140 ? "2.5rem" : "2rem"};
          font-weight: var(--weight-bold);
          letter-spacing: -0.03em;
          line-height: 1;
          color: var(--text-primary);
        }
        .compliance-score-label {
          font-size: 0.625rem;
          font-weight: var(--weight-medium);
          color: var(--text-tertiary);
          text-transform: uppercase;
          letter-spacing: 0.08em;
          margin-top: 2px;
        }
        .compliance-score-text {
          font-size: var(--text-xs);
          font-weight: var(--weight-medium);
          color: ${color};
        }
      `}</style>
      <div className="compliance-score-ring">
        <svg width={size} height={size}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--bg-elevated)"
            strokeWidth="8"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{
              transition: "stroke-dashoffset 0.5s cubic-bezier(0.16, 1, 0.3, 1), stroke 0.3s ease",
            }}
          />
        </svg>
        <div className="compliance-score-value">
          <span className="compliance-score-number">{clamped}</span>
          <span className="compliance-score-label">Score</span>
        </div>
      </div>
      <span className="compliance-score-text">
        {label} &mdash; {clamped >= 75 ? "On Track" : clamped >= 50 ? "Needs Review" : "Action Required"}
      </span>
    </div>
  );
}
