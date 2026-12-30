# VietShield AI

[Tiếng Việt](README.md) · [![CI](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml)

**Should I verify this Vietnamese message before acting on it?** VietShield flags suspicious SMS, explains which character fragments influenced the linear classifier, and suggests a next step. Its positive class includes both **spam and scams**, including advertising. A high score alone cannot establish fraud.

[Defense slides in Vietnamese](docs/BAO_VE.pdf) · [Lightweight interface](docs/demo/quick.png) · [English SMS](docs/demo/bilingual.png)

[Watch the walkthrough](docs/demo/vietshield.webm) · [OCR review](docs/demo/ocr.png) · [URL checks](docs/demo/url.png) · [Model comparison](docs/demo/models.png) · [Dashboard](docs/demo/dashboard.png)

![A Vietnamese prize message flagged by the character TF-IDF classifier](docs/demo/sms.png)

The recording shows the full local application. The demonstration uses an invented message, a reserved example IP address and a screenshot of the app title. These examples are excluded from the research results.

## Try it locally

Install Python 3.11 and Node.js 24 with npm. Run the following from a terminal.

```sh
git clone https://github.com/Coding-Hater/vietshield-ai.git
cd vietshield-ai
python demo.py --download
```

Open [the app](http://127.0.0.1:18080) when Uvicorn is ready. Use `--port 18081` if the default port is busy. Stop with Ctrl+C. After setup, run `python demo.py --check` and restart with `python demo.py --offline` for a local presentation. The interface is in Vietnamese. Choose **Tin nhắn** for SMS, enter a message and click **Phân tích**. **Đường dẫn** checks a URL as text.

The launcher installs dependencies under `.demo/`. With `--download` it fetches the missing [pinned SMS source](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset/tree/a90e2bd), checks the SHA-256 digest, reconstructs the grouped split and fits the reference baseline in memory using only the 1,357 training rows. Data and model weights stay out of Git. See [source credits and privacy limitations](docs/DATA_CARD.md).

This demo supports SMS and passive URL analysis. PostgreSQL, PaddleOCR and PhoBERT require [separate setup](docs/SETUP.md). The SMS readiness endpoint is [`/api/v1/ready/sms`](http://127.0.0.1:18080/api/v1/ready/sms). Database readiness returns HTTP 503 by design in the lightweight demo.

## How the application works

```mermaid
flowchart LR
    UI[React + TypeScript] --> API[FastAPI]
    API --> OCR[PaddleOCR] -->|Review and correct text| UI
    API --> Mask[Mask identifiers] --> Model[TF-IDF + LR or PhoBERT]
    API --> Rules[Offline URL rules]
    API -->|Opt-in metadata| DB[(PostgreSQL)]
```

- The baseline uses character 3–5 grams. Its explanation ranks signed contributions to log-odds. PhoBERT uses Vietnamese word segmentation and a 128-token limit.
- The URL checker parses strings locally. It never requests the submitted page, resolves its hostname or follows redirects.
- History is optional and scoped to a browser cookie. PostgreSQL stores analysis metadata for 30 days. Raw messages, submitted URLs and screenshots are excluded from history.

## Evidence and limitations

The original 2,991 records yielded 2,263 messages in 1,942 groups after filtering. Related templates stay together. Both models use the same 1,357/452/454 train/validation/test split. Validation determines the regularization parameter, checkpoint and warning thresholds.

| Reference model v2 | Test accuracy | Macro-F1 | False positives / negatives | Macro-F1 across 3 seeds, mean ± SD |
|---|---:|---:|---:|---:|
| Character TF-IDF + logistic regression | 94.93% | 93.90% | 13 / 10 | 93.90 ± 0.00% |
| PhoBERT-base | 96.92% | 96.29% | 9 / 5 | 96.04 ± 0.44% |

Single-run results use seed 42 and a binary threshold of 0.5. The 95% paired group bootstrap interval for the Macro-F1 difference spans −0.51 to +5.80 percentage points. The three training seeds share one split. [Recheck data](docs/RECHECK_V2.json) · [Error analysis and calibration](docs/STUDY.md)

The interface also asks for verification at medium risk. At that operating point PhoBERT misses 4 of 132 positives and flags 20 legitimate messages. The baseline misses 8 and flags 18. Scores are uncalibrated. [Decision thresholds and accent ablation](docs/DECISIONS.md)

## How well do the models transfer?

We froze both v2 models, removed groups linked to any of the original 2,991 messages and selected one representative per remaining group, capped at 500 per source. [Filtering, provenance and confusion matrices](docs/EXTERNAL.md#sms)

| External source | Source-defined positive class | TF-IDF Macro-F1 | PhoBERT Macro-F1 |
|---|---|---:|---:|
| VI Fraud Bench · thormia (upstream describes AI-generated data) | Scam (166/367) | 45.49% | 75.32% |
| Vietnamese SMS Spam Detection | Spam (48/500) | 14.98% | 56.16% |

**Generalization is limited.** At the fixed binary cutoff, PhoBERT missed 74 of 166 source-labelled scams on thormia. The baseline flagged 411 of 452 legitimate messages in the spam sample. The sources use different definitions. Their collection methods and labels have yet to be independently verified. These results do not establish effectiveness in the field.

### Can training on more sources help?

The [v3 adaptation study](docs/ADAPTATION.md) set aside the 500 groups above, added 2,134 other ham/spam groups to training and used two validation sets to select checkpoints. On **712 fresh groups from the same ham/spam source**, Macro-F1 rose from **14.83% to 85.49%** for TF-IDF and from **60.02% to 87.46%** for PhoBERT. Both v3 models missed 22 of 71 spam messages. The TF-IDF comparison includes one message the v2 API would reject. V3 remains offline.

### Transfer to publicly reported scam messages

The independent evaluation now covers **41 groups** from public reports. The [second wave](docs/SMS_EXTENSION.md) adds 11 reported scams and 9 controls after correcting a grouping error found after initial scoring. Both waves use the same three seed pairs and 0.5 cutoff, locked before scoring.

| Mean Macro-F1, v2 → v3 | [First 21 groups](docs/MULTISEED.md) | 20 new groups | All 41 groups |
|---|---:|---:|---:|
| TF-IDF | 65.41% → 55.53% | 74.94% → 74.42% | 70.29% → 64.83% |
| PhoBERT | 68.65% → 75.99% | 64.67% → 61.53% | 66.88% → 69.23% |

PhoBERT v3 improved on the first wave and declined on the second. Both 95% paired bootstrap intervals for the change on new groups include zero. The sample is small, only 9 of the new reports explicitly identify SMS as the channel, and labels lack independent review. The application still serves v2.

### Vietnamese and English experiment

**[Cross-source validation](docs/TRANSFER.md)** — Holding out each Vietnamese training source in turn, mean validation Macro-F1 rose from 52.23% to 55.86%. Most gains came from fewer false positives. Both Vietnamese validation scores fell with joint training. The candidate remains offline and untested on independent fraud data.

**[Vietnamese evaluation and English alerts](docs/V4_FOLLOWUP.md)** — Macro-F1 for v2 / v3 / v4 was 70.29% / 64.83% / 61.97% on 41 external groups and 14.83% / 85.49% / 89.49% on 712 held-out ham/spam groups from a source used to train v3 and v4. Select English in the v4 form to use the 0.39 and 0.75 cutoffs chosen on UCI validation. Their three risk levels still need independent evaluation.

[TF-IDF v4 and error analysis](docs/BILINGUAL.md) adds the UCI SMS Spam Collection (CC BY 4.0). Validation Macro-F1 rose from 93.72% to 94.04% on the original Vietnamese source, 87.98% to 88.68% on Vietnamese ham/spam and 87.12% to 94.73% on English UCI spam. These validation sets informed selection. On [967 held-out UCI groups](docs/V4_TEST.json), Macro-F1 rose from 87.63% to 96.32%. This measures English spam within the same source. The separate Vietnamese comparison reuses existing evaluation sets. With verified local weights, select v4 under **Mô hình AI**. The default remains v2. [Personal SMS intake](docs/FIELD_SMS.md) closed without submissions.

**URL safety limitation.** On 18,993 eligible PhishVN records the rules flagged only 349 of 2,583 phishing URLs (13.51%). An unflagged link can still be dangerous. OCR has yet to be evaluated on consented SMS screenshots with human transcripts. [Offline checks](docs/EXTERNAL.md#url)

## Run the tests

Use separate Python 3.11 environments for the two Python suites. Run each group from the repository root.

```sh
python -m pip install -r dataset_pipeline/requirements-dev.txt
python -m pytest -q dataset_pipeline/tests
```

```sh
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

```sh
cd frontend
npm ci
npm test
npm run build
```

Integration checks requiring model files, a local OCR runtime or a migrated test database may be skipped. [Verification record](docs/VERIFICATION.md) · [GitHub Actions](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml) · [Model Card](docs/MODEL_CARD.md) · [Architecture](docs/ARCHITECTURE.md)

With local weights and the grouped release, [the in-process benchmark](backend/benchmark_validation.py) sends all 452 masked validation messages through FastAPI. The measured p95 was 28.28 ms with one client and 158.08 ms with eight clients. These [development measurements](docs/VALIDATION_LATENCY.json) exclude networking, database access and cold start.

The [training notebooks](notebooks/) check the release's hosting permissions. The current SMS release is restricted to local processing pending privacy review. Keep this restriction in place when reproducing experiments.
