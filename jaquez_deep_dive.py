"""
Jaime Jaquez Jr. Deep Dive: The Trust Rebuild

A case study in earning back coach trust after a sophomore slump.
"""

import json
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def load_data():
    with open('nba_model_data.json') as f:
        return json.load(f)


def find_jaquez(players):
    return sorted(
        [p for p in players if 'jaquez' in p['name'].lower()],
        key=lambda x: x['season']
    )


def find_similar_players(players, profile, season, n=5):
    """Find players with similar profiles in the same season."""
    season_players = [p for p in players if p['season'] == season]

    def distance(p):
        return np.sqrt(
            (p['off'] - profile['off'])**2 +
            (p['play'] - profile['play'])**2 +
            (p['def'] - profile['def'])**2 +
            (p['reb'] - profile['reb'])**2
        )

    season_players.sort(key=distance)
    # Skip first (it's the player themselves)
    return [p for p in season_players if p['name'] != profile['name']][:n]


def main():
    data = load_data()
    all_players = data['players']
    jaquez_seasons = find_jaquez(all_players)

    print("=" * 80)
    print("  JAIME JAQUEZ JR.: THE TRUST REBUILD")
    print("  A Case Study in Coach Confidence")
    print("=" * 80)
    print()

    # The narrative
    y1, y2, y3 = jaquez_seasons

    print("THE STORY:")
    print("-" * 80)
    print()
    print("YEAR 1 (2022-23): THE PROMISING ROOKIE")
    print(f"  • Immediate trust: {y1['mpg']:.1f} MPG as a rookie")
    print(f"  • Balanced profile: Off={y1['off']:.0f} Play={y1['play']:.0f} Def={y1['def']:.0f} Reb={y1['reb']:.0f}")
    print(f"  • Radar: {y1['radar']:.1f} (solid starter production)")
    print()

    print("YEAR 2 (2023-24): THE SETBACK")
    print(f"  • Minutes dropped: {y1['mpg']:.1f} → {y2['mpg']:.1f} MPG ({y2['mpg']-y1['mpg']:+.1f})")
    print(f"  • Production fell: Radar {y1['radar']:.1f} → {y2['radar']:.1f} ({y2['radar']-y1['radar']:+.1f})")
    print(f"  • Defensive regression: {y1['def']:.0f} → {y2['def']:.0f}")
    print(f"  • Offensive regression: {y1['off']:.0f} → {y2['off']:.0f}")
    print("  • What happened? Likely injury recovery, role uncertainty, or adjustment period")
    print()

    print("YEAR 3 (2024-25): THE TRUST REBUILD")
    print(f"  • Minutes EARNED BACK: {y2['mpg']:.1f} → {y3['mpg']:.1f} MPG ({y3['mpg']-y2['mpg']:+.1f})")
    print(f"  • Career-high production: Radar {y3['radar']:.1f}")
    print(f"  • Playmaking explosion: {y2['play']:.0f} → {y3['play']:.0f} ({y3['play']-y2['play']:+.0f})")
    print(f"  • Rebounding surge: {y2['reb']:.0f} → {y3['reb']:.0f} ({y3['reb']-y2['reb']:+.0f})")
    print(f"  • Accepted trade-off: Defense dropped to {y3['def']:.0f}")
    print()

    # Trust analysis
    print("TRUST METRICS:")
    print("-" * 80)

    # Year-over-year trust deltas
    trust_y1_y2 = (y2['mpg'] - y1['mpg']) / y1['mpg'] * 100
    trust_y2_y3 = (y3['mpg'] - y2['mpg']) / y2['mpg'] * 100
    trust_net = (y3['mpg'] - y1['mpg']) / y1['mpg'] * 100

    print(f"\n  Year 1→2 trust change: {trust_y1_y2:+.1f}% (LOST)")
    print(f"  Year 2→3 trust change: {trust_y2_y3:+.1f}% (REBUILT)")
    print(f"  Net trust change:      {trust_net:+.1f}%")

    # Residual analysis (is he earning more than box score predicts?)
    print(f"\n  Residuals (actual - predicted MPG):")
    for p in jaquez_seasons:
        print(f"    {p['season']}: {p['residual']:+.2f} minutes")

    if y3['residual'] > 0:
        print(f"\n  → Positive residual in Year 3 means coaches trust him")
        print(f"     MORE than his box score suggests")
    else:
        print(f"\n  → Negative residual suggests room for more minutes")

    print()

    # Skill transformation
    print("SKILL TRANSFORMATION:")
    print("-" * 80)
    print("\n  What Jaquez GAINED:")
    print(f"    • Playmaking: +{y3['play']-y1['play']:.0f} percentile points")
    print(f"    • Rebounding: +{y3['reb']-y1['reb']:.0f} percentile points")
    print(f"    • Offensive:  +{y3['off']-y1['off']:.0f} percentile points")
    print("\n  What Jaquez TRADED:")
    print(f"    • Defense: {y3['def']-y1['def']:+.0f} percentile points")
    print("\n  → He became a MORE SPECIALIZED player")
    print("    Offense/Playmaking specialist who crashes the boards")
    print("    No longer a two-way player")
    print()

    # Find comparable players
    print("COMPARABLE PLAYERS (similar Year 3 profile):")
    print("-" * 80)
    comparables = find_similar_players(all_players, y3, y3['season'], 5)
    for i, p in enumerate(comparables, 1):
        print(f"  {i}. {p['name']} ({p['team']})")
        print(f"     Off={p['off']:.0f} Play={p['play']:.0f} Def={p['def']:.0f} Reb={p['reb']:.0f}")
        print(f"     MPG: {p['mpg']:.1f}  Radar: {p['radar']:.1f}")
    print()

    # Create visualization
    create_deep_dive_viz(jaquez_seasons, all_players)


def create_deep_dive_viz(jaquez_seasons, all_players):
    """Create comprehensive deep-dive visualization."""

    fig = make_subplots(
        rows=2, cols=2,
        specs=[
            [{"type": "polar"}, {"type": "xy"}],
            [{"type": "xy"}, {"type": "xy"}],
        ],
        subplot_titles=(
            'Profile Evolution (Cubic Scale)',
            'The U-Shaped Trust Curve',
            'Skill Trade-offs Over Time',
            'Production vs Minutes Earned'
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.1
    )

    seasons = [p['season'] for p in jaquez_seasons]
    colors = ['#93c5fd', '#3b82f6', '#1d4ed8']  # Light → Dark blue

    # Panel 1: Radar evolution
    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']

    for i, p in enumerate(jaquez_seasons):
        vals = [p[k]/100 for k in ['off', 'play', 'def', 'reb']]
        r = [v**3 for v in vals + [vals[0]]]

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta,
            mode='lines+markers',
            name=p['season'],
            line=dict(color=colors[i], width=2 + i),
            marker=dict(size=6 + i*2),
            fill='toself' if i == 2 else None,
            fillcolor='rgba(29, 78, 216, 0.15)' if i == 2 else None
        ), row=1, col=1)

    # Panel 2: U-shaped trust curve
    mpg_values = [p['mpg'] for p in jaquez_seasons]

    fig.add_trace(go.Scatter(
        x=seasons,
        y=mpg_values,
        mode='lines+markers+text',
        line=dict(color='#2563eb', width=4),
        marker=dict(size=20, color=colors, line=dict(color='white', width=3)),
        text=[f'{m:.1f}' for m in mpg_values],
        textposition='top center',
        textfont=dict(size=14, weight='bold'),
        showlegend=False
    ), row=1, col=2)

    # Annotations for the story
    fig.add_annotation(
        x=seasons[0], y=mpg_values[0] + 3,
        text='Trusted<br>Rookie',
        showarrow=False,
        font=dict(size=10, color='green'),
        row=1, col=2
    )
    fig.add_annotation(
        x=seasons[1], y=mpg_values[1] - 3,
        text='Setback',
        showarrow=False,
        font=dict(size=10, color='red'),
        row=1, col=2
    )
    fig.add_annotation(
        x=seasons[2], y=mpg_values[2] + 3,
        text='Trust<br>REBUILT',
        showarrow=False,
        font=dict(size=10, color='green'),
        row=1, col=2
    )

    # Panel 3: Skill trade-offs (stacked area)
    axes = ['off', 'play', 'def', 'reb']
    axis_colors = ['#ef4444', '#22c55e', '#3b82f6', '#f59e0b']
    axis_names = ['Offensive', 'Playmaking', 'Defense', 'Rebounding']

    for i, (ax, color, name) in enumerate(zip(axes, axis_colors, axis_names)):
        values = [p[ax] for p in jaquez_seasons]
        fig.add_trace(go.Scatter(
            x=seasons,
            y=values,
            mode='lines+markers',
            name=name,
            line=dict(color=color, width=3),
            marker=dict(size=10)
        ), row=2, col=1)

    # Panel 4: Production vs Minutes scatter with trajectory
    # Background: all players in all 3 seasons
    for season in seasons:
        sp = [p for p in all_players if p['season'] == season]
        fig.add_trace(go.Scatter(
            x=[p['radar'] for p in sp],
            y=[p['mpg'] for p in sp],
            mode='markers',
            marker=dict(size=4, color='lightgray', opacity=0.3),
            showlegend=False
        ), row=2, col=2)

    # Jaquez trajectory
    radar_values = [p['radar'] for p in jaquez_seasons]
    fig.add_trace(go.Scatter(
        x=radar_values,
        y=mpg_values,
        mode='lines+markers+text',
        line=dict(color='#dc2626', width=4),
        marker=dict(size=18, color=colors, symbol='star', line=dict(color='white', width=2)),
        text=['Y1', 'Y2', 'Y3'],
        textposition='top right',
        textfont=dict(size=12, weight='bold'),
        showlegend=False
    ), row=2, col=2)

    # Arrow annotations
    fig.add_annotation(
        x=radar_values[1], y=mpg_values[1],
        ax=radar_values[0], ay=mpg_values[0],
        xref='x4', yref='y4', axref='x4', ayref='y4',
        showarrow=True, arrowhead=2, arrowsize=1.5, arrowwidth=2,
        arrowcolor='red', opacity=0.7
    )
    fig.add_annotation(
        x=radar_values[2], y=mpg_values[2],
        ax=radar_values[1], ay=mpg_values[1],
        xref='x4', yref='y4', axref='x4', ayref='y4',
        showarrow=True, arrowhead=2, arrowsize=1.5, arrowwidth=2,
        arrowcolor='green', opacity=0.7
    )

    # Layout
    fig.update_layout(
        title=dict(
            text='<b>Jaime Jaquez Jr.</b>: The Trust Rebuild<br><sup>From Sophomore Slump to Career Year</sup>',
            font=dict(size=22),
            x=0.5
        ),
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100']
            )
        ),
        showlegend=True,
        legend=dict(x=1.02, y=0.5),
        width=1200,
        height=900,
        paper_bgcolor='white'
    )

    fig.update_yaxes(title_text='Minutes Per Game', range=[15, 35], row=1, col=2)
    fig.update_yaxes(title_text='Percentile', range=[0, 100], row=2, col=1)
    fig.update_xaxes(title_text='Radar Score', row=2, col=2)
    fig.update_yaxes(title_text='MPG', row=2, col=2)

    fig.write_html('figures/jaquez_deep_dive.html')
    print("=" * 80)
    print("Created: figures/jaquez_deep_dive.html")
    print("=" * 80)


if __name__ == '__main__':
    main()
