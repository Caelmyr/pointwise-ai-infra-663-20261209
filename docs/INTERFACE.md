# Operations

Start each request with an `op` string. `start` and `stop` describe two knot indices; the recorded values include both endpoints. An optional `revision` selects an existing revision in this session and otherwise means current. Exact quantities in rational fields use an integer or a string representing an integer or numerator/denominator.

| Operation | Additional fields | Response |
|---|---|---|
| `open` | `ticks`, `magnitudes`, `energy`, optional `areas` | New revision zero, inferred samples and actual full area. |
| `area` | `start`, `stop`, optional `revision` | Actual samples, signed area and energy for inclusive knots. |
| `export` | `start`, `stop` | Records the returned signed knots and advances revision. |
| `add_areas` | `areas` | Incorporates signed area observations with current inferred trace. |
| `inspect` | optional `revision` | Summary with whole area, sample signs, number of observations and exported knots. |
| `observations` | none | Original tick, magnitude and energy input records. |
| `history` | optional `after`, `limit` | Historical summary page with cursor. |
| `point` | `time`, optional `revision` | Linear interpolation at an exact physical time. |
| `probe` | `times`, optional `revision` | Up to 32 independent timestamp probes in source order. |
| `clip` | `begin`, `end`, optional `revision` | Signed, absolute and squared integral at rational sample times. |
| `segments` | `start`, `stop`, optional `revision` | Per-segment signed area, original and reconstructed energy and slope. |
| `crossings` | `start`, `stop`, optional `revision` | Exact isolated zeros and spans of identically zero readings. |
| `statistics` | `start`, `stop`, optional `revision` | Extremes, means, and exact duration-weighted variance. |
| `cumulative` | `start`, `stop`, optional `revision` | Signed and squared integrals at successive knots. |
| `compare` | `first`, `second`, `start`, `stop` | Difference between revisions' signed area and changed knot values. |
| `exports` | optional `revision` | Actual referenced samples, exported values and comparison. |
| `diagnostic` | optional `revision` | Actual measurement area and exported sample discrepancies. |
| `ranges` | `start`, `stop`, optional `revision` | Component directions and bounds of existing area reports. |
| `csv` | `start`, `stop`, optional `revision` | Current or historical samples as CSV. |
| `reports` | optional `revision` | Recorded signed area reports. |
| `verify` | `samples`, optional `revision` | Proposed samples checked against exact measurements and exported knots. |
| `components` | none | Potential independently flippable groups from the observed energy. |
| `energy_moments` | `start`, `stop`, optional `revision` | Time center and variance weighted by squared signal. |
| `threshold_time` | `start`, `stop`, `threshold`, optional `revision` | Exact durations spent above, below, and equal to an exact signed amplitude. |
| `energy_profile` | `begin`, `end`, optional `revision` | Exact clipped contributions and total energy. |
| `report_groups` | optional `revision` | Which observed signed windows depend on each component orientation. |
| `interval_projection` | `start`, `stop`, optional `revision` | Per-component and aggregate attainable bounds before other area constraints. |
| `close` | none | Final trace summary, ends current session. |

A request may use up to 65,536 bytes including newline. Duplicate fields and malformed records return structured errors. Both `open` and `add_areas` reject malformed observations without clearing an active trace. Status `error` records include current revision where possible. `history` starts after -1, reports up to 64 entries at a time, and returns null after the final page.
