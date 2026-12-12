import pandas as pd
import json

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Prepare data for HTML dashboard
# 1. Zone x Selling Group
pivot_sg = df.pivot_table(
    values='TOTAL_NET_DO', index='SALES_ZONE', columns='SELLING_GROUP',
    aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total'
)
pivot_sg = pivot_sg.sort_values('Grand Total', ascending=False)
zones_sg = pivot_sg.index.tolist()
sg_columns = [c for c in pivot_sg.columns if c != 'Grand Total']
sg_data = []
for zone in zones_sg:
    row = {'zone': zone}
    for sg in sg_columns:
        row[sg] = round(pivot_sg.loc[zone, sg], 3)
    row['Grand Total'] = round(pivot_sg.loc[zone, 'Grand Total'], 3)
    sg_data.append(row)

# 2. Zone x Item Group
pivot_ig = df.pivot_table(
    values='TOTAL_NET_DO', index='SALES_ZONE', columns='ITEM_GROUP',
    aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total'
)
pivot_ig = pivot_ig.sort_values('Grand Total', ascending=False)
ig_columns = [c for c in pivot_ig.columns if c != 'Grand Total']
ig_data = []
for zone in pivot_ig.index.tolist():
    row = {'zone': zone}
    for ig in ig_columns:
        row[ig] = round(pivot_ig.loc[zone, ig], 3)
    row['Grand Total'] = round(pivot_ig.loc[zone, 'Grand Total'], 3)
    ig_data.append(row)

# 3. Daily Trend
daily = df.groupby('DO_DATE')['TOTAL_NET_DO'].sum().reset_index()
daily.columns = ['Date', 'Total Net DO']
daily_data = [{'date': str(r['Date'])[:10], 'total': round(r['Total Net DO'], 3)} for _, r in daily.iterrows()]

# 4. Zone Summary
zone_summary = df.groupby('SALES_ZONE')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
zone_summary.columns = ['Sales Zone', 'Total Net DO']
zone_summary['% of Total'] = (zone_summary['Total Net DO'] / zone_summary['Total Net DO'].sum() * 100).round(2)
zone_data = zone_summary.to_dict('records')

# 5. Selling Group Summary
sg_summary = df.groupby('SELLING_GROUP')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
sg_summary.columns = ['Selling Group', 'Total Net DO']
sg_summary['% of Total'] = (sg_summary['Total Net DO'] / sg_summary['Total Net DO'].sum() * 100).round(2)
sg_summary_data = sg_summary.to_dict('records')

# 6. Item Group Summary
ig_summary = df.groupby('ITEM_GROUP')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
ig_summary.columns = ['Item Group', 'Total Net DO']
ig_summary['% of Total'] = (ig_summary['Total Net DO'] / ig_summary['Total Net DO'].sum() * 100).round(2)
ig_summary_data = ig_summary.to_dict('records')

# 7. Category Summary (Top 20)
cat_summary = df.groupby('CATEGORY')['TOTAL_NET_DO'].sum().sort_values(ascending=False).head(20).reset_index()
cat_summary.columns = ['Category', 'Total Net DO']
cat_summary['% of Total'] = (cat_summary['Total Net DO'] / df['TOTAL_NET_DO'].sum() * 100).round(2)
cat_summary_data = cat_summary.to_dict('records')

# 8. Top 50 Items
item_summary = df.groupby(['ITEM_ID', 'ITEM_NAME', 'ITEM_GROUP', 'CATEGORY'])['TOTAL_NET_DO'].sum().reset_index()
item_summary = item_summary.sort_values('TOTAL_NET_DO', ascending=False).head(50)
item_summary.columns = ['Item ID', 'Item Name', 'Item Group', 'Category', 'Total Net DO']
item_data = item_summary.to_dict('records')

# 9. Distributor x Zone (Top 5 per zone)
dist_zone = df.pivot_table(
    values='TOTAL_NET_DO', index=['SALES_ZONE', 'DIST_NAME'],
    aggfunc='sum', fill_value=0
).reset_index()
dist_zone = dist_zone.sort_values(['SALES_ZONE', 'TOTAL_NET_DO'], ascending=[True, False])
top_dist = dist_zone.groupby('SALES_ZONE').head(5).to_dict('records')

# Prepare all data
dashboard_data = {
    'zone_sg': {'zones': zones_sg, 'columns': sg_columns, 'data': sg_data},
    'zone_ig': {'zones': pivot_ig.index.tolist(), 'columns': ig_columns, 'data': ig_data},
    'daily': daily_data,
    'zone_summary': zone_data,
    'sg_summary': sg_summary_data,
    'ig_summary': ig_summary_data,
    'cat_summary': cat_summary_data,
    'top_items': item_data,
    'top_distributors': top_dist,
    'grand_total': round(df['TOTAL_NET_DO'].sum(), 3),
    'date_range': f"{df['DO_DATE'].min().strftime('%Y-%m-%d')} to {df['DO_DATE'].max().strftime('%Y-%m-%d')}",
    'total_zones': df['SALES_ZONE'].nunique(),
    'total_sg': df['SELLING_GROUP'].nunique(),
    'total_ig': df['ITEM_GROUP'].nunique(),
    'total_distributors': df['DIST_NAME'].nunique(),
    'total_items': df['ITEM_NAME'].nunique(),
}

# JSON data for embedding
data_json = json.dumps(dashboard_data)

# Build column headers
sg_columns_html = ''.join(f'<th>{col}</th>' for col in dashboard_data['zone_sg']['columns'])
ig_columns_html = ''.join(f'<th>{col}</th>' for col in dashboard_data['zone_ig']['columns'])

# Python variables to inject
date_range = dashboard_data['date_range']
grand_total = dashboard_data['grand_total']
total_zones = dashboard_data['total_zones']
total_sg = dashboard_data['total_sg']
total_ig = dashboard_data['total_ig']
total_distributors = dashboard_data['total_distributors']

# HTML template using f-string for Python variables, JavaScript is separate
html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zone Wise DO Sales Report - 11 Dec 2026</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {{ font-family: 'Inter', sans-serif; }}
        .tab-btn {{ transition: all 0.2s; }}
        .tab-btn.active {{ background: #1e40af; color: white; }}
        .tab-btn:not(.active):hover {{ background: #dbeafe; }}
        .table-container {{ max-height: 500px; overflow: auto; }}
        table {{ border-collapse: collapse; width: 100%; font-size: 12px; }}
        th, td {{ padding: 6px 8px; text-align: right; border: 1px solid #e5e7eb; }}
        th {{ background: #f9fafb; position: sticky; top: 0; z-index: 1; font-weight: 600; }}
        th:first-child, td:first-child {{ text-align: left; position: sticky; left: 0; background: #f9fafb; z-index: 2; }}
        tr:nth-child(even) {{ background: #fafafa; }}
        tr.total-row {{ background: #fef3c7; font-weight: 600; }}
        .number {{ text-align: right; }}
        .positive {{ color: #059669; }}
        .negative {{ color: #dc2626; }}
        .chart-container {{ height: 300px; }}
        @media (max-width: 768px) {{
            th, td {{ padding: 4px 6px; font-size: 11px; }}
            .sidebar {{ display: none; }}
        }}
    </style>
</head>
<body class="bg-gray-50 min-h-screen">
    <div class="flex">
        <!-- Sidebar -->
        <aside class="sidebar w-64 bg-white border-r border-gray-200 fixed inset-y-0 left-0 z-40 overflow-y-auto">
            <div class="p-4 border-b border-gray-200">
                <h1 class="text-xl font-bold text-gray-900">Sales Report</h1>
                <p class="text-sm text-gray-500 mt-1">Zone Wise DO Report</p>
                <p class="text-xs text-gray-400 mt-1">{date_range}</p>
            </div>
            <nav class="p-4 space-y-1">
                <button onclick="showTab('overview')" class="tab-btn active w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-overview">Overview</button>
                <button onclick="showTab('zone_sg')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-zone_sg">Zone x Selling Group</button>
                <button onclick="showTab('zone_ig')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-zone_ig">Zone x Item Group</button>
                <button onclick="showTab('daily')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-daily">Daily Trend</button>
                <button onclick="showTab('zone_summary')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-zone_summary">Zone Summary</button>
                <button onclick="showTab('sg_summary')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-sg_summary">Selling Group Summary</button>
                <button onclick="showTab('ig_summary')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-ig_summary">Item Group Summary</button>
                <button onclick="showTab('cat_summary')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-cat_summary">Top Categories</button>
                <button onclick="showTab('top_items')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-top_items">Top 50 Items</button>
                <button onclick="showTab('top_dist')" class="tab-btn w-full text-left px-3 py-2 rounded-lg font-medium" id="tab-top_dist">Top Distributors/Zone</button>
            </nav>
        </aside>

        <!-- Main Content -->
        <main class="flex-1 ml-64 p-6 lg:ml-64">
            <!-- Overview Tab -->
            <div id="tab-content-overview" class="tab-content">
                <div class="mb-6">
                    <h2 class="text-2xl font-bold text-gray-900">Zone Wise DO Sales Report</h2>
                    <p class="text-gray-500 mt-1">As of 11th December 2026</p>
                </div>

                <!-- KPI Cards -->
                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <p class="text-sm text-gray-500">Grand Total Net DO</p>
                        <p class="text-3xl font-bold text-gray-900 mt-1">{grand_total:,.3f}</p>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <p class="text-sm text-gray-500">Sales Zones</p>
                        <p class="text-3xl font-bold text-gray-900 mt-1">{total_zones}</p>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <p class="text-sm text-gray-500">Selling Groups</p>
                        <p class="text-3xl font-bold text-gray-900 mt-1">{total_sg}</p>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <p class="text-sm text-gray-500">Item Groups</p>
                        <p class="text-3xl font-bold text-gray-900 mt-1">{total_ig}</p>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <p class="text-sm text-gray-500">Distributors</p>
                        <p class="text-3xl font-bold text-gray-900 mt-1">{total_distributors:,}</p>
                    </div>
                </div>

                <!-- Charts Row -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <h3 class="text-lg font-semibold mb-4">Daily Sales Trend</h3>
                        <div class="chart-container">
                            <canvas id="dailyChart"></canvas>
                        </div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <h3 class="text-lg font-semibold mb-4">Top 10 Selling Groups</h3>
                        <div class="chart-container">
                            <canvas id="sgChart"></canvas>
                        </div>
                    </div>
                </div>

                <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <h3 class="text-lg font-semibold mb-4">Top 10 Item Groups</h3>
                        <div class="chart-container">
                            <canvas id="igChart"></canvas>
                        </div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-5 border border-gray-200">
                        <h3 class="text-lg font-semibold mb-4">Top 10 Zones</h3>
                        <div class="chart-container">
                            <canvas id="zoneChart"></canvas>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Zone x Selling Group Tab -->
            <div id="tab-content-zone_sg" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Zone x Selling Group</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table id="zoneSgTable">
                            <thead>
                                <tr>
                                    <th>Zone</th>
                                    {sg_columns_html}
                                    <th>Grand Total</th>
                                </tr>
                            </thead>
                            <tbody id="zoneSgBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Zone x Item Group Tab -->
            <div id="tab-content-zone_ig" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Zone x Item Group</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table id="zoneIgTable">
                            <thead>
                                <tr>
                                    <th>Zone</th>
                                    {ig_columns_html}
                                    <th>Grand Total</th>
                                </tr>
                            </thead>
                            <tbody id="zoneIgBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Daily Trend Tab -->
            <div id="tab-content-daily" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Daily Trend</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Date</th>
                                    <th>Total Net DO</th>
                                </tr>
                            </thead>
                            <tbody id="dailyBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Zone Summary Tab -->
            <div id="tab-content-zone_summary" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Zone Summary</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Sales Zone</th>
                                    <th>Total Net DO</th>
                                    <th>% of Total</th>
                                </tr>
                            </thead>
                            <tbody id="zoneSummaryBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Selling Group Summary Tab -->
            <div id="tab-content-sg_summary" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Selling Group Summary</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Selling Group</th>
                                    <th>Total Net DO</th>
                                    <th>% of Total</th>
                                </tr>
                            </thead>
                            <tbody id="sgSummaryBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Item Group Summary Tab -->
            <div id="tab-content-ig_summary" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Item Group Summary</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Item Group</th>
                                    <th>Total Net DO</th>
                                    <th>% of Total</th>
                                </tr>
                            </thead>
                            <tbody id="igSummaryBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Category Summary Tab -->
            <div id="tab-content-cat_summary" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Top 20 Categories</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Category</th>
                                    <th>Total Net DO</th>
                                    <th>% of Total</th>
                                </tr>
                            </thead>
                            <tbody id="catSummaryBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Top Items Tab -->
            <div id="tab-content-top_items" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Top 50 Items</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Item ID</th>
                                    <th>Item Name</th>
                                    <th>Item Group</th>
                                    <th>Category</th>
                                    <th>Total Net DO</th>
                                </tr>
                            </thead>
                            <tbody id="topItemsBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>

            <!-- Top Distributors Tab -->
            <div id="tab-content-top_dist" class="tab-content hidden">
                <h2 class="text-2xl font-bold text-gray-900 mb-4">Top 5 Distributors per Zone</h2>
                <div class="bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Zone</th>
                                    <th>Distributor</th>
                                    <th>Total Net DO</th>
                                </tr>
                            </thead>
                            <tbody id="topDistBody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </main>
    </div>

    <script>
        // Data embedded
        const data = {data_json};

        // Tab switching
        function showTab(tabName) {{
            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.getElementById('tab-content-' + tabName).classList.remove('hidden');
            document.getElementById('tab-' + tabName).classList.add('active');
        }}

        // Format number
        function fmt(n) {{
            if (n === null || n === undefined) return '-';
            return n.toLocaleString(undefined, {{minimumFractionDigits: 3, maximumFractionDigits: 3}});
        }}

        function fmtPct(n) {{
            return n.toLocaleString(undefined, {{minimumFractionDigits: 2, maximumFractionDigits: 2}}) + '%';
        }}

        // Render Zone x Selling Group
        function renderZoneSg() {{
            const tbody = document.getElementById('zoneSgBody');
            tbody.innerHTML = data.zone_sg.data.map(row => {{
                const isTotal = row.zone === 'Grand Total';
                const cls = isTotal ? 'total-row' : '';
                let rowHtml = '<tr class="' + cls + '">';
                rowHtml += '<td>' + row.zone + '</td>';
                data.zone_sg.columns.forEach(col => {{
                    rowHtml += '<td class="number">' + fmt(row[col]) + '</td>';
                }});
                rowHtml += '<td class="number">' + fmt(row['Grand Total']) + '</td>';
                rowHtml += '</tr>';
                return rowHtml;
            }}).join('');
        }}

        // Render Zone x Item Group
        function renderZoneIg() {{
            const tbody = document.getElementById('zoneIgBody');
            tbody.innerHTML = data.zone_ig.data.map(row => {{
                const isTotal = row.zone === 'Grand Total';
                const cls = isTotal ? 'total-row' : '';
                let rowHtml = '<tr class="' + cls + '">';
                rowHtml += '<td>' + row.zone + '</td>';
                data.zone_ig.columns.forEach(col => {{
                    rowHtml += '<td class="number">' + fmt(row[col]) + '</td>';
                }});
                rowHtml += '<td class="number">' + fmt(row['Grand Total']) + '</td>';
                rowHtml += '</tr>';
                return rowHtml;
            }}).join('');
        }}

        // Render Daily
        function renderDaily() {{
            const tbody = document.getElementById('dailyBody');
            tbody.innerHTML = data.daily.map(row =>
                '<tr><td>' + row.date + '</td><td class="number">' + fmt(row.total) + '</td></tr>'
            ).join('');
        }}

        // Render Zone Summary
        function renderZoneSummary() {{
            const tbody = document.getElementById('zoneSummaryBody');
            tbody.innerHTML = data.zone_summary.map(row =>
                '<tr><td>' + row['Sales Zone'] + '</td><td class="number">' + fmt(row['Total Net DO']) + '</td><td class="number">' + fmtPct(row['% of Total']) + '</td></tr>'
            ).join('');
        }}

        // Render SG Summary
        function renderSgSummary() {{
            const tbody = document.getElementById('sgSummaryBody');
            tbody.innerHTML = data.sg_summary.map(row =>
                '<tr><td>' + row['Selling Group'] + '</td><td class="number">' + fmt(row['Total Net DO']) + '</td><td class="number">' + fmtPct(row['% of Total']) + '</td></tr>'
            ).join('');
        }}

        // Render IG Summary
        function renderIgSummary() {{
            const tbody = document.getElementById('igSummaryBody');
            tbody.innerHTML = data.ig_summary.map(row =>
                '<tr><td>' + row['Item Group'] + '</td><td class="number">' + fmt(row['Total Net DO']) + '</td><td class="number">' + fmtPct(row['% of Total']) + '</td></tr>'
            ).join('');
        }}

        // Render Category Summary
        function renderCatSummary() {{
            const tbody = document.getElementById('catSummaryBody');
            tbody.innerHTML = data.cat_summary.map(row =>
                '<tr><td>' + row['Category'] + '</td><td class="number">' + fmt(row['Total Net DO']) + '</td><td class="number">' + fmtPct(row['% of Total']) + '</td></tr>'
            ).join('');
        }}

        // Render Top Items
        function renderTopItems() {{
            const tbody = document.getElementById('topItemsBody');
            tbody.innerHTML = data.top_items.map(row =>
                '<tr><td>' + row['Item ID'] + '</td><td>' + row['Item Name'] + '</td><td>' + row['Item Group'] + '</td><td>' + row['Category'] + '</td><td class="number">' + fmt(row['Total Net DO']) + '</td></tr>'
            ).join('');
        }}

        // Render Top Distributors
        function renderTopDist() {{
            const tbody = document.getElementById('topDistBody');
            tbody.innerHTML = data.top_distributors.map(row =>
                '<tr><td>' + row['SALES_ZONE'] + '</td><td>' + row['DIST_NAME'] + '</td><td class="number">' + fmt(row['TOTAL_NET_DO']) + '</td></tr>'
            ).join('');
        }}

        // Charts
        function initCharts() {{
            // Daily Chart
            new Chart(document.getElementById('dailyChart'), {{
                type: 'bar',
                data: {{
                    labels: data.daily.map(d => d.date),
                    datasets: [{{
                        label: 'Total Net DO',
                        data: data.daily.map(d => d.total),
                        backgroundColor: 'rgba(30, 64, 175, 0.8)',
                        borderColor: 'rgb(30, 64, 175)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{ legend: {{ display: false }} }},
                    scales: {{ y: {{ beginAtZero: true }} }}
                }}
            }});

            // SG Chart
            const sgTop10 = data.sg_summary.slice(0, 10);
            new Chart(document.getElementById('sgChart'), {{
                type: 'bar',
                data: {{
                    labels: sgTop10.map(d => d['Selling Group']),
                    datasets: [{{
                        label: 'Total Net DO',
                        data: sgTop10.map(d => d['Total Net DO']),
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderColor: 'rgb(16, 185, 129)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y',
                    plugins: {{ legend: {{ display: false }} }},
                    scales: {{ x: {{ beginAtZero: true }} }}
                }}
            }});

            // IG Chart
            const igTop10 = data.ig_summary.slice(0, 10);
            new Chart(document.getElementById('igChart'), {{
                type: 'bar',
                data: {{
                    labels: igTop10.map(d => d['Item Group']),
                    datasets: [{{
                        label: 'Total Net DO',
                        data: igTop10.map(d => d['Total Net DO']),
                        backgroundColor: 'rgba(245, 158, 11, 0.8)',
                        borderColor: 'rgb(245, 158, 11)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y',
                    plugins: {{ legend: {{ display: false }} }},
                    scales: {{ x: {{ beginAtZero: true }} }}
                }}
            }});

            // Zone Chart
            const zoneTop10 = data.zone_summary.slice(0, 10);
            new Chart(document.getElementById('zoneChart'), {{
                type: 'bar',
                data: {{
                    labels: zoneTop10.map(d => d['Sales Zone']),
                    datasets: [{{
                        label: 'Total Net DO',
                        data: zoneTop10.map(d => d['Total Net DO']),
                        backgroundColor: 'rgba(139, 92, 246, 0.8)',
                        borderColor: 'rgb(139, 92, 246)',
                        borderWidth: 1
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: 'y',
                    plugins: {{ legend: {{ display: false }} }},
                    scales: {{ x: {{ beginAtZero: true }} }}
                }}
            }});
        }}

        // Initialize
        document.addEventListener('DOMContentLoaded', () => {{
            renderZoneSg();
            renderZoneIg();
            renderDaily();
            renderZoneSummary();
            renderSgSummary();
            renderIgSummary();
            renderCatSummary();
            renderTopItems();
            renderTopDist();
            initCharts();
        }});
    </script>
</body>
</html>'''

with open('Zone_Wise_Sales_Dashboard_11Dec2026.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("HTML dashboard created successfully!")