# Signed Pulse Integrator

A small standard-library Python console for measuring signed piecewise-linear laboratory signals. Open a trace using sample magnitudes, exact energy measurements and any known signed integrals. Inspect interpolated trace values, cumulative area, energy and zeros. Export a sampled window, incorporate later integral observations and read old revisions.

Python 3.11, with no package installation:

```sh
python3 -B -m pulse < sample_data/lab-trace.jsonl
python3 -B -m unittest discover -s tests -v
docker compose build --pull=false
docker compose run --rm -T pulse < sample_data/lab-trace.jsonl
```

The service accepts one UTF-8 JSON request per line and replies as soon as it has processed that line. `docs/INTERFACE.md` lists the operations and `docs/SIGNAL.md` describes the physical and numerical conventions. Container runs disable networking.
