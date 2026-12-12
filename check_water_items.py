import pandas as pd

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Check for water purifier/filter items specifically by ITEM_NAME
water_items = df[df['ITEM_NAME'].str.contains('Water|Filter|Drinkit|Purifier|Jar|Pot', case=False, na=False)]
print('Water/Filter items by ITEM_NAME:')
for _, row in water_items[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP', 'CATEGORY', 'TOTAL_NET_DO']].drop_duplicates().iterrows():
    print(f"  ITEM_ID={row['ITEM_ID']}, ITEM_NAME={row['ITEM_NAME']}, CLASS_CODE={row['CLASS_CODE']}, CLASS_NAME={row['CLASS_NAME']}, SG={row['SELLING_GROUP']}, IG={row['ITEM_GROUP']}, CAT={row['CATEGORY']}, NET_DO={row['TOTAL_NET_DO']}")

print()
print('Total unique ITEM_IDs for water items:', water_items['ITEM_ID'].nunique())