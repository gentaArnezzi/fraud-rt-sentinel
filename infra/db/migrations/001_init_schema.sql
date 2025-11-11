-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create enums
CREATE TYPE alert_severity AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE alert_status AS ENUM ('open', 'approved', 'denied', 'false_positive', 'closed');
CREATE TYPE case_decision AS ENUM ('approve', 'deny', 'false_positive');

-- Alerts table
CREATE TABLE alerts (
    alert_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id TEXT UNIQUE NOT NULL,
    rule_id TEXT NOT NULL,
    score NUMERIC(5, 4) CHECK (score >= 0 AND score <= 1),
    severity alert_severity NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    payload JSONB NOT NULL,
    status alert_status DEFAULT 'open',
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for alerts
CREATE INDEX idx_alerts_event_id ON alerts(event_id);
CREATE INDEX idx_alerts_status ON alerts(status);
CREATE INDEX idx_alerts_created_at ON alerts(created_at);
CREATE INDEX idx_alerts_rule_id ON alerts(rule_id);
CREATE INDEX idx_alerts_payload_gin ON alerts USING GIN (payload);

-- Rules table (versioned)
CREATE TABLE rules (
    rule_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    name TEXT NOT NULL,
    dsl JSONB NOT NULL,
    enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    activated_at TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (rule_id, version)
);

-- Create indexes for rules
CREATE INDEX idx_rules_rule_id ON rules(rule_id);
CREATE INDEX idx_rules_enabled ON rules(enabled);
CREATE INDEX idx_rules_activated_at ON rules(activated_at) WHERE activated_at IS NOT NULL;

-- Cases table
CREATE TABLE cases (
    case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID NOT NULL REFERENCES alerts(alert_id) ON DELETE CASCADE,
    assignee TEXT,
    decision case_decision,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for cases
CREATE INDEX idx_cases_alert_id ON cases(alert_id);
CREATE INDEX idx_cases_assignee ON cases(assignee);
CREATE INDEX idx_cases_decision ON cases(decision);

-- Metrics table (TimescaleDB hypertable)
CREATE TABLE metrics_tx (
    ts TIMESTAMP WITH TIME ZONE NOT NULL,
    metric TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    labels JSONB DEFAULT '{}'::jsonb
);

-- Convert to hypertable
SELECT create_hypertable('metrics_tx', 'ts', if_not_exists => TRUE);

-- Create indexes for metrics
CREATE INDEX idx_metrics_tx_metric ON metrics_tx(metric);
CREATE INDEX idx_metrics_tx_ts ON metrics_tx(ts DESC);
CREATE INDEX idx_metrics_tx_labels_gin ON metrics_tx USING GIN (labels);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_alerts_updated_at BEFORE UPDATE ON alerts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_cases_updated_at BEFORE UPDATE ON cases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();



