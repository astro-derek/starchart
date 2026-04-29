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
            # The previous output showed HIP field as "0001 00058 1" which might not match hip_main id
            # Let's see if we can extract a numeric HIP id or just find the row
            if len(fields) >= 3 and fields[2].strip():
                named_rows.append({
                    'RAW_HIP': fields[0].strip(),
                    'HIP_VAL': fields[1].strip(), # Let's assume field 1 might be the numeric HIP
                    'NAME': fields[2].strip()
                })
                if len(named_rows) == 20:
                    break
    print(f"First 20 named Tycho rows (first 3): {named_rows[:3]}")
    return named_rows

def match_hip(named_rows):
    hip_main_path = 'data/hip_main.dat'
    # Check if field[1] in hip_main matches either RAW_HIP or HIP_VAL
    potential_ids = set()
    for row in named_rows:
        if row['RAW_HIP']: potential_ids.add(row['RAW_HIP'])
        if row['HIP_VAL']: potential_ids.add(row['HIP_VAL'])
        
    matches = 0
    with open(hip_main_path, 'r', encoding='latin-1') as f:
        for line in f:
            fields = line.split('|')
            if len(fields) > 1:
                h_id = fields[1].strip()
                if h_id in potential_ids:
                    print(f"\nMatch for HIP {h_id}:")
                    for i, val in enumerate(fields):
                        v = val.strip()
                        if v:
                            print(f"  [{i}]: {v}")
                    matches += 1
                    if matches >= 3:
                        break

def scan_regex():
    hip_main_path = 'data/hip_main.dat'
    # Simplified regex to find Bayer/Flamsteed like strings anywhere
    # Bayer: Alp, Bet, etc.
    # Flamsteed: 1-3 digits + constellation
    constellations = "And|Ant|Aps|Aqr|Aql|Ara|Ari|Aur|Boo|Cae|Cam|Cnc|CVn|CMa|CMi|Cap|Car|Cas|Cen|Cep|Cet|Cha|Cir|Col|Com|CrA|CrB|Crv|Crt|Cru|Cyg|Del|Dor|Dra|Equ|Eri|For|Gem|Gru|Her|Hor|Hya|Hyi|Ind|Lac|Leo|LMi|Lep|Lib|Lup|Lyn|Lyr|Men|Mic|Mon|Mus|Nor|Oct|Oph|Ori|Pav|Peg|Per|Phe|Pic|Psc|PsA|Pup|Pyx|Ret|Sge|Sgr|Sco|Scl|Sct|Ser|Sex|Tau|Tel|Tri|TrA|Tuc|UMa|UMi|Vel|Vir|Vol|Vul"
    bayer_names = "Alp|Bet|Gam|Del|Eps|Zet|Eta|The|Iot|Kap|Lam|Mu|Nu|Xi|Omi|Pi|Rho|Sig|Tau|Ups|Phi|Chi|Psi|Ome"
    
    # Matching pattern: Name + optional number + optional space + 3-char constellation
    bayer_pat = re.compile(r'\b(' + bayer_names + r')\d*\s?(' + constellations + r')\b', re.I)
    flam_pat = re.compile(r'\b\d{1,3}\s?(' + constellations + r')\b', re.I)
    
    bayer_matches = []
    flam_matches = []
    
    with open(hip_main_path, 'r', encoding='latin-1') as f:
        for line in f:
            b_finds = bayer_pat.findall(line)
            f_finds = flam_pat.findall(line)
            if b_finds: bayer_matches.extend([" ".join(x) for x in b_finds])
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
