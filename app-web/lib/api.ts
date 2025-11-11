const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Alert {
  alert_id: string;
  event_id: string;
  rule_id: string;
  score: number;
  severity: 'low' | 'medium' | 'high' | 'critical';
  created_at: string;
  payload: Record<string, any>;
  status: string;
}

export interface AlertListResponse {
  alerts: Alert[];
  total: number;
  limit: number;
  offset: number;
}

export interface Rule {
  rule_id: string;
  version: number;
  name: string;
  dsl: Record<string, any>;
  enabled: boolean;
  created_at: string;
  activated_at: string | null;
}

export interface Metric {
  ts: string;
  metric: string;
  value: number;
  labels: Record<string, any>;
}

export async function fetchAlerts(
  status?: string,
  limit = 50,
  offset = 0
): Promise<AlertListResponse> {
  const params = new URLSearchParams({
    limit: limit.toString(),
    offset: offset.toString(),
  });
  if (status) params.append('status', status);

  const response = await fetch(`${API_URL}/api/alerts?${params}`);
  if (!response.ok) throw new Error('Failed to fetch alerts');
  return response.json();
}

export async function fetchAlert(alertId: string): Promise<Alert> {
  const response = await fetch(`${API_URL}/api/alerts/${alertId}`);
  if (!response.ok) throw new Error('Failed to fetch alert');
  return response.json();
}

export async function decideAlert(
  alertId: string,
  decision: string,
  notes?: string
): Promise<any> {
  const response = await fetch(`${API_URL}/api/alerts/${alertId}/decide`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, notes }),
  });
  if (!response.ok) throw new Error('Failed to decide alert');
  return response.json();
}

export async function fetchRules(): Promise<Rule[]> {
  const response = await fetch(`${API_URL}/api/rules`);
  if (!response.ok) throw new Error('Failed to fetch rules');
  return response.json();
}

export async function fetchMetrics(
  metric: string,
  range = '1h'
): Promise<Metric[]> {
  const response = await fetch(
    `${API_URL}/api/metrics?metric=${metric}&range=${range}`
  );
  if (!response.ok) throw new Error('Failed to fetch metrics');
  return response.json();
}

export async function fetchHealth(): Promise<{ ok: boolean; timestamp: string }> {
  const response = await fetch(`${API_URL}/health`);
  if (!response.ok) throw new Error('Failed to fetch health');
  return response.json();
}

export interface DriftMetric {
  ts: string;
  value: number;
  status: 'GREEN' | 'AMBER' | 'RED';
}

export interface DriftFeature {
  feature: string;
  psi: DriftMetric[];
  ks: DriftMetric[];
  latest_psi: DriftMetric | null;
  latest_ks: DriftMetric | null;
  latest_psi_status: 'GREEN' | 'AMBER' | 'RED';
  latest_ks_status: 'GREEN' | 'AMBER' | 'RED';
}

export interface DriftResponse {
  features: DriftFeature[];
}

export async function fetchDriftMetrics(
  feature?: string,
  range = '24h'
): Promise<DriftResponse> {
  const params = new URLSearchParams({
    range,
  });
  if (feature) params.append('feature', feature);

  const response = await fetch(`${API_URL}/api/drift?${params}`);
  if (!response.ok) throw new Error('Failed to fetch drift metrics');
  return response.json();
}



