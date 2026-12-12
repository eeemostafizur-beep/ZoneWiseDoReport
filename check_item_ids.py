import pandas as pd
df = pd.read_excel("Zone wise DO report As Of 11th December'26.xlsx", sheet_name='Details')

# Check if the user's 14 item codes exist in ITEM_ID
user_codes = ['10026001', '10026002', '10026003', '10026004', '10026005', '10026006', '10026007',
              '10026008', '10026009', '10026010', '10026011', '10026012', '10026013', '10026014']

print("Checking user codes in ITEM_ID:")
for code in user_codes:
    matches = df[df['ITEM_ID'].astype(str) == str(code)]
    if len(matches) > 0:
        print(f"  {code}: FOUND - {matches['ITEM_NAME'].iloc[0]} (Group: {matches['ITEM_GROUP'].iloc[0]})")
    else:
        print(f"  {code}: NOT FOUND")

# Also check unique item groups
print("\nUnique Item Groups:", df['ITEM_GROUP'].unique())
print("\nUnique Selling Groups:", df['SELLING_GROUP'].unique())
print("\nSample ITEM_IDs:", df['ITEM_ID'].unique()[:20])