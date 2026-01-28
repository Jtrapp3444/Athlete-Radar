"""
Cross-League Player Linking: EYBL → NBA

Identifies players who appear in both datasets and enables
transition analysis.

Run: python link_leagues.py
"""

import json
import re
from collections import defaultdict


def clean_name(name):
    """Normalize player name for matching."""
    # Lowercase
    name = name.lower().strip()
    # Remove suffixes like Jr., III, etc.
    name = re.sub(r'\s+(jr\.?|sr\.?|ii|iii|iv)$', '', name, flags=re.IGNORECASE)
    # Remove special characters
    name = re.sub(r'[^\w\s]', '', name)
    # Collapse whitespace
    name = re.sub(r'\s+', ' ', name)
    return name


def load_model_data(filepath):
    """Load model JSON."""
    with open(filepath) as f:
        return json.load(f)


def main():
    print("=" * 75)
    print("  CROSS-LEAGUE PLAYER LINKING: EYBL → NBA")
    print("=" * 75)
    print()

    # Load both models
    try:
        eybl_data = load_model_data('model_data.json')
    except FileNotFoundError:
        print("ERROR: model_data.json not found. Run: python run.py")
        return

    try:
        nba_data = load_model_data('nba_model_data.json')
    except FileNotFoundError:
        print("ERROR: nba_model_data.json not found. Run: python nba_run.py")
        return

    eybl_players = eybl_data['players']
    nba_players = nba_data['players']

    print(f"EYBL: {len(eybl_players)} player-seasons ({eybl_data['seasons'][0]} to {eybl_data['seasons'][-1]})")
    print(f"NBA:  {len(nba_players)} player-seasons ({nba_data['seasons'][0]} to {nba_data['seasons'][-1]})")
    print()

    # Build NBA name lookup (by cleaned name -> list of seasons)
    nba_by_name = defaultdict(list)
    for p in nba_players:
        cname = clean_name(p['name'])
        nba_by_name[cname].append(p)

    # Find EYBL players in NBA
    print("SEARCHING FOR EYBL PLAYERS IN NBA:")
    print("-" * 75)

    matches = []
    unique_eybl_names = set()

    for ep in eybl_players:
        cname = clean_name(ep['name'])

        if cname in unique_eybl_names:
            continue  # Already checked this player
        unique_eybl_names.add(cname)

        if cname in nba_by_name:
            nba_records = nba_by_name[cname]
            matches.append({
                'name': ep['name'],
                'clean_name': cname,
                'eybl_seasons': [p['season'] for p in eybl_players if clean_name(p['name']) == cname],
                'nba_seasons': [p['season'] for p in nba_records],
                'eybl_data': [p for p in eybl_players if clean_name(p['name']) == cname],
                'nba_data': nba_records,
            })

    print(f"  Unique EYBL players: {len(unique_eybl_names)}")
    print(f"  Found in NBA: {len(matches)}")
    print()

    if matches:
        print("MATCHED PLAYERS:")
        print("-" * 75)
        for m in sorted(matches, key=lambda x: x['name']):
            eybl_str = ', '.join(m['eybl_seasons'])
            nba_str = ', '.join(sorted(set(m['nba_seasons'])))
            print(f"  {m['name']}")
            print(f"    EYBL: {eybl_str}")
            print(f"    NBA:  {nba_str}")
            print()

        # Profile comparison for matched players
        print("=" * 75)
        print("PROFILE COMPARISONS (Latest EYBL → Latest NBA):")
        print("-" * 75)

        for m in matches[:5]:  # Top 5
            # Get latest EYBL and NBA seasons
            eybl_latest = sorted(m['eybl_data'], key=lambda x: x['season'])[-1]
            nba_latest = sorted(m['nba_data'], key=lambda x: x['season'])[-1]

            print(f"\n{m['name']}")
            print(f"  EYBL {eybl_latest['season']} ({eybl_latest['team']}):")
            print(f"    Off={eybl_latest['off']:.0f}  Play={eybl_latest['play']:.0f}  "
                  f"Def={eybl_latest['def']:.0f}  Reb={eybl_latest['reb']:.0f}  "
                  f"Radar={eybl_latest['radar']:.1f}")

            print(f"  NBA {nba_latest['season']} ({nba_latest['team']}):")
            print(f"    Off={nba_latest['off']:.0f}  Play={nba_latest['play']:.0f}  "
                  f"Def={nba_latest['def']:.0f}  Reb={nba_latest['reb']:.0f}  "
                  f"Radar={nba_latest['radar']:.1f}")

            # Delta
            d_off = nba_latest['off'] - eybl_latest['off']
            d_play = nba_latest['play'] - eybl_latest['play']
            d_def = nba_latest['def'] - eybl_latest['def']
            d_reb = nba_latest['reb'] - eybl_latest['reb']
            d_radar = nba_latest['radar'] - eybl_latest['radar']

            print(f"  Delta (NBA - EYBL):")
            print(f"    Off={d_off:+.0f}  Play={d_play:+.0f}  "
                  f"Def={d_def:+.0f}  Reb={d_reb:+.0f}  "
                  f"Radar={d_radar:+.1f}")

    # Save linked data
    output = {
        'eybl_seasons': eybl_data['seasons'],
        'nba_seasons': nba_data['seasons'],
        'unique_eybl_players': len(unique_eybl_names),
        'matched_count': len(matches),
        'matches': [
            {
                'name': m['name'],
                'clean_name': m['clean_name'],
                'eybl_seasons': m['eybl_seasons'],
                'nba_seasons': m['nba_seasons'],
            }
            for m in matches
        ],
    }

    with open('linked_players.json', 'w') as f:
        json.dump(output, f, indent=2)

    print()
    print("=" * 75)
    print(f"SAVED: linked_players.json ({len(matches)} matches)")
    print("=" * 75)

    return matches


if __name__ == '__main__':
    main()
