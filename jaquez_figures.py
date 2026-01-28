"""
Jaquez Figures - Full Set Per Marc's Spec

Creates 7 figures for the Jaquez analysis.
FIXED: Historical files have per-game stats, not totals.
"""

import csv
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def normalize_name(name):
    """Normalize player name for matching - strip suffixes like Jr., Sr., III etc."""
    name = name.lower()
    # Handle backslash format (Lastname\\PLAYERID)
    name = name.split('\\')[0].strip()
    # Strip common suffixes
    for suffix in [' jr.', ' jr', ' sr.', ' sr', ' iii', ' ii', ' iv']:
        if name.endswith(suffix):
            name = name[:-len(suffix)]
    return name.strip()


def ecdf_transform(x):
    """ECDF transform: tiedrank / n * 100"""
    x = np.array(x, dtype=float)
    n = len(x)
    if n == 0:
        return np.array([])
    order = x.argsort()
    ranks = np.zeros(n)
    ranks[order] = np.arange(1, n + 1)
    for i in range(n):
        val = x[i]
        mask = x == val
        ranks[i] = ranks[mask].mean()
    return (ranks / n) * 100


def load_all_data():
    """Load all NBA data with Marc's filters."""
    data_dir = 'data/nba'
    all_players = []

    # Historical (G>=20) - STATS ARE ALREADY PER-GAME
    for year in range(2013, 2025):
        filepath = f'{data_dir}/nba_stats_{year}_regular.csv'
        try:
            with open(filepath, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        g = float(row.get('G', 0) or 0)
                        mp = float(row.get('MP', 0) or 0)
                    except ValueError:
                        continue

                    if g < 20 or mp < 10:
                        continue

                    # Stats are ALREADY per-game in these files
                    all_players.append({
                        'name': row['Player'],
                        'year': year,
                        'g': g,
                        'mp': mp,
                        'fga': float(row.get('FGA', 0) or 0),
                        'fta': float(row.get('FTA', 0) or 0),
                        'ast': float(row.get('AST', 0) or 0),
                        'tov': float(row.get('TOV', 0) or 0),
                        'stl': float(row.get('STL', 0) or 0),
                        'blk': float(row.get('BLK', 0) or 0),
                        'drb': float(row.get('DRB', 0) or 0),
                        'pos': row.get('Pos', ''),
                    })
        except FileNotFoundError:
            pass

    # Current season (G>=5, per-game stats)
    try:
        filepath = f'{data_dir}/25-26 nba stats for eybl.csv'
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    g = float(row.get('G', 0) or 0)
                    mp = float(row.get('MP', 0) or 0)
                except ValueError:
                    continue
                if g < 5 or mp < 10:
                    continue
                all_players.append({
                    'name': row['Player'],
                    'year': 2025,
                    'g': g,
                    'mp': mp,
                    'fga': float(row.get('FGA', 0) or 0),
                    'fta': float(row.get('FTA', 0) or 0),
                    'ast': float(row.get('AST', 0) or 0),
                    'tov': float(row.get('TOV', 0) or 0),
                    'stl': float(row.get('STL', 0) or 0),
                    'blk': float(row.get('BLK', 0) or 0),
                    'drb': float(row.get('DRB', 0) or 0),
                    'pos': row.get('Pos', ''),
                })
    except FileNotFoundError:
        pass

    # Compute axes per-season
    years = sorted(set(p['year'] for p in all_players))
    for year in years:
        season_players = [p for p in all_players if p['year'] == year]
        for p in season_players:
            p['raw_off'] = p['fga'] + 0.44 * p['fta']
            p['raw_play'] = p['ast'] - 0.5 * p['tov']
            p['raw_def'] = p['stl'] + p['blk']
            p['raw_reb'] = p['drb']

        raw_off = np.array([p['raw_off'] for p in season_players])
        raw_play = np.array([p['raw_play'] for p in season_players])
        raw_def = np.array([p['raw_def'] for p in season_players])
        raw_reb = np.array([p['raw_reb'] for p in season_players])

        pct_off = ecdf_transform(raw_off)
        pct_play = ecdf_transform(raw_play)
        pct_def = ecdf_transform(raw_def)
        pct_reb = ecdf_transform(raw_reb)

        for i, p in enumerate(season_players):
            p['off'] = pct_off[i]
            p['play'] = pct_play[i]
            p['def'] = pct_def[i]
            p['reb'] = pct_reb[i]
            p['radar'] = (p['off'] + p['play'] + p['def'] + p['reb']) / 4

    # Calculate years in league (use normalized names)
    player_first_year = {}
    for p in all_players:
        name = normalize_name(p['name'])
        if name not in player_first_year:
            player_first_year[name] = p['year']
        else:
            player_first_year[name] = min(player_first_year[name], p['year'])

    for p in all_players:
        name = normalize_name(p['name'])
        p['years_in_league'] = p['year'] - player_first_year[name] + 1

    return all_players


def find_player(players, name_query):
    """Find all seasons for a player."""
    matches = [p for p in players if name_query.lower() in p['name'].lower()]
    return sorted(matches, key=lambda x: x['year'])


def find_closest_trajectory(all_players, target, n=3):
    """Find players with closest 3-year trajectory to target."""
    if len(target) < 3:
        return []

    jj1, jj2, jj3 = target[0]['radar'], target[1]['radar'], target[2]['radar']

    # Group by player
    player_careers = {}
    for p in all_players:
        name = normalize_name(p['name'])
        if name not in player_careers:
            player_careers[name] = []
        player_careers[name].append(p)

    matches = []
    for name, seasons in player_careers.items():
        if 'jaquez' in name:
            continue
        seasons = sorted(seasons, key=lambda x: x['years_in_league'])

        # Need at least 3 years
        yr1 = [s for s in seasons if s['years_in_league'] == 1]
        yr2 = [s for s in seasons if s['years_in_league'] == 2]
        yr3 = [s for s in seasons if s['years_in_league'] == 3]

        if not yr1 or not yr2 or not yr3:
            continue

        p1, p2, p3 = yr1[0]['radar'], yr2[0]['radar'], yr3[0]['radar']
        dist = np.sqrt((p1-jj1)**2 + (p2-jj2)**2 + (p3-jj3)**2)

        matches.append({
            'name': seasons[0]['name'],
            'seasons': seasons,
            'distance': dist,
            'radars': [p1, p2, p3],
        })

    matches.sort(key=lambda x: x['distance'])
    return matches[:n]


def find_profile_twins(all_players, target_profile, threshold=25):
    """Find players with similar profile (within threshold distance)."""
    twins = []

    for p in all_players:
        if 'jaquez' in p['name'].lower():
            continue

        profile = [p['off'], p['play'], p['def'], p['reb']]
        dist = np.sqrt(sum((a-b)**2 for a, b in zip(profile, target_profile)))

        if dist <= threshold:
            twins.append({
                'name': p['name'],
                'year': p['year'],
                'years_in_league': p['years_in_league'],
                'profile': profile,
                'radar': p['radar'],
                'distance': dist,
            })

    return twins


def create_figure_1(jaquez, benchmark):
    """Figure 1: Jaquez Radar (4-Axis) - 3 years + benchmark"""
    fig = go.Figure()

    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']

    # Line styles per spec: Yr1=dash-dot, Yr2=dashed, Yr3=solid
    styles = ['dashdot', 'dash', 'solid']
    opacities = [0.5, 0.7, 1.0]
    widths = [2, 2.5, 3]
    colors = ['#3b82f6', '#3b82f6', '#dc2626']

    for i, p in enumerate(jaquez[:3]):
        vals = [p['off'], p['play'], p['def'], p['reb'], p['off']]
        r = [(v/100)**3 for v in vals]

        fig.add_trace(go.Scatterpolar(
            r=r, theta=theta,
            mode='lines+markers',
            name=f"Yr{i+1} ({p['year']})",
            line=dict(color=colors[i], width=widths[i], dash=styles[i]),
            marker=dict(size=6),
            opacity=opacities[i],
            fill='toself' if i == 2 else None,
            fillcolor='rgba(220, 38, 38, 0.1)' if i == 2 else None
        ))

    # Benchmark (gray dotted)
    bm_vals = [benchmark['off'], benchmark['play'], benchmark['def'], benchmark['reb'], benchmark['off']]
    bm_r = [(v/100)**3 for v in bm_vals]

    fig.add_trace(go.Scatterpolar(
        r=bm_r, theta=theta,
        mode='lines',
        name='Yr5 Benchmark',
        line=dict(color='gray', width=2, dash='dot'),
    ))

    fig.update_layout(
        title=dict(text='<b>Figure 1:</b> Jaquez 4-Axis Radar Evolution', x=0.5),
        polar=dict(radialaxis=dict(visible=False, range=[0, 1])),
        width=900, height=650,
        legend=dict(x=1.05, y=0.5)
    )

    return fig


def create_figure_2(jaquez, made_it_avg):
    """Figure 2: Career Progression Bar Chart"""
    fig = make_subplots(rows=1, cols=2,
                        subplot_titles=('Year-over-Year Radar Change', 'Absolute Radar Level'))

    years = ['Yr1', 'Yr2', 'Yr3']
    radars = [p['radar'] for p in jaquez[:3]]
    changes = [0, radars[1] - radars[0], radars[2] - radars[1]]

    # Left: Changes (Jaquez in red, "made it" avg in gray)
    fig.add_trace(go.Bar(
        x=['Yr1→2', 'Yr2→3'],
        y=changes[1:],
        name='Jaquez',
        marker_color='#dc2626',
        text=[f'{c:+.1f}' for c in changes[1:]],
        textposition='outside',
    ), row=1, col=1)

    fig.add_trace(go.Bar(
        x=['Yr1→2', 'Yr2→3'],
        y=[made_it_avg['yr1_to_yr2'], made_it_avg['yr2_to_yr3']],
        name='"Made It" Avg',
        marker_color='gray',
        text=[f"{made_it_avg['yr1_to_yr2']:+.1f}", f"{made_it_avg['yr2_to_yr3']:+.1f}"],
        textposition='outside',
    ), row=1, col=1)

    # Right: Levels
    fig.add_trace(go.Bar(
        x=years,
        y=radars,
        name='Jaquez',
        marker_color='#dc2626',
        text=[f'{r:.1f}' for r in radars],
        textposition='outside',
        showlegend=False
    ), row=1, col=2)

    fig.add_hline(y=made_it_avg['radar'], line_dash='dot', line_color='gray',
                  annotation_text=f'"Made It" Avg ({made_it_avg["radar"]:.1f})', row=1, col=2)

    fig.update_layout(
        title=dict(text='<b>Figure 2:</b> Career Progression', x=0.5),
        width=900, height=500,
        barmode='group'
    )

    return fig


def create_figure_3(jaquez, matches):
    """Figure 3: Closest Matches Trajectory"""
    fig = go.Figure()

    # Jaquez (thick red)
    jj_radars = [p['radar'] for p in jaquez[:3]]
    years = ['Yr1', 'Yr2', 'Yr3']

    fig.add_trace(go.Scatter(
        x=years, y=jj_radars,
        mode='lines+markers+text',
        name='Jaquez',
        line=dict(color='#dc2626', width=4),
        marker=dict(size=12, symbol='star'),
        text=[f'{r:.1f}' for r in jj_radars],
        textposition='top center'
    ))

    colors = ['#2563eb', '#22c55e', '#f59e0b']
    for i, m in enumerate(matches[:3]):
        # Extend to show career beyond yr3 if available
        career = sorted(m['seasons'], key=lambda x: x['years_in_league'])
        x_vals = [f'Yr{s["years_in_league"]}' for s in career]
        y_vals = [s['radar'] for s in career]

        fig.add_trace(go.Scatter(
            x=x_vals, y=y_vals,
            mode='lines+markers',
            name=f"{m['name'].split(chr(92))[0]} (d={m['distance']:.1f})",
            line=dict(color=colors[i], width=2),
            marker=dict(size=8),
        ))

    fig.update_layout(
        title=dict(text='<b>Figure 3:</b> Closest 3-Year Trajectory Matches', x=0.5),
        xaxis_title='Career Year',
        yaxis_title='Radar Score',
        width=900, height=650,
        legend=dict(x=1.02, y=0.5)
    )

    return fig


def create_figure_4(jaquez, avdija):
    """Figure 4: Jaquez vs Avdija Comparison"""
    fig = make_subplots(rows=1, cols=2,
                        specs=[[{"type": "polar"}, {"type": "polar"}]],
                        subplot_titles=('4-Axis Radar', '4-Axis Radar (Alternate View)'))

    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']

    # Jaquez Yr3 (solid red)
    if len(jaquez) >= 3:
        jj = jaquez[2]
        jj_vals = [jj['off'], jj['play'], jj['def'], jj['reb'], jj['off']]
        jj_r = [(v/100)**3 for v in jj_vals]

        fig.add_trace(go.Scatterpolar(
            r=jj_r, theta=theta,
            mode='lines+markers',
            name='Jaquez Yr3',
            line=dict(color='#dc2626', width=3),
            fill='toself',
            fillcolor='rgba(220, 38, 38, 0.1)'
        ), row=1, col=1)

        fig.add_trace(go.Scatterpolar(
            r=jj_r, theta=theta,
            mode='lines+markers',
            name='Jaquez Yr3',
            line=dict(color='#dc2626', width=3),
            showlegend=False
        ), row=1, col=2)

    # Avdija Yr3 (solid blue)
    av_yr3 = [s for s in avdija if s['years_in_league'] == 3]
    if av_yr3:
        av = av_yr3[0]
        av_vals = [av['off'], av['play'], av['def'], av['reb'], av['off']]
        av_r = [(v/100)**3 for v in av_vals]

        fig.add_trace(go.Scatterpolar(
            r=av_r, theta=theta,
            mode='lines+markers',
            name='Avdija Yr3',
            line=dict(color='#2563eb', width=3),
        ), row=1, col=1)

    # Avdija Yr4 (dashed blue)
    av_yr4 = [s for s in avdija if s['years_in_league'] == 4]
    if av_yr4:
        av = av_yr4[0]
        av_vals = [av['off'], av['play'], av['def'], av['reb'], av['off']]
        av_r = [(v/100)**3 for v in av_vals]

        fig.add_trace(go.Scatterpolar(
            r=av_r, theta=theta,
            mode='lines+markers',
            name='Avdija Yr4',
            line=dict(color='#2563eb', width=2, dash='dash'),
        ), row=1, col=2)

    fig.update_layout(
        title=dict(text='<b>Figure 4:</b> Jaquez vs Avdija Comparison', x=0.5),
        polar=dict(radialaxis=dict(visible=False, range=[0, 1])),
        polar2=dict(radialaxis=dict(visible=False, range=[0, 1])),
        width=900, height=500,
        legend=dict(x=1.02, y=0.5)
    )

    return fig


def create_figure_5(jaquez, all_players):
    """Figure 5: Closest 4-Axis Match by Career Year"""
    fig = make_subplots(rows=1, cols=2,
                        specs=[[{"type": "polar"}, {"type": "polar"}]],
                        subplot_titles=('Yr1 & Yr2 Closest', 'Yr3 & Yr4 Closest'))

    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']
    jj_profile = [jaquez[2]['off'], jaquez[2]['play'], jaquez[2]['def'], jaquez[2]['reb']]

    # Jaquez Yr3
    jj_vals = jj_profile + [jj_profile[0]]
    jj_r = [(v/100)**3 for v in jj_vals]

    fig.add_trace(go.Scatterpolar(
        r=jj_r, theta=theta,
        mode='lines+markers',
        name='Jaquez Yr3',
        line=dict(color='#dc2626', width=3),
    ), row=1, col=1)

    fig.add_trace(go.Scatterpolar(
        r=jj_r, theta=theta,
        mode='lines+markers',
        name='Jaquez Yr3',
        line=dict(color='#dc2626', width=3),
        showlegend=False
    ), row=1, col=2)

    colors = ['#22c55e', '#f59e0b', '#8b5cf6', '#6b7280']

    # Find closest for each career year
    for yr in [1, 2, 3, 4]:
        yr_players = [p for p in all_players if p['years_in_league'] == yr and p['mp'] >= 15]
        if not yr_players:
            continue

        best = None
        best_dist = float('inf')
        for p in yr_players:
            if 'jaquez' in p['name'].lower():
                continue
            profile = [p['off'], p['play'], p['def'], p['reb']]
            dist = np.sqrt(sum((a-b)**2 for a, b in zip(profile, jj_profile)))
            if dist < best_dist:
                best_dist = dist
                best = p

        if best:
            vals = [best['off'], best['play'], best['def'], best['reb'], best['off']]
            r = [(v/100)**3 for v in vals]
            col = 1 if yr <= 2 else 2

            fig.add_trace(go.Scatterpolar(
                r=r, theta=theta,
                mode='lines+markers',
                name=f"Yr{yr}: {best['name'].split(chr(92))[0]}",
                line=dict(color=colors[yr-1], width=2, dash='dash'),
            ), row=1, col=col)

    fig.update_layout(
        title=dict(text='<b>Figure 5:</b> Closest Profile Match by Career Year', x=0.5),
        polar=dict(radialaxis=dict(visible=False, range=[0, 1])),
        polar2=dict(radialaxis=dict(visible=False, range=[0, 1])),
        width=900, height=500,
        legend=dict(x=1.02, y=0.5)
    )

    return fig


def create_figure_7(twins):
    """Figure 7: Profile Twins Growth"""
    if not twins:
        return None

    # Calculate average growth for twins who have next year data
    fig = make_subplots(rows=1, cols=2,
                        specs=[[{"type": "xy"}, {"type": "polar"}]],
                        subplot_titles=('Profile Twin Distribution', 'Top 3 Closest Twins'))

    # Left: Distribution of twin distances
    distances = [t['distance'] for t in twins]
    fig.add_trace(go.Histogram(
        x=distances,
        nbinsx=10,
        marker_color='#3b82f6',
        name='Twin Distance'
    ), row=1, col=1)

    # Right: Top 3 radar
    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']
    colors = ['#22c55e', '#f59e0b', '#8b5cf6']

    sorted_twins = sorted(twins, key=lambda x: x['distance'])[:3]
    for i, t in enumerate(sorted_twins):
        vals = t['profile'] + [t['profile'][0]]
        r = [(v/100)**3 for v in vals]
        fig.add_trace(go.Scatterpolar(
            r=r, theta=theta,
            mode='lines+markers',
            name=f"{t['name'].split(chr(92))[0]} (d={t['distance']:.1f})",
            line=dict(color=colors[i], width=2),
        ), row=1, col=2)

    fig.update_layout(
        title=dict(text='<b>Figure 7:</b> Profile Twins (dist <= 25)', x=0.5),
        polar2=dict(radialaxis=dict(visible=False, range=[0, 1])),
        width=900, height=500,
        legend=dict(x=1.02, y=0.5)
    )

    return fig


def main():
    print("Loading data...")
    all_players = load_all_data()

    years = sorted(set(p['year'] for p in all_players))
    for year in years:
        n = len([p for p in all_players if p['year'] == year])
        print(f"  {year}: {n} players")

    print(f"\nTotal: {len(all_players)} player-seasons")

    # Find players
    jaquez = find_player(all_players, 'jaquez')
    avdija = find_player(all_players, 'avdija')

    print(f"\nJaquez: {len(jaquez)} seasons")
    for p in jaquez:
        print(f"  Yr{p['years_in_league']} ({p['year']}): Off={p['off']:.1f}, Play={p['play']:.1f}, Def={p['def']:.1f}, Reb={p['reb']:.1f}, Radar={p['radar']:.1f}")

    print(f"\nAvdija: {len(avdija)} seasons")

    # Benchmark (Yr5 rotation, 20+ MPG)
    yr5_rotation = [p for p in all_players if p['years_in_league'] == 5 and p['mp'] >= 20]
    benchmark = {
        'off': np.mean([p['off'] for p in yr5_rotation]),
        'play': np.mean([p['play'] for p in yr5_rotation]),
        'def': np.mean([p['def'] for p in yr5_rotation]),
        'reb': np.mean([p['reb'] for p in yr5_rotation]),
        'radar': np.mean([p['radar'] for p in yr5_rotation]),
    }
    print(f"\nBenchmark (Yr5, 20+ MPG): n={len(yr5_rotation)}, Radar={benchmark['radar']:.1f}")

    # "Made it" players - played 20+ MPG in Year 5+
    made_it_names = set()
    for p in all_players:
        if p['years_in_league'] >= 5 and p['mp'] >= 20:
            made_it_names.add(normalize_name(p['name']))

    # Calculate avg growth for "made it" players
    made_it_yr1_to_yr2 = []
    made_it_yr2_to_yr3 = []
    made_it_radars = []

    for name in made_it_names:
        seasons = sorted([p for p in all_players if normalize_name(p['name']) == name],
                        key=lambda x: x['years_in_league'])
        yr1 = [s for s in seasons if s['years_in_league'] == 1]
        yr2 = [s for s in seasons if s['years_in_league'] == 2]
        yr3 = [s for s in seasons if s['years_in_league'] == 3]

        if yr1 and yr2:
            made_it_yr1_to_yr2.append(yr2[0]['radar'] - yr1[0]['radar'])
        if yr2 and yr3:
            made_it_yr2_to_yr3.append(yr3[0]['radar'] - yr2[0]['radar'])
        for s in seasons:
            made_it_radars.append(s['radar'])

    made_it_avg = {
        'yr1_to_yr2': np.mean(made_it_yr1_to_yr2) if made_it_yr1_to_yr2 else 0,
        'yr2_to_yr3': np.mean(made_it_yr2_to_yr3) if made_it_yr2_to_yr3 else 0,
        'radar': np.mean(made_it_radars) if made_it_radars else 50,
    }
    print(f'"Made it" avg growth: Yr1→2={made_it_avg["yr1_to_yr2"]:+.1f}, Yr2→3={made_it_avg["yr2_to_yr3"]:+.1f}')

    # Find matches
    matches = find_closest_trajectory(all_players, jaquez, n=3)
    print(f"\nClosest trajectory matches:")
    for m in matches:
        print(f"  {m['name'].split(chr(92))[0]}: d={m['distance']:.1f}, Radars={m['radars']}")

    # Profile twins
    jj_profile = [jaquez[2]['off'], jaquez[2]['play'], jaquez[2]['def'], jaquez[2]['reb']]
    twins = find_profile_twins(all_players, jj_profile, threshold=25)
    print(f"\nProfile twins (dist <= 25): {len(twins)}")

    # Model fit
    current = [p for p in all_players if p['year'] == 2025]
    if current:
        X = np.column_stack([[p['off'] for p in current], [p['play'] for p in current],
                             [p['def'] for p in current], [p['reb'] for p in current]])
        y = np.array([p['mp'] for p in current])
        radar = np.array([p['radar'] for p in current])

        X_int = np.column_stack([np.ones(len(y)), X])
        coeffs, _, _, _ = np.linalg.lstsq(X_int, y, rcond=None)
        y_pred = X_int @ coeffs
        ss_res = np.sum((y - y_pred)**2)
        ss_tot = np.sum((y - np.mean(y))**2)
        r2 = 1 - ss_res / ss_tot
        r = np.corrcoef(radar, y)[0, 1]

        print(f"\nModel fit (2025): n={len(current)}, R²={r2:.4f} ({r2*100:.1f}%), r={r:.4f}")

    # Create figures
    print("\nCreating figures...")

    fig1 = create_figure_1(jaquez, benchmark)
    fig1.write_html('figures/jaquez_fig1_radar.html')
    print("  Created: figures/jaquez_fig1_radar.html")

    fig2 = create_figure_2(jaquez, made_it_avg)
    fig2.write_html('figures/jaquez_fig2_progression.html')
    print("  Created: figures/jaquez_fig2_progression.html")

    fig3 = create_figure_3(jaquez, matches)
    fig3.write_html('figures/jaquez_fig3_matches.html')
    print("  Created: figures/jaquez_fig3_matches.html")

    fig4 = create_figure_4(jaquez, avdija)
    fig4.write_html('figures/jaquez_fig4_avdija.html')
    print("  Created: figures/jaquez_fig4_avdija.html")

    fig5 = create_figure_5(jaquez, all_players)
    fig5.write_html('figures/jaquez_fig5_career_match.html')
    print("  Created: figures/jaquez_fig5_career_match.html")

    fig7 = create_figure_7(twins)
    if fig7:
        fig7.write_html('figures/jaquez_fig7_twins.html')
        print("  Created: figures/jaquez_fig7_twins.html")

    print("\nDone!")


if __name__ == '__main__':
    main()
