import pandas as pd
import numpy as np

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Create comprehensive Excel workbook with multiple sheets
with pd.ExcelWriter('Zone_Wise_Sales_Report_11Dec2026.xlsx', engine='openpyxl') as writer:

    # 1. Zone x Selling Group
    pivot_sg = df.pivot_table(
        values='TOTAL_NET_DO', index='SALES_ZONE', columns='SELLING_GROUP',
        aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total'
    )
    # Sort zones by grand total descending
    pivot_sg = pivot_sg.sort_values('Grand Total', ascending=False)
    pivot_sg.to_excel(writer, sheet_name='Zone x Selling Group')

    # 2. Zone x Item Group
    pivot_ig = df.pivot_table(
        values='TOTAL_NET_DO', index='SALES_ZONE', columns='ITEM_GROUP',
        aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total'
    )
    pivot_ig = pivot_ig.sort_values('Grand Total', ascending=False)
    pivot_ig.to_excel(writer, sheet_name='Zone x Item Group')

    # 3. Zone x Category (Top 20 categories)
    pivot_cat = df.pivot_table(
        values='TOTAL_NET_DO', index='SALES_ZONE', columns='CATEGORY',
        aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total'
    )
    # Keep only top 20 categories + Grand Total
    cat_totals = pivot_cat.loc['Grand Total'].sort_values(ascending=False)
    top_cats = cat_totals.head(21).index.tolist()  # top 20 + Grand Total
    pivot_cat = pivot_cat[top_cats]
    pivot_cat = pivot_cat.sort_values('Grand Total', ascending=False)
    pivot_cat.to_excel(writer, sheet_name='Zone x Top Categories')

    # 4. Daily Trend
    daily = df.groupby('DO_DATE')['TOTAL_NET_DO'].sum().reset_index()
    daily.columns = ['Date', 'Total Net DO']
    daily.to_excel(writer, sheet_name='Daily Trend', index=False)

    # 5. Selling Group Summary
    sg_summary = df.groupby('SELLING_GROUP')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
    sg_summary.columns = ['Selling Group', 'Total Net DO']
    sg_summary['% of Total'] = (sg_summary['Total Net DO'] / sg_summary['Total Net DO'].sum() * 100).round(2)
    sg_summary.to_excel(writer, sheet_name='Selling Group Summary', index=False)

    # 6. Item Group Summary
    ig_summary = df.groupby('ITEM_GROUP')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
    ig_summary.columns = ['Item Group', 'Total Net DO']
    ig_summary['% of Total'] = (ig_summary['Total Net DO'] / ig_summary['Total Net DO'].sum() * 100).round(2)
    ig_summary.to_excel(writer, sheet_name='Item Group Summary', index=False)

    # 7. Category Summary
    cat_summary = df.groupby('CATEGORY')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
    cat_summary.columns = ['Category', 'Total Net DO']
    cat_summary['% of Total'] = (cat_summary['Total Net DO'] / cat_summary['Total Net DO'].sum() * 100).round(2)
    cat_summary.to_excel(writer, sheet_name='Category Summary', index=False)

    # 8. Zone Summary
    zone_summary = df.groupby('SALES_ZONE')['TOTAL_NET_DO'].sum().sort_values(ascending=False).reset_index()
    zone_summary.columns = ['Sales Zone', 'Total Net DO']
    zone_summary['% of Total'] = (zone_summary['Total Net DO'] / zone_summary['Total Net DO'].sum() * 100).round(2)
    zone_summary.to_excel(writer, sheet_name='Zone Summary', index=False)

    # 9. Top Distributors by Zone
    dist_zone = df.pivot_table(
        values='TOTAL_NET_DO', index=['SALES_ZONE', 'DIST_NAME'],
        aggfunc='sum', fill_value=0
    ).reset_index()
    dist_zone = dist_zone.sort_values(['SALES_ZONE', 'TOTAL_NET_DO'], ascending=[True, False])
    dist_zone.to_excel(writer, sheet_name='Distributor x Zone', index=False)

    # 10. Top Items Overall
    item_summary = df.groupby(['ITEM_ID', 'ITEM_NAME', 'ITEM_GROUP', 'CATEGORY'])['TOTAL_NET_DO'].sum().reset_index()
    item_summary = item_summary.sort_values('TOTAL_NET_DO', ascending=False).head(100)
    item_summary.columns = ['Item ID', 'Item Name', 'Item Group', 'Category', 'Total Net DO']
    item_summary.to_excel(writer, sheet_name='Top 100 Items', index=False)

print("Excel workbook created successfully!")

# Also output some key stats
print(f"\nTotal Zones: {df['SALES_ZONE'].nunique()}")
print(f"Total Selling Groups: {df['SELLING_GROUP'].nunique()}")
print(f"Total Item Groups: {df['ITEM_GROUP'].nunique()}")
print(f"Total Categories: {df['CATEGORY'].nunique()}")
print(f"Total Distributors: {df['DIST_NAME'].nunique()}")
print(f"Total Items: {df['ITEM_NAME'].nunique()}")
print(f"Grand Total Net DO: {df['TOTAL_NET_DO'].sum():,.3f}")