import apiClient from "./client";

export interface ReportSummary {
  total_reports: number;
  high_risk_reports: number;
  medium_risk_reports: number;
  low_risk_reports: number;
  latest_report_at?: string | null;
}

export interface ReportListItem {
  id: number;
  source_type: string;
  filename?: string | null;
  overall_risk: string;
  summary: string;
  created_at: string;
}

export async function fetchReportSummary() {
  const { data } = await apiClient.get<ReportSummary>("/reports/stats/summary");
  return data;
}

export async function fetchReportList(limit = 20, offset = 0) {
  const { data } = await apiClient.get<ReportListItem[]>("/reports", {
    params: { limit, offset },
  });
  return data;
}

export async function fetchReportById(reportId: number) {
  const { data } = await apiClient.get(`/reports/${reportId}`);
  return data;
}
