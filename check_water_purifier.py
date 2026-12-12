import pandas as pd
df = pd.read_excel("Zone wise DO report As Of 11th December'26.xlsx", sheet_name='Details')

# Check CLASS_NAME for water purifier/filter related items
print("Searching for water purifier/filter related items:")
water_items = df[df['CLASS_NAME'].str.contains('water|purif|filter|strainer|drinkit', case=False, na=False)]
print(water_items[['CLASS_CODE', 'CLASS_NAME', 'ITEM_GROUP', 'ITEM_ID', 'ITEM_NAME']].drop_duplicates().to_string())

# Also check if user codes could be in CLASS_CODE with different format
print("\n\nAll CLASS_CODE starting with RC604 (Pure group):")
pure_codes = df[df['CLASS_CODE'].astype(str).str.startswith('RC604')]
print(pure_codes[['CLASS_CODE', 'CLASS_NAME', 'ITEM_GROUP', 'ITEM_ID', 'ITEM_NAME']].drop_duplicates().to_string())

print("\n\nAll CLASS_CODE starting with RC206 (Prominent group):")
prom_codes = df[df['CLASS_CODE'].astype(str).str.startswith('RC206')]
print(prom_codes[['CLASS_CODE', 'CLASS_NAME', 'ITEM_GROUP', 'ITEM_ID', 'ITEM_NAME']].drop_duplicates().to_string())

# Check ITEM_ID format - could they be 8-digit codes?
print("\n\nITEM_ID range:", df['ITEM_ID'].min(), "-", df['ITEM_ID'].max())
print("ITEM_ID unique count:", df['ITEM_ID'].nunique())