import pandas as pd

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Get unique ITEM_IDs for water filter items
water_filter = df[df['CATEGORY'] == 'Water Filter']
unique_ids = water_filter[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP']].drop_duplicates()
for _, row in unique_ids.iterrows():
    print(f'{row["ITEM_ID"]}, {row["ITEM_NAME"]}, {row["CLASS_CODE"]}, {row["CLASS_NAME"]}, {row["SELLING_GROUP"]}, {row["ITEM_GROUP"]}')

# Also check RC2060474 (Filter Stand-Prominent)
filter_stand = df[df['CLASS_CODE'] == 'RC2060474']
print('\n--- Filter Stand-Prominent (RC2060474) ---')
unique_fs = filter_stand[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP']].drop_duplicates()
for _, row in unique_fs.iterrows():
    print(f'{row["ITEM_ID"]}, {row["ITEM_NAME"]}, {row["CLASS_CODE"]}, {row["CLASS_NAME"]}, {row["SELLING_GROUP"]}, {row["ITEM_GROUP"]}')

# Check Water Pot-Prominent
water_pot = df[df['CLASS_CODE'] == 'RC2060611']
print('\n--- Water Pot-Prominent (RC2060611) ---')
unique_wp = water_pot[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP']].drop_duplicates()
for _, row in unique_wp.iterrows():
    print(f'{row["ITEM_ID"]}, {row["ITEM_NAME"]}, {row["CLASS_CODE"]}, {row["CLASS_NAME"]}, {row["SELLING_GROUP"]}, {row["ITEM_GROUP"]}')