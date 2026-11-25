"""Crashes the run at every moment, resumes it, and counts what
the store really did. One of each is the only right answer."""
import subprocess
import sys

import store

MOMENTS = ["before-return", "after-return", "before-refund",
           "after-refund", "before-email", "after-email"]

for moment in MOMENTS:
    subprocess.run([sys.executable, "durable_run.py",
                    "--crash=" + moment], capture_output=True)
    subprocess.run([sys.executable, "durable_run.py"],
                   capture_output=True)
    print(f"crash {moment:14} -> {store.counts()}")
