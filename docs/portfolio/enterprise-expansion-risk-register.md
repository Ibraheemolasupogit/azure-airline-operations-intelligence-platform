# Enterprise Expansion Risk Register (E00/E01 Baseline)

Initial register after baseline audit (E00) and synthetic schedule remediation (E01). Severity
is directional for expansion planning only.

| ID | Risk | Severity | Mitigation / gate |
| --- | --- | --- | --- |
| R-01 | Development vs CI profile drift | Medium | `validate-data-dev` in `make quality`; schedule regression tests |
| R-02 | Generator–validator contract drift | High | Keep FS-010 mirrored in generation invariants; do not weaken validation YAML |
| R-03 | Multi-tool agent leftover artefacts | Medium | `make clean`, `validate-portfolio-readiness`, `.gitignore`; scan boundaries exclude `.venv` only |
| R-04 | Accidental cloud deploy or secrets | High | Static forbidden-command checks; reference-only `infra/` |
| R-05 | Simulated capabilities misrepresented as production | High | README/milestone boundaries; evidence pack reviews |
| R-06 | Minimal runtime dependencies limit DS/Azure expansion | Medium | Owner-approved optional extras; preserve credential-free path |
| R-07 | Monolith package growth / CI duration | Medium | Modular domains; bounded CI + dev gates before full-scale pipelines in CI |
| R-08 | `operating_date` vs UTC departure misalignment (dev ~90.5% rows) | **Low (mitigated E02)** | Origin-local semantics; `utc_departure_date`; FS-011–FS-014; capacity summary |
| R-12 | Enterprise schema sprawl vs M1–M12 consumers | Medium | Optional `enterprise_extensions`; CI off; manifest-only validation of present datasets |
| R-13 | Development fleet sizing for 504-flight demand | Low (mitigated closeout) | 12 aircraft documented; fleet-sizing experiment; capacity summary |
| R-14 | Scaling benchmarks not production evidence | Low | `scripts/e02_scaling_benchmark.py`; aggregate tables in E02 milestone §D; memory/time ceilings; do not commit raw scale runs |
| R-15 | Seed-dependent delay class skew (no fixed on-time ratio) | Medium | Driver-based delays only; CI `operational_scale`; `test_e02_delay_class_distribution.py`; document extreme seeds (e.g. seed 7) |
| R-09 | No automated full development pipeline in CI | Low | `make development-pipeline` for release evidence; consider nightly job later |
| R-10 | Empty `optimisation` domain placeholder | Low | Explicit milestone before OR features |
| R-11 | Static scans missing repo-owned secrets if exclusions too broad | Medium | `test_validation_scan_boundaries.py`; periodic review of `EXCLUDED_PATH_PARTS` |

**E01 final status:** R-02 mitigated for FS-010; R-01 mitigated by dev quality gate; static scans
coexist with `.venv`; R-08 elevated and scoped to E02.

**E02 status:** R-08, R-13 mitigated; R-14/R-15 accepted limitations (synthetic benchmarks and
delay variance); enterprise extensions behind flag; see
[`e02-enterprise-aviation-data-model.md`](../milestones/e02-enterprise-aviation-data-model.md).