%% ADAPTIVE: Test Script
%
% Run: test
%
% Validates the adaptive blend model
%
clear; clc;

fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  ADAPTIVE MODEL: Tests\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

%% RUN MODEL
run;

%% LOAD RESULTS
load('adaptive_data.mat', 'adaptiveData');

%% TEST 1: Adaptive improves on base
fprintf('TEST 1: Adaptive >= Base correlation\n');
if adaptiveData.rA >= adaptiveData.r4
    fprintf('  ✓ PASS: rA=%.3f >= r4=%.3f\n\n', adaptiveData.rA, adaptiveData.r4);
else
    fprintf('  ✗ FAIL: rA=%.3f < r4=%.3f\n\n', adaptiveData.rA, adaptiveData.r4);
end

%% TEST 2: Prior data coverage reasonable
fprintf('TEST 2: Prior data coverage (> 30%%)\n');
coverage = sum(adaptiveData.HasPrior) / adaptiveData.n * 100;
if coverage > 30
    fprintf('  ✓ PASS: %.0f%% have prior data\n\n', coverage);
else
    fprintf('  ✗ FAIL: %.0f%% have prior data\n\n', coverage);
end

%% TEST 3: Weights are valid
fprintf('TEST 3: Weights in valid range [0, 1]\n');
wMin = min(adaptiveData.Weight);
wMax = max(adaptiveData.Weight);
if wMin >= 0 && wMax <= 1
    fprintf('  ✓ PASS: range = [%.2f, %.2f]\n\n', wMin, wMax);
else
    fprintf('  ✗ FAIL: range = [%.2f, %.2f]\n\n', wMin, wMax);
end

%% TEST 4: Intangibles only used when available
fprintf('TEST 4: No intangibles weight for players without prior\n');
noPriorWeights = adaptiveData.Weight(~adaptiveData.HasPrior);
if all(noPriorWeights == 0)
    fprintf('  ✓ PASS: All no-prior players have weight=0\n\n');
else
    fprintf('  ✗ FAIL: Some no-prior players have weight>0\n\n');
end

%% TEST 5: Adaptive radar range
fprintf('TEST 5: Adaptive radar in valid range\n');
rMin = min(adaptiveData.RadarAdaptive);
rMax = max(adaptiveData.RadarAdaptive);
if rMin >= 0 && rMax <= 100
    fprintf('  ✓ PASS: range = [%.1f, %.1f]\n\n', rMin, rMax);
else
    fprintf('  ✗ FAIL: range = [%.1f, %.1f]\n\n', rMin, rMax);
end

%% SUMMARY
fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  ADAPTIVE MODEL: Tests Complete\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n');
