# Simulations and reconstruction references

Versioned, hardware-free reconstruction and simulation sources used to interpret
recorded scans. Nothing here opens a camera, stage or Micro-Manager session; each
entry reads recorded data or generates synthetic input, and none of it is
operational acceptance for the acquisition path.

| entry | purpose | status |
| --- | --- | --- |
| [488 field relocation](field_relocation_488/README.md) | Recover earlier neighbourhoods after simulated growth using spatial density and masked correlation | offline benchmark, 2026-12-13 |
| [Continuous scan stitching](continuous_scan_stitch/README.md) | Register and place a continuously translated specimen: overlap-blended panorama or slit reconstruction, with scan-axis alignment and optional motion deconvolution | current, versioned 2026-10-20 |

## Conventions

- Each entry states its provenance, the exact source revision it was taken from and
  a content hash, so a later change to the same file is visible rather than silent.
- Entries keep their own usage notes beside the source. Method claims belong in the
  entry, not in this index.
- These sources are references for interpreting recorded data. They do not
  establish acquisition readiness, stage calibration or physical acceptance; those
  remain with the owning plans under `02_docs_offline/`.
