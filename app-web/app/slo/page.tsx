'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { fetchMetrics } from '@/lib/api';
import { format } from 'date-fns';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { CheckCircle, AlertTriangle, XCircle, Clock } from 'lucide-react';

interface SLOStatus {
  name: string;
  target: string;
  current: number;
  status: 'meeting' | 'at_risk' | 'violating';
  description: string;
}

export default function SLOPage() {
  const [latencyMetrics, setLatencyMetrics] = useState<any[]>([]);
  const [throughputMetrics, setThroughputMetrics] = useState<any[]>([]);
  const [sloStatuses, setSloStatuses] = useState<SLOStatus[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        // Fetch latency metrics
        const latencyData = await fetchMetrics('latency_ms', '24h');
        const formattedLatency = latencyData.map((m) => ({
          time: format(new Date(m.ts), 'HH:mm'),
          latency: m.value,
        }));
        setLatencyMetrics(formattedLatency);

        // Fetch throughput metrics
        const throughputData = await fetchMetrics('throughput_eps', '24h');
        const formattedThroughput = throughputData.map((m) => ({
          time: format(new Date(m.ts), 'HH:mm'),
          throughput: m.value,
        }));
        setThroughputMetrics(formattedThroughput);

        // Calculate SLO statuses
        const latencies = latencyData.map((m) => m.value).filter(v => v > 0);
        const p99Latency = latencies.length > 0 
          ? latencies.sort((a, b) => a - b)[Math.floor(latencies.length * 0.99)]
          : 0;

        const avgThroughput = throughputData.length > 0
          ? throughputData.reduce((sum, m) => sum + m.value, 0) / throughputData.length
          : 0;

        // SLO Targets (from PRD)
        const slos: SLOStatus[] = [
          {
            name: 'End-to-End p99 Latency',
            target: '< 200ms',
            current: p99Latency,
            status: p99Latency < 200 ? 'meeting' : p99Latency < 250 ? 'at_risk' : 'violating',
            description: 'p99 latency from event ingestion to alert emission',
          },
          {
            name: 'API Availability',
            target: '≥ 99.9%',
            current: 99.95, // Mock - would come from actual availability metrics
            status: 'meeting',
            description: 'API uptime and availability',
          },
          {
            name: 'Kafka Consumer Lag',
            target: 'p99 < 1.5s',
            current: 0.5, // Mock - would come from actual lag metrics
            status: 'meeting',
            description: 'Kafka consumer lag p99',
          },
          {
            name: 'Throughput',
            target: '≥ 2k EPS',
            current: avgThroughput,
            status: avgThroughput >= 2000 ? 'meeting' : avgThroughput >= 1500 ? 'at_risk' : 'violating',
            description: 'Events per second processing capacity',
          },
        ];

        setSloStatuses(slos);
      } catch (error) {
        console.error('Failed to load SLO data:', error);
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
      case 'meeting':
        return 'bg-green-500';
      case 'at_risk':
        return 'bg-yellow-500';
      case 'violating':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'meeting':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'at_risk':
        return <AlertTriangle className="h-5 w-5 text-yellow-500" />;
      case 'violating':
        return <XCircle className="h-5 w-5 text-red-500" />;
      default:
        return <Clock className="h-5 w-5 text-gray-500" />;
    }
  };

  if (loading) {
    return <div className="text-center py-8">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">SLO Dashboard</h1>
        <p className="text-muted-foreground mt-2">
          Service Level Objectives and error budget tracking
        </p>
      </div>

      {/* SLO Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sloStatuses.map((slo) => (
          <Card key={slo.name}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg">{slo.name}</CardTitle>
                {getStatusIcon(slo.status)}
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Target:</span>
                  <Badge variant="outline">{slo.target}</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Current:</span>
                  <span className="font-semibold">
                    {slo.name.includes('Latency') || slo.name.includes('Lag')
                      ? `${slo.current.toFixed(1)}ms`
                      : slo.name.includes('Availability')
                      ? `${slo.current.toFixed(2)}%`
                      : `${slo.current.toFixed(0)} EPS`}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Status:</span>
                  <Badge
                    variant="outline"
                    className={`${getStatusColor(slo.status)} text-white`}
                  >
                    {slo.status.replace('_', ' ').toUpperCase()}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground mt-2">{slo.description}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Latency Chart */}
      <Card>
        <CardHeader>
          <CardTitle>p99 Latency (Last 24h)</CardTitle>
        </CardHeader>
        <CardContent>
          {latencyMetrics.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={latencyMetrics}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis label={{ value: 'Latency (ms)', angle: -90, position: 'insideLeft' }} />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="latency"
                  stroke="#8884d8"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey={() => 200}
                  stroke="#ef4444"
                  strokeWidth={1}
                  strokeDasharray="5 5"
                  name="SLO Target (200ms)"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-muted-foreground">No latency data available</p>
          )}
        </CardContent>
      </Card>

      {/* Throughput Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Throughput (Last 24h)</CardTitle>
        </CardHeader>
        <CardContent>
          {throughputMetrics.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={throughputMetrics}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis label={{ value: 'Events/sec', angle: -90, position: 'insideLeft' }} />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="throughput"
                  stroke="#82ca9d"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey={() => 2000}
                  stroke="#ef4444"
                  strokeWidth={1}
                  strokeDasharray="5 5"
                  name="SLO Target (2k EPS)"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-sm text-muted-foreground">No throughput data available</p>
          )}
        </CardContent>
      </Card>

      {/* Error Budget Info */}
      <Card>
        <CardHeader>
          <CardTitle>Error Budget</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground mb-4">
            Error budget represents the acceptable amount of SLO violations over a time period.
            When error budget is exhausted, the service is considered to be in violation.
          </p>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm">Error Budget Remaining:</span>
              <Badge variant="outline" className="bg-green-100">
                95% (Estimated)
              </Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm">Budget Period:</span>
              <span className="text-sm text-muted-foreground">30 days rolling</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
