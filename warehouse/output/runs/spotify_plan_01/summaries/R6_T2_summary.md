# T2 — Artist-Level Anomalies and Aggregation/Name-String Artifacts

## Task context

The task asked which artists are anomalous in catalog size or aggregate performance, and whether those anomalies reflect genuine artist-level success or artifacts from treating full `artist(s)_name` strings as entity keys. The intended method was to build an artist-string summary, compute song counts and parsed stream aggregates, flag outliers, and inspect flagged artists for one/few-song concentration versus broad catalogs plus ambiguous naming.

No formal expected deliverables or acceptance criteria were supplied in the task context, so completion cannot be checked against explicit criteria. The finding reports `status: completed` and `errors: []`.

## Execution basis

- Dataset: `953` rows and `645` distinct full artist strings.
- Multi-artist records: `366` of `953` rows. Each full `artist(s)_name` string was treated as one entity; strings were not split into canonical artists.
- Flag rule: `catalog_size_flag = IQR(1.5) OR modified-z(>3.5) outlier on song_count`; `performance_flag = IQR OR modified-z outlier on median_streams OR total_streams`.
- Parsing summary:
  - `streams`: `0` missing, `1` parse failure across `953` rows.
  - `in_deezer_playlists`: `0` missing, `0` parse failures across `953` rows.
  - `in_shazam_charts`: `50` missing, `0` parse failures across `953` rows.

## Key findings

The finding flagged `161` artist strings. Flag distribution:

| Flag type | Count |
|---|---:|
| Catalog size only | 52 |
| Performance only | 57 |
| Both catalog size and performance | 52 |

Driver/verdict distribution across the `161` flagged entries:

| Verdict | Count |
|---|---:|
| `aggregation/naming artifact` | 85 |
| `plausible but concentrated (one/few songs)` | 47 |
| `mixed (possible artifact, broad catalog)` | 19 |
| `plausible exceptional catalog/performance` | 10 |

The finding’s conclusion is that artist-string grouping is not a canonical identifier. Multi-artist strings and collaboration separators can inflate catalog size and aggregate metrics. Broad-catalog flagged artists without naming ambiguity are treated as plausible exceptional cases; flagged artists with naming issues and one/few-song concentration are treated as likely aggregation/naming artifacts.

## Largest catalogs and top aggregate performers

The largest catalog strings were Taylor Swift (`34` songs), The Weeknd (`22`), Bad Bunny (`19`), SZA (`19`), and Harry Styles (`17`). All were flagged.

| Artist string | Songs | Median streams | Total streams | Verdict |
|---|---:|---:|---:|---|
| Taylor Swift | 34 | 322,967,023.5 | 14,053,658,300 | mixed |
| The Weeknd | 22 | 263,726,852.0 | 14,185,552,870 | mixed |
| Bad Bunny | 19 | 338,422,004.0 | 9,997,799,607 | mixed |
| SZA | 19 | 98,709,329.0 | 4,557,811,204 | mixed |
| Harry Styles | 17 | 311,482,393.0 | 11,608,645,649 | plausible exceptional |

These top catalog entities illustrate the main ambiguity: broad catalogs are real within the string-level data, but the strings also overlap with collaboration strings via substring matches. The finding therefore classified four of the five as `mixed`, not purely exceptional.

## Plausible exceptional broad-catalog cases

Ten flagged strings were classified as `plausible exceptional catalog/performance` because the anomaly was broad-based and no naming ambiguity was detected:

| Artist string | Songs | Median streams | Total streams |
|---|---:|---:|---:|
| Adele | 4 | 1,284,865,994.0 | 4,508,746,590 |
| Arctic Monkeys | 4 | 1,282,179,788.0 | 5,569,806,731 |
| BLACKPINK | 3 | 482,175,240.0 | 1,269,030,423 |
| Harry Styles | 17 | 311,482,393.0 | 11,608,645,649 |
| IVE | 4 | 256,643,391.5 | 942,190,597 |
| Joji | 3 | 988,515,741.0 | 2,357,270,185 |
| Lizzo | 3 | 723,894,473.0 | 1,695,478,069 |
| NewJeans | 6 | 314,095,063.5 | 1,544,567,007 |
| Olivia Rodrigo | 7 | 850,608,354.0 | 7,442,148,916 |
| Steve Lacy | 3 | 822,633,917.0 | 1,945,132,459 |

## Plausible but concentrated cases

`47` flagged strings were classified as `plausible but concentrated (one/few songs)`, meaning the finding judged the anomaly plausible as an exceptional hit rather than a broad catalog effect. This group includes many single-song or small-catalog artists with very high median streams, for example:

- `Tones and I` — `1` song, median/total `2,864,791,672`.
- `Glass Animals` — `1` song, median/total `2,557,975,762`.
- `Queen` — `1` song, median/total `2,197,010,679`.
- `Hozier` — `1` song, median/total `2,135,158,446`.
- `Vance Joy` — `1` song, median/total `2,009,094,673`.
- `Avicii` — `2` songs, median `1,713,377,373`, total `3,426,754,746`.

For one-song strings, `median_streams` and `total_streams` are identical by construction, so a performance flag on such a string is necessarily driven by that single song.

## Aggregation/naming artifacts

`85` flagged strings were classified as `aggregation/naming artifact`. The dominant patterns were:

- Collaboration strings containing a separator or multiple artist names, often with one song and high streams. Examples:
  - `Post Malone, Swae Lee` — `1` song, median/total `2,808,096,550`.
  - `Justin Bieber, The Kid Laroi` — `1` song, median/total `2,665,343,922`.
  - `The Chainsmokers, Halsey` — `1` song, median/total `2,591,224,264`.
  - `The Weeknd, Daft Punk` — `1` song, median/total `2,565,529,693`.
  - `Drake, WizKid, Kyla` — `1` song, median/total `2,713,922,350`.
- Base-name strings marked as substrings of other collaboration strings, for example `Ariana Grande`, `Dua Lipa`, `Justin Bieber`, `Maroon 5`, `Lady Gaga`, and `The Kid Laroi`.
- Several strings with mojibake/encoding corruption, such as `Beyoncï¿`, `Mï¿½ï¿½ne`, `ROSALï¿½`, `Michael Bublï¿`, and `Jasiel Nuï¿½ï¿½ez, Peso P`, which can create or obscure artist identities and were included in naming checks.

The substring rule is important: a base artist can be labeled an artifact simply because its name appears inside a collaboration string, even though the base string itself may be a valid grouping. Artifact verdicts should therefore be read as grouping-risk flags, not proof that every song in the base string is misattributed.

## Mixed cases

`19` flagged strings were classified as `mixed (possible artifact, broad catalog)`: the anomaly was broad-based, but the string or base artist also appeared in naming-ambiguity checks. The group is:

`BTS`, `Bad Bunny`, `Billie Eilish`, `Bruno Mars`, `Coldplay`, `Doja Cat`, `Drake`, `Drake, 21 Savage`, `Ed Sheeran`, `Eminem`, `Feid`, `Imagine Dragons`, `Kanye West`, `Labrinth`, `Morgan Wallen`, `Quevedo`, `SZA`, `Taylor Swift`, `The Weeknd`.

These are the cases where the finding could not cleanly separate genuine broad success from collaboration/substring grouping effects.

## Naming and grouping diagnostics

- `104` artist strings appear in `ambiguous_naming_cases`.
- Recorded ambiguity types are:
  - `contains collaboration separator/marker`
  - `substring of other artist string(s): ...`
- Some entries have both types.
- The ambiguity dictionary covers both collaboration strings and base names, e.g. `Taylor Swift` is noted as a substring of `Ed Sheeran, Taylor Swift`, `Lana Del Rey, Taylor Swift`, `Taylor Swift, Ice Spice`, and `Taylor Swift, Lana Del Rey`.
- The driver labels are not a simple function of `song_count`. For example, `Kendrick Lamar` has `12` songs but is labeled `one/few songs` and classified as an artifact, while `Drake` has `4` songs and is labeled `broad catalog` / mixed. The finding does not provide the threshold or rule that reconciles these labels.
- Catalog-size flags include artists with only `2` or `3` songs, such as `(G)I-DLE`, `BLACKPINK`, and `Burna Boy`. On a highly discrete `song_count` distribution, the IQR rule is permissive and “catalog-size anomaly” does not necessarily mean a large absolute catalog.

## Limitations reported by the finding

- `artist(s)_name` is treated as an entity key, not a canonical artist ID; multi-artist strings are not split.
- Aggregate platform metrics are sums over the artist string and are sensitive to catalog size.
- Univariate IQR/modified-z flags are sensitive to skew and heavy tails.
- `1` `streams` parse failure is reported but its handling and effect are not described.
- `in_shazam_charts` has `50` missing values; the effect on `shazam_charts_sum` is not described.

## Detailed evidence

The finding supplies two evidence-file paths as plain strings. No artifact IDs, formats, descriptions, columns, or record counts were supplied, and the file contents were not inspected.

- `output/runs/spotify_plan_01/evidence/R6_T2/artist_level_summary.csv`
- `output/runs/spotify_plan_01/evidence/R6_T2/flagged_artist_drivers.csv`
