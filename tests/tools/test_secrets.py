import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _lib in (os.path.join(HERE, "..", "..", "lib"),):
    if os.path.isdir(os.path.join(_lib, "eesx")) and _lib not in sys.path:
        sys.path.insert(0, _lib)


def load(name):
    for base in (HERE, os.path.join(HERE, "..", "..", "lib", "eesx")):
        p = os.path.join(base, name + ".py")
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location("eesx_" + name, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise ImportError(name)

secrets = load("secrets")


def joined(prefix, char, count):
    return prefix + char * count


class SecretChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def put(self, name, text, binary=False):
        p = os.path.join(self.d, name)
        mode = "wb" if binary else "w"
        with open(p, mode, encoding=None if binary else "utf-8") as f:
            f.write(text)
        return p

    def row(self, report, cid):
        return [x for x in report.rows if x["id"] == "secrets." + cid][0]

    def test_clean_file_has_all_rows_and_no_failures(self):
        p = self.put("clean.txt", "ordinary notes with no credentials\n")
        report = secrets.check_secrets(p)
        self.assertFalse(report.ids("FAIL"))
        self.assertEqual(len(report.rows), 11)
        self.assertEqual(report.facts["files_scanned"], 1)

    def test_missing_path_parse(self):
        report = secrets.check_secrets(os.path.join(self.d, "missing.txt"))
        self.assertEqual(self.row(report, "parse")["status"], "FAIL")
        self.assertEqual(report.facts["files_scanned"], 0)

    def test_private_key(self):
        header = "-" * 5 + "BEGIN " + "PRIVATE " + "KEY" + "-" * 5
        report = secrets.check_secrets(self.put("key.txt", header))
        self.assertEqual(self.row(report, "private_keys")["status"], "FAIL")

    def test_cloud_keys(self):
        aws = "AKIA" + "A1B2C3D4E5F6G7H8"
        google = "A" + "Iza" + "a" * 35
        report = secrets.check_secrets(self.put("cloud.txt", aws + " " + google))
        self.assertEqual(self.row(report, "cloud_keys")["status"], "FAIL")

    def test_vcs_tokens(self):
        github = "gh" + "p_" + joined("", "a", 36)
        gitlab = "glpat" + "-" + joined("", "b", 24)
        report = secrets.check_secrets(self.put("vcs.txt", github + " " + gitlab))
        self.assertEqual(self.row(report, "vcs_tokens")["status"], "FAIL")

    def test_ai_keys(self):
        values = ["sk" + "-" + joined("", "a", 24), "sk-ant-" + joined("", "b", 24),
                  "hf_" + joined("", "c", 24), "gsk_" + joined("", "d", 24),
                  "sk-or-v1-" + joined("", "e", 24)]
        report = secrets.check_secrets(self.put("ai.txt", "\n".join(values)))
        self.assertEqual(self.row(report, "ai_keys")["status"], "FAIL")

    def test_chat_tokens(self):
        slack = "xox" + "b-" + joined("", "a", 16)
        telegram = "123456789:" + joined("", "b", 35)
        report = secrets.check_secrets(self.put("chat.txt", slack + " " + telegram))
        self.assertEqual(self.row(report, "chat_tokens")["status"], "FAIL")

    def test_url_credentials(self):
        password = joined("", "p", 12)
        report = secrets.check_secrets(self.put("url.txt", "https://user:" + password + "@host.example/path"))
        self.assertEqual(self.row(report, "urls_with_creds")["status"], "FAIL")

    def test_jwt_is_warning(self):
        token = "eyJ" + joined("", "a", 22) + "." + joined("", "b", 22) + "." + joined("", "c", 22)
        report = secrets.check_secrets(self.put("jwt.txt", token))
        self.assertEqual(self.row(report, "jwt")["status"], "WARN")

    def test_assignment_entropy_and_placeholder(self):
        value = "aB7xQ2mN9zK4"
        report = secrets.check_secrets(self.put("config.txt", "password='" + value + "'\nsecret='<value>'\n"))
        self.assertEqual(self.row(report, "assignments")["status"], "WARN")

    def test_env_file_assignment(self):
        report = secrets.check_secrets(self.put(".env", "APP_SECRET=something\n"))
        self.assertEqual(self.row(report, "env_files")["status"], "WARN")

    def test_example_env_is_ignored(self):
        report = secrets.check_secrets(self.put(".env.example", "APP_SECRET=something\n"))
        self.assertEqual(self.row(report, "env_files")["status"], "PASS")

    def test_binary_and_large_files_skipped(self):
        self.put("image.bin", b"header\x00binary", binary=True)
        self.put("large.txt", "x" * 20)
        report = secrets.check_secrets(self.d, {"max_bytes": 10})
        self.assertEqual(report.facts["files_skipped"], 2)
        self.assertEqual(report.facts["files_scanned"], 0)

    def test_exclude_globs(self):
        os.mkdir(os.path.join(self.d, "vendor"))
        with open(os.path.join(self.d, "vendor", "x.txt"), "w") as f:
            f.write("gh" + "p_" + joined("", "a", 36))
        report = secrets.check_secrets(self.d, {"exclude": ["vendor"]})
        self.assertEqual(report.facts["findings"], 0)

    def test_allow_regex(self):
        token = "gh" + "p_" + joined("", "a", 36)
        report = secrets.check_secrets(self.put("allow.txt", token), {"allow": ["^gh"]})
        self.assertEqual(self.row(report, "vcs_tokens")["status"], "PASS")

    def test_baseline_fingerprint(self):
        token = "gh" + "p_" + joined("", "a", 36)
        p = self.put("base.txt", token)
        fingerprint = secrets._fingerprint("base.txt", "vcs_tokens", token)
        baseline = os.path.join(self.d, "baseline.json")
        with open(baseline, "w") as f:
            json.dump([fingerprint], f)
        report = secrets.check_secrets(p, {"baseline": baseline})
        self.assertEqual(self.row(report, "vcs_tokens")["status"], "PASS")

    def test_high_entropy_info(self):
        value = "0123456789abcdef" * 3
        report = secrets.check_secrets(self.put("entropy.txt", value))
        self.assertEqual(self.row(report, "high_entropy")["status"], "INFO")
        self.assertGreaterEqual(report.facts["findings"], 0)


if __name__ == "__main__":
    unittest.main()
