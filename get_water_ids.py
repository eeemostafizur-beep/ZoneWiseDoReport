import pandas as pd

df = pd.read_excel('Zone wise DO report As Of 11th December\x2726.xlsx', sheet_name='Details')

# Check specific CLASS_CODEs for water purifier/filter
codes = ['RC6040454', 'RC2060474', 'RC6040451', 'RC2060611', 'RC2030611', 'RC2020611']
for code in codes:
    items = df[df['CLASS_CODE'] == code]
    if len(items) > 0:
        for _, row in items[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP', 'CATEGORY', 'TOTAL_NET_DO']].drop_duplicates().iterrows():
            print(f'ITEM_ID={row["ITEM_ID"]}, ITEM_NAME={row["ITEM_NAME"]}, CLASS_CODE={row["CLASS_CODE"]}, CLASS_NAME={row["CLASS_NAME"]}, SG={row["SELLING_GROUP"]}, IG={row["ITEM_GROUP"]}, CAT={row["CATEGORY"]}, NET_DO={row["TOTAL_NET_DO"]}')
    else:
        print(f'No items found for CLASS_CODE={code}')

# Also get all items with CATEGORY "Water Filter"
print("\n--- All items with CATEGORY = Water Filter ---")
water_filter = df[df['CATEGORY'] == 'Water Filter']
for _, row in water_filter[['ITEM_ID', 'ITEM_NAME', 'CLASS_CODE', 'CLASS_NAME', 'SELLING_GROUP', 'ITEM_GROUP', 'CATEGORY', 'TOTAL_NET_DO']].drop_duplicates().iterrows():
    print(f'ITEM_ID={row["ITEM_ID"]}, ITEM_NAME={row["ITEM_NAME"]}, CLASS_CODE={row["CLASS_CODE"]}, CLASS_NAME={row["CLASS_NAME"]}, SG={row["SELLING_GROUP"]}, IG={row["ITEM_GROUP"]}, CAT={row["CATEGORY"]}, NET_DO={row["TOTAL_NET_DO"]}')