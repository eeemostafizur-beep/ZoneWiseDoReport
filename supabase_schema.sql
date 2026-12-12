-- Supabase Schema for Zone-wise Sales Reports
-- Run this in Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── Sales Reports Table ───
CREATE TABLE IF NOT EXISTS sales_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    file_hash TEXT UNIQUE NOT NULL,
    filename TEXT NOT NULL,
    report_date DATE NOT NULL,
    email_subject TEXT,
    email_from TEXT,
    email_received TIMESTAMPTZ,
    total_records INTEGER DEFAULT 0,
    total_net_do NUMERIC(15,3) DEFAULT 0,
    unique_zones INTEGER DEFAULT 0,
    unique_items INTEGER DEFAULT 0,
    processed_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_sales_reports_report_date ON sales_reports(report_date DESC);
CREATE INDEX idx_sales_reports_file_hash ON sales_reports(file_hash);
CREATE INDEX idx_sales_reports_email_received ON sales_reports(email_received DESC);

-- ─── Zone Sales Table ───
CREATE TABLE IF NOT EXISTS zone_sales (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID NOT NULL REFERENCES sales_reports(id) ON DELETE CASCADE,
    sales_zone TEXT NOT NULL,
    total_net_do NUMERIC(15,3) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_zone_sales_report_id ON zone_sales(report_id);
CREATE INDEX idx_zone_sales_sales_zone ON zone_sales(sales_zone);

-- ─── Item Sales Table ───
CREATE TABLE IF NOT EXISTS item_sales (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID NOT NULL REFERENCES sales_reports(id) ON DELETE CASCADE,
    item_id TEXT NOT NULL,
    item_name TEXT,
    item_group TEXT,
    category TEXT,
    selling_group TEXT,
    total_net_do NUMERIC(15,3) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_item_sales_report_id ON item_sales(report_id);
CREATE INDEX idx_item_sales_item_id ON item_sales(item_id);
CREATE INDEX idx_item_sales_category ON item_sales(category);
CREATE INDEX idx_item_sales_selling_group ON item_sales(selling_group);

-- ─── Daily Trends Table ───
CREATE TABLE IF NOT EXISTS daily_trends (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID NOT NULL REFERENCES sales_reports(id) ON DELETE CASCADE,
    trend_date DATE NOT NULL,
    total_net_do NUMERIC(15,3) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_daily_trends_report_id ON daily_trends(report_id);
CREATE INDEX idx_daily_trends_trend_date ON daily_trends(trend_date);

-- ─── Item Codes Whitelist Table (for filtering) ───
CREATE TABLE IF NOT EXISTS item_whitelist (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    item_id TEXT UNIQUE NOT NULL,
    item_name TEXT,
    category TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    added_at TIMESTAMPTZ DEFAULT NOW(),
    added_by TEXT
);

CREATE INDEX idx_item_whitelist_item_id ON item_whitelist(item_id);
CREATE INDEX idx_item_whitelist_category ON item_whitelist(category);

-- ─── Views for Dashboard ───

-- Zone-wise summary across all reports
CREATE OR REPLACE VIEW v_zone_summary AS
SELECT
    sr.report_date,
    zs.sales_zone,
    SUM(zs.total_net_do) AS total_net_do,
    COUNT(DISTINCT sr.id) AS report_count
FROM zone_sales zs
JOIN sales_reports sr ON zs.report_id = sr.id
GROUP BY sr.report_date, zs.sales_zone
ORDER BY sr.report_date DESC, total_net_do DESC;

-- Item-wise summary across all reports
CREATE OR REPLACE VIEW v_item_summary AS
SELECT
    sr.report_date,
    iss.item_id,
    iss.item_name,
    iss.category,
    iss.selling_group,
    SUM(iss.total_net_do) AS total_net_do,
    COUNT(DISTINCT sr.id) AS report_count
FROM item_sales iss
JOIN sales_reports sr ON iss.report_id = sr.id
GROUP BY sr.report_date, iss.item_id, iss.item_name, iss.category, iss.selling_group
ORDER BY sr.report_date DESC, total_net_do DESC;

-- Daily trend across all reports
CREATE OR REPLACE VIEW v_daily_trend AS
SELECT
    dt.trend_date,
    SUM(dt.total_net_do) AS total_net_do,
    COUNT(DISTINCT dt.report_id) AS report_count
FROM daily_trends dt
JOIN sales_reports sr ON dt.report_id = sr.id
GROUP BY dt.trend_date
ORDER BY dt.trend_date DESC;

-- Top selling groups across all reports
CREATE OR REPLACE VIEW v_selling_group_summary AS
SELECT
    sr.report_date,
    iss.selling_group,
    SUM(iss.total_net_do) AS total_net_do,
    COUNT(DISTINCT iss.item_id) AS unique_items
FROM item_sales iss
JOIN sales_reports sr ON iss.report_id = sr.id
WHERE iss.selling_group IS NOT NULL
GROUP BY sr.report_date, iss.selling_group
ORDER BY sr.report_date DESC, total_net_do DESC;

-- Category summary across all reports
CREATE OR REPLACE VIEW v_category_summary AS
SELECT
    sr.report_date,
    iss.category,
    SUM(iss.total_net_do) AS total_net_do,
    COUNT(DISTINCT iss.item_id) AS unique_items
FROM item_sales iss
JOIN sales_reports sr ON iss.report_id = sr.id
WHERE iss.category IS NOT NULL
GROUP BY sr.report_date, iss.category
ORDER BY sr.report_date DESC, total_net_do DESC;

-- ─── Row Level Security (RLS) ───
-- Enable RLS on all tables
ALTER TABLE sales_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE zone_sales ENABLE ROW LEVEL SECURITY;
ALTER TABLE item_sales ENABLE ROW LEVEL SECURITY;
ALTER TABLE daily_trends ENABLE ROW LEVEL SECURITY;
ALTER TABLE item_whitelist ENABLE ROW LEVEL SECURITY;

-- Public read access (for dashboard)
CREATE POLICY "Public read access" ON sales_reports FOR SELECT USING (true);
CREATE POLICY "Public read access" ON zone_sales FOR SELECT USING (true);
CREATE POLICY "Public read access" ON item_sales FOR SELECT USING (true);
CREATE POLICY "Public read access" ON daily_trends FOR SELECT USING (true);
CREATE POLICY "Public read access" ON item_whitelist FOR SELECT USING (true);

-- Service role can do everything (for email monitor)
CREATE POLICY "Service role full access" ON sales_reports FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON zone_sales FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON item_sales FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON daily_trends FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON item_whitelist FOR ALL USING (auth.role() = 'service_role');

-- ─── Seed initial whitelist (run after table creation) ───
-- INSERT INTO item_whitelist (item_id, item_name, category) VALUES
-- ('652323', 'Sample Item 1', 'Water Purifier'),
-- ('652375', 'Safe Way Water Strainer 24L Classic', 'Drinkit-Pure'),
-- ('880152', 'Drinkit Pure RO+UV', 'Drinkit-Pure'),
-- ('914598', 'Prominent Filter Stand', 'Prominent'),
-- ('87209', 'Water Jar Pure', 'Drinkit-Pure');