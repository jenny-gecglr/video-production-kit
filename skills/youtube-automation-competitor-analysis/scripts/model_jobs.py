"""Shared job runner: call the model CLI, a few jobs at a time, keep what succeeded.

The CLI is called as:  <cli> -p <prompt> --add-dir <job folder> --print-timeout <seconds>s
"""
import io
import os
import shutil
import subprocess
import sys
import threading
import time


class InputError(Exception):
    """Something the user has to fix before any job can run."""


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def add_runner_options(parser, timeout):
    group = parser.add_argument_group("model CLI and job control")
    group.add_argument("--cli", help="model CLI program or .py file (default: AGY variable, then agy on PATH)")
    group.add_argument("--workers", type=int, default=2, help="jobs at the same time (default 2)")
    group.add_argument("--stagger", type=float, default=30, help="seconds between worker starts and retries (default 30)")
    group.add_argument("--attempts", type=int, default=3, help="tries per job (default 3)")
    group.add_argument("--timeout", type=int, default=timeout, help="seconds per try (default %d)" % timeout)


def cli_command(option):
    found = option or os.environ.get("AGY") or shutil.which("agy")
    if not found or not (os.path.isfile(found) or shutil.which(found)):
        raise InputError("model CLI not found. Install agy, set AGY, or pass --cli <program>.")
    if found.endswith(".py"):
        return [sys.executable, "-B", found]
    return [found]


class Log:
    def __init__(self, work):
        self.path = os.path.join(work, "log.txt")
        self.lock = threading.Lock()

    def __call__(self, message):
        with self.lock:
            with io.open(self.path, "a", encoding="utf-8") as handle:
                handle.write(time.strftime("%H:%M:%S ") + message + "\n")
            print(message, flush=True)


def call_model(command, prompt, folder, timeout):
    """Return (answer text, short error text)."""
    try:
        done = subprocess.run(command + ["-p", prompt, "--add-dir", folder, "--print-timeout", "%ds" % timeout],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout + 60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return "", str(error)[:200]
    error = " ".join((done.stderr or "").split())[:200]
    if done.returncode != 0:
        return "", "exit %d %s" % (done.returncode, error)
    return done.stdout or "", error


def run_jobs(jobs, args, log):
    """Run jobs = [{name, prompt, folder, out, problem(text) -> str}].

    A job whose out file exists is skipped. An answer that fails its check is kept as
    <out>.incomplete and never counted. The run stops if the first three jobs that were
    tried all failed. Returns the names of the jobs without a good answer.
    """
    if args.workers < 1 or args.attempts < 1 or args.timeout < 1 or args.stagger < 0:
        raise InputError("--workers, --attempts and --timeout must be at least 1, --stagger not negative")
    pending, done = [], []
    for job in jobs:
        if os.path.exists(job["out"]):
            done.append(job["name"])
            log("%s: already done, skipped" % job["name"])
        else:
            pending.append(job)
    if not pending:
        return []
    command = cli_command(args.cli)
    queue, succeeded, failed = list(pending), [], []
    lock, stop = threading.Lock(), threading.Event()

    def one(job):
        for attempt in range(1, args.attempts + 1):
            started = time.time()
            answer, error = call_model(command, job["prompt"], job["folder"], args.timeout)
            problem = job["problem"](answer)
            log("%s: try %d, %d s, %d characters, %s" % (
                job["name"], attempt, round(time.time() - started), len(answer),
                "ok" if not problem else "%s %s" % (problem, error)))
            os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
            if not problem:
                write(job["out"], answer)
                if os.path.exists(job["out"] + ".incomplete"):
                    os.remove(job["out"] + ".incomplete")
                return True
            if answer.strip():
                write(job["out"] + ".incomplete", answer)
            if attempt < args.attempts and stop.wait(args.stagger):
                break
        return False

    def worker(index):
        if stop.wait(index * args.stagger):
            return
        while not stop.is_set():
            with lock:
                if not queue:
                    return
                job = queue.pop(0)
            good = one(job)
            with lock:
                (succeeded if good else failed).append(job["name"])
                if not succeeded and len(failed) >= 3 and queue:
                    log("the first 3 jobs failed: stopping. Check that the CLI is signed in.")
                    stop.set()

    threads = [threading.Thread(target=worker, args=(i,), daemon=True)
               for i in range(min(args.workers, len(pending)))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    missing = [j["name"] for j in pending if j["name"] not in succeeded]
    log("finished: %d of %d jobs have a good answer" % (len(jobs) - len(missing), len(jobs)))
    return missing


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def read(path):
    with io.open(path, encoding="utf-8-sig") as handle:
        return handle.read()
