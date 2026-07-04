export interface Summary {
  month: string;
  total_sales: number;
  total_input_tax_credit: number;
  net_payable_gst: number;
  transaction_count: number;
  compliance_score: number;
}

export interface Transaction {
  id: string;
  date: string;
  vendor_name: string;
  gstin: string;
  total_amount: number;
  gst_amount: number;
  transaction_type: "SALE" | "EXPENSE";
  invoice_no?: string;
  extraction_confidence?: number;
}

export interface Anomaly {
  id: string;
  description: string;
  severity: "low" | "medium" | "high" | "critical";
  rule_id: string;
  resolved: boolean;
  created_at: string;
  remediation_suggestion?: string;
}

export interface Document {
  id: string;
  filename: string;
  status: string;
  uploaded_at: string;
  transaction_count: number;
}

export interface Activity {
  id: string;
  type: string;
  description: string;
  timestamp: string;
  icon?: string;
}

export interface HealthStatus {
  status: string;
  version: string;
  database: string;
  uptime_seconds: number;
}

export interface CopilotMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}
