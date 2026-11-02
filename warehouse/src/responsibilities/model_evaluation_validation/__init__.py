"""R8 model evaluation and validation responsibility package.

Evaluates R7 candidate predictive models against appropriate baselines under a
consistent validation protocol, and (in later tasks) assesses overfitting,
leakage, and subgroup generalization.

Task T1 (baseline comparison) lives in ``baseline_comparison``. Shared helpers:
``data_loader`` (R7 outcome/artifact resolution), ``evaluation_metrics``
(outcome-appropriate metrics + variability), ``validation_protocol`` (repeated
CV / held-out splits).
"""
