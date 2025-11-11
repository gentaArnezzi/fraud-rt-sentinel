'use client';

import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Play, Loader2 } from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function ReplayPage() {
  // Set default times (last hour)
  const now = new Date();
  const oneHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
  
  const formatDateTimeLocal = (date: Date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${year}-${month}-${day}T${hours}:${minutes}`;
  };

  const [defaultFrom, defaultTo] = [
    formatDateTimeLocal(oneHourAgo),
    formatDateTimeLocal(now),
  ];

  const [fromTime, setFromTime] = useState(defaultFrom);
  const [toTime, setToTime] = useState(defaultTo);
  const [speed, setSpeed] = useState(10);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleReplay = async () => {
    if (!fromTime || !toTime) {
      setError('Please provide both start and end times');
      return;
    }

    // Validate dates
    const fromDate = new Date(fromTime);
    const toDate = new Date(toTime);
    
    if (isNaN(fromDate.getTime()) || isNaN(toDate.getTime())) {
      setError('Invalid date format. Please select valid dates.');
      return;
    }

    if (fromDate >= toDate) {
      setError('Start time must be before end time');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      // Convert local datetime to ISO format
      const fromISO = fromDate.toISOString();
      const toISO = toDate.toISOString();

      const response = await fetch(
        `${API_URL}/api/replay?from=${encodeURIComponent(fromISO)}&to=${encodeURIComponent(toISO)}&speed=${speed}`,
        {
          method: 'POST',
          headers: {
            'Authorization': 'Bearer dev-token',
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        throw new Error('Failed to trigger replay');
      }

      const data = await response.json();
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to trigger replay');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Incident Replay</h1>
        <p className="text-muted-foreground mt-2">
          Replay historical events for investigation
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Replay Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="from-time">From Time</Label>
              <Input
                id="from-time"
                type="datetime-local"
                value={fromTime}
                onChange={(e) => setFromTime(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="to-time">To Time</Label>
              <Input
                id="to-time"
                type="datetime-local"
                value={toTime}
                onChange={(e) => setToTime(e.target.value)}
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="speed">Replay Speed (multiplier)</Label>
            <Input
              id="speed"
              type="number"
              min="1"
              max="100"
              value={speed}
              onChange={(e) => setSpeed(parseInt(e.target.value) || 10)}
            />
            <p className="text-sm text-muted-foreground">
              Speed multiplier (e.g., 10x means replay 10x faster than original)
            </p>
          </div>

          {error && (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {result && (
            <Alert>
              <AlertDescription>
                <div className="space-y-2">
                  <p><strong>Job ID:</strong> {result.job_id}</p>
                  <p><strong>Status:</strong> {result.status}</p>
                  <p className="text-sm text-muted-foreground mt-2">
                    {result.message}
                  </p>
                  <p className="text-xs text-muted-foreground mt-4">
                    <strong>Note:</strong> For actual replay execution, use the CLI tool:
                  </p>
                  <pre className="mt-2 p-2 bg-muted rounded text-xs overflow-auto">
                    <code>
                      docker compose -f docker-compose.dev.yml exec flink-job python /app/tools/replay_incident.py --from {result.from} --to {result.to} --speed {result.speed} --kafka-bootstrap kafka:29092
                    </code>
                  </pre>
                </div>
              </AlertDescription>
            </Alert>
          )}

          <Button
            onClick={handleReplay}
            disabled={loading}
            className="w-full"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Triggering Replay...
              </>
            ) : (
              <>
                <Play className="h-4 w-4 mr-2" />
                Trigger Replay
              </>
            )}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>How It Works</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <h3 className="font-semibold mb-2">1. Select Time Range</h3>
            <p className="text-sm text-muted-foreground">
              Choose the start and end time for the incident you want to replay.
            </p>
          </div>
          <div>
            <h3 className="font-semibold mb-2">2. Set Replay Speed</h3>
            <p className="text-sm text-muted-foreground">
              Configure how fast to replay (1x = real-time, 10x = 10x faster).
            </p>
          </div>
          <div>
            <h3 className="font-semibold mb-2">3. Execute Replay</h3>
            <p className="text-sm text-muted-foreground">
              The replay will read transactions from Parquet files (or alerts payload as fallback)
              and send them to Kafka at the specified speed.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
