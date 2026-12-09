# Trace session

Measure knot times and magnitudes, one energy per segment and any available signed area windows. Open a trace and inspect its current reconstruction. Compare the reconstructed signed area to a numerical field measurement. `verify` accepts externally measured signed samples as a diagnostic. `area` reads the actual signal, `export` records the selected sampled window as released, and `csv` prepares a snapshot for analysis without a new export. When another signed area observation arrives, `add_areas` evaluates it in the same open session. Use `compare` to see the actual signed differences between revisions. `observations` and `reports` show the retained source measurements. `close` ends the session, and a later `open` starts fresh.

`sample_data/lab-trace.jsonl` uses alternating signed adjacent knots over irregular time intervals, then reads a subwindow and confirms exact full-area measurements. The file also includes rational interpolation and a historical read.
