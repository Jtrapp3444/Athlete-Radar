"""
Advanced Player Trajectory Analysis

In-depth visualization of player development across seasons.
Demonstrates "coach trustworthiness" through minutes allocation
and production consistency.

Run: python player_trajectory.py "Jaime Jaquez"
"""

import json
import sys
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Visual standards from philosophy
AXIS_NAMES = ['Off', 'Play', 'Def', 'Reb']
AXIS_KEYS = ['off', 'play', 'def', 'reb']

# Temporal color progression (oldest → newest = lightest → darkest)
def get_temporal_colors(base_color, n_seasons):
    """Generate color progression from light (past) to dark (present)."""
    # Base colors for different hues
    base_colors = {
        'blue': [(200, 220, 255), (37, 99, 235)],    # Light blue → Blue
        'green': [(200, 255, 200), (26, 122, 26)],   # Light green → Green
        'purple': [(230, 210, 255), (124, 58, 237)], # Light purple → Purple
    }

    light, dark = base_colors.get(base_color, base_colors['blue'])

    colors = []
    for i in range(n_seasons):
        t = i / max(n_seasons - 1, 1)  # 0 to 1
        r = int(light[0] + t * (dark[0] - light[0]))
        g = int(light[1] + t * (dark[1] - light[1]))
        b = int(light[2] + t * (dark[2] - light[2]))
        colors.append(f'rgb({r},{g},{b})')

    return colors


def cubic_scale(values):
    """Apply cubic scaling for visual emphasis."""
    return [v ** 3 for v in values]


def load_nba_data():
    """Load NBA model data."""
    with open('nba_model_data.json') as f:
        return json.load(f)


def find_player_seasons(players, name_query):
    """Find all seasons for a player by name."""
    name_lower = name_query.lower()
    matches = [p for p in players if name_lower in p['name'].lower()]

    # Sort by season
    matches.sort(key=lambda x: x['season'])
    return matches


def compute_league_context(players, seasons):
    """Compute league averages and percentiles for context."""
    context = {}
    for season in seasons:
        season_players = [p for p in players if p['season'] == season]
        if not season_players:
            continue

        context[season] = {
            'n_players': len(season_players),
            'avg_mpg': np.mean([p['mpg'] for p in season_players]),
            'avg_radar': np.mean([p['radar'] for p in season_players]),
            'std_mpg': np.std([p['mpg'] for p in season_players]),
        }
    return context


def create_trajectory_dashboard(player_seasons, all_players, player_name):
    """Create comprehensive trajectory visualization."""

    n_seasons = len(player_seasons)
    seasons = [p['season'] for p in player_seasons]
    colors = get_temporal_colors('blue', n_seasons)

    # Temporal line styles (per philosophy)
    line_styles = ['dash', 'dashdot', 'dot', 'solid'][-n_seasons:]  # Most recent = solid
    line_widths = [1.5, 2.0, 2.5, 3.0][-n_seasons:]
    opacities = [0.4, 0.6, 0.8, 1.0][-n_seasons:]

    # Create subplot layout
    fig = make_subplots(
        rows=3, cols=2,
        specs=[
            [{"type": "polar", "colspan": 2}, None],
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "xy", "colspan": 2}, None],
        ],
        subplot_titles=(
            f'{player_name}: Radar Profile Evolution',
            'Axis Progression by Season',
            'Minutes Per Game Trend',
            'Trust Index: Production vs Minutes'
        ),
        row_heights=[0.45, 0.3, 0.25],
        vertical_spacing=0.12,
        horizontal_spacing=0.1
    )

    # =========================================================================
    # Panel 1: Radar overlay (temporal progression)
    # =========================================================================
    theta = AXIS_NAMES + [AXIS_NAMES[0]]

    # League average baseline
    league_context = compute_league_context(all_players, seasons)
    current_season = seasons[-1]
    current_players = [p for p in all_players if p['season'] == current_season]

    avg_vals = [np.mean([p[k] for p in current_players]) / 100 for k in AXIS_KEYS]
    avg_r = cubic_scale(avg_vals + [avg_vals[0]])

    fig.add_trace(go.Scatterpolar(
        r=avg_r,
        theta=theta,
        mode='lines',
        name='League Avg',
        line=dict(color='gray', width=2, dash='dot'),
        opacity=0.7
    ), row=1, col=1)

    # Add each season
    for i, p in enumerate(player_seasons):
        vals = [p[k] / 100 for k in AXIS_KEYS]
        r = cubic_scale(vals + [vals[0]])

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta,
            mode='lines+markers',
            name=f"{p['season']} (MPG: {p['mpg']:.1f})",
            line=dict(color=colors[i], width=line_widths[i], dash=line_styles[i]),
            marker=dict(size=8 if i == n_seasons - 1 else 5),
            opacity=opacities[i],
            fill='toself' if i == n_seasons - 1 else None,
            fillcolor=colors[i].replace('rgb', 'rgba').replace(')', ',0.1)')
        ), row=1, col=1)

    # =========================================================================
    # Panel 2: Axis progression bar chart
    # =========================================================================
    x_positions = list(range(len(AXIS_NAMES)))
    bar_width = 0.8 / n_seasons

    for i, p in enumerate(player_seasons):
        offset = (i - n_seasons/2 + 0.5) * bar_width
        vals = [p[k] for k in AXIS_KEYS]

        fig.add_trace(go.Bar(
            x=[x + offset for x in x_positions],
            y=vals,
            name=p['season'],
            marker_color=colors[i],
            width=bar_width,
            opacity=opacities[i],
            showlegend=False
        ), row=2, col=1)

    # =========================================================================
    # Panel 3: Minutes trend with annotations
    # =========================================================================
    mpg_values = [p['mpg'] for p in player_seasons]
    radar_values = [p['radar'] for p in player_seasons]

    fig.add_trace(go.Scatter(
        x=seasons,
        y=mpg_values,
        mode='lines+markers+text',
        name='Minutes',
        line=dict(color='#2563eb', width=3),
        marker=dict(size=12, color=colors),
        text=[f'{m:.1f}' for m in mpg_values],
        textposition='top center',
        textfont=dict(size=12, weight='bold')
    ), row=2, col=2)

    # Add year-over-year change annotations
    for i in range(1, n_seasons):
        delta = mpg_values[i] - mpg_values[i-1]
        mid_x = i - 0.5
        mid_y = (mpg_values[i] + mpg_values[i-1]) / 2

        fig.add_annotation(
            x=seasons[i],
            y=mid_y,
            text=f'{"+" if delta > 0 else ""}{delta:.1f}',
            showarrow=False,
            font=dict(size=10, color='green' if delta > 0 else 'red'),
            xshift=-30,
            row=2, col=2
        )

    # =========================================================================
    # Panel 4: Trust Index (Radar vs MPG relationship)
    # =========================================================================

    # Get all players from each season for context
    for season in seasons:
        season_players = [p for p in all_players if p['season'] == season]
        mpgs = [p['mpg'] for p in season_players]
        radars = [p['radar'] for p in season_players]

        fig.add_trace(go.Scatter(
            x=radars,
            y=mpgs,
            mode='markers',
            name=f'{season} league',
            marker=dict(size=4, color='lightgray', opacity=0.3),
            showlegend=False
        ), row=3, col=1)

    # Highlight player's trajectory
    fig.add_trace(go.Scatter(
        x=radar_values,
        y=mpg_values,
        mode='lines+markers+text',
        name=player_name,
        line=dict(color='#dc2626', width=3),
        marker=dict(size=14, color=colors, line=dict(color='white', width=2)),
        text=seasons,
        textposition='top right',
        textfont=dict(size=10, weight='bold')
    ), row=3, col=1)

    # Add arrows showing direction
    for i in range(1, n_seasons):
        fig.add_annotation(
            x=radar_values[i],
            y=mpg_values[i],
            ax=radar_values[i-1],
            ay=mpg_values[i-1],
            xref='x3', yref='y3',
            axref='x3', ayref='y3',
            showarrow=True,
            arrowhead=2,
            arrowsize=1.5,
            arrowwidth=2,
            arrowcolor='#dc2626',
            opacity=0.5
        )

    # =========================================================================
    # Layout
    # =========================================================================
    fig.update_layout(
        title=dict(
            text=f'<b>{player_name}</b>: Career Trajectory & Coach Trust Analysis',
            font=dict(size=20),
            x=0.5
        ),
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100'],
                tickfont=dict(size=9)
            ),
            angularaxis=dict(tickfont=dict(size=11, weight='bold'))
        ),
        showlegend=True,
        legend=dict(
            x=1.02, y=0.98,
            font=dict(size=10),
            bgcolor='rgba(255,255,255,0.8)'
        ),
        width=1100,
        height=1000,
        paper_bgcolor='white',
        plot_bgcolor='white'
    )

    # Update axes for subplots
    fig.update_xaxes(
        tickvals=x_positions,
        ticktext=AXIS_NAMES,
        tickfont=dict(size=11),
        row=2, col=1
    )
    fig.update_yaxes(title_text='Percentile', range=[0, 100], row=2, col=1)
    fig.update_yaxes(title_text='MPG', row=2, col=2)
    fig.update_xaxes(title_text='Radar Score', row=3, col=1)
    fig.update_yaxes(title_text='Minutes Per Game', row=3, col=1)

    return fig


def print_trajectory_analysis(player_seasons, player_name):
    """Print detailed trajectory analysis."""

    print("=" * 80)
    print(f"  {player_name.upper()}: CAREER TRAJECTORY ANALYSIS")
    print("=" * 80)
    print()

    n = len(player_seasons)

    # Season-by-season breakdown
    print("SEASON-BY-SEASON BREAKDOWN:")
    print("-" * 80)

    prev = None
    for p in player_seasons:
        print(f"\n{p['season']} ({p['team']})")
        print(f"  Minutes: {p['mpg']:.1f} MPG", end='')
        if prev:
            delta = p['mpg'] - prev['mpg']
            print(f" ({'+' if delta > 0 else ''}{delta:.1f})")
        else:
            print()

        print(f"  Radar:   {p['radar']:.1f}", end='')
        if prev:
            delta = p['radar'] - prev['radar']
            print(f" ({'+' if delta > 0 else ''}{delta:.1f})")
        else:
            print()

        print(f"  Profile: Off={p['off']:.0f} Play={p['play']:.0f} Def={p['def']:.0f} Reb={p['reb']:.0f}")

        # Identify dominant and weak axes
        axes = [(k, p[k]) for k in AXIS_KEYS]
        axes.sort(key=lambda x: x[1], reverse=True)
        print(f"  Strength: {axes[0][0].upper()} ({axes[0][1]:.0f})")
        print(f"  Growth area: {axes[-1][0].upper()} ({axes[-1][1]:.0f})")

        prev = p

    print()

    # Trust trajectory
    print("TRUST TRAJECTORY:")
    print("-" * 80)

    first = player_seasons[0]
    last = player_seasons[-1]

    mpg_growth = last['mpg'] - first['mpg']
    radar_growth = last['radar'] - first['radar']

    print(f"\nYear 1 → Year {n}:")
    print(f"  Minutes: {first['mpg']:.1f} → {last['mpg']:.1f} ({'+' if mpg_growth > 0 else ''}{mpg_growth:.1f})")
    print(f"  Radar:   {first['radar']:.1f} → {last['radar']:.1f} ({'+' if radar_growth > 0 else ''}{radar_growth:.1f})")

    # Trust ratio: are minutes growing faster than production?
    if first['mpg'] > 0 and first['radar'] > 0:
        mpg_pct_growth = (last['mpg'] - first['mpg']) / first['mpg'] * 100
        radar_pct_growth = (last['radar'] - first['radar']) / first['radar'] * 100
        trust_ratio = mpg_pct_growth / max(radar_pct_growth, 1)

        print(f"\n  MPG growth:   {mpg_pct_growth:+.1f}%")
        print(f"  Radar growth: {radar_pct_growth:+.1f}%")
        print(f"  Trust ratio:  {trust_ratio:.2f}")

        if trust_ratio > 1.5:
            print(f"  → EARNED TRUST: Minutes growing faster than production")
            print(f"    Coaches value intangibles not captured in box score")
        elif trust_ratio > 0.8:
            print(f"  → MATCHED GROWTH: Minutes track production proportionally")
        else:
            print(f"  → PRODUCTION OUTPACING ROLE: May deserve more minutes")

    print()

    # Axis evolution
    print("SKILL EVOLUTION:")
    print("-" * 80)

    for key in AXIS_KEYS:
        first_val = first[key]
        last_val = last[key]
        delta = last_val - first_val

        arrow = "↑" if delta > 5 else "↓" if delta < -5 else "→"
        print(f"  {key.upper():4s}: {first_val:5.1f} → {last_val:5.1f} ({'+' if delta > 0 else ''}{delta:5.1f}) {arrow}")

    print()


def main():
    # Default to Jaime Jaquez if no argument
    player_name = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else "Jaime Jaquez"

    data = load_nba_data()
    all_players = data['players']

    player_seasons = find_player_seasons(all_players, player_name)

    if not player_seasons:
        print(f"Player '{player_name}' not found in NBA data.")
        print("\nSearching for similar names...")
        name_lower = player_name.lower().split()[0]
        suggestions = set()
        for p in all_players:
            if name_lower in p['name'].lower():
                suggestions.add(p['name'])
        if suggestions:
            print("Did you mean:")
            for s in list(suggestions)[:5]:
                print(f"  - {s}")
        return

    # Use the actual name from data
    actual_name = player_seasons[0]['name']

    print_trajectory_analysis(player_seasons, actual_name)

    # Create visualization
    fig = create_trajectory_dashboard(player_seasons, all_players, actual_name)

    # Save with player name in filename
    safe_name = actual_name.lower().replace(' ', '_').replace('.', '')
    output_path = f'figures/trajectory_{safe_name}.html'
    fig.write_html(output_path)

    print(f"Created: {output_path}")


if __name__ == '__main__':
    main()
