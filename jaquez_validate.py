"""
Jaquez Validation - Following Marc's Spec Exactly

Compare our results to Marc's expected values and identify discrepancies.
"""

import csv
import numpy as np
from glob import glob


def ecdf_transform(x):
    """ECDF transform exactly as Marc specifies: tiedrank / n"""
    x = np.array(x, dtype=float)
    n = len(x)
    if n == 0:
        return np.array([])

    # tiedrank: average rank for tied values
    order = x.argsort()
    ranks = np.zeros(n)
    ranks[order] = np.arange(1, n + 1)  # 1-indexed like MATLAB

    # Handle ties by averaging
    for i in range(n):
        val = x[i]
        mask = x == val
        ranks[i] = ranks[mask].mean()

    return (ranks / n) * 100  # Marc's formula: r / n * 100


def load_season(filepath, year, is_current=False):
    """Load a season with Marc's filtering."""
    players = []

    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                g = float(row.get('G', 0))
                mp = float(row.get('MP', 0))

                # Marc's filters
                if is_current:
                    if g < 5 or mp < 10:
                        continue
                else:
                    if g < 20 or mp < 10:
                        continue

                # Detect format: are stats totals or per-game?
                # If FGA < 30 and G > 20, stats are likely per-game already
                fga_raw = float(row.get('FGA', 0))

                if fga_raw < 50 and g > 5:
                    # Stats are already per-game (current season format)
                    players.append({
                        'name': row['Player'],
                        'year': year,
                        'g': g,
                        'mp': mp,
                        'fga': fga_raw,
                        'fta': float(row.get('FTA', 0)),
                        'ast': float(row.get('AST', 0)),
                        'tov': float(row.get('TOV', 0)),
                        'stl': float(row.get('STL', 0)),
                        'blk': float(row.get('BLK', 0)),
                        'drb': float(row.get('DRB', 0)),
                    })
                else:
                    # Stats are totals (historical format)
                    players.append({
                        'name': row['Player'],
                        'year': year,
                        'g': g,
                        'mp': mp,
                        'fga': fga_raw / g if g > 0 else 0,
                        'fta': float(row.get('FTA', 0)) / g if g > 0 else 0,
                        'ast': float(row.get('AST', 0)) / g if g > 0 else 0,
                        'tov': float(row.get('TOV', 0)) / g if g > 0 else 0,
                        'stl': float(row.get('STL', 0)) / g if g > 0 else 0,
                        'blk': float(row.get('BLK', 0)) / g if g > 0 else 0,
                        'drb': float(row.get('DRB', 0)) / g if g > 0 else 0,
                    })
            except (ValueError, KeyError):
                continue

    return players


def compute_axes(players):
    """Compute 4-axis model per Marc's spec."""
    # Raw values
    for p in players:
        p['raw_off'] = p['fga'] + 0.44 * p['fta']
        p['raw_play'] = p['ast'] - 0.5 * p['tov']
        p['raw_def'] = p['stl'] + p['blk']
        p['raw_reb'] = p['drb']

    # ECDF transform
    raw_off = np.array([p['raw_off'] for p in players])
    raw_play = np.array([p['raw_play'] for p in players])
    raw_def = np.array([p['raw_def'] for p in players])
    raw_reb = np.array([p['raw_reb'] for p in players])

    pct_off = ecdf_transform(raw_off)
    pct_play = ecdf_transform(raw_play)
    pct_def = ecdf_transform(raw_def)
    pct_reb = ecdf_transform(raw_reb)

    for i, p in enumerate(players):
        p['off'] = pct_off[i]
        p['play'] = pct_play[i]
        p['def'] = pct_def[i]
        p['reb'] = pct_reb[i]
        p['radar'] = (p['off'] + p['play'] + p['def'] + p['reb']) / 4

    return players


def main():
    print("=" * 75)
    print("  JAQUEZ VALIDATION - Checking Against Marc's Spec")
    print("=" * 75)
    print()

    # Load all years
    data_dir = 'data/nba'
    all_players = []

    print("LOADING DATA (Marc's filters: Historical G>=20, Current G>=5, all MP>=10):")
    print("-" * 75)

    # Historical seasons (2013-2024)
    for year in range(2013, 2025):
        filepath = f'{data_dir}/nba_stats_{year}_regular.csv'
        try:
            players = load_season(filepath, year, is_current=False)
            if players:
                players = compute_axes(players)
                all_players.extend(players)
                print(f"  {year}: {len(players)} players")
        except FileNotFoundError:
            pass

    # Current season (2025)
    current_files = [
        f'{data_dir}/25-26 nba stats for eybl.csv',
        f'{data_dir}/nba_stats_2025_regular.csv',
    ]

    for filepath in current_files:
        try:
            players = load_season(filepath, 2025, is_current=True)
            if players:
                players = compute_axes(players)
                all_players.extend(players)
                print(f"  2025: {len(players)} players (current season)")
                break
        except FileNotFoundError:
            continue

    print(f"\n  TOTAL: {len(all_players)} player-seasons")
    print()

    # Find Jaquez
    print("JAQUEZ DATA:")
    print("-" * 75)

    jaquez = sorted(
        [p for p in all_players if 'jaquez' in p['name'].lower()],
        key=lambda x: x['year']
    )

    if not jaquez:
        print("  ERROR: Jaquez not found!")
        return

    print(f"  Found {len(jaquez)} seasons\n")
    print(f"  {'Year':<6} {'MP':<6} {'Off':<6} {'Play':<6} {'Def':<6} {'Reb':<6} {'Radar':<6}")
    for p in jaquez:
        print(f"  {p['year']:<6} {p['mp']:<6.1f} {p['off']:<6.1f} {p['play']:<6.1f} {p['def']:<6.1f} {p['reb']:<6.1f} {p['radar']:<6.1f}")

    print()

    # Year-over-year changes
    print("YEAR-OVER-YEAR CHANGES:")
    print("-" * 75)

    if len(jaquez) >= 2:
        for i in range(1, len(jaquez)):
            delta = jaquez[i]['radar'] - jaquez[i-1]['radar']
            print(f"  Yr{i} -> Yr{i+1}: {delta:+.1f} Radar")

    print()

    # Compare to Marc's expected values
    print("COMPARISON TO MARC'S EXPECTED VALUES:")
    print("-" * 75)

    marc_expected = {
        1: {'radar': 47, 'note': 'Yr1'},
        2: {'radar': 52, 'note': 'Yr2'},
        3: {'radar': 60, 'note': 'Yr3'},
    }

    print(f"  {'Year':<6} {'Our Radar':<12} {'Marc Expected':<15} {'Diff':<10}")
    for i, p in enumerate(jaquez, 1):
        if i in marc_expected:
            expected = marc_expected[i]['radar']
            diff = p['radar'] - expected
            print(f"  Yr{i:<4} {p['radar']:<12.1f} {expected:<15} {diff:+.1f}")

    print()

    # Calculate Years in League and find benchmark
    print("BENCHMARK (Yr5 Rotation Players, 20+ MPG):")
    print("-" * 75)

    # Build years in league
    player_first_year = {}
    for p in all_players:
        name = p['name'].lower().split('\\')[0].strip()
        if name not in player_first_year:
            player_first_year[name] = p['year']
        else:
            player_first_year[name] = min(player_first_year[name], p['year'])

    for p in all_players:
        name = p['name'].lower().split('\\')[0].strip()
        p['years_in_league'] = p['year'] - player_first_year[name] + 1

    # Year 5, 20+ MPG
    yr5_rotation = [p for p in all_players if p['years_in_league'] == 5 and p['mp'] >= 20]

    print(f"  n = {len(yr5_rotation)} players\n")

    if yr5_rotation:
        avg_off = np.mean([p['off'] for p in yr5_rotation])
        avg_play = np.mean([p['play'] for p in yr5_rotation])
        avg_def = np.mean([p['def'] for p in yr5_rotation])
        avg_reb = np.mean([p['reb'] for p in yr5_rotation])
        avg_radar = np.mean([p['radar'] for p in yr5_rotation])

        print(f"  Avg Off:   {avg_off:.1f}")
        print(f"  Avg Play:  {avg_play:.1f}")
        print(f"  Avg Def:   {avg_def:.1f}")
        print(f"  Avg Reb:   {avg_reb:.1f}")
        print(f"  Avg Radar: {avg_radar:.1f}")

        # Compare Jaquez Yr3 to benchmark
        if len(jaquez) >= 3:
            jj_yr3 = jaquez[2]
            print(f"\n  Jaquez Yr3 vs Benchmark:")
            print(f"    Jaquez Radar: {jj_yr3['radar']:.1f}")
            print(f"    Benchmark:    {avg_radar:.1f}")
            print(f"    Difference:   {jj_yr3['radar'] - avg_radar:+.1f}")

    print()

    # Model fit for current year
    print("MODEL FIT (Current Year):")
    print("-" * 75)

    current_players = [p for p in all_players if p['year'] == 2025]

    if current_players:
        X = np.column_stack([
            [p['off'] for p in current_players],
            [p['play'] for p in current_players],
            [p['def'] for p in current_players],
            [p['reb'] for p in current_players],
        ])
        y = np.array([p['mp'] for p in current_players])
        radar = np.array([p['radar'] for p in current_players])

        # Simple OLS
        X_with_intercept = np.column_stack([np.ones(len(y)), X])
        coeffs, _, _, _ = np.linalg.lstsq(X_with_intercept, y, rcond=None)
        y_pred = X_with_intercept @ coeffs

        ss_res = np.sum((y - y_pred)**2)
        ss_tot = np.sum((y - np.mean(y))**2)
        r2 = 1 - ss_res / ss_tot

        r_radar = np.corrcoef(radar, y)[0, 1]

        print(f"  n = {len(current_players)} players")
        print(f"  R² = {r2:.4f} ({r2*100:.1f}%)")
        print(f"  Radar -> MP correlation: r = {r_radar:.4f}")
        print()
        print(f"  Marc expected: R² ~ 45-55%, r ~ 0.65")
        print(f"  Difference: R² {(r2 - 0.50)*100:+.1f}%, r {r_radar - 0.65:+.3f}")

    print()

    # Summary of discrepancies
    print("=" * 75)
    print("  DISCREPANCY SUMMARY")
    print("=" * 75)
    print()

    print("ISSUES FOUND:")
    print("-" * 75)

    issues = []

    # Check radar values
    if len(jaquez) >= 3:
        if abs(jaquez[0]['radar'] - 47) > 10:
            issues.append(f"Yr1 Radar: Got {jaquez[0]['radar']:.1f}, expected ~47")
        if abs(jaquez[1]['radar'] - 52) > 10:
            issues.append(f"Yr2 Radar: Got {jaquez[1]['radar']:.1f}, expected ~52")
        if abs(jaquez[2]['radar'] - 60) > 10:
            issues.append(f"Yr3 Radar: Got {jaquez[2]['radar']:.1f}, expected ~60")

        # Check for growth pattern
        if jaquez[1]['radar'] < jaquez[0]['radar']:
            issues.append(f"Yr1->Yr2 shows DIP ({jaquez[0]['radar']:.1f} -> {jaquez[1]['radar']:.1f}), Marc expected growth")
    elif len(jaquez) == 2:
        issues.append(f"Only found 2 seasons for Jaquez (expected 3)")

    if issues:
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("  No major discrepancies found!")

    print()

    # Key insight
    print("KEY INSIGHT:")
    print("-" * 75)

    if len(jaquez) >= 3:
        print("  Jaquez's trajectory in our model:")
        print(f"    Yr1: Radar {jaquez[0]['radar']:.1f}")
        print(f"    Yr2: Radar {jaquez[1]['radar']:.1f} ({jaquez[1]['radar'] - jaquez[0]['radar']:+.1f})")
        print(f"    Yr3: Radar {jaquez[2]['radar']:.1f} ({jaquez[2]['radar'] - jaquez[1]['radar']:+.1f})")

        # The real story
        if jaquez[1]['radar'] < jaquez[0]['radar'] and jaquez[2]['radar'] > jaquez[1]['radar']:
            print()
            print("  PATTERN: Classic U-curve (dip then recovery)")
            print("  This CONTRADICTS Marc's expected smooth growth (47->52->60)")
        elif jaquez[2]['radar'] > jaquez[1]['radar'] > jaquez[0]['radar']:
            print()
            print("  PATTERN: Smooth growth (consistent improvement)")
            print("  This MATCHES Marc's expectation")

    print()


if __name__ == '__main__':
    main()
