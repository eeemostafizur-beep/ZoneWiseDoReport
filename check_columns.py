import pandas as pd
df = pd.read_excel("Zone wise DO report As Of 11th December'26.xlsx", sheet_name='Details')
print('Columns:', list(df.columns))
print()
print('First 3 rows:')
print(df.head(3).to_string())