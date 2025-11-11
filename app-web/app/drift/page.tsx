'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { fetchDriftMetrics, DriftFeature } from '@/lib/api';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { format } from 'date-fns';
import { AlertTriangle, CheckCircle, Clock } from 'lucide-react';

export default function DriftPage() {
  const [features, setFeatures] = useState<DriftFeature[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const data = await fetchDriftMetrics(undefined, '24h');
        setFeatures(data.features);
      } catch (error) {
        console.error('Failed to load drift data:', error);
      } finally {
        setLoading(false);
      }
    }

    loadData();
    const interval = setInterval(loadData, 60000); // Refresh every minute
    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'GREEN':
        return 'bg-green-500';
      case 'AMBER':
        return 'bg-yellow-500';
      case 'RED':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'GREEN':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'AMBER':
        return <Clock className="h-4 w-4 text-yellow-500" />;
      case 'RED':
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      default:
        return null;
    }
  };

  if (loading) {
    return <div className="text-center py-8">Loading...</div>;
  }

  if (features.length === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold">Drift Monitoring</h1>
          <p className="text-muted-foreground mt-2">
            Data and model drift metrics (PSI/KS)
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>No Drift Data Available</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-muted-foreground">
              Drift metrics will appear here after the drift monitoring job runs.
              Run the drift monitoring job to calculate PSI/KS metrics:
            </p>
            <pre className="mt-4 p-4 bg-muted rounded-md">
              <code>
                docker compose -f docker-compose.dev.yml exec flink-job python drift_monitoring_job.py
              </code>
            </pre>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Drift Monitoring</h1>
        <p className="text-muted-foreground mt-2">
          Data and model drift metrics (PSI/KS) - Last 24 hours
        </p>
      </div>

      {features.map((feature) => (
        <Card key={feature.feature}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="capitalize">{feature.feature}</CardTitle>
              <div className="flex gap-4">
                <div className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground">PSI:</span>
                  {getStatusIcon(feature.latest_psi_status)}
                  <Badge
                    variant="outline"
                    className={`${getStatusColor(feature.latest_psi_status)} text-white`}
                  >
                    {feature.latest_psi?.value.toFixed(4) || 'N/A'}
                  </Badge>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground">KS:</span>
                  {getStatusIcon(feature.latest_ks_status)}
                  <Badge
                    variant="outline"
                    className={`${getStatusColor(feature.latest_ks_status)} text-white`}
                  >
                    {feature.latest_ks?.value.toFixed(4) || 'N/A'}
                  </Badge>
                </div>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {/* PSI Chart */}
              <div>
                <h3 className="text-sm font-medium mb-2">PSI (Population Stability Index)</h3>
                <p className="text-xs text-muted-foreground mb-4">
                  Thresholds: &lt;0.1 (GREEN), 0.1-0.25 (AMBER), ≥0.25 (RED)
                </p>
                {feature.psi.length > 0 ? (
                  <ResponsiveContainer width="100%" height={200}>
                    <LineChart data={feature.psi.map((m) => ({
                      time: format(new Date(m.ts), 'HH:mm'),
                      psi: m.value,
                    }))}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="time" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="psi"
                        stroke="#8884d8"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-sm text-muted-foreground">No PSI data available</p>
                )}
              </div>

              {/* KS Chart */}
              <div>
                <h3 className="text-sm font-medium mb-2">KS (Kolmogorov-Smirnov)</h3>
                <p className="text-xs text-muted-foreground mb-4">
                  Thresholds: &lt;0.1 (GREEN), 0.1-0.2 (AMBER), ≥0.2 (RED)
                </p>
                {feature.ks.length > 0 ? (
                  <ResponsiveContainer width="100%" height={200}>
                    <LineChart data={feature.ks.map((m) => ({
                      time: format(new Date(m.ts), 'HH:mm'),
                      ks: m.value,
                    }))}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="time" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="ks"
                        stroke="#82ca9d"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-sm text-muted-foreground">No KS data available</p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
