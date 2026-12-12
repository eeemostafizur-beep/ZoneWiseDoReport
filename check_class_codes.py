import pandas as pd
df = pd.read_excel("Zone wise DO report As Of 11th December'26.xlsx", sheet_name='Details')

# Check CLASS_CODE values
print("Unique CLASS_CODE values (first 30):")
print(df['CLASS_CODE'].unique()[:30])

print("\nCLASS_CODE with Pure/Prominent ITEM_GROUP:")
pure_prom = df[df['ITEM_GROUP'].isin(['Pure', 'Prominent'])]
print(pure_prom[['CLASS_CODE', 'CLASS_NAME', 'ITEM_GROUP', 'ITEM_ID', 'ITEM_NAME']].drop_duplicates().to_string())

# Also check Summary sheet
df_sum = pd.read_excel("Zone wise DO report As Of 11th December'26.xlsx", sheet_name='Summary')
print("\n\nSummary sheet columns:", list(df_sum.columns))
print("Summary shape:", df_sum.shape)