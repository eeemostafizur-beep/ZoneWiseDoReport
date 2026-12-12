'use client'

import { useState, useEffect } from 'react'
import {
  getReports,
  getLatestReport,
  getZoneSales,
  getItemSales,
  getDailyTrends,
  getAllZoneSummary,
  getAllItemSummary,
  getAllDailyTrend,
  getSellingGroupSummary,
  getCategorySummary,
  getWhitelist,
} from '@/lib/supabase'
import {
  BarChart,
  LineChart,
  PieChart,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Pie,
  Bar,
  Line,
} from 'recharts'

// Types
interface SalesReport {
  id: string
  file_hash: string
  filename: string
  report_date: string
  email_subject: string | null
  email_from: string | null
  email_received: string | null
  total_records: number
  total_net_do: number
  unique_zones: number
  unique_items: number
  processed_at: string
  created_at: string
}

interface ZoneSale {
  sales_zone: string
  total_net_do: number
}

interface ItemSale {
  item_id: string
  item_name: string | null
  category: string | null
  selling_group: string | null
  total_net_do: number
}

interface DailyTrend {
  trend_date: string
  total_net_do: number
}

interface WhitelistItem {
  item_id: string
  item_name: string | null
  category: string | null
}

type TabType = 'overview' | 'zones' | 'items' | 'trends' | 'selling-groups' | 'categories' | 'whitelist' | 'reports'

const TABS: { id: TabType; label: string; icon: string }[] = [
  { id: 'overview', label: 'Overview', icon: '📊' },
  { id: 'zones', label: 'Zones', icon: '🗺️' },
  { id: 'items', label: 'Items', icon: '📦' },
  { id: 'trends', label: 'Trends', icon: '📈' },
  { id: 'selling-groups', label: 'Selling Groups', icon: '🏷️' },
  { id: 'categories', label: 'Categories', icon: '📂' },
  { id: 'whitelist', label: 'Whitelist', icon: '✅' },
  { id: 'reports', label: 'Reports', icon: '📋' },
]

const COLORS = ['#0ea5e9', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16']

function formatNumber(num: number): string {
  return new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
  }).format(num)
}

function StatCard({ label, value, change }: { label: string; value: string | number; change?: string }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {change && <div className="text-sm text-green-600 mt-1">{change}</div>}
    </div>
  )
}

function ZoneChart({ data }: { data: ZoneSale[] }) {
  if (!data.length) return <div className="chart-container flex items-center justify-center text-gray-500">No data</div>

  const topData = data.slice(0, 15)

  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={topData} layout="vertical">
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis type="number" tickFormatter={formatNumber} />
          <YAxis dataKey="sales_zone" type="category" width={150} tick={{ fontSize: 11 }} />
          <Tooltip formatter={(value: number) => [formatNumber(value), 'Net DO']} />
          <Legend />
          <Bar dataKey="total_net_do" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function TrendChart({ data }: { data: DailyTrend[] }) {
  if (!data.length) return <div className="chart-container flex items-center justify-center text-gray-500">No data</div>

  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="trend_date" tickFormatter={(v) => new Date(v).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' })} tick={{ fontSize: 11 }} />
          <YAxis tickFormatter={formatNumber} />
          <Tooltip formatter={(value: number) => [formatNumber(value), 'Net DO']} />
          <Legend />
          <Line
            type="monotone"
            dataKey="total_net_do"
            stroke="#0ea5e9"
            strokeWidth={2}
            dot={{ fill: '#0ea5e9', strokeWidth: 2 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

function CategoryPieChart({ data }: { data: { category: string; total_net_do: number }[] }) {
  if (!data.length) return <div className="chart-container flex items-center justify-center text-gray-500">No data</div>

  const topData = data.slice(0, 8)
  const otherValue = data.slice(8).reduce((sum, d) => sum + d.total_net_do, 0)
  const chartData = otherValue > 0 ? [...topData, { category: 'Others', total_net_do: otherValue }] : topData

  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="50%"
            innerRadius={60}
            outerRadius={100}
            fill="#8884d8"
            dataKey="total_net_do"
            nameKey="category"
            label={({ category, percent }) => `${category} ${(percent * 100).toFixed(1)}%`}
            labelLine={false}
          >
            {chartData.map((_, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip formatter={(value: number) => [formatNumber(value), 'Net DO']} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

function DataTable<T extends Record<string, any>>({
  data,
  columns,
  keyField,
}: {
  data: T[]
  columns: { key: keyof T; label: string; render?: (v: any, row: T) => React.ReactNode; className?: string }[]
  keyField: keyof T
}) {
  if (!data.length) return <div className="text-center py-8 text-gray-500">No data available</div>

  return (
    <div className="table-container">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={String(col.key)} className={col.className}>{col.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row) => (
            <tr key={String(row[keyField])}>
              {columns.map((col) => (
                <td key={String(col.key)} className={col.className}>
                  {col.render ? col.render(row[col.key], row) : String(row[col.key] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<TabType>('overview')
  const [reports, setReports] = useState<SalesReport[]>([])
  const [selectedReport, setSelectedReport] = useState<SalesReport | null>(null)
  const [zoneSales, setZoneSales] = useState<ZoneSale[]>([])
  const [itemSales, setItemSales] = useState<ItemSale[]>([])
  const [dailyTrends, setDailyTrends] = useState<DailyTrend[]>([])
  const [allZoneSummary, setAllZoneSummary] = useState<any[]>([])
  const [allItemSummary, setAllItemSummary] = useState<any[]>([])
  const [allDailyTrend, setAllDailyTrend] = useState<any[]>([])
  const [sellingGroupSummary, setSellingGroupSummary] = useState<any[]>([])
  const [categorySummary, setCategorySummary] = useState<any[]>([])
  const [whitelist, setWhitelist] = useState<WhitelistItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Load initial data
  useEffect(() => {
    async function loadInitialData() {
      try {
        setLoading(true)
        const [reportsData, latestReport, whitelistData] = await Promise.all([
          getReports(20),
          getLatestReport(),
          getWhitelist(),
        ])
        setReports(reportsData)
        setWhitelist(whitelistData)

        if (latestReport) {
          setSelectedReport(latestReport)
          await loadReportData(latestReport.id)
        }

        // Load historical summaries
        const [zoneSum, itemSum, dailyTrend, sgSum, catSum] = await Promise.all([
          getAllZoneSummary(),
          getAllItemSummary(),
          getAllDailyTrend(),
          getSellingGroupSummary(),
          getCategorySummary(),
        ])
        setAllZoneSummary(zoneSum)
        setAllItemSummary(itemSum)
        setAllDailyTrend(dailyTrend)
        setSellingGroupSummary(sgSum)
        setCategorySummary(catSum)
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load data')
      } finally {
        setLoading(false)
      }
    }
    loadInitialData()
  }, [])

  async function loadReportData(reportId: string) {
    try {
      const [zones, items, trends] = await Promise.all([
        getZoneSales(reportId),
        getItemSales(reportId),
        getDailyTrends(reportId),
      ])
      setZoneSales(zones)
      setItemSales(items)
      setDailyTrends(trends)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load report data')
    }
  }

  async function handleReportChange(reportId: string) {
    const report = reports.find((r) => r.id === reportId)
    if (report) {
      setSelectedReport(report)
      await loadReportData(reportId)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="loading-skeleton w-64 h-8 rounded-lg"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="card p-8 max-w-md mx-4 text-center">
          <h2 className="text-xl font-semibold text-red-600 mb-2">Error Loading Data</h2>
          <p className="text-gray-600 mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  const latestReport = selectedReport

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-primary-600 rounded-lg flex items-center justify-center text-white font-bold">
                📊
              </div>
              <h1 className="text-xl font-bold text-gray-900">Zone-wise Sales Dashboard</h1>
            </div>
            <div className="flex items-center gap-4">
              <select
                value={latestReport?.id || ''}
                onChange={(e) => handleReportChange(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                {reports.map((r) => (
                  <option key={r.id} value={r.id}>
                    {new Date(r.report_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })} - {r.filename}
                  </option>
                ))}
              </select>
              {latestReport && (
                <span className="badge badge-primary">
                  {new Date(latestReport.report_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                </span>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <nav className="bg-white border-b border-gray-200 sticky top-16 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex overflow-x-auto space-x-1 pb-2" role="tablist">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                role="tab"
                aria-selected={activeTab === tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`tab-button whitespace-nowrap flex items-center gap-1 ${activeTab === tab.id ? 'active' : ''}`}
              >
                <span>{tab.icon}</span>
                <span>{tab.label}</span>
              </button>
            ))}
          </div>
        </div>
      </nav>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-800">
            {error}
          </div>
        )}

        {/* Overview Tab */}
        {activeTab === 'overview' && latestReport && (
          <div className="space-y-6">
            {/* Stats Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard label="Total Net DO" value={formatNumber(latestReport.total_net_do)} />
              <StatCard label="Total Records" value={latestReport.total_records.toLocaleString()} />
              <StatCard label="Unique Zones" value={latestReport.unique_zones} />
              <StatCard label="Unique Items" value={latestReport.unique_items} />
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Top 15 Zones by Net DO</h3>
                <ZoneChart data={zoneSales} />
              </div>
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Daily Trend</h3>
                <TrendChart data={dailyTrends} />
              </div>
            </div>

            {/* Category Distribution */}
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Category Distribution</h3>
              <CategoryPieChart data={categorySummary.filter((c: any) => c.report_date === latestReport.report_date)} />
            </div>
          </div>
        )}

        {/* Zones Tab */}
        {activeTab === 'zones' && (
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Zone-wise Sales (Selected Report)</h3>
              <DataTable
                data={zoneSales}
                keyField="sales_zone"
                columns={[
                  { key: 'sales_zone', label: 'Sales Zone' },
                  { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                ]}
              />
            </div>

            {allZoneSummary.length && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Historical Zone Summary</h3>
                <DataTable
                  data={allZoneSummary.slice(0, 100)}
                  keyField="sales_zone"
                  columns={[
                    { key: 'report_date', label: 'Report Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                    { key: 'sales_zone', label: 'Sales Zone' },
                    { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                    { key: 'report_count', label: 'Reports', className: 'number' },
                  ]}
                />
              </div>
            )}
          </div>
        )}

        {/* Items Tab */}
        {activeTab === 'items' && (
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Item-wise Sales (Selected Report)</h3>
              <DataTable
                data={itemSales.slice(0, 200)}
                keyField="item_id"
                columns={[
                  { key: 'item_id', label: 'Item ID' },
                  { key: 'item_name', label: 'Item Name' },
                  { key: 'category', label: 'Category' },
                  { key: 'selling_group', label: 'Selling Group' },
                  { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                ]}
              />
            </div>

            {allItemSummary.length && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Historical Item Summary</h3>
                <DataTable
                  data={allItemSummary.slice(0, 200)}
                  keyField="item_id"
                  columns={[
                    { key: 'report_date', label: 'Report Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                    { key: 'item_id', label: 'Item ID' },
                    { key: 'item_name', label: 'Item Name' },
                    { key: 'category', label: 'Category' },
                    { key: 'selling_group', label: 'Selling Group' },
                    { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                    { key: 'report_count', label: 'Reports', className: 'number' },
                  ]}
                />
              </div>
            )}
          </div>
        )}

        {/* Trends Tab */}
        {activeTab === 'trends' && (
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">Daily Trend (Selected Report)</h3>
              <TrendChart data={dailyTrends} />
            </div>

            {allDailyTrend.length && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Historical Daily Trend (All Reports)</h3>
                <TrendChart data={allDailyTrend.slice(0, 60)} />
                <div className="mt-4">
                  <DataTable
                    data={allDailyTrend.slice(0, 60)}
                    keyField="trend_date"
                    columns={[
                      { key: 'trend_date', label: 'Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                      { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                      { key: 'report_count', label: 'Reports', className: 'number' },
                    ]}
                  />
                </div>
              </div>
            )}
          </div>
        )}

        {/* Selling Groups Tab */}
        {activeTab === 'selling-groups' && (
          <div className="space-y-6">
            {sellingGroupSummary.length && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Selling Group Summary (All Reports)</h3>
                <DataTable
                  data={sellingGroupSummary.slice(0, 100)}
                  keyField="selling_group"
                  columns={[
                    { key: 'report_date', label: 'Report Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                    { key: 'selling_group', label: 'Selling Group' },
                    { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                    { key: 'unique_items', label: 'Unique Items', className: 'number' },
                  ]}
                />
              </div>
            )}

            {latestReport && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Selling Groups in Selected Report</h3>
                <DataTable
                  data={itemSales.reduce((acc, item) => {
                    const sg = item.selling_group || 'Unknown'
                    acc[sg] = (acc[sg] || 0) + item.total_net_do
                    return acc
                  }, {} as Record<string, number>)
                    ? Object.entries(itemSales.reduce((acc, item) => {
                        const sg = item.selling_group || 'Unknown'
                        acc[sg] = (acc[sg] || 0) + item.total_net_do
                        return acc
                      }, {} as Record<string, number>))
                        .map(([selling_group, total_net_do]) => ({ selling_group, total_net_do }))
                        .sort((a, b) => b.total_net_do - a.total_net_do)
                    : []
                  keyField="selling_group"
                  columns={[
                    { key: 'selling_group', label: 'Selling Group' },
                    { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                  ]}
                />
              </div>
            )}
          </div>
        )}

        {/* Categories Tab */}
        {activeTab === 'categories' && (
          <div className="space-y-6">
            {categorySummary.length && (
              <div className="card p-6">
                <h3 className="text-lg font-semibold mb-4">Category Summary (All Reports)</h3>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                  <div>
                    <h4 className="font-medium mb-3">Distribution (Latest Report)</h4>
                    <CategoryPieChart
                      data={categorySummary.filter((c: any) => c.report_date === latestReport?.report_date)}
                    />
                  </div>
                  <div>
                    <h4 className="font-medium mb-3">Top Categories</h4>
                    <DataTable
                      data={categorySummary.filter((c: any) => c.report_date === latestReport?.report_date).slice(0, 15)}
                      keyField="category"
                      columns={[
                        { key: 'category', label: 'Category' },
                        { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                        { key: 'unique_items', label: 'Unique Items', className: 'number' },
                      ]}
                    />
                  </div>
                </div>
                <DataTable
                  data={categorySummary.slice(0, 100)}
                  keyField="category"
                  columns={[
                    { key: 'report_date', label: 'Report Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                    { key: 'category', label: 'Category' },
                    { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                    { key: 'unique_items', label: 'Unique Items', className: 'number' },
                  ]}
                />
              </div>
            )}
          </div>
        )}

        {/* Whitelist Tab */}
        {activeTab === 'whitelist' && (
          <div className="space-y-6">
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold">Item Whitelist</h3>
                <span className="badge badge-primary">{whitelist.length} items</span>
              </div>
              <DataTable
                data={whitelist}
                keyField="item_id"
                columns={[
                  { key: 'item_id', label: 'Item ID' },
                  { key: 'item_name', label: 'Item Name' },
                  { key: 'category', label: 'Category' },
                ]}
              />
            </div>

            <div className="card p-6 bg-blue-50 border-blue-200">
              <h4 className="font-semibold text-blue-900 mb-2">How to Update Whitelist</h4>
              <p className="text-blue-800 text-sm">
                Add items to the <code className="bg-blue-100 px-1 rounded">item_whitelist</code> table in Supabase.
                The email monitor will only process items matching these Item IDs.
              </p>
            </div>
          </div>
        )}

        {/* Reports Tab */}
        {activeTab === 'reports' && (
          <div className="space-y-6">
            <div className="card p-6">
              <h3 className="text-lg font-semibold mb-4">All Processed Reports</h3>
              <DataTable
                data={reports}
                keyField="id"
                columns={[
                  { key: 'report_date', label: 'Report Date', render: (v) => new Date(v).toLocaleDateString('en-IN') },
                  { key: 'filename', label: 'Filename' },
                  { key: 'email_from', label: 'From Email' },
                  { key: 'email_received', label: 'Received', render: (v) => v ? new Date(v).toLocaleString('en-IN') : '-' },
                  { key: 'total_records', label: 'Records', className: 'number', render: (v) => v.toLocaleString() },
                  { key: 'total_net_do', label: 'Total Net DO', className: 'number', render: (v) => formatNumber(v) },
                  { key: 'unique_zones', label: 'Zones', className: 'number' },
                  { key: 'unique_items', label: 'Items', className: 'number' },
                  { key: 'processed_at', label: 'Processed', render: (v) => new Date(v).toLocaleString('en-IN') },
                ]}
              />
            </div>
          </div>
        )}

        {/* Empty state for tabs without data */}
        {!latestReport && activeTab !== 'reports' && activeTab !== 'whitelist' && (
          <div className="card p-12 text-center">
            <div className="text-6xl mb-4">📭</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">No Report Selected</h3>
            <p className="text-gray-600">
              Select a report from the dropdown in the header to view its data.
            </p>
          </div>
        )}
      </main>
    </div>
  )
}