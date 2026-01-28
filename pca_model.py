"""
PCA-Based Radar Model - Using Data-Driven Axes

Run: source venv/bin/activate && python pca_model.py [section]

Sections:
  1 or loadings   - PCA factor loadings (the "formulas")
  2 or regression - Linear regression with PCA components
  3 or profiles   - Player profile predictions
  4 or compare    - PCA vs Hand-Crafted comparison
  all             - Run all sections
"""

import csv
import sys
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# =============================================================================
# DATA LOADING & PCA
# =============================================================================

def load_and_fit_pca(filepath='data/eybl_stats_2025.csv', min_games=2, min_mpg=0.0):
    """Load data, fit PCA, return players with PC scores."""

    players = []
    feature_names = ['fga', 'fta', 'ast', 'tov', 'stl', 'blk', 'drb',
                     'fg', 'ft', '3p', 'trb', 'orb', 'fg_pct', 'ft_pct', 'ast_tov']

    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            g = int(row['G'])
            mp = float(row['MP'])
            mpg = mp / g if g > 0 else 0

            if g < min_games or mpg < min_mpg:
                continue

            player = {
                'name': row['Player'],
                'team': row['Team'],
                'season': row['Season'],
                'games': g,
                'mpg': mpg,
                'fga': int(row['FGA']) / g,
                'fta': int(row['FTA']) / g,
                'ast': int(row['AST']) / g,
                'tov': int(row['TOV']) / g,
                'stl': int(row['STL']) / g,
                'blk': int(row['BLK']) / g,
                'drb': int(row['DRB']) / g,
                'fg': int(row['FG']) / g,
                'ft': int(row['FT']) / g,
                '3p': int(row['3P']) / g,
                'trb': int(row['TRB']) / g,
            }
            player['orb'] = player['trb'] - player['drb']
            player['fg_pct'] = player['fg'] / player['fga'] if player['fga'] > 0 else 0
            player['ft_pct'] = player['ft'] / player['fta'] if player['fta'] > 0 else 0
            player['ast_tov'] = player['ast'] / player['tov'] if player['tov'] > 0 else player['ast']

            players.append(player)

    # Build feature matrix
    X = np.array([[p[f] for f in feature_names] for p in players])

    # Standardize
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Fit PCA
    pca = PCA()
    X_pca = pca.fit_transform(X_scaled)

    # Add PC scores to players
    for i, p in enumerate(players):
        p['pc1'] = X_pca[i, 0]
        p['pc2'] = X_pca[i, 1]
        p['pc3'] = X_pca[i, 2]
        p['pc4'] = X_pca[i, 3]

    return players, pca, feature_names, scaler


def percentile_rank(x):
    """Percentile Rank = Average Rank / N"""
    x = np.array(x)
    n = len(x)
    if n == 0:
        return np.array([])
    order = x.argsort()
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(n)
    for i in range(n):
        val = x[i]
        mask = x == val
        ranks[i] = ranks[mask].mean()
    return (ranks + 1) / n * 100


def linear_regression(X, y):
    """OLS regression: y = Xb + e"""
    X = np.column_stack([np.ones(len(y)), X])
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    y_pred = X @ coeffs
    residuals = y - y_pred
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return r2, coeffs, residuals, y_pred


# =============================================================================
# SECTION 1: PCA LOADINGS (THE "FORMULAS")
# =============================================================================

def section_loadings(pca, feature_names):
    print("=" * 80)
    print("  SECTION 1: PCA FACTOR LOADINGS")
    print("=" * 80)

    print("""
  Instead of hand-crafted formulas, PCA derives axes from the data.
  Each component is a weighted sum of all standardized variables.
  """)

    print("  FACTOR LOADINGS MATRIX:")
    print("  " + "-" * 70)
    print()

    header = f"  {'Feature':<10}"
    for i in range(4):
        header += f"     PC{i+1}"
    print(header)

    var_row = f"  {'(var %)':<10}"
    for i in range(4):
        var_row += f"   {pca.explained_variance_ratio_[i]*100:5.1f}"
    print(var_row)
    print("  " + "-" * 50)

    for j, feat in enumerate(feature_names):
        row = f"  {feat:<10}"
        for i in range(4):
            loading = pca.components_[i, j]
            row += f"  {loading:+.3f}"
        print(row)

    print()
    cumvar = np.cumsum(pca.explained_variance_ratio_)
    print(f"  PC1-4 cumulative variance: {cumvar[3]*100:.1f}%")

    print("""
  HOW TO READ:

    PC1 = +0.38(fga) + 0.32(fta) + 0.28(ast) + ... (standardized)

  A player's PC1 score is high when they have high values on variables
  with positive loadings AND low values on variables with negative loadings.

  INTERPRETATION (bipolar):

    PC1: General production (all positive) - volume across the board
    PC2: Big (+orb,+trb,+blk) vs Guard (-3p,-ast)
    PC3: Free throw style (+ft,+fta,+ft_pct) vs FG efficiency (-fg_pct,-fg)
    PC4: Ball security (+ast_tov,+ast,-tov)
    """)


# =============================================================================
# SECTION 2: REGRESSION WITH PCA COMPONENTS
# =============================================================================

def section_regression(players):
    print("=" * 80)
    print("  SECTION 2: LINEAR REGRESSION (PCA COMPONENTS)")
    print("=" * 80)

    # Build arrays
    mpg = np.array([p['mpg'] for p in players])
    pc1 = np.array([p['pc1'] for p in players])
    pc2 = np.array([p['pc2'] for p in players])
    pc3 = np.array([p['pc3'] for p in players])
    pc4 = np.array([p['pc4'] for p in players])

    X = np.column_stack([pc1, pc2, pc3, pc4])

    # Raw PCA scores regression
    r2_raw, coeffs_raw, residuals_raw, y_pred_raw = linear_regression(X, mpg)

    print(f"""
  MODEL (raw PCA scores):

    Minutes = b0 + b1*PC1 + b2*PC2 + b3*PC3 + b4*PC4

  FITTED COEFFICIENTS:

    b0 (intercept): {coeffs_raw[0]:+.3f}
    b1 (PC1):       {coeffs_raw[1]:+.3f}
    b2 (PC2):       {coeffs_raw[2]:+.3f}
    b3 (PC3):       {coeffs_raw[3]:+.3f}
    b4 (PC4):       {coeffs_raw[4]:+.3f}

  R² = {r2_raw*100:.1f}%
  Residual σ = {np.std(residuals_raw):.2f} minutes
    """)

    # Now with percentile-ranked PCA scores
    pc1_pct = percentile_rank(pc1)
    pc2_pct = percentile_rank(pc2)
    pc3_pct = percentile_rank(pc3)
    pc4_pct = percentile_rank(pc4)

    X_pct = np.column_stack([pc1_pct, pc2_pct, pc3_pct, pc4_pct])
    r2_pct, coeffs_pct, residuals_pct, y_pred_pct = linear_regression(X_pct, mpg)

    print(f"""  MODEL (percentile-ranked PCA scores, 0-100):

    Minutes = b0 + b1*PC1% + b2*PC2% + b3*PC3% + b4*PC4%

  FITTED COEFFICIENTS:

    b0 (intercept): {coeffs_pct[0]:+.3f}
    b1 (PC1%):      {coeffs_pct[1]:+.4f}
    b2 (PC2%):      {coeffs_pct[2]:+.4f}
    b3 (PC3%):      {coeffs_pct[3]:+.4f}
    b4 (PC4%):      {coeffs_pct[4]:+.4f}

  R² = {r2_pct*100:.1f}%
  Residual σ = {np.std(residuals_pct):.2f} minutes

  IMPACT OF 50th → 99th PERCENTILE:

    PC1: 49 × {coeffs_pct[1]:.4f} = {49*coeffs_pct[1]:+.1f} minutes
    PC2: 49 × {coeffs_pct[2]:.4f} = {49*coeffs_pct[2]:+.1f} minutes
    PC3: 49 × {coeffs_pct[3]:.4f} = {49*coeffs_pct[3]:+.1f} minutes
    PC4: 49 × {coeffs_pct[4]:.4f} = {49*coeffs_pct[4]:+.1f} minutes
    """)

    # Correlations
    corr_pc1 = np.corrcoef(pc1, mpg)[0, 1]
    corr_pc2 = np.corrcoef(pc2, mpg)[0, 1]
    corr_pc3 = np.corrcoef(pc3, mpg)[0, 1]
    corr_pc4 = np.corrcoef(pc4, mpg)[0, 1]

    print(f"""  CORRELATIONS WITH MINUTES:

    PC1 ↔ MPG: {corr_pc1:+.3f}
    PC2 ↔ MPG: {corr_pc2:+.3f}
    PC3 ↔ MPG: {corr_pc3:+.3f}
    PC4 ↔ MPG: {corr_pc4:+.3f}
    """)

    return coeffs_pct


# =============================================================================
# SECTION 3: PLAYER PROFILES
# =============================================================================

def section_profiles(players, coeffs_pct):
    print("=" * 80)
    print("  SECTION 3: PLAYER PROFILES (TOP/BOTTOM BY COMPONENT)")
    print("=" * 80)

    def predict(pc1, pc2, pc3, pc4):
        return coeffs_pct[0] + coeffs_pct[1]*pc1 + coeffs_pct[2]*pc2 + coeffs_pct[3]*pc3 + coeffs_pct[4]*pc4

    # Compute percentile ranks
    pc1_raw = np.array([p['pc1'] for p in players])
    pc2_raw = np.array([p['pc2'] for p in players])
    pc3_raw = np.array([p['pc3'] for p in players])
    pc4_raw = np.array([p['pc4'] for p in players])
    mpg = np.array([p['mpg'] for p in players])

    pc1_pct = percentile_rank(pc1_raw)
    pc2_pct = percentile_rank(pc2_raw)
    pc3_pct = percentile_rank(pc3_raw)
    pc4_pct = percentile_rank(pc4_raw)

    for i, p in enumerate(players):
        p['pc1_pct'] = pc1_pct[i]
        p['pc2_pct'] = pc2_pct[i]
        p['pc3_pct'] = pc3_pct[i]
        p['pc4_pct'] = pc4_pct[i]
        p['pred_mpg'] = predict(pc1_pct[i], pc2_pct[i], pc3_pct[i], pc4_pct[i])
        p['residual'] = p['mpg'] - p['pred_mpg']

    print(f"\n  {'Player':<25} {'PC1%':>6} {'PC2%':>6} {'PC3%':>6} {'PC4%':>6} │ {'Pred':>6} {'Actual':>6} {'Resid':>6}")
    print("  " + "-" * 85)

    # Top 10 by predicted minutes
    print("\n  TOP 10 BY PREDICTED MINUTES:")
    sorted_pred = sorted(players, key=lambda p: p['pred_mpg'], reverse=True)[:10]
    for p in sorted_pred:
        print(f"  {p['name'][:25]:<25} {p['pc1_pct']:>6.1f} {p['pc2_pct']:>6.1f} {p['pc3_pct']:>6.1f} {p['pc4_pct']:>6.1f} │ {p['pred_mpg']:>6.1f} {p['mpg']:>6.1f} {p['residual']:>+6.1f}")

    # Biggest positive residuals (undervalued by model)
    print("\n  BIGGEST POSITIVE RESIDUALS (actual > predicted):")
    sorted_resid = sorted(players, key=lambda p: p['residual'], reverse=True)[:10]
    for p in sorted_resid:
        print(f"  {p['name'][:25]:<25} {p['pc1_pct']:>6.1f} {p['pc2_pct']:>6.1f} {p['pc3_pct']:>6.1f} {p['pc4_pct']:>6.1f} │ {p['pred_mpg']:>6.1f} {p['mpg']:>6.1f} {p['residual']:>+6.1f}")

    # Biggest negative residuals (overvalued by model)
    print("\n  BIGGEST NEGATIVE RESIDUALS (actual < predicted):")
    sorted_resid = sorted(players, key=lambda p: p['residual'])[:10]
    for p in sorted_resid:
        print(f"  {p['name'][:25]:<25} {p['pc1_pct']:>6.1f} {p['pc2_pct']:>6.1f} {p['pc3_pct']:>6.1f} {p['pc4_pct']:>6.1f} │ {p['pred_mpg']:>6.1f} {p['mpg']:>6.1f} {p['residual']:>+6.1f}")

    # Hypothetical profiles
    print("\n  HYPOTHETICAL PROFILES:")
    print("  " + "-" * 60)
    baseline = predict(50, 50, 50, 50)
    profiles = [
        ("Average (50/50/50/50)", 50, 50, 50, 50),
        ("Elite PC1 (99/50/50/50)", 99, 50, 50, 50),
        ("Elite PC2 (50/99/50/50)", 50, 99, 50, 50),
        ("Elite PC3 (50/50/99/50)", 50, 50, 99, 50),
        ("Elite PC4 (50/50/50/99)", 50, 50, 50, 99),
        ("All elite (99/99/99/99)", 99, 99, 99, 99),
        ("All poor (1/1/1/1)", 1, 1, 1, 1),
    ]

    print(f"\n  {'Profile':<30} {'PC1%':>6} {'PC2%':>6} {'PC3%':>6} {'PC4%':>6} │ {'Pred':>6} {'Δ':>6}")
    print("  " + "-" * 75)
    for name, pc1, pc2, pc3, pc4 in profiles:
        pred = predict(pc1, pc2, pc3, pc4)
        diff = pred - baseline
        diff_str = f"+{diff:.1f}" if diff > 0 else f"{diff:.1f}"
        print(f"  {name:<30} {pc1:>6} {pc2:>6} {pc3:>6} {pc4:>6} │ {pred:>6.1f} {diff_str:>6}")


# =============================================================================
# SECTION 4: PCA vs HAND-CRAFTED COMPARISON
# =============================================================================

def section_compare(players, pca, feature_names):
    print("=" * 80)
    print("  SECTION 4: PCA vs HAND-CRAFTED COMPARISON")
    print("=" * 80)

    # Compute hand-crafted axes
    for p in players:
        p['off_raw'] = p['fga'] + 0.44 * p['fta']
        p['play_raw'] = p['ast'] - 0.5 * p['tov']
        p['def_raw'] = p['stl'] + p['blk']
        p['reb_raw'] = p['drb']

    off_raw = np.array([p['off_raw'] for p in players])
    play_raw = np.array([p['play_raw'] for p in players])
    def_raw = np.array([p['def_raw'] for p in players])
    reb_raw = np.array([p['reb_raw'] for p in players])
    mpg = np.array([p['mpg'] for p in players])

    off_pct = percentile_rank(off_raw)
    play_pct = percentile_rank(play_raw)
    def_pct = percentile_rank(def_raw)
    reb_pct = percentile_rank(reb_raw)

    # Hand-crafted regression
    X_hand = np.column_stack([off_pct, play_pct, def_pct, reb_pct])
    r2_hand, coeffs_hand, resid_hand, _ = linear_regression(X_hand, mpg)

    # PCA regression (percentile)
    pc1_raw = np.array([p['pc1'] for p in players])
    pc2_raw = np.array([p['pc2'] for p in players])
    pc3_raw = np.array([p['pc3'] for p in players])
    pc4_raw = np.array([p['pc4'] for p in players])

    pc1_pct = percentile_rank(pc1_raw)
    pc2_pct = percentile_rank(pc2_raw)
    pc3_pct = percentile_rank(pc3_raw)
    pc4_pct = percentile_rank(pc4_raw)

    X_pca = np.column_stack([pc1_pct, pc2_pct, pc3_pct, pc4_pct])
    r2_pca, coeffs_pca, resid_pca, _ = linear_regression(X_pca, mpg)

    print(f"""
  ┌────────────────────────┬─────────────────┬─────────────────┐
  │ Metric                 │ Hand-Crafted    │ PCA (PC1-4)     │
  ├────────────────────────┼─────────────────┼─────────────────┤
  │ R²                     │ {r2_hand*100:>6.1f}%         │ {r2_pca*100:>6.1f}%         │
  │ Residual σ             │ {np.std(resid_hand):>6.2f} min      │ {np.std(resid_pca):>6.2f} min      │
  │ Variance explained     │ N/A (designed)  │ {np.sum(pca.explained_variance_ratio_[:4])*100:>6.1f}%         │
  └────────────────────────┴─────────────────┴─────────────────┘

  COEFFICIENTS (on percentile scale 0-100):

  Hand-Crafted:
    Intercept:   {coeffs_hand[0]:+.3f}
    Offensive:   {coeffs_hand[1]:+.4f}  (50→99: {49*coeffs_hand[1]:+.1f} min)
    Playmaking:  {coeffs_hand[2]:+.4f}  (50→99: {49*coeffs_hand[2]:+.1f} min)
    Defense:     {coeffs_hand[3]:+.4f}  (50→99: {49*coeffs_hand[3]:+.1f} min)
    Rebounding:  {coeffs_hand[4]:+.4f}  (50→99: {49*coeffs_hand[4]:+.1f} min)

  PCA:
    Intercept:   {coeffs_pca[0]:+.3f}
    PC1:         {coeffs_pca[1]:+.4f}  (50→99: {49*coeffs_pca[1]:+.1f} min)
    PC2:         {coeffs_pca[2]:+.4f}  (50→99: {49*coeffs_pca[2]:+.1f} min)
    PC3:         {coeffs_pca[3]:+.4f}  (50→99: {49*coeffs_pca[3]:+.1f} min)
    PC4:         {coeffs_pca[4]:+.4f}  (50→99: {49*coeffs_pca[4]:+.1f} min)
    """)

    # Correlation between axes
    print("  CORRELATION BETWEEN HAND-CRAFTED AND PCA AXES:")
    print("  " + "-" * 50)
    print()
    print(f"  {'':>12}    PC1     PC2     PC3     PC4")
    axes = [('Offensive', off_pct), ('Playmaking', play_pct), ('Defense', def_pct), ('Rebounding', reb_pct)]
    pcs = [pc1_pct, pc2_pct, pc3_pct, pc4_pct]

    for name, ax in axes:
        row = f"  {name:>12}"
        for pc in pcs:
            corr = np.corrcoef(ax, pc)[0, 1]
            row += f"  {corr:+.3f}"
        print(row)

    print("""
  INTERPRETATION:

  If hand-crafted axes correlate strongly with specific PCs, they're
  capturing similar dimensions. If not, they may be:
    - Combining multiple PCA dimensions
    - Missing variance that PCA captures
    - Capturing something orthogonal to max-variance directions
    """)


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("Loading data and fitting PCA...")
    players, pca, feature_names, scaler = load_and_fit_pca()
    print(f"Loaded {len(players)} players\n")

    sections = {
        '1': lambda: section_loadings(pca, feature_names),
        'loadings': lambda: section_loadings(pca, feature_names),
        '2': lambda: section_regression(players),
        'regression': lambda: section_regression(players),
        '3': lambda: section_profiles(players, section_regression(players) if len(sys.argv) < 2 or sys.argv[1] != '3' else None),
        'profiles': lambda: section_profiles(players, section_regression(players)),
        '4': lambda: section_compare(players, pca, feature_names),
        'compare': lambda: section_compare(players, pca, feature_names),
    }

    if len(sys.argv) < 2:
        print(__doc__)
        return

    arg = sys.argv[1].lower()

    if arg == 'all':
        section_loadings(pca, feature_names)
        print("\n")
        coeffs = section_regression(players)
        print("\n")
        section_profiles(players, coeffs)
        print("\n")
        section_compare(players, pca, feature_names)
    elif arg in ['3', 'profiles']:
        # Need coefficients first
        print("(Computing regression coefficients first...)\n")
        coeffs = section_regression(players)
        print("\n")
        section_profiles(players, coeffs)
    elif arg in sections:
        sections[arg]()
    else:
        print(f"Unknown section: {arg}")
        print("Use: 1, 2, 3, 4, loadings, regression, profiles, compare, or all")


if __name__ == '__main__':
    main()
