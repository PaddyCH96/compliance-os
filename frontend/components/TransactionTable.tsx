"use client";

import type { Transaction } from "@/types";

interface TransactionTableProps {
  transactions: Transaction[];
}

export default function TransactionTable({ transactions }: TransactionTableProps) {
  return (
    <div className="tx-table-wrap">
      <style>{`
        .tx-table-wrap {
          background: var(--bg-surface);
          border: 1px solid var(--border);
          border-radius: var(--radius-xl);
          box-shadow: var(--shadow-md);
          overflow: hidden;
        }
        .tx-table-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: var(--space-5) var(--space-6);
          border-bottom: 1px solid var(--border);
        }
        .tx-table-title {
          font-size: var(--text-sm);
          font-weight: var(--weight-semibold);
          color: var(--text-primary);
        }
        .tx-table-count {
          font-size: var(--text-xs);
          color: var(--text-tertiary);
          background: var(--bg-elevated);
          padding: 2px 8px;
          border-radius: var(--radius-full);
        }
        .tx-table {
          width: 100%;
          border-collapse: collapse;
        }
        .tx-table th {
          font-size: var(--text-xs);
          font-weight: var(--weight-medium);
          color: var(--text-tertiary);
          text-transform: uppercase;
          letter-spacing: 0.05em;
          padding: var(--space-3) var(--space-6);
          text-align: left;
          border-bottom: 1px solid var(--border);
        }
        .tx-table td {
          font-size: var(--text-sm);
          padding: var(--space-3) var(--space-6);
          border-bottom: 1px solid var(--border-subtle);
          color: var(--text-secondary);
          transition: background var(--duration-fast) var(--ease-out);
        }
        .tx-table tr:last-child td { border-bottom: none; }
        .tx-table tbody tr {
          transition: background var(--duration-fast) var(--ease-out);
          cursor: pointer;
        }
        .tx-table tbody tr:hover { background: var(--bg-elevated); }
        .tx-badge {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          padding: 2px 8px;
          border-radius: var(--radius-full);
          font-size: 0.625rem;
          font-weight: var(--weight-semibold);
        }
        .tx-badge.sale { background: var(--severity-low-bg); color: var(--severity-low-text); }
        .tx-badge.expense { background: var(--severity-high-bg); color: var(--severity-high-text); }
        .tx-vendor { font-weight: var(--weight-medium); color: var(--text-primary); }
        .tx-mono { font-family: var(--font-mono); font-size: 0.625rem; }
        .tx-empty {
          text-align: center;
          padding: var(--space-12) var(--space-6);
          color: var(--text-tertiary);
        }
        .tx-empty-icon { margin-bottom: var(--space-3); opacity: 0.4; }
        .tx-empty-text { font-size: var(--text-sm); }
      `}</style>

      <div className="tx-table-header">
        <span className="tx-table-title">Transaction Ledger</span>
        {transactions.length > 0 && (
          <span className="tx-table-count">{transactions.length} entries</span>
        )}
      </div>

      <div style={{ overflowX: "auto" }}>
        <table className="tx-table">
          <thead>
            <tr>
              <th>Type</th>
              <th>Date</th>
              <th>Vendor</th>
              <th>GSTIN</th>
              <th>Amount</th>
              <th>Tax</th>
            </tr>
          </thead>
          <tbody>
            {transactions.length === 0 ? (
              <tr>
                <td colSpan={6}>
                  <div className="tx-empty">
                    <div className="tx-empty-icon">
                      <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="2" y="3" width="20" height="14" rx="2" ry="2" /><line x1="8" y1="21" x2="16" y2="21" /><line x1="12" y1="17" x2="12" y2="21" />
                      </svg>
                    </div>
                    <div className="tx-empty-text">No transactions this month</div>
                  </div>
                </td>
              </tr>
            ) : (
              transactions.map((tx, i) => (
                <tr key={tx.id || i}>
                  <td>
                    <span className={`tx-badge ${tx.transaction_type === "SALE" ? "sale" : "expense"}`}>
                      {tx.transaction_type}
                    </span>
                  </td>
                  <td>{tx.date ? new Date(tx.date).toLocaleDateString("en-IN") : "—"}</td>
                  <td className="tx-vendor">{tx.vendor_name || "—"}</td>
                  <td><span className="tx-mono">{tx.gstin || "B2C"}</span></td>
                  <td>₹{tx.total_amount?.toLocaleString("en-IN")}</td>
                  <td>₹{tx.gst_amount?.toLocaleString("en-IN")}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
