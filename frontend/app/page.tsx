"use client";

import { useState, useEffect } from "react";
import "./globals.css";
import Sidebar from "@/components/Sidebar";
import KpiCard from "@/components/KpiCard";
import ComplianceScore from "@/components/ComplianceScore";
import UploadArea from "@/components/UploadArea";
import TransactionTable from "@/components/TransactionTable";
import AnomalyCard from "@/components/AnomalyCard";
import ActivityFeed from "@/components/ActivityFeed";
import CopilotPanel from "@/components/CopilotPanel";
import LoadingSkeleton from "@/components/LoadingSkeleton";
import type { Summary, Transaction, Anomaly, Activity } from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

interface DashboardData {
  summary: Summary | null;
  transactions: Transaction[];
  anomalies: Anomaly[];
}

async function fetchDashboardData(month: string, signal?: AbortSignal): Promise<DashboardData> {
  const [summaryRes, txRes, anomRes] = await Promise.all([
    fetch(`${API_BASE}/transactions/summary?month=${month}`, { signal }),
    fetch(`${API_BASE}/transactions/`, { signal }),
    fetch(`${API_BASE}/anomalies/`, { signal }),
  ]);
  const summary = summaryRes.ok ? await summaryRes.json() : null;
  const allTx: Transaction[] = txRes.ok ? await txRes.json() : [];
  const anomalies = anomRes.ok ? await anomRes.json() : [];
  return { summary, transactions: allTx.filter((tx) => tx.date?.startsWith(month)), anomalies };
}

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [activities] = useState<Activity[]>([
    { id: "1", type: "upload", description: "Invoice INV-001 processed successfully", timestamp: "2026-07-04T10:30:00Z" },
    { id: "2", type: "anomaly", description: "GST mismatch detected in invoice #1024", timestamp: "2026-07-04T09:15:00Z" },
    { id: "3", type: "reconcile", description: "Bank statement March 2026 reconciled", timestamp: "2026-07-04T08:00:00Z" },
    { id: "4", type: "score", description: "Compliance score updated to 82/100", timestamp: "2026-07-03T23:00:00Z" },
  ]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [selectedMonth] = useState("2023-10");

  useEffect(() => {
    const controller = new AbortController();
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    fetchDashboardData(selectedMonth, controller.signal)
      .then((data) => {
        setSummary(data.summary);
        setTransactions(data.transactions);
        setAnomalies(data.anomalies);
      })
      .catch(() => console.error("Failed to fetch dashboard data"))
      .finally(() => setLoading(false));
    return () => controller.abort();
  }, [selectedMonth]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);
    try {
      await fetch(`${API_BASE}/upload/`, { method: "POST", body: formData });
      const data = await fetchDashboardData(selectedMonth);
      setSummary(data.summary);
      setTransactions(data.transactions);
      setAnomalies(data.anomalies);
    } catch {
      console.error("Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="app-layout">
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />

      <main className="main-workspace">
        <style>{`
          .main-workspace {
            flex: 1;
            overflow-y: auto;
            padding: var(--space-8);
            min-width: 0;
          }
          .workspace-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: var(--space-8);
          }
          .workspace-greeting h1 {
            font-size: var(--text-2xl);
            font-weight: var(--weight-bold);
            letter-spacing: -0.03em;
            color: var(--text-primary);
            margin: 0;
          }
          .workspace-greeting p {
            font-size: var(--text-sm);
            color: var(--text-tertiary);
            margin-top: var(--space-1);
          }
          .workspace-actions {
            display: flex;
            align-items: center;
            gap: var(--space-3);
          }
          .workspace-export-btn {
            display: inline-flex;
            align-items: center;
            gap: var(--space-2);
            padding: var(--space-2) var(--space-4);
            border-radius: var(--radius-md);
            border: 1px solid var(--border);
            background: var(--bg-elevated);
            color: var(--text-secondary);
            font-size: var(--text-xs);
            font-weight: var(--weight-medium);
            transition: all var(--duration-fast) var(--ease-out);
          }
          .workspace-export-btn:hover {
            border-color: var(--border-hover);
            color: var(--text-primary);
          }
          .kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: var(--space-4);
            margin-bottom: var(--space-6);
          }
          @media (max-width: 1200px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
          @media (max-width: 640px) { .kpi-grid { grid-template-columns: 1fr; } }
          .content-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: var(--space-6);
            margin-bottom: var(--space-6);
          }
          @media (max-width: 1024px) { .content-grid { grid-template-columns: 1fr; } }
          .full-width { margin-bottom: var(--space-6); }
          .anomaly-list {
            display: flex;
            flex-direction: column;
            gap: var(--space-3);
          }
          .section-title {
            font-size: var(--text-sm);
            font-weight: var(--weight-semibold);
            color: var(--text-primary);
            margin-bottom: var(--space-4);
          }
        `}</style>

        <div className="workspace-header">
          <div className="workspace-greeting">
            <h1>Compliance Overview</h1>
            <p>Monitor your GST compliance health at a glance</p>
          </div>
          <div className="workspace-actions">
            <button className="workspace-export-btn" onClick={() => window.open(`${API_BASE}/transactions/export?month=${selectedMonth}&format=json`, "_blank")}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Export
            </button>
          </div>
        </div>

        {loading ? (
          <>
            <div className="kpi-grid">
              <LoadingSkeleton variant="metric" count={4} />
            </div>
            <div className="full-width"><LoadingSkeleton variant="card" /></div>
          </>
        ) : (
          <>
            <div className="kpi-grid">
              <KpiCard
                title="Total Sales"
                value={`₹${(summary?.total_sales || 0).toLocaleString("en-IN")}`}
                trend={{ value: 12, positive: true }}
                color="#22c55e"
              />
              <KpiCard
                title="ITC Claimed"
                value={`₹${(summary?.total_input_tax_credit || 0).toLocaleString("en-IN")}`}
                trend={{ value: 8, positive: true }}
                color="#4b8bff"
              />
              <KpiCard
                title="Net Payable"
                value={`₹${(summary?.net_payable_gst || 0).toLocaleString("en-IN")}`}
                trend={{ value: 3, positive: false }}
                color="#f59e0b"
              />
              <KpiCard
                title="Transactions"
                value={String(summary?.transaction_count || 0)}
                subtitle="This month"
                color="#8b5cf6"
              />
            </div>

            <div className="content-grid">
              <UploadArea onUpload={handleUpload} uploading={uploading} />

              <div className="card-floating" style={{ padding: "var(--space-6)", display: "flex", flexDirection: "column", alignItems: "center" }}>
                <div className="section-title" style={{ alignSelf: "flex-start" }}>Compliance Score</div>
                <div style={{ flex: 1, display: "flex", alignItems: "center" }}>
                  <ComplianceScore score={summary?.compliance_score ?? 0} />
                </div>
              </div>
            </div>

            <div className="full-width">
              <TransactionTable transactions={transactions} />
            </div>

            <div className="content-grid">
              <div className="card-floating" style={{ padding: "var(--space-6)" }}>
                <div className="section-title">Active Anomalies</div>
                {anomalies.length === 0 ? (
                  <div style={{ textAlign: "center", padding: "var(--space-8)", color: "var(--text-tertiary)", fontSize: "var(--text-sm)" }}>
                    No anomalies detected
                  </div>
                ) : (
                  <div className="anomaly-list">
                    {anomalies.slice(0, 4).map((a) => (
                      <AnomalyCard key={a.id} anomaly={a} />
                    ))}
                  </div>
                )}
              </div>
              <ActivityFeed activities={activities} />
            </div>
          </>
        )}
      </main>

      <CopilotPanel />
    </div>
  );
}
