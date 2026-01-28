%% EYBL: Test Script
%
% Run: test
%
% Validates the 4-axis radar model for EYBL data
%
clear; clc;

fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  EYBL RADAR: Tests\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

%% RUN MODEL
run;

%% LOAD RESULTS
load('base_data.mat', 'baseData');

%% TEST 1: R² in expected range
fprintf('TEST 1: Model R² in expected range (30-80%%)\n');
r2 = baseData.R2 * 100;
if r2 >= 30 && r2 <= 80
    fprintf('  ✓ PASS: R² = %.1f%%\n\n', r2);
else
    fprintf('  ✗ FAIL: R² = %.1f%% (outside range)\n\n', r2);
end

%% TEST 2: Radar correlates with minutes
fprintf('TEST 2: Radar correlates with minutes (r > 0.5)\n');
r = corr(baseData.Radar, baseData.MP);
if r > 0.5
    fprintf('  ✓ PASS: r = %.3f\n\n', r);
else
    fprintf('  ✗ FAIL: r = %.3f\n\n', r);
end

%% TEST 3: Each axis contributes
fprintf('TEST 3: Each axis correlates with minutes\n');
axes = {'Off', 'Play', 'Def', 'Reb'};
allPass = true;
for i = 1:4
    r_ax = corr(baseData.(axes{i}), baseData.MP);
    status = '✓';
    if r_ax < 0.15
        status = '✗';
        allPass = false;
    end
    fprintf('  %s %s: r = %.3f\n', status, axes{i}, r_ax);
end
fprintf('\n');

%% TEST 4: Residuals centered at zero
fprintf('TEST 4: Residuals centered at zero (|mean| < 0.1)\n');
meanResid = mean(baseData.Residuals);
if abs(meanResid) < 0.1
    fprintf('  ✓ PASS: mean = %.4f\n\n', meanResid);
else
    fprintf('  ✗ FAIL: mean = %.4f\n\n', meanResid);
end

%% SUMMARY
fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  EYBL RADAR: Tests Complete\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n');
