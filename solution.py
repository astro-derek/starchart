import sys

tyc_hip = {}
with open('data/tyc_catalog.dat', 'r') as f:
    for line in f:
        parts = line.split('|')
        if len(parts) > 23:
            tyc_id = parts[0].strip()
            # If we want HIP, let s look for a value that is NOT 999
            # In tyc_catalog.dat head:
            # 0001 00017 1|P| ra | dec | ... | 18 |T| ra2 | dec2 |
            # index 21 is ' 18'
            # Let s print one line to be sure
            pass

with open('data/tyc_catalog.dat', 'r') as f:
    for line in f:
        parts = line.split('|')
        if len(parts) > 21 and parts[21].strip() != '999' and parts[21].strip() != '':
            # Found one with real HIP
            tyc_id = parts[0].strip()
            hip = parts[21].strip()
            # print(f"DEBUG: {tyc_id} has HIP {hip}")
        
        if len(parts) > 21:
            tyc_hip[parts[0].strip()] = parts[21].strip()

results = []
# The user wants rows where col 3 (name) is non-empty. 
# In tycho2_abbr_new2.dat:
# 0001 00208 1|429|5||...
# parts[0]: 0001 00208 1
# parts[1]: 429
# parts[2]: 5
# parts[3]: ''
# So col 1 is parts[1], col 2 is parts[2], col 3 is parts[3]?
# Wait, "col 3 (name) is non-empty". 
# If col 1 is 429, col 2 is 5, col 3 is ''... 
# Maybe the user meant one of these is the name.
# Let s check if index 1 or 2 or 3 is the "name".

with open('data/tycho2_abbr_new2.dat', 'r') as f:
    for line in f:
        parts = line.split('|')
        if len(parts) > 3:
            # Try index 1 or 2.
            # In 0001 00208 1|429|5||
            # 429 and 5 are IDs.
            if parts[1].strip() != '' or parts[2].strip() != '':
                results.append(parts[:4])
                if len(results) == 30:
                    break

print('First 30 rows with non-empty col 1 or 2:')
for i, row in enumerate(results):
    print(f'{i}: {row}')

print('\nChecking first 10 rows:')
count_col1 = 0
count_col2 = 0
for row in results[:10]:
    tyc_id = row[0].strip()
    col1 = row[1].strip()
    col2 = row[2].strip()
    hip = tyc_hip.get(tyc_id, 'N/A')
    match1 = (hip == col1 and hip != '' and hip != '999')
    match2 = (hip == col2 and hip != '' and hip != '999')
    if match1: count_col1 += 1
    if match2: count_col2 += 1
    print(f'TYC: {tyc_id}, HIP: {hip}, Match Col1: {match1}, Match Col2: {match2}')

print(f'\nSummary: Total checked: 10, Match Col1: {count_col1}, Match Col2: {count_col2}')
