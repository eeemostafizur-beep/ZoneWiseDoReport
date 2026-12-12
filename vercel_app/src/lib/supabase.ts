import { createClient } from '@supabase/supabase-js'

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!

export const supabase = createClient(supabaseUrl, supabaseAnonKey)

// Types
export interface SalesReport {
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

export interface ZoneSale {
  id: string
  report_id: string
  sales_zone: string
  total_net_do: number
  created_at: string
}

export interface ItemSale {
  id: string
  report_id: string
  item_id: string
  item_name: string | null
  item_group: string | null
  category: string | null
  selling_group: string | null
  total_net_do: number
  created_at: string
}

export interface DailyTrend {
  id: string
  report_id: string
  trend_date: string
  total_net_do: number
  created_at: string
}

export interface ItemWhitelist {
  id: string
  item_id: string
  item_name: string | null
  category: string | null
  is_active: boolean
  added_at: string
  added_by: string | null
}

// API functions
export async function getReports(limit = 50): Promise<SalesReport[]> {
  const { data, error } = await supabase
    .from('sales_reports')
    .select('*')
    .order('report_date', { ascending: false })
    .limit(limit)

  if (error) throw error
  return data || []
}

export async function getLatestReport(): Promise<SalesReport | null> {
  const { data, error } = await supabase
    .from('sales_reports')
    .select('*')
    .order('report_date', { ascending: false })
    .limit(1)
    .single()

  if (error) return null
  return data
}

export async function getZoneSales(reportId: string): Promise<ZoneSale[]> {
  const { data, error } = await supabase
    .from('zone_sales')
    .select('*')
    .eq('report_id', reportId)
    .order('total_net_do', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getItemSales(reportId: string): Promise<ItemSale[]> {
  const { data, error } = await supabase
    .from('item_sales')
    .select('*')
    .eq('report_id', reportId)
    .order('total_net_do', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getDailyTrends(reportId: string): Promise<DailyTrend[]> {
  const { data, error } = await supabase
    .from('daily_trends')
    .select('*')
    .eq('report_id', reportId)
    .order('trend_date', { ascending: true })

  if (error) throw error
  return data || []
}

export async function getAllZoneSummary(): Promise<any[]> {
  const { data, error } = await supabase
    .from('v_zone_summary')
    .select('*')
    .order('report_date', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getAllItemSummary(): Promise<any[]> {
  const { data, error } = await supabase
    .from('v_item_summary')
    .select('*')
    .order('report_date', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getAllDailyTrend(): Promise<any[]> {
  const { data, error } = await supabase
    .from('v_daily_trend')
    .select('*')
    .order('trend_date', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getSellingGroupSummary(): Promise<any[]> {
  const { data, error } = await supabase
    .from('v_selling_group_summary')
    .select('*')
    .order('report_date', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getCategorySummary(): Promise<any[]> {
  const { data, error } = await supabase
    .from('v_category_summary')
    .select('*')
    .order('report_date', { ascending: false })

  if (error) throw error
  return data || []
}

export async function getWhitelist(): Promise<ItemWhitelist[]> {
  const { data, error } = await supabase
    .from('item_whitelist')
    .select('*')
    .eq('is_active', true)
    .order('item_id')

  if (error) throw error
  return data || []
}