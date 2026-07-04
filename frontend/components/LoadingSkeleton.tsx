"use client";

interface SkeletonProps {
  variant?: "card" | "metric" | "table-row" | "circle";
  count?: number;
}

export default function LoadingSkeleton({ variant = "card", count = 1 }: SkeletonProps) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      <style>{`
        @keyframes skeletonShimmer {
          0% { background-position: -200% 0; }
          100% { background-position: 200% 0; }
        }
        .sk { background: linear-gradient(90deg, var(--bg-surface) 25%, var(--bg-elevated) 50%, var(--bg-surface) 75%); background-size: 200% 100%; animation: skeletonShimmer 1.5s ease-in-out infinite; border-radius: var(--radius-md); }
        .sk-card { height: 120px; border-radius: var(--radius-xl); }
        .sk-metric { height: 100px; border-radius: var(--radius-xl); }
        .sk-table-row { height: 40px; }
        .sk-circle { width: 120px; height: 120px; border-radius: 50%; margin: 0 auto; }
      `}</style>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className={`sk sk-${variant}`} />
      ))}
    </div>
  );
}
