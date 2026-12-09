"""Waits in one call for a background job, instead of many short polls (each poll re-reads the conversation).

Stops as soon as the condition holds or after --max seconds (keep it under the terminal timeout, 180 s):
  --pid N              process N has exited
  --file PATH          PATH exists (and is not empty)
  --log PATH --until R the regex R appears in PATH
Then prints the elapsed time, whether the condition held, and the last --tail lines of --log (if given).

Usage: python3 wait_for.py --pid 1234 --log run.log [--max 170] [--tail 15]
"""

import argparse
import os
import re
import time


def done(a):
  if a.pid:
    try:
      os.kill(a.pid, 0)
    except ProcessLookupError:
      return True
    except PermissionError:
      pass
    try:
      with open(f"/proc/{a.pid}/stat") as f:
        if f.read().split(")")[-1].split()[0] == "Z":
          return True
    except OSError:
      pass
  if a.file and os.path.exists(a.file) and os.path.getsize(a.file) > 0:
    return True
  if a.until and a.log and os.path.exists(a.log):
    with open(a.log, errors="replace") as f:
      if re.search(a.until, f.read()):
        return True
  return False


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--pid", type=int)
  ap.add_argument("--file")
  ap.add_argument("--log")
  ap.add_argument("--until")
  ap.add_argument("--max", type=float, default=170)
  ap.add_argument("--tail", type=int, default=15)
  a = ap.parse_args()
  if not (a.pid or a.file or (a.log and a.until)):
    ap.error("give --pid, --file, or --log with --until")
  start = time.time()
  ok = done(a)
  while not ok and time.time() - start < a.max:
    time.sleep(2)
    ok = done(a)
  print(f"{'done' if ok else 'still running'} after {time.time() - start:.0f} s")
  if a.log and os.path.exists(a.log):
    with open(a.log, errors="replace") as f:
      lines = f.read().splitlines()[-a.tail:]
    print("\n".join(lines))


if __name__ == "__main__":
  main()
