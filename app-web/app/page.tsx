'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { fetchMetrics, fetchAlerts, fetchRules } from '@/lib/api';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { format } from 'date-fns';
import { Activity, AlertTriangle, Clock, CheckCircle } from 'lucide-react';

export default function OverviewPage() {
  const [latencyMetrics, setLatencyMetrics] = useState<any[]>([]);
  const [alertsMetrics, setAlertsMetrics] = useState<any[]>([]);
  const [kpis, setKpis] = useState({
    p99Latency: 0,
    alertsPerMin: 0,
    openCases: 0,
    qualityPassRate: 99.5,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        // Fetch latency metrics
        const latencyData = await fetchMetrics('latency_ms', '1h');
        const formattedLatency = latencyData.map((m) => ({
          time: format(new Date(m.ts), 'HH:mm'),
          latency: m.value,
        }));
        setLatencyMetrics(formattedLatency);

        // Calculate p99 latency
        const latencies = latencyData.map((m) => m.value).sort((a, b) => a - b);
        const p99Index = Math.floor(latencies.length * 0.99);
        setKpis((prev) => ({ ...prev, p99Latency: latencies[p99Index] || 0 }));

        // Fetch alerts per minute
        const alertsData = await fetchMetrics('alerts_per_min', '1h');
        const formattedAlerts = alertsData.map((m) => ({
          time: format(new Date(m.ts), 'HH:mm'),
          alerts: m.value,
        }));
        setAlertsMetrics(formattedAlerts);

        // Calculate average alerts per minute
        const avgAlerts = alertsData.reduce((sum, m) => sum + m.value, 0) / alertsData.length;
        setKpis((prev) => ({ ...prev, alertsPerMin: avgAlerts }));

        // Fetch alerts to get open cases count
        const alertsResponse = await fetchAlerts('open', 100);
        setKpis((prev) => ({ ...prev, openCases: alertsResponse.total }));
      } catch (error) {
        console.error('Failed to load data:', error);
      } finally {
        setLoading(false);
      }
    }

    loadData();
    const interval = setInterval(loadData, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="text-center py-8">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Overview</h1>
        <p className="text-muted-foreground mt-2">
          Real-time fraud detection system metrics and KPIs
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">P99 Latency</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {kpis.p99Latency.toFixed(0)} ms
            </div>
            <p className="text-xs text-muted-foreground">
              Target: &lt; 200 ms
            </p>
            <div className="mt-2">
              <div
                className={`h-2 rounded-full ${
                  kpis.p99Latency < 200 ? 'bg-green-500' : 'bg-red-500'
                }`}
                style={{ width: `${Math.min((kpis.p99Latency / 200) * 100, 100)}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Alerts/min</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {kpis.alertsPerMin.toFixed(1)}
            </div>
            <p className="text-xs text-muted-foreground">Last hour average</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Open Cases</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{kpis.openCases}</div>
            <p className="text-xs text-muted-foreground">Requiring attention</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Quality Pass Rate</CardTitle>
            <CheckCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{kpis.qualityPassRate}%</div>
            <p className="text-xs text-muted-foreground">Target: ≥ 99%</p>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>Latency (ms) - Last Hour</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={latencyMetrics}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="latency"
                  stroke="#8884d8"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Alerts per Minute - Last Hour</CardTitle>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={alertsMetrics}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="alerts"
                  stroke="#82ca9d"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
