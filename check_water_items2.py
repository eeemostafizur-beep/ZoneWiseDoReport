import pandas as pd

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Check for water purifier/filter items specifically by CLASS_NAME (more specific)
water_items = df[df['CLASS_NAME'].str.contains('Water|Filter|Drinkit|Pure|Jar|Pot', case=False, na=False)]
print('Water/Filter items by CLASS_NAME:')
for _, row in water_items[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP', 'CATEGORY', 'TOTAL_NET_DO']].drop_duplicates().iterrows():
    print(f"  ITEM_ID={row['ITEM_ID']}, ITEM_NAME={row['ITEM_NAME']}, CLASS_CODE={row['CLASS_CODE']}, CLASS_NAME={row['CLASS_NAME']}, SG={row['SELLING_GROUP']}, IG={row['ITEM_GROUP']}, CAT={row['CATEGORY']}, NET_DO={row['TOTAL_NET_DO']}")

print()
print('Total unique ITEM_IDs for water items:', water_items['ITEM_ID'].nunique())

# Also check CLASS_CODE that look like water purifier codes (RC604 for Pure, RC206 for Prominent)
print("\n\nItems with CLASS_CODE starting with RC604 (Pure) or RC206 (Prominent):")
pure_prom = df[df['CLASS_CODE'].str.startswith('RC604') | df['CLASS_CODE'].str.startswith('RC206')]
for _, row in pure_prom[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP', 'CATEGORY', 'TOTAL_NET_DO']].drop_duplicates().iterrows():
    print(f"  ITEM_ID={row['ITEM_ID']}, ITEM_NAME={row['ITEM_NAME']}, CLASS_CODE={row['CLASS_CODE']}, CLASS_NAME={row['CLASS_NAME']}, SG={row['SELLING_GROUP']}, IG={row['ITEM_GROUP']}, CAT={row['CATEGORY']}, NET_DO={row['TOTAL_NET_DO']}")

print()
print('Total unique ITEM_IDs for RC604/RC206:', pure_prom['ITEM_ID'].nunique())