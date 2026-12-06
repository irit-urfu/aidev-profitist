import os
import subprocess
import sys
import unittest


class ConsoleTest(unittest.TestCase):
    def run_cli(self, *options):
        return subprocess.run(
            [sys.executable, "-m", "kuda_poehat", "--city", "Екатеринбург",
             "--departure", "2027-01-30", "--return-date", "2027-02-08",
             "--travelers", "2", *options],
            capture_output=True, text=True, encoding="utf-8", timeout=10,
            env={**os.environ, "PYTHONPATH": "src"},
        )

    def test_main_path(self):
        result = self.run_cli("--budget", "170000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Шерегеш — 121000 ₽\nТбилиси — 142000 ₽\nАнталья — 170000 ₽\n")
        self.assertEqual(result.stderr, "")

    def test_empty(self):
        result = self.run_cli("--budget", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Ничего не нашлось — попробуйте увеличить бюджет или выбрать тип отдыха „любой“\n")
        self.assertEqual(result.stderr, "")

    def test_filters_reach_search(self):
        result = self.run_cli("--budget", "300000", "--holiday", "море", "--visa-free")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Анталья — 170000 ₽\nДубай — 234000 ₽\n")

    def test_errors_have_no_traceback(self):
        for options in [("--budget", "0"), ("--budget", "x"),
                        ("--budget", "170000", "--travelers", "0"),
                        ("--budget", "170000", "--travelers", "x"),
                        ("--budget", "170000", "--departure", "20270130"),
                        ("--budget", "170000", "--return-date", "2027-01-30"),
                        ("--budget", "170000", "--departure", "broken")]:
            with self.subTest(options=options):
                result = self.run_cli(*options)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_help(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--budget", result.stdout)
        self.assertIn("--visa-free", result.stdout)

    def test_each_filter_individually(self):
        for flags, expected in [
            (("--holiday", "море"), "Анталья — 170000 ₽\nДубай — 234000 ₽\nДенпасар — 248000 ₽\n"),
            (("--visa-free",), "Шерегеш — 121000 ₽\nТбилиси — 142000 ₽\nАнталья — 170000 ₽\nДубай — 234000 ₽\n"),
        ]:
            with self.subTest(flags=flags):
                result = self.run_cli("--budget", "300000", *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)
                self.assertEqual(result.stderr, "")
