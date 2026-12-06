"""Task scores from measured host reference costs.

These local reference costs come from full official verification of the host
sample_submission, salt quantum2026-local-audit-v1. Original measurements are
embedded in resource_profiles/<task>/001_baseline.json under host_reference.
Kaggle supplies its own per-split baseline_cost values in the scoring solution;
these local constants do not replace or modify that host metric.
"""
import math

REFERENCE_COSTS={
    'isr':2076774.233715282,
    'dqi':24439464139703.555,
    'chemistry':3355599588.3155375,
}
OFFICIAL_NAMES={'isr':'invsqrt','dqi':'dqi','chemistry':'dfthcsos'}


def contribution(task,cost):
    if not math.isfinite(cost) or cost<=0:raise ValueError('Task cost must be finite and positive')
    return (REFERENCE_COSTS[task]/cost)**(1/3)
