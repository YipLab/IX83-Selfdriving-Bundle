---
name: cleanup-tmp
description: Use for reviewed IX83 research cleanup, recovery of qualified evidence from tmp, deduplication against original share data and verified retention through a one-shot Windows scheduled task.
---

# Review and retire research scratch

Read the bundle conventions, Windows execution gate and owning project's test guidance first. Get scope from the live request. The scheduler supplies no extra permission. Stop if a file is changing, in use, outside the reviewed root or behind a reparse point. Exclude active studies, originals, primary tracks and unknown evidence. Never recursively purge tmp.

1. Inventory exact files beneath bundle tmp with sizes, nanosecond mtimes and SHA-256. Trace readers and citations. Preserve methods, run settings, source versions, plots, exclusions, calibration identities, failed controls and provenance in 07_experiment_notebook or 08_session_logs. Create README files and refresh both applicable indexes. Keep prior seals and document supersession.
2. Read recordings directly from the original share. Prove every claimed duplicate byte for byte or reproduce it and verify its hash, including page selection and geometry. Exercise the replacement reader before retiring anything. Prefer regenerated data over cold copies. Use E:/redsun_data_archive only for required large retained results. Put new movie output in its own native processed result folder.
3. In 08_session_logs/<record> write <batch>.csv with header `source,bytes,mtime_ns,sha256,action,target,other_hash,peer_ns,reason`. Use slash paths relative to tmp for source. Inspect scripts/retain.py for exact guards. Actions session and notebook use targets relative to 08 and 07. Cold and cold-note use the corresponding E: session_logs and experiment_notebook roots, with lowercase action names. For published use the verified processed UNC file, peer digest and mtime. For rebuilt supply a reproducible reference and verified matching digest. Cache applies only to recognized disposable paths. Store comparison logs alongside the plan. Never infer equivalence from filenames.
4. Review the whole plan, record its digest independently and use PowerShell 7 from the bundle. Supply the reviewed record, batch and digest as variables. Run copy-cold only for cold batches. Run stage, inspect the complete outcome CSV and spot-check the relocated readers. Run retire only on that unchanged, successful plan with authorization. Do not automate acceptance of new hashes.

```powershell
$opts = @{Record=$record; Batch=$batch; PlanHash=$reviewedDigest}
& ./11_skills/cleanup-tmp/scripts/copy-cold.ps1 @opts
& ./11_skills/cleanup-tmp/scripts/dispatch.ps1 @opts -Phase stage
# Review the stage report before proceeding.
& ./11_skills/cleanup-tmp/scripts/dispatch.ps1 @opts -Phase retire
```

The dispatcher runs once as the interactive user at limited privilege and unregisters after completion. If disconnected, inspect task state and logs before retrying. Preserve mismatches and partial copies for review. Reconcile unique source paths and bytes across outcomes. Check references, re-run the owning audits, report leftovers and record what moved versus what was removed. Do not alter ACLs or create a recurring job.
