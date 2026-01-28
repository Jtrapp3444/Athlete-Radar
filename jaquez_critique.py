"""
Jaquez Analysis Critique - Visual Summary

Creates figures comparing our findings to Marc's expectations.
"""

import json
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def main():
    # Our validated data
    jaquez_data = {
        'years': ['Yr1\n(2023)', 'Yr2\n(2024)', 'Yr3\n(2025)'],
        'mpg': [28.2, 20.7, 29.2],
        'radar': [57.6, 52.0, 70.2],
        'off': [64.2, 45.3, 75.7],
        'play': [59.4, 60.4, 87.8],
        'def': [60.4, 45.2, 38.5],
        'reb': [46.2, 57.1, 78.9],
    }

    # Marc's expected values
    marc_expected = {
        'radar': [47, 52, 60],
    }

    # Benchmark (Yr5 rotation players)
    benchmark = {
        'off': 67.2,
        'play': 60.5,
        'def': 62.7,
        'reb': 62.7,
        'radar': 63.3,
    }

    # Create figure
    fig = make_subplots(
        rows=2, cols=2,
        specs=[
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "polar"}, {"type": "xy"}],
        ],
        subplot_titles=(
            'Radar Score: Ours vs Marc Expected',
            'Minutes Per Game Trajectory',
            'Yr3 Profile vs Yr5 Benchmark',
            'Axis Changes Year-Over-Year'
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )

    # Panel 1: Radar comparison
    fig.add_trace(go.Scatter(
        x=jaquez_data['years'],
        y=jaquez_data['radar'],
        mode='lines+markers+text',
        name='Our Radar',
        line=dict(color='#dc2626', width=4),
        marker=dict(size=16),
        text=[f'{v:.1f}' for v in jaquez_data['radar']],
        textposition='top center',
        textfont=dict(size=14, color='#dc2626'),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=jaquez_data['years'],
        y=marc_expected['radar'],
        mode='lines+markers+text',
        name='Marc Expected',
        line=dict(color='#6b7280', width=3, dash='dash'),
        marker=dict(size=12, symbol='square'),
        text=[f'{v}' for v in marc_expected['radar']],
        textposition='bottom center',
        textfont=dict(size=12, color='#6b7280'),
    ), row=1, col=1)

    # Annotation for the key discrepancy
    fig.add_annotation(
        x='Yr2\n(2024)', y=54,
        text='DIP!<br>Marc expected growth',
        showarrow=True,
        arrowhead=2,
        ax=40, ay=-40,
        font=dict(color='#dc2626', size=11),
        row=1, col=1
    )

    # Panel 2: MPG trajectory
    fig.add_trace(go.Scatter(
        x=jaquez_data['years'],
        y=jaquez_data['mpg'],
        mode='lines+markers+text',
        name='MPG',
        line=dict(color='#2563eb', width=4),
        marker=dict(size=16),
        text=[f'{v:.1f}' for v in jaquez_data['mpg']],
        textposition='top center',
        textfont=dict(size=14, color='#2563eb'),
        showlegend=False
    ), row=1, col=2)

    # U-curve annotation
    fig.add_annotation(
        x='Yr2\n(2024)', y=22,
        text='U-CURVE<br>Trust lost then rebuilt',
        showarrow=True,
        arrowhead=2,
        ax=0, ay=40,
        font=dict(color='#2563eb', size=11),
        row=1, col=2
    )

    # Panel 3: Radar chart - Yr3 vs Benchmark
    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']

    # Jaquez Yr3
    jj_vals = [jaquez_data['off'][2], jaquez_data['play'][2],
               jaquez_data['def'][2], jaquez_data['reb'][2], jaquez_data['off'][2]]
    jj_r = [(v/100)**3 for v in jj_vals]

    fig.add_trace(go.Scatterpolar(
        r=jj_r, theta=theta,
        mode='lines+markers',
        name='Jaquez Yr3',
        line=dict(color='#dc2626', width=3),
        marker=dict(size=10),
        fill='toself',
        fillcolor='rgba(220, 38, 38, 0.15)'
    ), row=2, col=1)

    # Benchmark
    bm_vals = [benchmark['off'], benchmark['play'],
               benchmark['def'], benchmark['reb'], benchmark['off']]
    bm_r = [(v/100)**3 for v in bm_vals]

    fig.add_trace(go.Scatterpolar(
        r=bm_r, theta=theta,
        mode='lines+markers',
        name='Yr5 Benchmark',
        line=dict(color='#6b7280', width=2, dash='dash'),
        marker=dict(size=8),
    ), row=2, col=1)

    # Panel 4: Axis changes bar chart
    axes = ['Off', 'Play', 'Def', 'Reb']
    yr1_to_yr2 = [
        jaquez_data['off'][1] - jaquez_data['off'][0],
        jaquez_data['play'][1] - jaquez_data['play'][0],
        jaquez_data['def'][1] - jaquez_data['def'][0],
        jaquez_data['reb'][1] - jaquez_data['reb'][0],
    ]
    yr2_to_yr3 = [
        jaquez_data['off'][2] - jaquez_data['off'][1],
        jaquez_data['play'][2] - jaquez_data['play'][1],
        jaquez_data['def'][2] - jaquez_data['def'][1],
        jaquez_data['reb'][2] - jaquez_data['reb'][1],
    ]

    x_pos = np.arange(len(axes))
    width = 0.35

    fig.add_trace(go.Bar(
        x=[x - width/2 for x in x_pos],
        y=yr1_to_yr2,
        width=width,
        name='Yr1→Yr2',
        marker_color=['#ef4444' if v < 0 else '#22c55e' for v in yr1_to_yr2],
        text=[f'{v:+.1f}' for v in yr1_to_yr2],
        textposition='outside',
        showlegend=False
    ), row=2, col=2)

    fig.add_trace(go.Bar(
        x=[x + width/2 for x in x_pos],
        y=yr2_to_yr3,
        width=width,
        name='Yr2→Yr3',
        marker_color=['#ef4444' if v < 0 else '#3b82f6' for v in yr2_to_yr3],
        text=[f'{v:+.1f}' for v in yr2_to_yr3],
        textposition='outside',
        showlegend=False
    ), row=2, col=2)

    # Layout
    fig.update_layout(
        title=dict(
            text='<b>Jaquez Analysis Critique</b>: U-Curve vs Expected Growth',
            font=dict(size=20),
            x=0.5
        ),
        showlegend=True,
        legend=dict(x=1.02, y=0.98),
        width=1200,
        height=900,
        polar=dict(
            radialaxis=dict(
                visible=True, range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100']
            )
        )
    )

    fig.update_yaxes(title_text='Radar Score', range=[40, 80], row=1, col=1)
    fig.update_yaxes(title_text='Minutes Per Game', range=[15, 35], row=1, col=2)
    fig.update_xaxes(tickvals=list(range(4)), ticktext=axes, row=2, col=2)
    fig.update_yaxes(title_text='Change', range=[-25, 35], row=2, col=2)

    fig.write_html('figures/jaquez_critique.html')
    print("Created: figures/jaquez_critique.html")

    # Print summary
    print()
    print("=" * 75)
    print("  CRITIQUE SUMMARY")
    print("=" * 75)
    print()

    print("WHAT WE GOT WRONG:")
    print("-" * 75)
    print("  1. U-CURVE IS REAL, NOT JUST IN MPG")
    print("     - Both MPG and Radar show the same dip-recovery pattern")
    print("     - Yr1→Yr2: MPG -7.5, Radar -5.6")
    print("     - Yr2→Yr3: MPG +8.5, Radar +18.2")
    print()
    print("  2. MARC'S EXPECTED VALUES ARE OFF")
    print("     - He expected smooth growth: 47→52→60")
    print("     - We found: 57.6→52.0→70.2 (higher baseline, bigger leap)")
    print("     - Yr2 is the only match (both ~52)")
    print()

    print("WHAT WE OVERLOOKED:")
    print("-" * 75)
    print("  1. DEFENSE ACTUALLY DECLINED")
    print(f"     - Yr1: {jaquez_data['def'][0]:.1f} → Yr3: {jaquez_data['def'][2]:.1f}")
    print("     - Jaquez traded defense for offense/playmaking")
    print()
    print("  2. THE PLAYMAKING EXPLOSION IS THE STORY")
    print(f"     - Yr1: {jaquez_data['play'][0]:.1f} → Yr3: {jaquez_data['play'][2]:.1f} (+28.4)")
    print("     - This is a massive jump - top tier playmaker territory")
    print()
    print("  3. REBOUNDING SURGE")
    print(f"     - Yr1: {jaquez_data['reb'][0]:.1f} → Yr3: {jaquez_data['reb'][2]:.1f} (+32.7)")
    print("     - From below-average to elite rebounder")
    print()

    print("MODEL FIT DISCREPANCY:")
    print("-" * 75)
    print("  Marc expected: R² ~ 45-55%, r ~ 0.65")
    print("  We got: R² = 83.1%, r = 0.87")
    print()
    print("  Possible explanations:")
    print("    - Different data source/quality")
    print("    - Different filtering thresholds")
    print("    - Marc's expected values may be from older analysis")
    print()

    print("CONCLUSION:")
    print("-" * 75)
    print("  The U-CURVE narrative is CORRECT.")
    print("  But the 'trust rebuild' framing may oversimplify it.")
    print()
    print("  What actually happened:")
    print("    Yr1: Good rookie season, balanced profile")
    print("    Yr2: REGRESSION - offense and defense both dropped")
    print("    Yr3: TRANSFORMATION - became offensive specialist")
    print("        - Traded defense for elite playmaking + rebounding")
    print("        - Not just 'trust rebuild' - it's a role change")
    print()


if __name__ == '__main__':
    main()
