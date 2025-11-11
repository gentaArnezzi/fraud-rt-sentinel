'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import { fetchAlerts, decideAlert, type Alert } from '@/lib/api';
import { format } from 'date-fns';
import { Eye, Check, X, AlertCircle } from 'lucide-react';

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadAlerts() {
      try {
        const response = await fetchAlerts('open', 50);
        setAlerts(response.alerts);
      } catch (error) {
        console.error('Failed to load alerts:', error);
      } finally {
        setLoading(false);
      }
    }

    loadAlerts();
    const interval = setInterval(loadAlerts, 10000); // Refresh every 10 seconds
    return () => clearInterval(interval);
  }, []);

  const handleViewAlert = (alert: Alert) => {
    setSelectedAlert(alert);
    setIsDialogOpen(true);
  };

  const handleDecide = async (decision: string) => {
    if (!selectedAlert) return;

    try {
      await decideAlert(selectedAlert.alert_id, decision);
      setIsDialogOpen(false);
      setSelectedAlert(null);
      // Reload alerts
      const response = await fetchAlerts('open', 50);
      setAlerts(response.alerts);
    } catch (error) {
      console.error('Failed to decide alert:', error);
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical':
        return 'destructive';
      case 'high':
        return 'destructive';
      case 'medium':
        return 'default';
      case 'low':
        return 'secondary';
      default:
        return 'secondary';
    }
  };

  const formatAmount = (amount: number, currency: string) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency || 'USD',
      minimumFractionDigits: 0,
    }).format(amount);
  };

  const getMerchantDisplay = (payload: any) => {
    const merchantMap: Record<string, string> = {
      'M001': 'CryptoExchange',
      'M002': 'SuperMarket',
      'M003': 'GasStation',
      'M004': 'OnlineStore',
      'M005': 'CryptoWallet',
    };
    
    const merchantId = payload.merchant_id;
    const merchantName = merchantId ? merchantMap[merchantId] : null;
    const category = payload.merchant_category;
    
    if (merchantName) {
      return `${merchantName} (${category || merchantId})`;
    } else if (merchantId) {
      return `${merchantId}${category ? ` (${category})` : ''}`;
    }
    return 'N/A';
  };

  if (loading) {
    return <div className="text-center py-8">Loading alerts...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Alerts</h1>
        <p className="text-muted-foreground mt-2">
          Real-time fraud alerts requiring review
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Active Alerts</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Time</TableHead>
                <TableHead>Rule</TableHead>
                <TableHead>Severity</TableHead>
                <TableHead>Score</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Merchant</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {alerts.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-muted-foreground">
                    No alerts found
                  </TableCell>
                </TableRow>
              ) : (
                alerts.map((alert) => (
                  <TableRow key={alert.alert_id}>
                    <TableCell>
                      {format(new Date(alert.created_at), 'MMM dd, HH:mm:ss')}
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {alert.rule_id}
                    </TableCell>
                    <TableCell>
                      <Badge variant={getSeverityColor(alert.severity)}>
                        {alert.severity}
                      </Badge>
                    </TableCell>
                    <TableCell>{(alert.score * 100).toFixed(0)}%</TableCell>
                    <TableCell>
                      {formatAmount(
                        alert.payload.amount || 0,
                        alert.payload.currency || 'USD'
                      )}
                    </TableCell>
                    <TableCell>{getMerchantDisplay(alert.payload)}</TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleViewAlert(alert)}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {/* Alert Detail Dialog */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Alert Details</DialogTitle>
            <DialogDescription>
              Review alert information and make a decision
            </DialogDescription>
          </DialogHeader>

          {selectedAlert && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Alert ID
                  </p>
                  <p className="font-mono text-sm">{selectedAlert.alert_id}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Event ID
                  </p>
                  <p className="font-mono text-sm">{selectedAlert.event_id}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Rule
                  </p>
                  <p className="font-mono text-sm">{selectedAlert.rule_id}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Severity
                  </p>
                  <Badge variant={getSeverityColor(selectedAlert.severity)}>
                    {selectedAlert.severity}
                  </Badge>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Score
                  </p>
                  <p>{(selectedAlert.score * 100).toFixed(0)}%</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-muted-foreground">
                    Created At
                  </p>
                  <p>
                    {format(
                      new Date(selectedAlert.created_at),
                      'MMM dd, yyyy HH:mm:ss'
                    )}
                  </p>
                </div>
              </div>

              <div>
                <p className="text-sm font-medium text-muted-foreground mb-2">
                  Transaction Details
                </p>
                <pre className="bg-muted p-4 rounded-md text-sm overflow-auto">
                  {JSON.stringify(selectedAlert.payload, null, 2)}
                </pre>
              </div>
            </div>
          )}

          <DialogFooter className="gap-2">
            <Button
              variant="outline"
              onClick={() => handleDecide('false_positive')}
            >
              <AlertCircle className="h-4 w-4 mr-2" />
              False Positive
            </Button>
            <Button
              variant="default"
              onClick={() => handleDecide('approve')}
            >
              <Check className="h-4 w-4 mr-2" />
              Approve
            </Button>
            <Button
              variant="destructive"
              onClick={() => handleDecide('deny')}
            >
              <X className="h-4 w-4 mr-2" />
              Deny
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}



