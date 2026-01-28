"""
EYBL Radar Model - Test Suite

Run: source venv/bin/activate && python test.py

Validates the 4-axis radar model for EYBL data.
"""

import json
import os
import numpy as np

# =============================================================================
# TEST CONFIGURATION
# =============================================================================

MODEL_FILE = 'model_data.json'

TESTS = {
    'r2_range': {'min': 0.10, 'max': 0.50},  # R² between 10-50%
    'radar_corr': {'min': 0.30},              # Radar↔Minutes r > 0.30
    'axis_corr': {'min': 0.10},               # Each axis↔Minutes r > 0.10
    'residual_mean': {'max': 0.1},            # |mean residual| < 0.1
    'min_players': {'min': 100},              # At least 100 players
}


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 75)
    print("  EYBL RADAR: Test Suite")
    print("=" * 75)
    print()

    # Check if model exists, run if not
    if not os.path.exists(MODEL_FILE):
        print(f"Model file not found: {MODEL_FILE}")
        print("Running model builder...")
        print()
        import run
        run.main()
        print()

    # Load model
    with open(MODEL_FILE, 'r') as f:
        model_data = json.load(f)

    model = model_data['model']
    players = model_data['players']
    n_players = model_data['n_players']

    results = []
    all_passed = True

    # Test 1: R² in expected range
    print("TEST 1: R² in expected range")
    print("-" * 50)
    r2 = model['r2']
    r2_min, r2_max = TESTS['r2_range']['min'], TESTS['r2_range']['max']
    passed = r2_min <= r2 <= r2_max
    status = "PASS" if passed else "FAIL"
    print(f"  Expected: {r2_min*100:.0f}% - {r2_max*100:.0f}%")
    print(f"  Actual:   {r2*100:.1f}%")
    print(f"  Result:   {status}")
    print()
    results.append(('R² in range', passed))
    if not passed:
        all_passed = False

    # Test 2: Radar correlates with minutes
    print("TEST 2: Radar correlates with minutes")
    print("-" * 50)
    r_radar = model['correlations']['radar']
    r_min = TESTS['radar_corr']['min']
    passed = r_radar >= r_min
    status = "PASS" if passed else "FAIL"
    print(f"  Expected: r >= {r_min}")
    print(f"  Actual:   r = {r_radar:.3f}")
    print(f"  Result:   {status}")
    print()
    results.append(('Radar↔Minutes', passed))
    if not passed:
        all_passed = False

    # Test 3: Each axis correlates with minutes
    print("TEST 3: Each axis correlates with minutes")
    print("-" * 50)
    axes = ['offensive', 'playmaking', 'defense', 'rebounding']
    axis_min = TESTS['axis_corr']['min']
    axis_passed = True
    for axis in axes:
        r = model['correlations'][axis]
        passed = r >= axis_min
        status = "PASS" if passed else "FAIL"
        print(f"  {axis.capitalize():12} r = {r:.3f}  [{status}]")
        if not passed:
            axis_passed = False
    print()
    results.append(('Axis correlations', axis_passed))
    if not axis_passed:
        all_passed = False

    # Test 4: Residuals centered at zero
    print("TEST 4: Residuals centered at zero")
    print("-" * 50)
    residuals = np.array([p['residual'] for p in players])
    mean_resid = np.mean(residuals)
    max_mean = TESTS['residual_mean']['max']
    passed = abs(mean_resid) < max_mean
    status = "PASS" if passed else "FAIL"
    print(f"  Expected: |mean| < {max_mean}")
    print(f"  Actual:   mean = {mean_resid:.6f}")
    print(f"  Result:   {status}")
    print()
    results.append(('Residuals centered', passed))
    if not passed:
        all_passed = False

    # Test 5: Sufficient sample size
    print("TEST 5: Sufficient sample size")
    print("-" * 50)
    min_players = TESTS['min_players']['min']
    passed = n_players >= min_players
    status = "PASS" if passed else "FAIL"
    print(f"  Expected: n >= {min_players}")
    print(f"  Actual:   n = {n_players}")
    print(f"  Result:   {status}")
    print()
    results.append(('Sample size', passed))
    if not passed:
        all_passed = False

    # Test 6: Coefficients are reasonable
    print("TEST 6: Coefficients are positive (offense should drive minutes)")
    print("-" * 50)
    coeffs = model['coefficients']
    off_coeff = coeffs['offensive']
    passed = off_coeff > 0
    status = "PASS" if passed else "FAIL"
    print(f"  Offensive coefficient: {off_coeff:.4f}")
    print(f"  Result:   {status}")
    print()
    results.append(('Positive offense coeff', passed))
    if not passed:
        all_passed = False

    # Test 7: Radar scores are bounded 0-100
    print("TEST 7: Radar scores bounded 0-100")
    print("-" * 50)
    radars = [p['radar'] for p in players]
    min_radar, max_radar = min(radars), max(radars)
    passed = min_radar >= 0 and max_radar <= 100
    status = "PASS" if passed else "FAIL"
    print(f"  Range: [{min_radar:.1f}, {max_radar:.1f}]")
    print(f"  Result:   {status}")
    print()
    results.append(('Radar bounded', passed))
    if not passed:
        all_passed = False

    # Summary
    print("=" * 75)
    print("  TEST SUMMARY")
    print("=" * 75)
    print()
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}")
    print()

    passed_count = sum(1 for _, p in results if p)
    total_count = len(results)
    print(f"  {passed_count}/{total_count} tests passed")
    print()

    if all_passed:
        print("  STATUS: ALL TESTS PASSED")
    else:
        print("  STATUS: SOME TESTS FAILED")

    print()
    print("=" * 75)

    return all_passed


if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)
