import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from eesx import worker  # noqa: E402

FAKE_AGENT = r'''import os, sys, time
prompt = sys.argv[1]
print("ARGC %d" % len(sys.argv))
print("PROMPT<" + prompt + ">")
print("CWD " + os.path.basename(os.getcwd()))
if prompt.startswith("sleep"):
    time.sleep(float(prompt.split()[1]))
if prompt.startswith("flood"):
    for i in range(4000):
        print("line %05d of the flood" % i)
if prompt.startswith("leak"):
    print("token " + "gh" + "p_" + "a1B2" * 9)
if prompt.startswith("fail"):
    sys.exit(3)
print("DONE")
'''


def sh(*args, **kw):
    p = subprocess.run(list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
    if p.returncode != 0:
        raise AssertionError("%s failed: %s" % (" ".join(args), p.stdout.decode("utf-8", "replace")))
    return p.stdout.decode("utf-8", "replace")


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.remote = os.path.join(self.tmp, "remote.git")
        sh("git", "init", "-q", "--bare", "-b", "main", self.remote)
        self.orch = os.path.join(self.tmp, "orch")
        sh("git", "clone", "-q", self.remote, self.orch)
        sh("git", "-C", self.orch, "config", "user.email", "orch@example.invalid")
        sh("git", "-C", self.orch, "config", "user.name", "orch")
        self.put({"README.md": "# queue\n"}, "first")
        self.home = os.path.join(self.tmp, "home")
        self.project = os.path.join(self.tmp, "proj")
        os.makedirs(self.project)
        self.agent = os.path.join(self.tmp, "fake_agent.py")
        with open(self.agent, "w", encoding="utf-8") as f:
            f.write(FAKE_AGENT)
        self.assertEqual(self.cli("init", "--queue", self.remote, "--name", "w1"), 0)
        self.assertEqual(self.cli("project", "demo", self.project), 0)
        self.assertEqual(self.cli("agent", "fake", "--", sys.executable, self.agent, "{prompt}"), 0)
        cfg = worker.load_config(self.home)
        cfg.update({"cancel_poll_s": 1, "heartbeat_s": 0})
        worker.save_config(self.home, cfg)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def cli(self, *args, **kw):
        keep = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = open(os.devnull, "w")
        try:
            return worker.main(["--home", kw.get("home", self.home)] + list(args), ROOT)
        finally:
            sys.stdout.close()
            sys.stdout, sys.stderr = keep

    def put(self, files, message, remove=()):
        sh("git", "-C", self.orch, "pull", "-q", "--ff-only", "origin", "main") if os.path.isdir(os.path.join(self.orch, "jobs")) or message != "first" else None
        for rel, text in files.items():
            full = os.path.join(self.orch, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
        sh("git", "-C", self.orch, "add", "-A")
        sh("git", "-C", self.orch, "commit", "-q", "-m", message)
        sh("git", "-C", self.orch, "push", "-q", "origin", "HEAD:main")

    def job(self, jid, **fields):
        data = {"schema": 1, "id": jid, "kind": "agent", "project": "demo", "agent": "fake", "prompt": "hello"}
        data.update(fields)
        data = {k: v for k, v in data.items() if v is not None}
        self.put({"jobs/%s.json" % jid: json.dumps(data)}, "job " + jid)

    def remote_file(self, rel):
        p = subprocess.run(["git", "-C", self.remote, "show", "main:" + rel], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None

    def result(self, jid):
        text = self.remote_file("results/%s/result.json" % jid)
        return json.loads(text) if text else None

    def once(self):
        return worker.once(self.home, ROOT)

    # ---- setup
    def test_init_writes_config_with_safe_defaults(self):
        home = os.path.join(self.tmp, "home2")
        self.assertEqual(self.cli("init", "--queue", self.remote, "--name", "w2", home=home), 0)
        cfg = worker.load_config(home)
        self.assertEqual(cfg["kinds"], ["ees"])
        self.assertEqual(cfg["agents"], {})
        self.assertTrue(os.path.isdir(os.path.join(cfg["queue"], ".git")))

    def test_init_refuses_to_overwrite_without_force(self):
        self.assertEqual(self.cli("init", "--queue", self.remote), 1)
        self.assertEqual(self.cli("init", "--queue", self.remote, "--force"), 0)
        self.assertIn("demo", worker.load_config(self.home)["projects"])

    def test_init_makes_first_commit_in_an_empty_queue(self):
        empty = os.path.join(self.tmp, "empty.git")
        sh("git", "init", "-q", "--bare", "-b", "main", empty)
        home = os.path.join(self.tmp, "home3")
        self.assertEqual(self.cli("init", "--queue", empty, "--name", "w3", home=home), 0)
        self.assertIn("README.md", sh("git", "-C", empty, "ls-tree", "--name-only", "main"))

    def test_agent_profile_needs_prompt_placeholder(self):
        self.assertEqual(self.cli("agent", "bad", "--", "echo", "no placeholder"), 1)
        self.assertNotIn("bad", worker.load_config(self.home)["agents"])

    def test_idle_queue_reports_idle_and_heartbeat(self):
        self.assertEqual(self.once(), "idle")
        beat = json.loads(self.remote_file("workers/w1.json"))
        self.assertEqual((beat["worker"], beat["state"], beat["projects"]), ("w1", "idle", ["demo"]))

    # ---- running
    def test_agent_job_runs_in_the_project_and_reports(self):
        self.job("job-001")
        self.assertEqual(self.once(), "job-001: succeeded")
        res = self.result("job-001")
        self.assertEqual((res["status"], res["exit_code"], res["worker"], res["project"]), ("succeeded", 0, "w1", "demo"))
        out = self.remote_file("results/job-001/output.txt")
        self.assertIn("PROMPT<hello>", out)
        self.assertIn("CWD proj", out)
        self.assertIsNotNone(self.remote_file("claims/job-001.json"))

    def test_prompt_is_one_argument_and_never_a_shell_line(self):
        marker = os.path.join(self.project, "pwned")
        self.job("job-002", prompt="x; touch %s; $(touch %s) `touch %s` && echo y" % (marker, marker, marker))
        self.assertEqual(self.once(), "job-002: succeeded")
        self.assertFalse(os.path.exists(marker))
        out = self.remote_file("results/job-002/output.txt")
        self.assertIn("ARGC 2", out)
        self.assertIn("$(touch", out)

    def test_failing_command_is_reported_as_failed(self):
        self.job("job-003", prompt="fail now")
        self.assertEqual(self.once(), "job-003: failed")
        self.assertEqual(self.result("job-003")["exit_code"], 3)

    def test_ees_job_runs_an_allowed_command(self):
        self.job("job-004", kind="ees", agent=None, prompt=None, args=["version"])
        self.assertEqual(self.once(), "job-004: succeeded")
        with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
            self.assertIn(f.read().strip(), self.remote_file("results/job-004/output.txt"))

    def test_jobs_are_taken_in_name_order_one_per_round(self):
        self.job("job-b")
        self.job("job-a")
        self.assertEqual(self.once(), "job-a: succeeded")
        self.assertIsNone(self.result("job-b"))
        self.assertEqual(self.once(), "job-b: succeeded")
        self.assertEqual(self.once(), "idle")

    def test_finished_job_is_not_run_twice(self):
        self.job("job-005")
        self.once()
        first = self.result("job-005")["finished"]
        self.assertEqual(self.once(), "idle")
        self.assertEqual(self.result("job-005")["finished"], first)

    # ---- refusing
    def test_unknown_project_is_rejected(self):
        self.job("job-010", project="other")
        self.assertEqual(self.once(), "job-010: rejected")
        self.assertIn("project", self.result("job-010")["reason"])

    def test_path_instead_of_project_name_is_rejected(self):
        self.job("job-011", project=self.project)
        self.assertEqual(self.once(), "job-011: rejected")

    def test_unknown_agent_is_rejected(self):
        self.job("job-012", agent="bash")
        self.assertEqual(self.once(), "job-012: rejected")

    def test_command_field_in_a_job_is_ignored(self):
        marker = os.path.join(self.project, "pwned")
        self.job("job-013", command=["touch", marker], argv=["touch", marker])
        self.assertEqual(self.once(), "job-013: succeeded")
        self.assertFalse(os.path.exists(marker))

    def test_kind_switched_off_is_rejected(self):
        cfg = worker.load_config(self.home)
        cfg["kinds"] = ["ees"]
        worker.save_config(self.home, cfg)
        self.job("job-014")
        self.assertEqual(self.once(), "job-014: rejected")
        self.assertIn("switched off", self.result("job-014")["reason"])

    def test_unknown_kind_is_rejected(self):
        self.job("job-015", kind="shell")
        self.assertEqual(self.once(), "job-015: rejected")

    def test_ees_command_outside_the_allow_list_is_rejected(self):
        for n, args in enumerate((["uninstall"], ["add", "node"], ["self-update"], ["harness", "add", "codex"], ["worker", "run"])):
            jid = "job-02%d" % n
            self.job(jid, kind="ees", agent=None, prompt=None, args=args)
            self.assertEqual(self.once(), jid + ": rejected", args)

    def test_ees_paths_outside_the_project_are_rejected(self):
        for n, args in enumerate((["check", "gcode", "/etc/passwd"], ["check", "doc", "../other/file.docx"],
                                  ["check", "dxf", "a.dxf", "--out=/tmp/x.json"], ["check", "dxf", "~/a.dxf"])):
            jid = "job-03%d" % n
            self.job(jid, kind="ees", agent=None, prompt=None, args=args)
            self.assertEqual(self.once(), jid + ": rejected", args)
            self.assertIn("inside the project", self.result(jid)["reason"])

    def test_id_must_match_file_name(self):
        self.put({"jobs/job-040.json": json.dumps({"schema": 1, "id": "job-999", "kind": "agent", "project": "demo",
                                                   "agent": "fake", "prompt": "x"})}, "bad id")
        self.assertEqual(self.once(), "job-040: rejected")

    def test_broken_json_is_rejected(self):
        self.put({"jobs/job-041.json": "{not json"}, "broken")
        self.assertEqual(self.once(), "job-041: rejected")

    def test_wrong_schema_and_bad_limits_are_rejected(self):
        self.job("job-042", schema=2)
        self.assertEqual(self.once(), "job-042: rejected")
        self.job("job-043", timeout_s=999999)
        self.assertEqual(self.once(), "job-043: rejected")
        self.job("job-044", max_output_bytes=10)
        self.assertEqual(self.once(), "job-044: rejected")
        self.job("job-045", timeout_s=True)
        self.assertEqual(self.once(), "job-045: rejected")

    def test_empty_or_oversized_prompt_is_rejected(self):
        self.job("job-046", prompt="   ")
        self.assertEqual(self.once(), "job-046: rejected")
        self.job("job-047", prompt="x" * 20001)
        self.assertEqual(self.once(), "job-047: rejected")

    def test_prompt_that_starts_with_a_hyphen_is_rejected(self):
        self.job("job-048", prompt="--permission-mode=bypassPermissions")
        self.assertEqual(self.once(), "job-048: rejected")
        self.job("job-049", prompt="  -x do it")
        self.assertEqual(self.once(), "job-049: rejected")

    def test_expired_job_is_not_run(self):
        self.job("job-050", not_after="2020-01-01T00:00:00Z")
        self.assertEqual(self.once(), "job-050: expired")
        self.assertIsNone(self.remote_file("results/job-050/output.txt"))

    def test_bad_deadline_format_is_rejected(self):
        self.job("job-051", not_after="tomorrow")
        self.assertEqual(self.once(), "job-051: rejected")

    # ---- limits
    def test_timeout_stops_the_command(self):
        self.job("job-060", prompt="sleep 30", timeout_s=1)
        t = time.time()
        self.assertEqual(self.once(), "job-060: timeout")
        self.assertLess(time.time() - t, 20)
        self.assertNotIn("DONE", self.remote_file("results/job-060/output.txt"))

    def test_output_is_bounded_and_marked_truncated(self):
        self.job("job-061", prompt="flood", max_output_bytes=2000)
        self.assertEqual(self.once(), "job-061: succeeded")
        res = self.result("job-061")
        out = self.remote_file("results/job-061/output.txt")
        self.assertTrue(res["truncated"])
        self.assertGreater(res["output_bytes"], 50000)
        self.assertLessEqual(len(out.encode("utf-8")), 2100)
        self.assertIn("DONE", out)

    def test_secrets_in_output_are_redacted(self):
        self.job("job-062", prompt="leak")
        self.assertEqual(self.once(), "job-062: succeeded")
        out = self.remote_file("results/job-062/output.txt")
        self.assertIn("<redacted>", out)
        self.assertNotIn("a1B2a1B2", out)
        self.assertNotIn("a1B2a1B2", json.dumps(self.result("job-062")))

    def test_cancel_file_stops_a_running_job(self):
        self.job("job-063", prompt="sleep 60", timeout_s=120)
        self.put({"cancel/job-063": "stop\n"}, "cancel")
        t = time.time()
        self.assertEqual(self.once(), "job-063: cancelled")
        self.assertLess(time.time() - t, 30)

    # ---- approval and switches
    def test_approval_waits_for_the_owner_then_runs(self):
        self.job("job-070", approval="required")
        self.assertEqual(self.once(), "job-070: approval_pending")
        self.assertIsNone(self.remote_file("results/job-070/output.txt"))
        self.assertEqual(self.once(), "idle")
        self.assertEqual(self.cli("approve", "job-070"), 0)
        self.assertEqual(self.once(), "job-070: succeeded")
        self.assertIn("PROMPT<hello>", self.remote_file("results/job-070/output.txt"))

    def test_approval_cannot_be_given_through_the_queue(self):
        self.job("job-071", approval="required", approved=True)
        self.put({"approved/job-071": "yes\n", "approvals/job-071.json": "{}"}, "fake approval")
        self.assertEqual(self.once(), "job-071: approval_pending")

    def test_stop_file_in_the_queue_blocks_new_jobs(self):
        self.put({"STOP": "stop\n"}, "stop")
        self.job("job-080")
        self.assertEqual(self.once(), "stopped")
        self.assertIsNone(self.result("job-080"))
        self.assertEqual(json.loads(self.remote_file("workers/w1.json"))["state"], "stopped")

    def test_local_stop_and_start(self):
        self.job("job-081")
        self.assertEqual(self.cli("stop"), 0)
        self.assertEqual(self.once(), "stopped")
        self.assertEqual(self.cli("start"), 0)
        self.assertEqual(self.once(), "job-081: succeeded")

    def test_job_claimed_by_another_worker_is_skipped(self):
        self.job("job-082")
        self.put({"claims/job-082.json": json.dumps({"id": "job-082", "worker": "other"})}, "claimed elsewhere")
        self.assertEqual(self.once(), "idle")
        self.assertIsNone(self.result("job-082"))

    def test_own_claim_without_result_is_reported_as_interrupted(self):
        self.job("job-084")
        self.put({"claims/job-084.json": json.dumps({"id": "job-084", "worker": "w1"})}, "left over claim")
        self.assertEqual(self.once(), "job-084: failed")
        self.assertIn("interrupted", self.result("job-084")["reason"])
        self.assertEqual(self.once(), "idle")

    def test_claim_marks_the_worker_as_running(self):
        self.job("job-085", prompt="sleep 3")
        seen = {}
        real = worker.execute

        def spy(*args, **kw):
            seen["beat"] = json.loads(self.remote_file("workers/w1.json"))
            return real(*args, **kw)
        worker.execute = spy
        try:
            self.assertEqual(self.once(), "job-085: succeeded")
        finally:
            worker.execute = real
        self.assertEqual((seen["beat"]["state"], seen["beat"]["job"]), ("running", "job-085"))
        self.assertEqual(json.loads(self.remote_file("workers/w1.json"))["state"], "idle")

    def test_result_survives_a_push_race(self):
        self.job("job-083")
        calls = {"n": 0}
        real = worker.git

        def racing(queue, *args, **kw):
            if args[:1] == ("push",) and calls["n"] == 0:
                calls["n"] = 1
                self.put({"notes/other.txt": "someone else pushed first\n"}, "race")
            return real(queue, *args, **kw)
        worker.git = racing
        try:
            self.assertEqual(self.once(), "job-083: succeeded")
        finally:
            worker.git = real
        self.assertEqual(self.result("job-083")["status"], "succeeded")
        self.assertIsNotNone(self.remote_file("notes/other.txt"))

    def test_offline_remote_is_reported_not_raised(self):
        shutil.move(self.remote, self.remote + ".gone")
        self.assertTrue(self.once().startswith("offline"))

    # ---- helper commands
    def test_submit_then_result(self):
        self.assertEqual(self.cli("submit", "--id", "job-090", "--kind", "ees", "--project", "demo", "--", "version"), 0)
        self.assertEqual(self.cli("submit", "--id", "job-090", "--kind", "ees", "--project", "demo", "--", "version"), 1)
        self.assertEqual(self.cli("result", "job-090"), 1)
        self.assertEqual(self.once(), "job-090: succeeded")
        self.assertEqual(self.cli("result", "job-090"), 0)

    def test_status_lists_jobs_and_states(self):
        self.job("job-091")
        self.job("job-092", project="nope")
        self.once()
        self.once()
        data = worker.status(self.home, ROOT)
        self.assertTrue(data["online"])
        self.assertEqual({j["id"]: j["state"] for j in data["jobs"]}, {"job-091": "succeeded", "job-092": "rejected"})

    def test_run_loop_stops_after_max_jobs(self):
        self.job("job-093")
        self.job("job-094")
        out = open(os.devnull, "w")
        try:
            self.assertEqual(worker.run(self.home, ROOT, max_jobs=2, max_seconds=60, out=out), 0)
        finally:
            out.close()
        self.assertEqual(self.result("job-094")["status"], "succeeded")

    def test_redact_patterns(self):
        samples = ["sk" + "-ant-" + "x" * 30, "gh" + "p_" + "A1" * 15, "github" + "_pat_" + "a_1" * 10,
                   "AK" + "IA" + "ABCDEFGHIJKLMNOP",
                   "https://user:" + "p4ssw0rd" + "@example.invalid/repo.git"]
        for s in samples:
            got = worker.redact("before " + s + " after")
            self.assertIn("<redacted>", got, s)
            self.assertNotIn(s.split("@")[0][-8:], got, s)
        self.assertEqual(worker.redact("plain text 12345"), "plain text 12345")


if __name__ == "__main__":
    unittest.main()
