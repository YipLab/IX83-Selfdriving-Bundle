# IX83-Automation

Instrument profiles, integration code and evidence for the IX83 microscope and the separate `ix71-system` host. The checkout is named IX83-Selfdriving-Bundle. The primary acquisition application is [Redsun searching and imaging](03_external/redsun-searching-is-imaging/README.md); [RTASPT](03_external/Realtime-Anisotropy-SPT-Analysis/docs/architecture.md) owns recorded-data processing.

## Instrument profiles

- **IX83:** the [Ludl/PVCAM and Sapphire profile](03_external/redsun-searching-is-imaging/docs/ix83_ludl_sapphire.md) uses its own stage, camera and optics service, including the Arduino shutter. Configuration, calibration and physical acceptance remain open; see the [IX83 setup plan](02_docs_offline/device_bundle_setup_plan.md).
- **ix71-system:** the separate profile uses an ASI stage and associates the AAAOTF with the ix71 instrument. Redsun implements an AAAOTF shutter service, including persistent service attachment; physical acceptance remains pending. The owning ix71 setup record is absent from this checkout: follow the [recovery gate](02_docs_offline/device_bundle_setup_plan.md#missing-ix71-setup-record) before relying on historical hardware or acceptance summaries.

The profiles share acquisition infrastructure, but their devices, wiring, calibration and acceptance evidence are not interchangeable. Historical AOTF calibration software and its transfer record are also absent from this checkout. The [hardware availability snapshot](02_docs_offline/hardware_devices_available_to_agents.md) does not authorize device access.

## Start here

Read the [contributor conventions](AGENTS.md), [setup plan](02_docs_offline/device_bundle_setup_plan.md), [environment inventory](02_docs_offline/python_environment_inventory.md), and [architecture](02_docs_offline/architecture_flowchart.md). The [current priorities](02_docs_offline/redsun_rtaspt_integration_next_steps.md#immediate-handoff-priorities-rechecked-2026-11-18) cover software qualification, profile completion, experimental APR and recovery of missing records.

Redsun uses the installed [planner](03_external/sample_search/README.md) for reusable plans and calculations. The [IX83 acquisition package](04_code/ix83_acquisition/README.md) remains a temporary compatibility and qualification path. The app's locked planner revision and bundle planner checkout are distinct; use the app lock when qualifying the app. APR remains experimental and physical acceptance remains separate from hardware-free checks.

The numbered directories contain offline documentation, external software, instrument code, simulations and module descriptions. Browse the [experiment notebook index](07_experiment_notebook/README.md) and [session evidence index](08_session_logs/README.md) for supporting records and their limitations.
