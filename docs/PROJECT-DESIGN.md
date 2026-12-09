# Measured signal architecture

AI Infra 与底层算法

## 功能模块

| ID | Responsibility | Contract | Core | Tests |
|---|---|---|---|---|
| M1 | Physical signal integration | Exact observations, rational interpolation and integrals | `pulse/measured_signal/model.py` `pulse/measured_signal/integrals.py` `pulse/measured_signal/analysis.py` `pulse/measured_signal/moments.py` | `tests/test_integrals.py` `tests/test_analysis.py` |
| M2 | Polarity reconstruction | Relative signs, area observations and orientation bounds | `pulse/polarity_solver/groups.py` `pulse/polarity_solver/search.py` `pulse/polarity_solver/constraints.py` | `tests/test_polarity.py` `tests/test_boundaries.py` |
| M3 | Persistent trace session | Actual exports, historical reads and atomic changes | `pulse/signal_session/core.py` `pulse/signal_session/readbacks.py` | `tests/test_workspace.py` `tests/test_console.py` |

The numerical trace starts from independent energy readings and magnitude data. The solver reconstructs actual signed sample values. The session stores each reconstruction and export, and yields the samples for exact integration and later use.

## 回归边界

| ID | User-visible behavior | Location | Tests |
|---|---|---|---|
| TRAP-09 | Wide consecutive timestamps and squared amplitudes preserve exact integrals and interpolated readings. | `pulse/measured_signal/integrals.py` | `tests/test_integrals.py` |
| TRAP-43 | Zero energy spans return no energy centroid, and the zero plateau duration is explicit. | `pulse/measured_signal/moments.py` | `tests/test_analysis.py` |
| TRAP-14 | Reject inconsistent report batches atomically and permit a valid retry. | `pulse/signal_session/core.py` | `tests/test_workspace.py` |
| TRAP-31 | Oversize physical lines are entirely discarded before subsequent current readback. | `pulse/__main__.py` | `tests/test_endpoint.py` |
