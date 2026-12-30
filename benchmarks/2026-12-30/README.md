# HAL benchmark record · December 29–30, 2026

[Download the reference archive](HAL_Reference_Log.zip) · [Inspect all 45 measurements](results.csv) · [Reconstructed server commands](Launch_commands.txt)

Extract the entire ZIP and open `OPEN_FIRST.html` locally. It includes the complete response texts, timings, screenshots and links to the underlying evidence. Use the original JSON for exact comparisons. Treat model-generated code as untrusted text.

Archive SHA-256: `e6a6e27dc59d78a1f7277511ff2b78120c7771f502dcc50aa9f654adefa56ad5`

## Evidence boundaries

This chronology was reconstructed from the session and saved measurements. The archive contains no verbatim chat transcript or account export. Keep any later personal export private. The supplied terminal outputs establish the client measurements. Launch settings are based on the commands provided in the session. No new physical GPU tests were run during archiving.

## 1. Classification fixtures

The Python generator produced 150 unique cases, 75 per verdict, covering 52 test kinds. Each verdict has 60 short and 15 long cases. Twenty positive cases contain planned failures or successful retries. A DNS suffix that could cue the answer was corrected before release. The 15-case review and the exact key are in Tests. The initial chat examples for n_049 and n_052 contained transcription errors. Use Tests/logs.txt and Tests/key.csv. Re-running the generator reproduced both files byte for byte. The operator reported a pass. No individual HAL verdicts were available for independent scoring.

## 2. Earlier GPU measurements

Windows, RX 7900 XT 20 GB, Vulkan, driver 32.0.32031.5009, llama.cpp 13435 (0c93da0d7), Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS, two GGUF shards. The original 37-run report in Reports includes the command lines, per-run samples and model checksums. Opening and closing baseline medians were 126.41 and 126.50 tokens/s. Flash Attention off achieved 128.08. The Watcher later returned 8.93 and the verbose run returned 122.23. The cause of the slow Watcher run remains unknown. The verbose run selected Vulkan0, reported 42/42 layers offloaded, CPU-mapped buffers and automatic Flash Attention enabled. It did not establish the placement during the Watcher run. The additional hal_speed.py harness was exercised against mock data only.

## 3. Live server tests in order

One 32,768-token slot. Each batch used five requests to /completion with the same 46-token prompt, temperature zero, seed 42, prompt caching off, streaming off, and a 1,024-token output limit. Run 1 is retained separately. Median throughput and aggregate draft acceptance use runs 2–5. The baseline came last.

| Batch | First t/s | Warm median t/s | Accepted / proposed | Distinct answers |
|---|---:|---:|---:|---:|
| MTP-2 Auto |111.51|164.82|2576 / 3028|1|
| MTP-3 Auto |169.12|185.14|2900 / 3576|1|
| MTP-4 Auto |120.48|159.92|3028 / 4240|1|
| MTP-3 FA off |168.64|186.54|2985 / 3315|3|
| MTP-4 FA off |139.32|173.73|3149 / 3760|2|
| MTP-3 p-min 0.10 |160.50|179.75|2900 / 3576|1|
| MTP-3 p-min 0.50 |128.59|158.66|2820 / 3238|2|
| MTP-3 Auto recheck |158.87|180.34|2900 / 3576|1|
| Speculation disabled |109.61|117.48|—|1|

The first recheck attempt received five HTTP 503 “Loading model” replies. These are excluded. The retry waited for /health to return ok, stopped on request errors and checked the generation count.

MTP-3 Auto recheck gained 53.5% in generation throughput over the matched server baseline on this prompt. The 2.6% change between Auto batches exceeded the initial 0.75% lead of FA off. No reliable FA-off win was established. Both FA-off captures showed 1.4 GB shared GPU memory versus about 0.4 GB under MTP Auto. Screenshots alone cannot assign causality. Prompt processing, generation and end-to-end latency are separate metrics.

## 4. Answer audit and decision

All 45 requests hit the limit. Eleven distinct outputs were found. Five baseline answers repeated completion claims without Python. All 40 MTP responses differed from baseline. MTP-3 Auto, recheck and p-min 0.10 matched exactly across 15 responses, ending inside a string. MTP-4 Auto yielded parseable code after extracting it from prose, with 90 physical lines, no requested aggregate statistics, inadequate documentation and an unsupported source-document claim. No response met the complete assignment. Syntax checks did not execute generated code.

MTP-3 Auto remains a candidate. Production adoption is pending. The next proposed comparison uses the chat template, a 4,096-token allowance and three runs each for baseline, MTP-3 and MTP-4. Repeat the original 150-log qualification and measure actual verdict latency separately. Long-context behavior, alternative backends, and a 200 t/s warm median remain unverified.
