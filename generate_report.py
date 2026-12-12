#!/usr/bin/env python3
"""
Zone-wise Sales Report Generator
Flexible script that accepts configurable input file, item code filters, and output paths.
"""

import pandas as pd
import numpy as np
import argparse
import json
import os
from datetime import datetime


# Column mapping from actual data to internal names
COL_MAP = {
    'item_code': 'ITEM_ID',
    'item_name': 'ITEM_NAME',
    'item_group': 'ITEM_GROUP',
    'selling_group': 'SELLING_GROUP',
    'sales_zone': 'SALES_ZONE',
    'do_date': 'DO_DATE',
    'net_do': 'TOTAL_NET_DO',
    'dist_code': 'DIST_ID',
    'dist_name': 'DIST_NAME',
    'category': 'CATEGORY',
    'class_code': 'CLASS_CODE',
    'class_name': 'CLASS_NAME',
}


def get_col(df, key):
    """Get the actual column name from the dataframe."""
    return COL_MAP.get(key, key)


def load_config(config_path):
    """Load configuration from JSON file."""
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return json.load(f)
    return {}


def filter_by_item_codes(df, include_codes=None, exclude_codes=None, code_column='ITEM_ID'):
    """Filter dataframe by item codes (inclusion/exclusion lists)."""
    if include_codes is not None and len(include_codes) > 0:
        # Convert to string for comparison
        include_str = [str(c) for c in include_codes]
        df = df[df[code_column].astype(str).isin(include_str)]
        print(f"Filtered to {len(include_codes)} included item codes. Rows: {len(df)}")
    if exclude_codes is not None and len(exclude_codes) > 0:
        exclude_str = [str(c) for c in exclude_codes]
        df = df[~df[code_column].astype(str).isin(exclude_str)]
        print(f"Excluded {len(exclude_codes)} item codes. Rows: {len(df)}")
    return df


def create_excel_report(df, output_path):
    """Create 10-sheet analytical Excel workbook."""
    print(f"Creating Excel report: {output_path}")

    # Map columns for this report
    net_do = get_col(df, 'net_do')
    sales_zone = get_col(df, 'sales_zone')
    selling_group = get_col(df, 'selling_group')
    item_group = get_col(df, 'item_group')
    category = get_col(df, 'category')
    do_date = get_col(df, 'do_date')
    dist_code = get_col(df, 'dist_code')
    dist_name = get_col(df, 'dist_name')
    item_code = get_col(df, 'item_code')
    item_name = get_col(df, 'item_name')

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # 1. Zone x Selling Group
        pivot_sg = pd.pivot_table(df, values=net_do, index=sales_zone,
                                   columns=selling_group, aggfunc='sum',
                                   fill_value=0, margins=True, margins_name='Total')
        pivot_sg.to_excel(writer, sheet_name='Zone x Selling Group')

        # 2. Zone x Item Group
        pivot_ig = pd.pivot_table(df, values=net_do, index=sales_zone,
                                   columns=item_group, aggfunc='sum',
                                   fill_value=0, margins=True, margins_name='Total')
        pivot_ig.to_excel(writer, sheet_name='Zone x Item Group')

        # 3. Zone x Top 20 Categories
        top_cats = df.groupby(category)[net_do].sum().nlargest(20).index
        df_top = df[df[category].isin(top_cats)]
        pivot_cat = pd.pivot_table(df_top, values=net_do, index=sales_zone,
                                    columns=category, aggfunc='sum',
                                    fill_value=0, margins=True, margins_name='Total')
        pivot_cat.to_excel(writer, sheet_name='Zone x Top Categories')

        # 4. Daily Trend
        if do_date in df.columns:
            df[do_date] = pd.to_datetime(df[do_date], errors='coerce')
            daily = df.groupby(do_date)[net_do].sum().reset_index()
            daily.columns = ['Date', 'Total Net DO']
            daily = daily.sort_values('Date')
            daily.to_excel(writer, sheet_name='Daily Trend', index=False)

        # 5. Selling Group Summary
        sg_summary = df.groupby(selling_group)[net_do].sum().reset_index()
        sg_summary.columns = ['Selling Group', 'Total Net DO']
        sg_summary = sg_summary.sort_values('Total Net DO', ascending=False)
        sg_summary['% of Total'] = sg_summary['Total Net DO'] / sg_summary['Total Net DO'].sum() * 100
        sg_summary.to_excel(writer, sheet_name='SG Summary', index=False)

        # 6. Item Group Summary
        ig_summary = df.groupby(item_group)[net_do].sum().reset_index()
        ig_summary.columns = ['Item Group', 'Total Net DO']
        ig_summary = ig_summary.sort_values('Total Net DO', ascending=False)
        ig_summary['% of Total'] = ig_summary['Total Net DO'] / ig_summary['Total Net DO'].sum() * 100
        ig_summary.to_excel(writer, sheet_name='IG Summary', index=False)

        # 7. Category Summary
        cat_summary = df.groupby(category)[net_do].sum().reset_index()
        cat_summary.columns = ['Category', 'Total Net DO']
        cat_summary = cat_summary.sort_values('Total Net DO', ascending=False)
        cat_summary['% of Total'] = cat_summary['Total Net DO'] / cat_summary['Total Net DO'].sum() * 100
        cat_summary.to_excel(writer, sheet_name='Category Summary', index=False)

        # 8. Zone Summary
        zone_summary = df.groupby(sales_zone)[net_do].sum().reset_index()
        zone_summary.columns = ['Sales Zone', 'Total Net DO']
        zone_summary = zone_summary.sort_values('Total Net DO', ascending=False)
        zone_summary['% of Total'] = zone_summary['Total Net DO'] / zone_summary['Total Net DO'].sum() * 100
        zone_summary.to_excel(writer, sheet_name='Zone Summary', index=False)

        # 9. Distributor x Zone
        dist_cols = [dist_code, dist_name, sales_zone, net_do]
        if all(c in df.columns for c in dist_cols):
            dist_zone = df.groupby([sales_zone, dist_code, dist_name])[net_do].sum().reset_index()
            dist_zone.columns = ['Sales Zone', 'Distributor Code', 'Distributor Name', 'Total Net DO']
            dist_zone = dist_zone.sort_values(['Sales Zone', 'Total Net DO'], ascending=[True, False])
            dist_zone.to_excel(writer, sheet_name='Distributor x Zone', index=False)

        # 10. Top 100 Items
        item_cols = [item_code, item_name, item_group, category, net_do]
        if all(c in df.columns for c in item_cols):
            top_items = df.groupby([item_code, item_name, item_group, category])[net_do].sum().reset_index()
            top_items = top_items.nlargest(100, net_do)
            top_items.columns = ['Item ID', 'Item Name', 'Item Group', 'Category', 'Total Net DO']
            top_items.to_excel(writer, sheet_name='Top 100 Items', index=False)

    print(f"Excel report created successfully: {output_path}")


def create_html_dashboard(df, output_path, title="Zone-wise Sales Dashboard"):
    """Create interactive HTML dashboard with Chart.js."""
    print(f"Creating HTML dashboard: {output_path}")

    # Map columns
    net_do = get_col(df, 'net_do')
    sales_zone = get_col(df, 'sales_zone')
    selling_group = get_col(df, 'selling_group')
    item_group = get_col(df, 'item_group')
    category = get_col(df, 'category')
    do_date = get_col(df, 'do_date')
    dist_code = get_col(df, 'dist_code')
    dist_name = get_col(df, 'dist_name')
    item_code = get_col(df, 'item_code')
    item_name = get_col(df, 'item_name')

    def fmt(val):
        return f"{val:,.2f}"
    def fmtPct(val):
        return f"{val:.2f}%"

    # Zone x SG
    pivot_sg = pd.pivot_table(df, values=net_do, index=sales_zone,
                               columns=selling_group, aggfunc='sum', fill_value=0)
    zone_sg_data = pivot_sg.reset_index().to_dict('records')
    sg_columns = [sales_zone] + list(pivot_sg.columns)

    # Zone x IG
    pivot_ig = pd.pivot_table(df, values=net_do, index=sales_zone,
                               columns=item_group, aggfunc='sum', fill_value=0)
    zone_ig_data = pivot_ig.reset_index().to_dict('records')
    ig_columns = [sales_zone] + list(pivot_ig.columns)

    # Zone x Top Categories
    top_cats = df.groupby(category)[net_do].sum().nlargest(20).index
    df_top = df[df[category].isin(top_cats)]
    pivot_cat = pd.pivot_table(df_top, values=net_do, index=sales_zone,
                                columns=category, aggfunc='sum', fill_value=0)
    zone_cat_data = pivot_cat.reset_index().to_dict('records')
    cat_columns = [sales_zone] + list(pivot_cat.columns)

    # Daily Trend
    if do_date in df.columns:
        df[do_date] = pd.to_datetime(df[do_date], errors='coerce')
        daily = df.groupby(do_date)[net_do].sum().reset_index()
        daily.columns = ['date', 'total']
        daily = daily.sort_values('date')
        daily['date'] = daily['date'].dt.strftime('%Y-%m-%d')
        daily_data = daily.to_dict('records')
    else:
        daily_data = []

    # Summaries
    sg_summary = df.groupby(selling_group)[net_do].sum().reset_index()
    sg_summary.columns = ['Selling Group', 'Total Net DO']
    sg_summary = sg_summary.sort_values('Total Net DO', ascending=False)
    sg_summary['% of Total'] = sg_summary['Total Net DO'] / sg_summary['Total Net DO'].sum() * 100
    sg_data = sg_summary.to_dict('records')

    ig_summary = df.groupby(item_group)[net_do].sum().reset_index()
    ig_summary.columns = ['Item Group', 'Total Net DO']
    ig_summary = ig_summary.sort_values('Total Net DO', ascending=False)
    ig_summary['% of Total'] = ig_summary['Total Net DO'] / ig_summary['Total Net DO'].sum() * 100
    ig_data = ig_summary.to_dict('records')

    cat_summary = df.groupby(category)[net_do].sum().reset_index()
    cat_summary.columns = ['Category', 'Total Net DO']
    cat_summary = cat_summary.sort_values('Total Net DO', ascending=False)
    cat_summary['% of Total'] = cat_summary['Total Net DO'] / cat_summary['Total Net DO'].sum() * 100
    cat_data = cat_summary.to_dict('records')

    zone_summary = df.groupby(sales_zone)[net_do].sum().reset_index()
    zone_summary.columns = ['SALES_ZONE', 'TOTAL_NET_DO']
    zone_summary = zone_summary.sort_values('TOTAL_NET_DO', ascending=False)
    zone_summary['% of Total'] = zone_summary['TOTAL_NET_DO'] / zone_summary['TOTAL_NET_DO'].sum() * 100

    # Add distributor count and item count per zone
    zone_dist = df.groupby(sales_zone)[dist_code].nunique().reset_index()
    zone_dist.columns = ['SALES_ZONE', 'Distributors']
    zone_items = df.groupby(sales_zone)[item_code].nunique().reset_index()
    zone_items.columns = ['SALES_ZONE', 'Items']

    zone_summary = zone_summary.merge(zone_dist, on='SALES_ZONE', how='left')
    zone_summary = zone_summary.merge(zone_items, on='SALES_ZONE', how='left')
    zone_summary['Avg DO/Dist'] = zone_summary['TOTAL_NET_DO'] / zone_summary['Distributors']
    zone_summary['Avg DO/Dist'] = zone_summary['Avg DO/Dist'].fillna(0)

    zone_data = zone_summary.to_dict('records')

    # Top Items
    top_items = df.groupby([item_code, item_name, item_group, category])[net_do].sum().reset_index()
    top_items = top_items.nlargest(100, net_do)
    top_items.columns = ['Item ID', 'Item Name', 'Item Group', 'Category', 'Total Net DO']
    top_items_data = top_items.to_dict('records')

    # Top Distributors
    if all(c in df.columns for c in [dist_code, dist_name, sales_zone, net_do]):
        top_dist = df.groupby([sales_zone, dist_code, dist_name])[net_do].sum().reset_index()
        top_dist = top_dist.nlargest(50, net_do)
        top_dist.columns = ['SALES_ZONE', 'DIST_CODE', 'DIST_NAME', 'TOTAL_NET_DO']
        top_dist_data = top_dist.to_dict('records')
    else:
        top_dist_data = []

    # Grand total
    grand_total = df[net_do].sum()
    gen_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    zone_count = df[sales_zone].nunique()
    dist_count = df[dist_name].nunique() if dist_name in df.columns else 0
    item_count = df[item_code].nunique() if item_code in df.columns else 0

    # Build header row HTML
    sg_header = "".join(f"<th>{c}</th>" for c in sg_columns)
    ig_header = "".join(f"<th>{c}</th>" for c in ig_columns)
    cat_header = "".join(f"<th>{c}</th>" for c in cat_columns)

    import json
    # Serialize data for JavaScript
    data_js = (
        "const data = {\n"
        f"  zone_sg: {{columns: {json.dumps(sg_columns)}, rows: {json.dumps(zone_sg_data)}}},\n"
        f"  zone_ig: {{columns: {json.dumps(ig_columns)}, rows: {json.dumps(zone_ig_data)}}},\n"
        f"  zone_cat: {{columns: {json.dumps(cat_columns)}, rows: {json.dumps(zone_cat_data)}}},\n"
        f"  daily: {json.dumps(daily_data)},\n"
        f"  sg_summary: {json.dumps(sg_data)},\n"
        f"  ig_summary: {json.dumps(ig_data)},\n"
        f"  cat_summary: {json.dumps(cat_data)},\n"
        f"  zone_summary: {json.dumps(zone_data)},\n"
        f"  top_items: {json.dumps(top_items_data)},\n"
        f"  top_distributors: {json.dumps(top_dist_data)}\n"
        "};"
    )

    # Build HTML using string concatenation (not f-string) to avoid brace conflicts
    html_parts = [
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n',
        '    <meta charset="UTF-8">\n',
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n',
        f'    <title>{title}</title>\n',
        '    <script src="https://cdn.tailwindcss.com"></script>\n',
        '    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>\n',
        '    <style>\n',
        '        .tab-content { display: none; }\n',
        '        .tab-content.active { display: block; }\n',
        '        .tab-btn { padding: 0.5rem 1rem; border-bottom: 2px solid transparent; cursor: pointer; }\n',
        '        .tab-btn.active { border-bottom-color: #1e40af; color: #1e40af; font-weight: 600; }\n',
        '        .number { text-align: right; font-variant-numeric: tabular-nums; }\n',
        '        table { width: 100%; border-collapse: collapse; }\n',
        '        th, td { padding: 0.5rem; text-align: left; border-bottom: 1px solid #e5e7eb; }\n',
        '        th { background: #f9fafb; position: sticky; top: 0; }\n',
        '        .chart-container { height: 300px; }\n',
        '    </style>\n',
        '</head>\n',
        '<body class="bg-gray-50 min-h-screen">\n',
        '    <div class="max-w-7xl mx-auto px-4 py-8">\n',
        '        <header class="mb-8">\n',
        f'            <h1 class="text-3xl font-bold text-gray-900">{title}</h1>\n',
        f'            <p class="text-gray-600 mt-1">Generated: {gen_time} | Grand Total Net DO: {fmt(grand_total)}</p>\n',
        '        </header>\n',
        '\n',
        '        <nav class="flex flex-wrap gap-1 mb-6 border-b border-gray-200" id="tabNav">\n',
        '            <button class="tab-btn active" data-tab="overview">Overview</button>\n',
        '            <button class="tab-btn" data-tab="zone-sg">Zone × SG</button>\n',
        '            <button class="tab-btn" data-tab="zone-ig">Zone × IG</button>\n',
        '            <button class="tab-btn" data-tab="zone-cat">Zone × Category</button>\n',
        '            <button class="tab-btn" data-tab="daily">Daily Trend</button>\n',
        '            <button class="tab-btn" data-tab="sg-summary">SG Summary</button>\n',
        '            <button class="tab-btn" data-tab="ig-summary">IG Summary</button>\n',
        '            <button class="tab-btn" data-tab="cat-summary">Category Summary</button>\n',
        '            <button class="tab-btn" data-tab="zone-summary">Zone Summary</button>\n',
        '            <button class="tab-btn" data-tab="top-items">Top Items</button>\n',
        '            <button class="tab-btn" data-tab="top-dist">Top Distributors</button>\n',
        '        </nav>\n',
        '\n',
        '        <!-- Overview Tab -->\n',
        '        <div class="tab-content active" id="tab-overview">\n',
        '            <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <p class="text-gray-500">Total Net DO</p>\n',
        f'                    <p class="text-3xl font-bold text-blue-600">{fmt(grand_total)}</p>\n',
        '                </div>\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <p class="text-gray-500">Zones</p>\n',
        f'                    <p class="text-3xl font-bold text-green-600">{zone_count}</p>\n',
        '                </div>\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <p class="text-gray-500">Distributors</p>\n',
        f'                    <p class="text-3xl font-bold text-purple-600">{dist_count}</p>\n',
        '                </div>\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <p class="text-gray-500">Items</p>\n',
        f'                    <p class="text-3xl font-bold text-orange-600">{item_count}</p>\n',
        '                </div>\n',
        '            </div>\n',
        '            <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <h3 class="text-lg font-semibold mb-4">Top 5 Selling Groups</h3>\n',
        '                    <canvas id="sgChart" class="chart-container"></canvas>\n',
        '                </div>\n',
        '                <div class="bg-white p-6 rounded-lg shadow">\n',
        '                    <h3 class="text-lg font-semibold mb-4">Top 5 Categories</h3>\n',
        '                    <canvas id="catChart" class="chart-container"></canvas>\n',
        '                </div>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Zone x SG Tab -->\n',
        '        <div class="tab-content" id="tab-zone-sg">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <div class="overflow-x-auto">\n',
        '                    <table id="zoneSgTable">\n',
        f'                        <thead><tr>{sg_header}</tr></thead>\n',
        '                        <tbody id="zoneSgBody"></tbody>\n',
        '                    </table>\n',
        '                </div>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Zone x IG Tab -->\n',
        '        <div class="tab-content" id="tab-zone-ig">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <div class="overflow-x-auto">\n',
        '                    <table id="zoneIgTable">\n',
        f'                        <thead><tr>{ig_header}</tr></thead>\n',
        '                        <tbody id="zoneIgBody"></tbody>\n',
        '                    </table>\n',
        '                </div>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Zone x Category Tab -->\n',
        '        <div class="tab-content" id="tab-zone-cat">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <div class="overflow-x-auto">\n',
        '                    <table id="zoneCatTable">\n',
        f'                        <thead><tr>{cat_header}</tr></thead>\n',
        '                        <tbody id="zoneCatBody"></tbody>\n',
        '                    </table>\n',
        '                </div>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Daily Trend Tab -->\n',
        '        <div class="tab-content" id="tab-daily">\n',
        '            <div class="bg-white p-6 rounded-lg shadow mb-6">\n',
        '                <canvas id="dailyChart" class="chart-container"></canvas>\n',
        '            </div>\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Date</th><th class="number">Total Net DO</th></tr></thead>\n',
        '                    <tbody id="dailyBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- SG Summary Tab -->\n',
        '        <div class="tab-content" id="tab-sg-summary">\n',
        '            <div class="bg-white p-6 rounded-lg shadow mb-6">\n',
        '                <canvas id="sgSummaryChart" class="chart-container"></canvas>\n',
        '            </div>\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Selling Group</th><th class="number">Total Net DO</th><th class="number">% of Total</th></tr></thead>\n',
        '                    <tbody id="sgSummaryBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- IG Summary Tab -->\n',
        '        <div class="tab-content" id="tab-ig-summary">\n',
        '            <div class="bg-white p-6 rounded-lg shadow mb-6">\n',
        '                <canvas id="igSummaryChart" class="chart-container"></canvas>\n',
        '            </div>\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Item Group</th><th class="number">Total Net DO</th><th class="number">% of Total</th></tr></thead>\n',
        '                    <tbody id="igSummaryBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Category Summary Tab -->\n',
        '        <div class="tab-content" id="tab-cat-summary">\n',
        '            <div class="bg-white p-6 rounded-lg shadow mb-6">\n',
        '                <canvas id="catSummaryChart" class="chart-container"></canvas>\n',
        '            </div>\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Category</th><th class="number">Total Net DO</th><th class="number">% of Total</th></tr></thead>\n',
        '                    <tbody id="catSummaryBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Zone Summary Tab -->\n',
        '        <div class="tab-content" id="tab-zone-summary">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Zone</th><th class="number">Total Net DO</th><th class="number">Distributors</th><th class="number">Items</th><th class="number">Avg DO/Dist</th></tr></thead>\n',
        '                    <tbody id="zoneSummaryBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Top Items Tab -->\n',
        '        <div class="tab-content" id="tab-top-items">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Item ID</th><th>Item Name</th><th>Item Group</th><th>Category</th><th class="number">Total Net DO</th></tr></thead>\n',
        '                    <tbody id="topItemsBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '\n',
        '        <!-- Top Distributors Tab -->\n',
        '        <div class="tab-content" id="tab-top-dist">\n',
        '            <div class="bg-white rounded-lg shadow overflow-hidden">\n',
        '                <table>\n',
        '                    <thead><tr><th>Zone</th><th>Distributor</th><th class="number">Total Net DO</th></tr></thead>\n',
        '                    <tbody id="topDistBody"></tbody>\n',
        '                </table>\n',
        '            </div>\n',
        '        </div>\n',
        '    </div>\n',
        '\n',
        '    <script>\n',
        data_js + '\n',
        '\n',
        '        function fmt(val) { return val.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}); }\n',
        '        function fmtPct(val) { return val.toFixed(2) + "%"; }\n',
        '\n',
        '        // Tab switching\n',
        '        document.querySelectorAll(\'.tab-btn\').forEach(btn => {\n',
        '            btn.addEventListener(\'click\', () => {\n',
        '                document.querySelectorAll(\'.tab-btn\').forEach(b => b.classList.remove(\'active\'));\n',
        '                document.querySelectorAll(\'.tab-content\').forEach(c => c.classList.remove(\'active\'));\n',
        '                btn.classList.add(\'active\');\n',
        '                document.getElementById(\'tab-\' + btn.dataset.tab).classList.add(\'active\');\n',
        '            });\n',
        '        });\n',
        '\n',
        '        // Render functions\n',
        '        function renderZoneSg() {\n',
        '            const tbody = document.getElementById(\'zoneSgBody\');\n',
        '            tbody.innerHTML = data.zone_sg.rows.map(row => {\n',
        '                return \'<tr>\' + data.zone_sg.columns.map(col => {\n',
        '                    const val = row[col];\n',
        '                    const cls = (col !== \'Sales Zone\' && typeof val === \'number\') ? \'number\' : \'\';\n',
        '                    return \'<td class="\' + cls + \'">\' + (typeof val === \'number\' ? fmt(val) : val) + \'</td>\';\n',
        '                }).join(\'\') + \'</tr>\';\n',
        '            }).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderZoneIg() {\n',
        '            const tbody = document.getElementById(\'zoneIgBody\');\n',
        '            tbody.innerHTML = data.zone_ig.rows.map(row => {\n',
        '                return \'<tr>\' + data.zone_ig.columns.map(col => {\n',
        '                    const val = row[col];\n',
        '                    const cls = (col !== \'Sales Zone\' && typeof val === \'number\') ? \'number\' : \'\';\n',
        '                    return \'<td class="\' + cls + \'">\' + (typeof val === \'number\' ? fmt(val) : val) + \'</td>\';\n',
        '                }).join(\'\') + \'</tr>\';\n',
        '            }).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderZoneCat() {\n',
        '            const tbody = document.getElementById(\'zoneCatBody\');\n',
        '            tbody.innerHTML = data.zone_cat.rows.map(row => {\n',
        '                return \'<tr>\' + data.zone_cat.columns.map(col => {\n',
        '                    const val = row[col];\n',
        '                    const cls = (col !== \'Sales Zone\' && typeof val === \'number\') ? \'number\' : \'\';\n',
        '                    return \'<td class="\' + cls + \'">\' + (typeof val === \'number\' ? fmt(val) : val) + \'</td>\';\n',
        '                }).join(\'\') + \'</tr>\';\n',
        '            }).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderDaily() {\n',
        '            const tbody = document.getElementById(\'dailyBody\');\n',
        '            tbody.innerHTML = data.daily.map(row =>\n',
        '                \'<tr><td>\' + row.date + \'</td><td class="number">\' + fmt(row.total) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderSgSummary() {\n',
        '            const tbody = document.getElementById(\'sgSummaryBody\');\n',
        '            tbody.innerHTML = data.sg_summary.map(row =>\n',
        '                \'<tr><td>\' + row[\'Selling Group\'] + \'</td><td class="number">\' + fmt(row[\'Total Net DO\']) + \'</td><td class="number">\' + fmtPct(row[\'% of Total\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderIgSummary() {\n',
        '            const tbody = document.getElementById(\'igSummaryBody\');\n',
        '            tbody.innerHTML = data.ig_summary.map(row =>\n',
        '                \'<tr><td>\' + row[\'Item Group\'] + \'</td><td class="number">\' + fmt(row[\'Total Net DO\']) + \'</td><td class="number">\' + fmtPct(row[\'% of Total\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderCatSummary() {\n',
        '            const tbody = document.getElementById(\'catSummaryBody\');\n',
        '            tbody.innerHTML = data.cat_summary.map(row =>\n',
        '                \'<tr><td>\' + row[\'Category\'] + \'</td><td class="number">\' + fmt(row[\'Total Net DO\']) + \'</td><td class="number">\' + fmtPct(row[\'% of Total\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderZoneSummary() {\n',
        '            const tbody = document.getElementById(\'zoneSummaryBody\');\n',
        '            tbody.innerHTML = data.zone_summary.map(row =>\n',
        '                \'<tr><td>\' + row[\'SALES_ZONE\'] + \'</td><td class="number">\' + fmt(row[\'TOTAL_NET_DO\']) + \'</td><td class="number">\' + row[\'Distributors\'] + \'</td><td class="number">\' + row[\'Items\'] + \'</td><td class="number">\' + fmt(row[\'Avg DO/Dist\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderTopItems() {\n',
        '            const tbody = document.getElementById(\'topItemsBody\');\n',
        '            tbody.innerHTML = data.top_items.map(row =>\n',
        '                \'<tr><td>\' + row[\'Item ID\'] + \'</td><td>\' + row[\'Item Name\'] + \'</td><td>\' + row[\'Item Group\'] + \'</td><td>\' + row[\'Category\'] + \'</td><td class="number">\' + fmt(row[\'Total Net DO\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        function renderTopDist() {\n',
        '            const tbody = document.getElementById(\'topDistBody\');\n',
        '            tbody.innerHTML = data.top_distributors.map(row =>\n',
        '                \'<tr><td>\' + row[\'SALES_ZONE\'] + \'</td><td>\' + row[\'DIST_NAME\'] + \'</td><td class="number">\' + fmt(row[\'TOTAL_NET_DO\']) + \'</td></tr>\'\n',
        '            ).join(\'\');\n',
        '        }\n',
        '\n',
        '        // Charts\n',
        '        function initCharts() {\n',
        '            // Daily Chart\n',
        '            if (data.daily.length) {\n',
        '                new Chart(document.getElementById(\'dailyChart\'), {\n',
        '                    type: \'bar\',\n',
        '                    data: {\n',
        '                        labels: data.daily.map(d => d.date),\n',
        '                        datasets: [{\n',
        '                            label: \'Total Net DO\',\n',
        '                            data: data.daily.map(d => d.total),\n',
        '                            backgroundColor: \'rgba(30, 64, 175, 0.8)\',\n',
        '                            borderColor: \'rgb(30, 64, 175)\',\n',
        '                            borderWidth: 1\n',
        '                        }]\n',
        '                    },\n',
        '                    options: {responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}, scales: {y: {beginAtZero: true}}}\n',
        '                });\n',
        '            }\n',
        '\n',
        '            // SG Chart\n',
        '            const sgTop5 = data.sg_summary.slice(0, 5);\n',
        '            new Chart(document.getElementById(\'sgChart\'), {\n',
        '                type: \'doughnut\',\n',
        '                data: {\n',
        '                    labels: sgTop5.map(d => d[\'Selling Group\']),\n',
        '                    datasets: [{data: sgTop5.map(d => d[\'Total Net DO\']), backgroundColor: [\'#1e40af\',\'#3b82f6\',\'#60a5fa\',\'#93c5fd\',\'#bfdbfe\']}]\n',
        '                },\n',
        '                options: {responsive: true, maintainAspectRatio: false}\n',
        '            });\n',
        '\n',
        '            // Category Chart\n',
        '            const catTop5 = data.cat_summary.slice(0, 5);\n',
        '            new Chart(document.getElementById(\'catChart\'), {\n',
        '                type: \'doughnut\',\n',
        '                data: {\n',
        '                    labels: catTop5.map(d => d[\'Category\']),\n',
        '                    datasets: [{data: catTop5.map(d => d[\'Total Net DO\']), backgroundColor: [\'#166534\',\'#22c55e\',\'#4ade80\',\'#86efac\',\'#bbf7d0\']}]\n',
        '                },\n',
        '                options: {responsive: true, maintainAspectRatio: false}\n',
        '            });\n',
        '\n',
        '            // SG Summary Chart\n',
        '            new Chart(document.getElementById(\'sgSummaryChart\'), {\n',
        '                type: \'bar\',\n',
        '                data: {\n',
        '                    labels: data.sg_summary.map(d => d[\'Selling Group\']),\n',
        '                    datasets: [{label: \'Total Net DO\', data: data.sg_summary.map(d => d[\'Total Net DO\']), backgroundColor: \'rgba(30, 64, 175, 0.8)\'}]\n',
        '                },\n',
        '                options: {indexAxis: \'y\', responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}}\n',
        '            });\n',
        '\n',
        '            // IG Summary Chart\n',
        '            new Chart(document.getElementById(\'igSummaryChart\'), {\n',
        '                type: \'bar\',\n',
        '                data: {\n',
        '                    labels: data.ig_summary.map(d => d[\'Item Group\']),\n',
        '                    datasets: [{label: \'Total Net DO\', data: data.ig_summary.map(d => d[\'Total Net DO\']), backgroundColor: \'rgba(22, 101, 52, 0.8)\'}]\n',
        '                },\n',
        '                options: {indexAxis: \'y\', responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}}\n',
        '            });\n',
        '\n',
        '            // Category Summary Chart\n',
        '            new Chart(document.getElementById(\'catSummaryChart\'), {\n',
        '                type: \'bar\',\n',
        '                data: {\n',
        '                    labels: data.cat_summary.slice(0, 20).map(d => d[\'Category\']),\n',
        '                    datasets: [{label: \'Total Net DO\', data: data.cat_summary.slice(0, 20).map(d => d[\'Total Net DO\']), backgroundColor: \'rgba(124, 45, 18, 0.8)\'}]\n',
        '                },\n',
        '                options: {indexAxis: \'y\', responsive: true, maintainAspectRatio: false, plugins: {legend: {display: false}}}\n',
        '            });\n',
        '        }\n',
        '\n',
        '        // Initialize\n',
        '        renderZoneSg();\n',
        '        renderZoneIg();\n',
        '        renderZoneCat();\n',
        '        renderDaily();\n',
        '        renderSgSummary();\n',
        '        renderIgSummary();\n',
        '        renderCatSummary();\n',
        '        renderZoneSummary();\n',
        '        renderTopItems();\n',
        '        renderTopDist();\n',
        '        initCharts();\n',
        '    </script>\n',
        '</body>\n',
        '</html>'
    ]

    html = ''.join(html_parts)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"HTML dashboard created successfully: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Generate Zone-wise Sales Report from DO data')
    parser.add_argument('input_file', nargs='?', help='Path to input Excel file (Details sheet)')
    parser.add_argument('-o', '--output-dir', default='.', help='Output directory for reports')
    parser.add_argument('-c', '--config', help='Path to config JSON file')
    parser.add_argument('--include', nargs='*', help='Item codes to include (whitelist)')
    parser.add_argument('--exclude', nargs='*', help='Item codes to exclude (blacklist)')
    parser.add_argument('--code-column', default='ITEM_ID', help='Column name for item codes (default: ITEM_ID)')
    parser.add_argument('--sheet', default='Details', help='Sheet name to read (default: Details)')
    parser.add_argument('--excel-only', action='store_true', help='Generate only Excel report')
    parser.add_argument('--html-only', action='store_true', help='Generate only HTML dashboard')
    parser.add_argument('--title', default='Zone-wise Sales Dashboard', help='Dashboard title')

    args = parser.parse_args()

    # Load config file if provided
    config = load_config(args.config) if args.config else {}

    # Merge config with CLI args (CLI takes precedence)
    input_file = args.input_file or config.get('input_file')
    include_codes = args.include or config.get('include_codes', [])
    exclude_codes = args.exclude or config.get('exclude_codes', [])
    code_column = args.code_column or config.get('code_column', 'ITEM_ID')
    output_dir = args.output_dir or config.get('output_dir', '.')
    sheet_name = args.sheet or config.get('sheet_name', 'Details')
    title = args.title or config.get('title', 'Zone-wise Sales Dashboard')

    if not input_file:
        parser.error('Input file required (provide as argument or in config)')

    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        return 1

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Generate timestamp for output files
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_name = f"Zone_Wise_Sales_Report_{timestamp}"
    excel_path = os.path.join(output_dir, f"{base_name}.xlsx")
    html_path = os.path.join(output_dir, f"{base_name}.html")

    print(f"Reading input file: {input_file}")
    print(f"Sheet: {sheet_name}")
    if include_codes:
        print(f"Include codes: {include_codes}")
    if exclude_codes:
        print(f"Exclude codes: {exclude_codes}")
    print(f"Code column: {code_column}")

    # Read data
    df = pd.read_excel(input_file, sheet_name=sheet_name)
    print(f"Loaded {len(df)} rows, {len(df.columns)} columns")

    # Filter by item codes
    df = filter_by_item_codes(df, include_codes, exclude_codes, code_column)

    if len(df) == 0:
        print("Warning: No data remaining after filtering!")
        return 1

    # Generate reports
    if not args.html_only:
        create_excel_report(df, excel_path)

    if not args.excel_only:
        create_html_dashboard(df, html_path, title)

    print("\nDone!")
    return 0


if __name__ == '__main__':
    exit(main())