# Scientific manuscript update

This Phase 11 supplement updates Deployment, Results, and Limitations in the Phase 10 manuscript. The study design, denominators, and original experimental tables remain applicable.

**Deployment.** Android 1.3.2 (version code 8) displayed all five production telemetry series on the test phone. MQ-2 is reported as raw ADC. The Phase 10 field evidence for firmware af01c21 includes three successful Wi-Fi scans with the phone online and three with it offline, and successful provisioning via offline BLE and an open SoftAP session. The owner confirmed automatic Wi-Fi fallback and MQTT recovery. Transition latency was not instrumented.

**Research results.** The firmware-based host replay matched 73/73 frames and observed a 30,000 ms cutoff on a virtual clock. The MQTT fault fixture shows 27/33 versus 33/33 unique commits. On seven previously opened Mendeley runs, COMMON_SENSOR Hybrid achieved F1 0.889 and abstained (UNKNOWN) on all seven during the sustained missing-data condition. The advisory model remains offline, separate from actuator control.

**Limitations.** Automatic SoftAP activation during concurrent loss of all stored networks, physical output and NVS timing, and independent AI validation remain open. A fixed production observation window uses persisted sensor records and backend events to measure record spacing and backend transitions. These observations alone cannot identify packet-loss rate or the radio-level recovery latency. [Observation method](PRODUCTION_STABILITY_REPORT.md) · [Evidence matrix](SCIENTIFIC_EVIDENCE_MATRIX.csv)
