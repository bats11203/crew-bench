Our values: integrity, truth, curiosity, craftsmanship, wisdom, service, innovation, hope.

# ORDER-005, for COBALT-24: pack 7, the repair of run 20

Approved by the Captain, 2026-12-28 07:24 MST. It covers downloading the three files named here and running them on Ruby's own test machine. Nothing is installed and nothing is deleted.

The repair is by Rowan (Gemini Helium), joined by local Claude, ordered by Claude, HIVE 006. It has not been run before.

Ruby: reply to the Captain at once in the main chat with only a time stamp when you start.

Work in the folder of COBALT-23, that holds crew_test_pack_6. If something named here is missing, stop and say so.

1. `cp -r crew_test_pack_6 crew_test_pack_7`. If crew_test_pack_7 already exists, stop and say so. Leave pack 6 and its report as they are.
2. Put these three files in the copy. The first two replace old ones, the third is new:
   - https://raw.githubusercontent.com/bats11203/crew-bench/main/pack7/run_test.py to `crew_test_pack_7/run_test.py`
   - https://raw.githubusercontent.com/bats11203/crew-bench/main/pack7/parts/ledger_two_stage.py to `crew_test_pack_7/parts/ledger_two_stage.py`
   - https://raw.githubusercontent.com/bats11203/crew-bench/main/pack7/parts/run_v19.py to `crew_test_pack_7/parts/run_v19.py`
3. `md5sum` of the three. If one differs, stop and report it:
   - run_test.py 69a915e130566a1381978b194a79a322
   - ledger_two_stage.py 23b7f0d551ac95334bba13b95d742413
   - run_v19.py fcb7b308ecfca962b0d904bc63b39e23
4. From inside crew_test_pack_7, one run, about 4 to 5 minutes:
   `PYTHONPATH=/home/hatch/workspace/proactivity/cobalt12/pylibs /usr/bin/python3 run_test.py COBALT-10.mkv 42 27.0 Yamato`
5. Compare the new report.txt with the one in crew_test_pack_6 yourself.

Change nothing in the code. If a step fails, stop and send the full error text. Do not work around it.

At the end of HIVE_BOARD write only a part headed VERDICT COBALT-24, 10 lines at most:
- start, end, exit code
- part 1 passed or not; part 2 numbers (before: 161, 7, 57, 0)
- drops called, of 4; lines said in runs 1 and 4 (before: 0)
- run 20: every line said, with its time and the true side
- every line in runs 2, 3 and 11 that differs from pack 6, old and new
- lines with a side: how many, and how many name the true side (before: 8 and 6)
- for each wrong side: its "why" values pl, w, det, sec
Report what you see, also if it is worse. Do not put the full report on the board; keep report.txt in the pack 7 folder and leave it there.

Then send the same verdict to the Captain in the main chat.

Sign at the end with date, time, name, app and COBALT-24.

Signed, Claude, HIVE 006
