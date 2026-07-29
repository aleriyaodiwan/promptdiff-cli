import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from promptdiff.cli import EXIT_CLEAN, EXIT_REMOVED_CONSTRAINT, main
from promptdiff.diff import build_report, is_constraint, normalize, render_text


def report_for(old_text, new_text):
    return build_report('v1.md', 'v2.md', old_text.splitlines(), new_text.splitlines())


class NormalizeTest(unittest.TestCase):
    def test_collapses_whitespace_and_case(self):
        self.assertEqual(normalize('  Must   Not  '), 'must not')

    def test_blank_line_normalises_to_empty_string(self):
        self.assertEqual(normalize('   '), '')


class ConstraintTest(unittest.TestCase):
    def test_detects_keyword(self):
        self.assertTrue(is_constraint('Never mention pricing.'))

    def test_ignores_plain_sentence(self):
        self.assertFalse(is_constraint('Summarise the webhook payload.'))


class BuildReportTest(unittest.TestCase):
    def test_classifies_rows(self):
        report = report_for('a\nb\nc\n', 'a\nc\nd\n')
        self.assertEqual(report.count('removed'), 1)
        self.assertEqual(report.count('added'), 1)
        self.assertEqual(report.count('kept'), 2)

    def test_removed_constraint_is_listed(self):
        report = report_for('Always reply in JSON.\nBe brief.\n', 'Be brief.\n')
        self.assertEqual(report.removed_constraints(), ['Always reply in JSON.'])

    def test_reworded_line_is_not_a_constraint_drop(self):
        report = report_for('Group replies by topic.\n', 'Group replies by topic and sender.\n')
        self.assertEqual(report.removed_constraints(), [])

    def test_stats_cover_three_kinds(self):
        self.assertEqual(set(report_for('a\n', 'b\n').stats()), {'removed', 'added', 'kept'})


class RenderTextTest(unittest.TestCase):
    def test_marks_removed_lines(self):
        self.assertIn('-    1 | keep me', render_text(report_for('keep me\n', '')))

    def test_reports_no_constraints(self):
        self.assertIn('removed constraints: none', render_text(report_for('a\n', 'b\n')))


class CliTest(unittest.TestCase):
    def write_revision(self, directory, name, text):
        path = Path(directory) / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_identical_files_exit_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.write_revision(tmp, 'v1.md', 'be brief\n')
            new = self.write_revision(tmp, 'v2.md', 'be brief\n')
            self.assertEqual(main([str(old), str(new)]), EXIT_CLEAN)

    def test_fail_on_removed_flags_constraint(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.write_revision(tmp, 'v1.md', 'Never invent URLs.\n')
            new = self.write_revision(tmp, 'v2.md', 'Answer helpfully.\n')
            code = main([str(old), str(new), '--fail-on-removed'])
            self.assertEqual(code, EXIT_REMOVED_CONSTRAINT)

    def test_json_output_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.write_revision(tmp, 'v1.md', 'a\n')
            new = self.write_revision(tmp, 'v2.md', 'b\n')
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                main([str(old), str(new), '--json'])
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload['stats']['added'], 1)


if __name__ == '__main__':
    unittest.main()
