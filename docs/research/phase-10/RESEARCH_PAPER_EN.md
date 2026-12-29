# Reliability-Aware Advisory Inference and Firmware-Based Validation for a Fire-Monitoring IoT System

## Abstract

We evaluate whether channel-wise fallback, durable telemetry delivery, and replay of shared firmware logic support reproducible safety-adjacent research. A thermal-only classifier is selected on NIST TN1947 and transferred without target-domain adaptation to eight previously unused FR4019 runs. On clean target measurements, the selected hybrid achieves F1 0.500, compared with 0.667 for Random Forest and 0.667 for a feature-matched V5-style comparator. It scores all runs under combined data faults and misses all four positive runs. In a paired transport experiment, durable FIFO delivers 816 of 968 samples before the fixed deadline, compared with 672 for send-once. Neither yields a positive F1 for the selected hybrid under this workload. Two shared-firmware host traces exercise the 30-second cutoff and the local-verification RESET interlock. The evidence supports bounded and reproducible evaluation of transfer, abstention, and queue policy. Subsequent hardware-compatible experiments show improved coverage for delayed packets on a previously opened cohort, with a nuisance false positive and continued abstention under prolonged loss. Passive product acceptance adds evidence for current production transport and single-device Android notification delivery without changing safety control.

## Introduction

A fire-monitoring IoT device may retain local control while its telemetry is delayed or incomplete. Advisory inference has a different input path and can therefore fail even when firmware controls behave as designed. Evaluation should account for missing evidence, timing, and failure-dependent coverage. The An Tâm case study isolates those questions from physical deployment.

## Related Work

Solórzano and colleagues publish a gas-array study and data spanning multiple campaigns [1]. Work on multimodal missingness [2], selective prediction [3], and predictive uncertainty under shift [4] motivates our use of separate modality experts and reporting of selective risk. End-to-end acknowledgement and duplicate suppression inform the transport design [5]. Firmware-based emulation has separately been studied for embedded targets and radio models [6]. Our comparison focuses on the measured effect of delivery on a fixed advisory model and on separate replay checks for actuator decisions.

## Research Gap

A successful network delivery count says little about the content and freshness of features present at inference time. An increase in predictions may also conceal higher miss rates. A single evaluation can expose these gaps by holding experimental runs, deadline and model configuration constant while varying delivery policy. A firmware replay track can test control behavior even when public sensor inputs cannot be mapped to the embedded device.

## Research Questions

RQ1 asks whether shared firmware supports reproducible control replay and reduces uncertainty about what was executed. RQ2 asks which traffic a finite outbox preserves, and how preservation changes the advisory benchmark. RQ3 asks whether channel-wise fallback improves coverage and the balance of misses and false alarms under sensor faults and cross-source transfer.

## Proposed Method

We extract temperature and relative-humidity features from causal windows, centered by each run's initial 20 seconds. Per-channel logistic classifiers contribute estimates only when sample count, age, plausible range and sustained variability support use. A rule proxy contributes a train-derived nuisance deviation score. The three evaluated configurations use channel fallback, calibration, or calibrated temporal aggregation. The chosen configuration averages the current prediction and an earlier eligible estimate. It emits UNKNOWN if the required input evidence is absent. The control firmware operates independently.

## System Architecture

The experimental path is source measurements, finite outbox, receiver commit and acknowledgement, causal feature reconstruction, and offline advisory. A separate host executes the development project's original control implementation with virtual input and output. Advisory is a projection next to the fixed control trace. Production actuation is outside both paths.

## Dataset and Experimental Protocol

TN1947 has 72 runs in G1–G4. G1/G2 train the shared-modality models, G3 calibrates, and G4 selects the configuration and threshold. G5 remains excluded. FR4019 contributes eight previously unused workbooks, balanced by incipient and nuisance condition. The four pilot workbooks from Phase 4 are excluded. Measurements are scored at 120 seconds on the source test clock. The scoring commit, dataset hashes, model weights and protocol were frozen before opening FR4019 workbook values for scoring. EN‑54 is retained as prior campaign evidence, and no corrected Small Scale results are inferred from ambiguous timestamps [1,7,8].

## Hybrid AI Evaluation

| Configuration on clean FR4019 | F1 | AP | Trapezoidal PR-AUC | False positives / 4 | Misses / 4 |
|---|---:|---:|---:|---:|---:|
| Thermal proxy | 0.727 | 0.501 | 0.417 | 3 | 0 |
| Thermal RF | 0.667 | 1.000 | 1.000 | 4 | 0 |
| V5-style comparator, refitted to the source | 0.667 | 0.875 | 0.866 | 2 | 1 |
| Locked Phase 5 | 0.500 | 0.775 | 0.754 | 2 | 2 |

Under combined faults, the locked model assigns a decision on all eight cases and misses all four positives. Random Forest detects all four positives and flags all nuisance cases in this fixture. The clean paired F1 difference versus RF is −0.167 (run-stratified bootstrap 95% interval −0.667 to +0.190). An RF ranking score can be high while its source-selected decision threshold transfers poorly. **Evidence** [target table](../phase-5/CROSS_DOMAIN_BENCHMARK.csv), `evidence/evaluation/PAIRED_BOOTSTRAP.csv`, `figures/cross-domain-f1-coverage.png`.

## Fault-tolerant Evaluation

We compare four policies over five stress conditions and three matched storage budgets, yielding 60 configurations. With 32 slots and a long outage, static reservation reduces severe-event loss from four to zero while increasing aggregate losses from 49 to 55. The reboot-between-commit-and-ACK case loses six ACKs in flight for both FIFO and static reserve. FIFO eventually commits and acknowledges 94 of 100 events. Static reserve commits and acknowledges 87. Both use idempotent commit. **Evidence** [queue frontier](../phase-5/QUEUE_POLICY_PARETO_ANALYSIS.csv), `figures/queue-32slots-tradeoff.png`.

## Digital Twin Validation

Two new fixtures produce 50 reproducible frames. With flame still confirmed, pump ON precedes cutoff by 30,000 ms on the virtual clock. The RESET fixture rejects stale DHT and missing on-site verification, then applies a verified RESET once the fresh-sample guard passes. Four advisory outcomes per frame preserve actuator, timer, state, and command trace. **Evidence** [host report](../phase-5/TWIN_SAFETY_INVARIANTS.md), `evidence/twin/TWIN_SAFETY_RESULTS.json`.

## Integrated Experiment

When receiver delivery is interrupted for 31 seconds and humidity is missing, FIFO preserves 816 of 968 samples before the deadline while send-once preserves 672. FIFO preserves 128 recent temperature measurements and send-once preserves 136. Both are unable to restore humidity observations, and both have a selected-model F1 of 0. At 43 seconds of outage, all transport strategies abstain on all eight cases under both simulated budgets. **Evidence** [integration report](../phase-5/INTEGRATED_EXPERIMENT_REPORT.md), `evidence/evaluation/INTEGRATED_RUNS.csv` and `INTEGRATED_PREDICTIONS.csv`.

## Ablation Study

Source-side validation selects calibrated temporal aggregation at threshold 0.35, with weighted cost 10.625. The locked Phase 5 model and the V5-style comparator have the same F1 of zero in the combined target fault, despite improved Brier score for Phase 5 within that scenario (0.277 vs 0.402). Clean-target Brier is worse for Phase 5 (0.273 vs 0.254). Single-channel fallback sustains coverage under humidity loss but has zero target recall. Rejection under the longer transport outage shows a limit of the remaining evidence. **Evidence** `evidence/evaluation/MODEL_SELECTION_GRID.csv`, `CALIBRATION.csv`, and [risk–coverage report](../phase-5/RISK_COVERAGE_REPORT.md).

## Discussion

The results support an engineering methodology for linking network state to causal feature availability and for testing the advisory boundary out of production. More recovered frames alone do not create signal in an absent modality. A reserved queue can preserve more severe events at the cost of total data loss. The selected hybrid should not be preferred from this cross-source pilot merely because it lowers false alarms in one condition. The observed false-negative cost and the uncertainty interval remain central to model choice.

## Threats to Validity

Target estimates use eight runs at one site. The bootstrap addresses run sampling within strata and cannot capture campaign-level or site-level uncertainty. Relative time origins and thermal measurement locations differ between sources. The train/validation workbooks use documented experimental conditions, not field case incidence. Faults and queue resource budgets are deterministic, and surrogate delays may differ from physical MQTT and NVS.

## Limitations

EN‑54 Small Scale still lacks a verified mapping from exported ticks to acquisition time. Recovered FR4019 action anchors and an observed flaming transition do not establish per-run initial ignition. We cannot report early warning, field false alerts per hour, or physical relay timing. The Phase 5 snapshot had no usable MQ-2 variation. Phase 6 recovered three non-rail readings in one owner-confirmed gas exposure. No thermochemical conversion across sources is assumed.

## Conclusion

Shared firmware host replay and a frozen cross-source protocol provide reproducible and falsifiable evidence. A channel-fallback model can retain decision coverage during some faults without retaining discrimination. Durable delivery benefits packet retention but its effect on classification depends on data age and surviving modality. Larger prospective studies with time-aligned onset and independent sites are needed to validate early-warning claims or change field policies.

## Extension through Phases 6–9

### Data, provenance and experimental design

Phase 6 recovered 5,675 historical An Tâm sensor frames and identified 34 incident clusters with telemetry. Only one gas exposure was owner-confirmed. Its three non-rail ADC values represent one trial. FIRE and WARNING emitted by firmware remain system observations. UCI 309 evaluates controlled gas release windows on 36 held-out runs. UCI 270 evaluates six dosed gas identities on 4,364 measurements in three later batches. These outcomes differ from fire-condition recognition. The Mendeley release reconciles nineteen trials across two CSV versions, with twelve fire and seven nuisance trials in one room. Five or more node labels define the curated phase marker. Each trial and all its sensors reside in one role, including all overlapping representations. Phase 7 held out seven trials. Phase 8 reused that opened test for exploratory matched comparisons, with no new independent test. [Dataset register](DATASET_EVIDENCE_MATRIX.csv)

### Expanded method and architecture

The safety branch executes Rule V3 on the ESP32. In a separate path, a receiver admits snapshots before a deadline and propagates quality and explicit missingness into causal features. A finite transport model records commit, application ACK and watermark separately. A native diagnostic path retains the device's measured temperature, humidity, MQ-2 ADC and flame flag. The lab-trained common-modality branch uses temperature and relative humidity. Carbon monoxide, particle counts, MOX responses, ultraviolet photon counts and ADC codes remain instrument-specific. The advisory payload remains a sidecar to the firmware trace. [System architecture](UNIFIED_RESEARCH_ARCHITECTURE.md)

### Digital Twin and fault tolerance evaluation

Phase 3 matched 73 of 73 direct C++ host frame comparisons in five non-segmented cases. Phase 4 covered eight previously unobserved transition entries in its harness and preserved 243 advisory/control comparisons. Phase 5 retained a 30,000 ms virtual pump limit and verified RESET rejection under stale DHT and missing on-site verification. The later historical replays exposed differences between receive-clock projections and physical timing. Phase 8 verified 150 inherited frame/advisory pairs and a nine-frame new host fixture. Phase 9 added passive production observations but no physical cutoff or reset measurement.

Durability changed receipt counts under matched impairment. Phase 5 recovered 816 of 968 before deadline versus 672 for send-once, with F1 zero in both impaired cases. Phase 8's simulated 60-second outage raised pre-deadline commits from 295 to 316, yet both policies supplied zero fresh eligible frames, and all seven cases abstained. Static reservation can reduce critical losses with greater total losses. The production event policy remains unchanged. [Twin evidence](DIGITAL_TWIN_FINAL_EVALUATION.md) · [Transport evidence](FAULT_TOLERANCE_FINAL_EVALUATION.md)

### Hybrid AI evaluation, ablation and null results

Phase 7 full-sensor Hybrid attained four of four fire decisions and no nuisance alarms at the dataset's +120 s endpoint on its seven held-out lab trials. Removing PM reduced detection to two of four. No independent per-trial physical ignition landmark was verified. Phase 8's thermal-only candidate reached F1 0.889 on the seven previously opened trials with four detections and one nuisance alert. In delayed/reordered replay, adaptive Hybrid coverage improved from zero of seven to seven of seven, with four fire detections and one nuisance false positive. The prolonged burst fixture remained seven UNKNOWN. These are exploratory performance estimates. The UCI 309 Hybrid retained coverage with a three-channel omission, and UCI 270's Hybrid macro-F1 fell from 0.407 to 0.290 with four channels missing. Neither experiment establishes An Tâm fire sensitivity. Native MQ-2 agreement was three of three WARNING frames from one owner-confirmed gas trial. [Consolidated metrics](FINAL_BENCHMARK_COMPARISON.csv)

### Product acceptance as operational evidence

Phase 9 used the official application session to observe authenticated REST and three fresh, consecutive realtime frames from the production ESP32. Android 1.3.0 and the official signing certificate were checked by ADB. A harmless one-device Firebase test produced OS notification records in foreground and background. This operational work does not add independent ground truth, retrain a model or test physical actuation. [Acceptance registry](MASTER_ACCEPTANCE_MATRIX.csv)

### Discussion, threats to validity and final conclusions

The evidence supports a reproducible method for tracing transport failure to causal feature support and for preserving the control trace while reporting advisory. The small single-site test and already opened comparisons limit estimates of robustness under site shift. Thermal installation, onset uncertainty and paired observation dependence remain unresolved. Queue simulations approximate resource and network behavior, and Python timing excludes MCU workload and physical sensor response. Failures of transfer and coverage are retained in the artifacts. No model is currently shadow-ready. Future confirmatory testing requires a prospective independent cohort, frozen scoring and safe hardware verification. [Research limitations](../phase-9/RESEARCH_LIMITATIONS.md) · [Reproduction](REPRODUCIBILITY_MASTER_GUIDE.md)

## Phase 10 evidence and deployment boundary

Phase 10 consolidates existing experiments and operational acceptance records. It contributes no additional independent test cohort.

The firmware-based twin agreed on 73 of 73 aligned frames in five uninterrupted traces. The pump cutoff measured 30,000 ms on the harness clock. Limited hardware observations include agreement across 15 stable-state MQTT frames and alignment of 42 out of 44 reported real-world windows. Physical relay and reset timing require separate measurements.

Durable, idempotent delivery increased unique commits from 27 to 33 of 33 in the disconnect simulation. Under the matched long outage and 32-slot budget, static reserve avoided four critical losses but increased total losses from 49 to 55. Delivery after a decision deadline can still make history more complete.

On the seven previously inspected Mendeley runs, the common-sensor configuration had F1 of 0.889. Under delayed packets, coverage rose from 0 of 7 to 7 of 7, including one nuisance false alarm. All seven remained UNKNOWN under persistent packet loss. The native An Tâm result is agreement on three correlated warning frames in one owner-confirmed gas trial.

Physical flame latency, GPIO and relay timing, power-loss recovery, NVS pressure and independent deployment eligibility remain separate acceptance criteria.

## References

1. A. Solórzano et al. *Early fire detection based on gas sensor arrays: Multivariate calibration and validation*. Sensors and Actuators B 352 (2022), 130961. [Article](https://doi.org/10.1016/j.snb.2021.130961). [EN‑54 dataset](https://doi.org/10.5281/zenodo.5707399).
2. N. Neverova et al. *ModDrop: Adaptive Multi-Modal Gesture Recognition*. IEEE TPAMI. [Article](https://doi.org/10.1109/TPAMI.2015.2461544).
3. Y. Geifman and R. El‑Yaniv. *Selective Classification for Deep Neural Networks*. NeurIPS 2017. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html).
4. Y. Ovadia et al. *Can You Trust Your Model’s Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift*. NeurIPS 2019. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html).
5. J. H. Saltzer, D. P. Reed, and D. D. Clark. *End-to-End Arguments in System Design*. ACM TOCS 1984. [Article](https://doi.org/10.1145/357401.357402).
6. F. N. Presti et al. *Creating Digital Twins in Renode: A Case Study with STM32L4 and AT86RF233 ZigBee radio*. IEEE INDUSCON 2025. [Article](https://doi.org/10.1109/INDUSCON66435.2025.11241484).
7. T. Cleary. *Data on Smoke Alarm Performance: A Compilation to NIST TN 1947*. [Dataset](https://doi.org/10.18434/T4530X).
8. T. G. Cleary. *Home Smoke Alarm Project, Alarm Response to Nuisance Sources, Report of Test FR4019*. [Dataset and test descriptions](https://www.nist.gov/el/nist-report-test-fr-4019). [Revised Technical Note 1455‑1](https://www.nist.gov/system/files/documents/2017/04/28/NIST_TN_1455-1_Feb2008.pdf).
9. P. Vorwerk, J. Kelleter, S. Müller, and U. Krause. *Distance-Based Analysis of Early Fire Indicators on a New Indoor Laboratory Dataset with Distributed Multi-Sensor Nodes*. Fire 6(8), 323 (2023). [Article](https://doi.org/10.3390/fire6080323) · [Dataset v2](https://doi.org/10.17632/npk2zcm85h.2).
10. J. Fonollosa et al. *Gas sensor array exposed to turbulent gas mixtures*. [UCI 309](https://doi.org/10.24432/C5JS5P).
11. A. Vergara. *Gas Sensor Array Drift at Different Concentrations*. [UCI 270](https://doi.org/10.24432/C5MK6M).
