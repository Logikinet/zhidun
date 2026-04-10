import apiClient from "./client";

export interface ScanReport {
  report_id?: number;
  source_type: string;
  filename?: string | null;
  overall_risk: string;
  summary: string;
  statistics: Record<string, any>;
  rule_hits: Array<Record<string, any>>;
  ai_findings: Record<string, any>;
  original_preview: string;
  masked_preview: string;
  created_at?: string | null;
}

export async function scanText(payload: {
  text: string;
  do_masking: boolean;
  save_report: boolean;
}) {
  const { data } = await apiClient.post<ScanReport>("/scan/text", payload);
  return data;
}

export async function scanBatch(payload: {
  texts: string[];
  do_masking: boolean;
  save_report: boolean;
}) {
  const { data } = await apiClient.post<ScanReport[]>("/scan/batch", payload);
  return data;
}

export async function scanFile(formData: FormData) {
  const { data } = await apiClient.post<ScanReport>("/scan/file", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
  return data;
}
