"""
PCA Exploration - Higher Dimensional Analysis of EYBL Player Stats

Run: source venv/bin/activate && python pca_explore.py

Requires: pip install scikit-learn

Purpose:
  - Discover latent statistical dimensions beyond the hand-crafted 4-axis model
  - Understand factor loadings (what stats cluster together)
  - Validate whether 4 dimensions are sufficient or if we're missing signal
  - Compare PCA components to hand-crafted axes
"""

import csv
import numpy as np

try:
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
except ImportError:
    print("ERROR: scikit-learn required")
    print("Run: pip install scikit-learn")
    exit(1)


# =============================================================================
# DATA LOADING
# =============================================================================

def load_data(filepath='data/eybl_stats_2025.csv', min_games=2, min_mpg=5.0):
    """Load and filter player data, return per-game stats."""

    players = []

    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            g = int(row['G'])
            mp = float(row['MP'])
            mpg = mp / g if g > 0 else 0

            # Filter criteria
            if g < min_games or mpg < min_mpg:
                continue

            # Per-game stats (all numeric columns)
            player = {
                'name': row['Player'],
                'team': row['Team'],
                'season': row['Season'],
                'games': g,
                'mpg': mpg,
                # Per-game rates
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

            # Derived stats
            player['fg_pct'] = player['fg'] / player['fga'] if player['fga'] > 0 else 0
            player['ft_pct'] = player['ft'] / player['fta'] if player['fta'] > 0 else 0
            player['ast_tov'] = player['ast'] / player['tov'] if player['tov'] > 0 else player['ast']
            player['orb'] = player['trb'] - player['drb']  # Offensive rebounds

            players.append(player)

    return players


# =============================================================================
# PCA ANALYSIS
# =============================================================================

def run_pca(players):
    """Run PCA on all available stats."""

    # Features to include (all per-game stats + derived)
    feature_names = [
        'fga', 'fta', 'ast', 'tov', 'stl', 'blk',
        'drb', 'fg', 'ft', '3p', 'trb', 'orb',
        'fg_pct', 'ft_pct', 'ast_tov'
    ]

    # Build feature matrix
    X = np.array([[p[f] for f in feature_names] for p in players])

    # Standardize (PCA requires this - mean=0, std=1)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Run PCA
    pca = PCA()
    pca.fit(X_scaled)

    return pca, feature_names, X_scaled, scaler


def print_loadings_matrix(pca, feature_names, n_components=6):
    """Print factor loadings as a matrix - no interpretation, just numbers."""

    print("=" * 100)
    print("  FACTOR LOADINGS MATRIX")
    print("=" * 100)
    print()

    n_comp = min(n_components, len(pca.components_))

    # Header row
    header = f"  {'Feature':<10}"
    for i in range(n_comp):
        header += f"   PC{i+1}  "
    print(header)

    # Variance row
    var_row = f"  {'(var %)':<10}"
    for i in range(n_comp):
        var_row += f"  {pca.explained_variance_ratio_[i]*100:5.1f}%"
    print(var_row)
    print("  " + "-" * (10 + 8 * n_comp))

    # Each feature row
    for j, feat in enumerate(feature_names):
        row = f"  {feat:<10}"
        for i in range(n_comp):
            loading = pca.components_[i, j]
            row += f"  {loading:+.3f}"
        print(row)

    print()

    # Cumulative variance
    cumvar = np.cumsum(pca.explained_variance_ratio_)
    print("  CUMULATIVE VARIANCE:")
    print("  " + "-" * 50)
    for i in range(n_comp):
        print(f"    PC1-{i+1}: {cumvar[i]*100:.1f}%")

    print()
    return pca.components_, pca.explained_variance_ratio_


def compare_to_axes(pca, feature_names):
    """Compare PCA components to our hand-crafted 4 axes."""

    print("\n" + "=" * 80)
    print("  COMPARISON: PCA vs HAND-CRAFTED AXES")
    print("=" * 80)

    print("""
  Our 4-axis model:
    - Offensive:   FGA + 0.44*FTA    (shot volume)
    - Playmaking:  AST - 0.5*TOV     (net creation)
    - Defense:     STL + BLK         (active disruption)
    - Rebounding:  DRB               (boards)

  PCA components are orthogonal by construction. Let's see how they map:
""")

    # Create synthetic "axis loadings" for comparison
    axes = {
        'Offensive': {'fga': 1.0, 'fta': 0.44},
        'Playmaking': {'ast': 1.0, 'tov': -0.5},
        'Defense': {'stl': 1.0, 'blk': 1.0},
        'Rebounding': {'drb': 1.0},
    }

    print("  AXIS-COMPONENT ALIGNMENT:")
    print("  " + "-" * 60)
    print()

    for axis_name, axis_loadings in axes.items():
        print(f"  {axis_name}:")

        for pc_idx in range(min(4, len(pca.components_))):
            pc_loadings = pca.components_[pc_idx]

            # Compute alignment (dot product of normalized vectors)
            alignment = 0
            for feat, weight in axis_loadings.items():
                feat_idx = feature_names.index(feat)
                alignment += weight * pc_loadings[feat_idx]

            bar_len = int(abs(alignment) * 20)
            direction = "+" if alignment > 0 else "-"
            bar = direction * bar_len
            print(f"    vs PC{pc_idx+1}: {alignment:+.3f}  [{bar:<20}]")
        print()


def find_player_extremes(players, pca, X_scaled, feature_names, n_top=5):
    """Find players at extremes of each principal component."""

    print("\n" + "=" * 80)
    print("  PLAYER EXTREMES BY COMPONENT")
    print("=" * 80)
    print()
    print("  Who scores highest/lowest on each PCA dimension?")
    print()

    # Transform players to PC space
    X_pca = pca.transform(X_scaled)

    for pc_idx in range(min(4, X_pca.shape[1])):
        scores = X_pca[:, pc_idx]
        var_pct = pca.explained_variance_ratio_[pc_idx] * 100

        print(f"  PC{pc_idx+1} ({var_pct:.1f}% variance):")

        # Top loadings for context
        loadings = pca.components_[pc_idx]
        top_feats = np.argsort(np.abs(loadings))[::-1][:3]
        feat_desc = ", ".join([f"{feature_names[i]}({loadings[i]:+.2f})" for i in top_feats])
        print(f"    Key features: {feat_desc}")
        print()

        # Highest scores
        top_idx = np.argsort(scores)[::-1][:n_top]
        print(f"    HIGH (positive direction):")
        for i, idx in enumerate(top_idx):
            p = players[idx]
            print(f"      {i+1}. {p['name'][:25]:<25} ({p['season']}) Score: {scores[idx]:+.2f}")

        # Lowest scores
        bottom_idx = np.argsort(scores)[:n_top]
        print(f"    LOW (negative direction):")
        for i, idx in enumerate(bottom_idx):
            p = players[idx]
            print(f"      {i+1}. {p['name'][:25]:<25} ({p['season']}) Score: {scores[idx]:+.2f}")
        print()


def app_considerations():
    """Print considerations for using PCA in an app."""

    print("\n" + "=" * 80)
    print("  APP CONSIDERATIONS: PCA vs HAND-CRAFTED AXES")
    print("=" * 80)

    print("""
  FOR A USER-FACING APP:

  HAND-CRAFTED AXES (your current 4-axis model):
    + Interpretable: "Offensive score of 85" means something
    + Stable: Same formula works across seasons, new data
    + Domain-valid: Basketball experts can validate
    + Actionable: "Work on playmaking" is clear feedback
    - May miss latent structure
    - Formulas are subjective choices

  PCA COMPONENTS:
    + Data-driven: Captures actual variance structure
    + Optimal: Maximizes explained variance per component
    + Discovers hidden patterns (efficiency, versatility)
    - Abstract: "PC2 score of 1.3" means nothing to users
    - Unstable: Loadings change with new data
    - Rotation arbitrary: PC1/PC2 could swap with more data
    - Requires fitting: Need reference population

  RECOMMENDED HYBRID APPROACH:

    1. FRONT-END (user-facing):
       - Keep the 4-axis radar for visualization
       - Interpretable, stable, actionable

    2. BACK-END (analytics):
       - Use PCA for similarity search ("players like X")
       - Use PCA for clustering (player archetypes)
       - Use PCA for anomaly detection (unusual profiles)
       - Don't expose raw PC scores to users

    3. VALIDATION:
       - Compare PCA components to your axes
       - If PC1 ≈ Offensive, your model captures the main signal
       - If PC5 has high variance and doesn't map to any axis,
         you might be missing a dimension

  IMPLEMENTATION FOR APP:

    Option A: Pre-computed loadings (stable)
      - Fit PCA once on large historical dataset
      - Freeze loadings, use them to transform new players
      - Rebuild loadings annually or when data drifts

    Option B: Per-season PCA (adaptive)
      - Fit PCA per season (like your percentile ranks)
      - More accurate within-season, but loadings shift
      - Harder to compare across seasons

    Option C: Incremental PCA
      - Update loadings as new data arrives
      - Complex, may drift over time
""")


# =============================================================================
# MAIN
# =============================================================================

def main():
    print(__doc__)

    # Load data
    print("Loading data...")
    players = load_data()
    print(f"Loaded {len(players)} players (after filtering)")
    print()

    # Run PCA
    pca, feature_names, X_scaled, scaler = run_pca(players)

    # Show results
    print_loadings_matrix(pca, feature_names)
    compare_to_axes(pca, feature_names)
    find_player_extremes(players, pca, X_scaled, feature_names)
    app_considerations()

    # Summary
    print("\n" + "=" * 80)
    print("  SUMMARY")
    print("=" * 80)
    cumvar = np.cumsum(pca.explained_variance_ratio_)
    n_90 = np.argmax(cumvar >= 0.90) + 1
    n_95 = np.argmax(cumvar >= 0.95) + 1

    print(f"""
  Total features: {len(feature_names)}
  Components for 90% variance: {n_90}
  Components for 95% variance: {n_95}

  YOUR 4 AXES CAPTURE: {cumvar[3]*100:.1f}% of variance (if aligned with PC1-4)

  KEY QUESTIONS TO ANSWER:

    1. Do PCA components align with your 4 axes?
       → If yes, your model is well-designed
       → If no, explore what PCA is capturing that you're not

    2. How many components explain 90% variance?
       → If 4: Your axis count is right
       → If 6+: Consider adding axes

    3. What does PC5 (and beyond) capture?
       → If it's noise, stop at 4
       → If it's meaningful (e.g., efficiency), consider adding it
""")


if __name__ == '__main__':
    main()
