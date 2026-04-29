import re
from collections import Counter

def analyze_hip_main():
    hip_main_path = 'data/hip_main.dat'
    field_counts = Counter()
    with open(hip_main_path, 'r', encoding='latin-1') as f:
        for line in f:
            fields = line.split('|')
            field_counts[len(fields)] += 1
    print(f"hip_main.dat field count distribution: {dict(field_counts)}")

def get_tycho_named():
    tycho_path = 'data/tycho2_abbr_new2.dat'
    named_rows = []
    with open(tycho_path, 'r', encoding='latin-1') as f:
        for line in f:
            fields = line.split('|')
            if len(fields) >= 3 and fields[2].strip():
                named_rows.append({'HIP': fields[0].strip(), 'NAME': fields[2].strip()})
                if len(named_rows) == 20:
                    break
    print(f"First 20 named Tycho rows: {named_rows}")
    return named_rows

def match_hip(named_rows):
    hip_main_path = 'data/hip_main.dat'
    hip_ids = {row['HIP'] for row in named_rows if row['HIP']}
    matches = 0
    with open(hip_main_path, 'r', encoding='latin-1') as f:
        for line in f:
            fields = line.split('|')
            if len(fields) > 1 and fields[1].strip() in hip_ids:
                print(f"\nMatch for HIP {fields[1].strip()}:")
                for i, val in enumerate(fields):
                    v = val.strip()
                    if v:
                        print(f"  [{i}]: {v}")
                matches += 1
                if matches >= 3:
                    break

def scan_regex():
    hip_main_path = 'data/hip_main.dat'
    # Bayer: (Alp|Bet|...) followed by optional digit and 3-char constellation
    # Flamsteed: 1-2 digits followed by 3-char constellation
    bayer_pat = re.compile(r'(Alp|Bet|Gam|Del|Eps|Zet|Eta|The|Iot|Kap|Lam|Mu|Nu|Xi|Omi|Pi|Rho|Sig|Tau|Ups|Phi|Chi|Psi|Ome)\s?\d?\s?[A-Z][a-z]{2}')
    flam_pat = re.compile(r'\d{1,2}\s?[A-Z][a-z]{2}')
    
    bayer_matches = []
    flam_matches = []
    
    with open(hip_main_path, 'r', encoding='latin-1') as f:
        for line in f:
            b_finds = bayer_pat.findall(line)
            f_finds = flam_pat.findall(line)
            if b_finds: bayer_matches.extend(b_finds)
            if f_finds: flam_matches.extend(f_finds)
            
    print(f"\nBayer matches total: {len(bayer_matches)}")
    print(f"Bayer examples: {list(set(bayer_matches))[:10]}")
    print(f"Flamsteed matches total: {len(flam_matches)}")
    print(f"Flamsteed examples: {list(set(flam_matches))[:10]}")

if __name__ == "__main__":
    analyze_hip_main()
    named = get_tycho_named()
    match_hip(named)
    scan_regex()
