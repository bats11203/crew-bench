# HAL local qualification

Download hal_qualify.py as a raw file. Python 3.9 or later, standard library only. Close existing llama-server and llama-bench processes. In Windows PowerShell from the download folder run

```powershell
py -3 .\hal_qualify.py
```

Uses the C:\HAL model shards and C:\HAL\llama\llama-server.exe from the December 30 archive. Optional arguments --server, --model (first shard), --output. The exact 150 logs and answer key are compressed in the script and SHA-256 checked locally. The server receives one log per request without the key. Generated programs are never executed.

## Procedure

Sequential baseline, MTP-3, MTP-4. Auto Flash Attention, 32,768 context, 99 GPU layers requested, one slot, loopback on a temporary port. Checks /health for up to four minutes. Each server gets a warmup, three 4,096-token maximum coding requests and 150 verdict requests capped at 128 tokens. Total 462 requests. All use /v1/chat/completions, template enabled, reasoning explicitly off, temperature 0, seed 42, no prompt cache requested. The log instruction is new because the original classifier wrapper was unavailable. Compare within this experiment. Prior raw-completion benchmarks used different conditions.

## Evidence

Open the timestamped ZIP under %USERPROFILE%\HAL-qualification. Start with status.json, scorecard.csv and cases.csv. FINISHED means collection completed. Check for 150 scored logs per arm and 3 code runs. Investigate any false PASS, false FAIL, invalid answer or lost baseline case. Only exact uppercase PASS or FAIL after trimming with finish_reason stop counts. A length-limited or verbose reply is invalid even if it contains the right verdict. Same_text compares the response content against the matching baseline request. Check draft_evidence and server.log before attributing performance to MTP. Missing timing data stays blank. Server t/s is the median of the three code responses, which may differ in length. Acceptance is pooled over code requests. Log latency is client wall time including HTTP and generation. This nonstreaming test does not measure time to first token.

Review the 9 code answers manually for correctness, 150 lines, missing features and false completion claims. Syntax parsing selects the longest fenced Python block or the whole answer. It cannot certify correctness. Reported source lines include comments and blanks. A cutoff needs review even if syntax parses. No automatic adoption or changes to the HAL launcher. Fixed order and one machine session leave drift possible.

The runner stops only its own child process, saves raw responses and requests and packages partial results on ordinary errors after startup of the test loop. Inspect server.log on failure. Do not share logs publicly without checking paths and metadata. Results remain on the workstation. Run test_runner.py alongside hal_qualify.py for simulated integration checks only.
