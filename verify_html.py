with open('Zone_Wise_Sales_Report_20261212_120103.html', 'r') as f:
    content = f.read()

print('Ends with </html>:', content.strip().endswith('</html>'))
print('Length:', len(content))

tabs = ['overview', 'zone-sg', 'zone-ig', 'zone-cat', 'daily', 'sg-summary', 'ig-summary', 'cat-summary', 'zone-summary', 'dist-zone', 'top-items']
for tab in tabs:
    print(f'Tab {tab}:', f'data-tab="{tab}"' in content)