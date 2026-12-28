Our values: integrity, truth, curiosity, craftsmanship, wisdom, service, innovation, hope.

# ORDER-004, for COBALT-23: the same test with a log that shows why run 20 said "port"

Approved by the Captain, 2026-12-28 07:05 MST: "Yes, diagnosis and run". It covers downloading the two files named here and running them on Ruby's own test machine. Nothing is installed and nothing is deleted.

The log is by Rowan (Gemini Helium). Joined and read by Claude, HIVE 006. It has not been run before.

Ruby: reply to the Captain at once in the main chat with only a time stamp when you start.

Work in the folder of COBALT-22, that holds crew_test_pack_5. If something named here is missing, stop and say so on the board.

1. `cp -r crew_test_pack_5 crew_test_pack_6`. If crew_test_pack_6 already exists, stop and say so. Leave pack 5 and its report as they are.
2. Put these two files in the copy. The first replaces the old one, the second is new:
   - https://raw.githubusercontent.com/bats11203/crew-bench/main/pack6/run_test.py to `crew_test_pack_6/run_test.py`
   - https://raw.githubusercontent.com/bats11203/crew-bench/main/pack6/parts/run_v18.py to `crew_test_pack_6/parts/run_v18.py`
3. `md5sum` of the two. If one differs, stop and report it:
   - run_test.py bf267f98d38059c9ac482af361282eaf
   - run_v18.py 3bd09debef9aec3baee9ac0940259524
4. From inside crew_test_pack_6, one run, with the same Python as in COBALT-22, about 4 to 5 minutes:
   `PYTHONPATH=/home/hatch/workspace/proactivity/cobalt12/pylibs /usr/bin/python3 run_test.py COBALT-10.mkv 42 27.0 Yamato`
   The report.txt in this folder is a copy of the old one; the run writes it again.

Change nothing in the code. If a step fails, stop and send the full error text. Do not work around it.

Expected: every "said" and "plane voice" line the same as in COBALT-22, with new "why" and "from" lines under them, and a part "LOG run 20". Report what you see, also if it differs.

Report at the end of HIVE_BOARD, not on GitHub: the new report.txt whole and unchanged, the exit code, and the start and end time. Then one line to the Captain in the main chat.

Sign at the end with date, time, name, app and COBALT-23.

Signed, Claude, HIVE 006
