# T2 — Overfitting and resampling stability of the R7 candidate models (finding for responsibility `R8`, run `spotify_plan_01`)

## Task context

The task asked, for each candidate model from R7, to compare training performance against validation/out-of-fold performance, run repeated cross-validation or learning curves where feasible, and quantify both the train-vs-validation gap and metric variability across folds/resamples — reported per model and per outcome metric. Planned coverage: train-versus-validation comparison, overfitting assessment, robustness/stability across resampling. No expected deliverables or acceptance criteria were supplied in the task context.

The finding reports `status: "completed"` with no errors (`errors: []`).

## Work completed

- Repeated 5-fold cross-validation, 3 repeats (`n_repeats: 3`), `random_state: 42`, `total_folds: 15`, `held_out_test_size: 0.2`. Stated rationale: ~953 rows means ~190 validation rows per fold and 15 fold-level metric values per model for variability estimation.
- 24 learning-curve fits (2 outcomes × 2 models × 3 metrics × 4 training fractions: 0.25, 0.5, 0.75, 1.0), each with `n_folds: 5`, marked `feasible: true` with `reason: null` for both outcomes.
- `n_fold_records: 360`, consistent with 4 models × 3 metrics × 15 folds × 2 splits.
- Two outcomes analysed, both regression, both with `n_predictors: 40`:
  - `streams` — continuous stream count, `log1p` transform for fitting, metrics `rmse`, `mae`, `r2`.
  - `in_spotify_playlists` — non-negative integer playlist-inclusion count, transform `none`, same metric set.
- Candidate models (as listed): `streams_ridge_baseline`, `streams_random_forest_alternative`, `platform_outcome_poisson_baseline`, `platform_outcome_random_forest_alternative`.

**Gap sign convention (derived from the reported structure):** `gap_mean = mean_train − mean_validation`. For `rmse`/`mae` a negative gap means validation error exceeded training error; for `r2` a positive gap means validation R² fell below training R².

## Key findings — repeated CV (15 folds per model-metric)

### `streams` (log1p for fitting, 40 predictors)

| Model | Metric | Train mean (SD) | Validation mean (SD) | Gap mean (gap SD) | Gap min … max | Validation range | overfitting / instability flags |
|---|---|---|---|---|---|---|---|
| `streams_ridge_baseline` | rmse | 578084053.0968244 (12227140.966895241) | 596750354.505161 (49988271.50260216) | −18666301.40833659 (60448157.923095234) | −115510448.17230415 … 80414152.39958751 | 157148230.74434626 | false / false |
| `streams_ridge_baseline` | mae | 348555901.0484814 (6386794.272109866) | 363155808.12674814 (24593209.69481464) | −14599907.078266792 (30620016.97150701) | −61434146.47900945 … 33910990.55997753 | 73103093.60439926 | false / false |
| `streams_ridge_baseline` | r2 | −0.041752239128450386 (0.017359231425763316) | −0.12427273269688627 (0.12805552714570495) | 0.0825204935684359 (0.13680327915689844) | −0.06289893120416379 … 0.47768135631449304 | 0.4985264988173518 | true / true |
| `streams_random_forest_alternative` | rmse | 257464234.28826296 (9800550.35574263) | 445300717.50689685 (38409945.78218771) | −187836483.21863383 (47141353.41705066) | −260136823.94107804 … −129478061.7429148 | 106860631.32611609 | true / false |
| `streams_random_forest_alternative` | mae | 133860974.20524181 (4406976.682543541) | 262414644.3561615 (23778982.54721154) | −128553670.15091969 (27827363.539369754) | −187842666.66564083 … −83569165.87582588 | 104273500.78981495 | true / false |
| `streams_random_forest_alternative` | r2 | 0.7932067058276269 (0.012813514816835089) | 0.37550019193347595 (0.05180374558462923) | 0.417706513894151 (0.06347077508802847) | 0.2932242550782195 … 0.5564887024938397 | 0.2127949537793118 | true / false |

### `in_spotify_playlists` (untransformed count, 40 predictors)

| Model | Metric | Train mean (SD) | Validation mean (SD) | Gap mean (gap SD) | Gap min … max | Validation range | overfitting / instability flags |
|---|---|---|---|---|---|---|---|
| `platform_outcome_poisson_baseline` | rmse | 6961.90023989369 (200.81420293235647) | 8308.479150662806 (2076.9183711998485) | −1346.5789107691173 (2193.6210485781035) | −6125.87416357924 … 907.8683367857602 | 6715.829694518083 | true / false |
| `platform_outcome_poisson_baseline` | mae | 4276.345086128894 (109.98502007694779) | 4671.534035401902 (355.47422897486865) | −395.1889492730084 (455.7252755185934) | −1163.028570483314 … 295.4535076480579 | 1113.2908980621523 | true / false |
| `platform_outcome_poisson_baseline` | r2 | 0.21994941623541092 (0.035442279122721534) | −0.2999384237353066 (0.9940727675839277) | 0.5198878399707175 (1.0251778590229312) | −0.050168042249258304 … 3.1122891577533838 | 3.05059794024091 | true / true |
| `platform_outcome_random_forest_alternative` | rmse | 2728.6037980520396 (105.42836474773235) | 5840.837776736536 (720.1041112646841) | −3112.233978684497 (813.2241985244274) | −4703.640612529417 … −1837.4979617557424 | 2505.587518015449 | true / false |
| `platform_outcome_random_forest_alternative` | mae | 1562.9260644859676 (67.27698403666012) | 3399.5853944285054 (412.6116057010399) | −1836.6593299425376 (475.8896791356428) | −2630.3294671034546 … −1147.2796510608625 | 1256.8542757669184 | true / false |
| `platform_outcome_random_forest_alternative` | r2 | 0.8802117428121131 (0.006417644314069777) | 0.43301021065269957 (0.06807987928957777) | 0.4472015321594138 (0.07306580018067925) | 0.3494402982706457 … 0.631887277773844 | 0.26373538389140927 | true / false |

Per-fold train min/max values and the train/std ranges are present in the source for every row but are not reproduced above; train SD is shown for comparison with validation SD.

### Flag summary (as reported)

- `overfitting_signal: true` in 10 of 12 model-metric rows; `false` only for `streams_ridge_baseline` `rmse` and `mae`.
- `instability_signal: true` in 2 of 12 rows: `streams_ridge_baseline` `r2` and `platform_outcome_poisson_baseline` `r2`; `false` in the other 10.
- The finding states the flags but **does not report the threshold or rule** used to assign them.

## Learning-curve evidence (5 folds, first repeat only)

Gap by training fraction (`gap_mean`, same sign convention):

| Model | Metric | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| `streams_ridge_baseline` | rmse | −139223151.4149774 | −28999917.252249766 | −26355684.618839264 | −17292942.95899079 |
| `streams_ridge_baseline` | mae | −69053825.58759214 | −11530617.122212851 | −17835882.575588096 | −14585451.648617899 |
| `streams_ridge_baseline` | r2 | 0.6447287188446474 | 0.2191102977827471 | 0.10326672412756262 | 0.07741401363396783 |
| `streams_random_forest_alternative` | rmse | −219838716.70265016 | −179991756.5003491 | −196052215.0515952 | −190610108.57856202 |
| `streams_random_forest_alternative` | mae | −147484552.66224122 | −128636266.7031606 | −131695049.52276151 | −130199594.62159891 |
| `streams_random_forest_alternative` | r2 | 0.49383073877700623 | 0.42629853818448016 | 0.43564676250240497 | 0.4258079706985084 |
| `platform_outcome_poisson_baseline` | rmse | −14306.980390423874 | −1440.714478214763 | −843.6678884541652 | −953.6493955757329 |
| `platform_outcome_poisson_baseline` | mae | −3511.197513706263 | −682.5080901035332 | −428.58030487188387 | −330.7770901854061 |
| `platform_outcome_poisson_baseline` | r2 | 10.29766406614706 | 0.3890978251128302 | 0.26873629252804604 | 0.26898082982361543 |
| `platform_outcome_random_forest_alternative` | rmse | −2759.096278087415 | −2996.0442192409164 | −2928.0853527779827 | −3059.561583189739 |
| `platform_outcome_random_forest_alternative` | mae | −1741.5173951734564 | −1784.5449763810043 | −1742.7531743694876 | −1798.7430370314755 |
| `platform_outcome_random_forest_alternative` | r2 | 0.44757707037214906 | 0.4375173668669775 | 0.4229016926073729 | 0.4345848264600306 |

Endpoint extract (train / validation at fraction 0.25 and 1.0):

- `streams_ridge_baseline` `r2`: 0.07166794349955057 / −0.5730607753450968 at 0.25 → −0.042114119281471615 / −0.11952813291543944 at 1.0.
- `streams_ridge_baseline` `rmse`: 544858290.8613224 / 684081442.2762998 at 0.25 → 578211453.5217508 / 595504396.4807416 at 1.0.
- `streams_random_forest_alternative` `r2`: 0.7834348396817996 / 0.28960410090479344 at 0.25 → 0.7958586519277236 / 0.37005068122921525 at 1.0.
- `platform_outcome_poisson_baseline` `r2`: 0.5295041040407329 / −9.768159962106328 at 0.25 → 0.2178896544888067 / −0.05109117533480876 at 1.0.
- `platform_outcome_poisson_baseline` `rmse`: 5534.808573161876 / 19841.78896358575 at 0.25 → 6976.131807149706 / 7929.78120272544 at 1.0.
- `platform_outcome_random_forest_alternative` `r2`: 0.8461627545460686 / 0.39858568417391965 at 0.25 → 0.8779442770738151 / 0.4433594506137843 at 1.0.

Pattern as reported by the numbers: the two baseline models show gaps that shrink sharply as training fraction increases (largest at 0.25), whereas both random-forest alternatives show gaps that are large and roughly flat across fractions. The 1.0-fraction learning-curve values differ slightly from the 15-fold summary (e.g. ridge `rmse` validation 595504396.4807416 vs 596750354.505161) because curves use only the first repeat's 5 folds — this is a difference in fold sets, not a reported contradiction.

## Exceptions and anomalies

- `streams_ridge_baseline` `r2` is negative on both train (mean −0.0418) and validation (mean −0.1243), i.e. worse than a constant-mean reference on both splits; its best validation fold reaches only 0.004630157935967882 while the worst is −0.4938963408813839.
- `platform_outcome_poisson_baseline` `r2` validation is negative on average (−0.2999) with validation values spanning −2.8105509532645128 to 0.24004698697639704 (range 3.05059794024091) and gap values spanning −0.0502 to 3.1123 — the widest relative instability in the finding.
- Validation SD exceeds train SD by a wide margin in every row (e.g. streams ridge `rmse`: 49988271.50 vs 12227140.97; platform RF `r2`: 0.0681 vs 0.0064).
- Although validation error exceeded train error in all 12 rows, `streams_ridge_baseline` `rmse`/`mae` are flagged `overfitting_signal: false` while its `rmse` validation range (157148230.74434626) is the largest in the streams outcome; without the flagging rule the basis for this classification cannot be verified from the finding.
- The finding does not state the scale on which `rmse`/`mae` for `streams` are reported. Fitting uses `log1p`, but the magnitudes (~5.8×10⁸) are consistent with raw stream counts rather than log scale — this is an inference from magnitude, not a stated fact.

## Limitations and caveats

As reported in the finding:

1. Models were refit inside each CV training fold using R7 hyperparameters; R7 persisted artifacts were **not** re-scored on a single held-out set (the declared `held_out_test_size: 0.2` is not shown to have been used for scoring).
2. The modest sample (~953 rows) limits precision of fold-level estimates.
3. Learning curves use the first repeat's folds only, to bound computational cost.

Additional boundaries visible in the evidence:

- No significance tests, confidence intervals, or formal thresholds for the overfitting/instability flags are reported; the assessment rests on gap means/SDs and metric ranges.
- Train min/max and validation min/max exist per row but were not all reproduced here.
- `n_predictors: 40` against ~953 rows is the ratio the task context flagged as an overfitting risk; the finding does not test reduced predictor sets or regularisation strength.

## Coverage against the task question

- Supported: per-model, per-metric train-vs-validation comparison; gap quantification (mean, SD, min, max, range) over 15 folds; repeated CV; learning curves for both outcomes; variability across resamples.
- Not verifiable from the finding: whether the four listed models are the complete R7 candidate set (the finding does not enumerate R7's models), and the rule behind the `overfitting_signal` / `instability_signal` labels.
- Not supplied in task context: expected deliverables and acceptance criteria, so satisfaction of those cannot be asserted.

## Detailed evidence

Two evidence artifacts are declared. Their contents were not opened or inspected; the metadata below is as supplied.

- `R8_T2_E01` — `output/runs/spotify_plan_01/evidence/R8_T2/train_validation_gap.csv` (csv, 360 records). Description: per-model, per-metric, per-fold train and validation values with computed gaps. Columns: `model`, `metric`, `fold`, `split`, `value`, `gap`, `repeat`, `outcome`, `outcome_type`. Purpose: detailed supporting evidence for the overfitting and stability assessment.
- `R8_T2_E02` — `output/runs/spotify_plan_01/evidence/R8_T2/stability_plot.png` (png). Description: plot of train-versus-validation metric distributions per model across folds. Purpose: visual evidence supporting the stability conclusion.

## Artifacts and source references

- Run: `spotify_plan_01`; responsibility `R8`; task `T2`.
- Validation protocol: `repeated_k_fold_cross_validation`, `n_splits: 5`, `n_repeats: 3`, `random_state: 42`, `total_folds: 15`, `held_out_test_size: 0.2`.
- Outcome statement in the finding: all R7 outcomes are regression targets (streams continuous/`log1p`; platform counts non-negative integers); metric set RMSE, MAE, R².
- Learning curves: `feasible: true`, `n_folds: 5`, training fractions 0.25/0.5/0.75/1.0.
