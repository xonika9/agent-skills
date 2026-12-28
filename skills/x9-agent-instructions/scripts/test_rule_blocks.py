#!/usr/bin/env python3
"""Run with python3 -m unittest discover -s this-directory -p 'test_*.py'."""

from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import indent
import unittest


SCRIPT = Path(__file__).with_name('rule_blocks.py')
BLOCK = (SCRIPT.parent.parent / 'references/rule-blocks/execution.md').read_text()


class RuleBlockTests(unittest.TestCase):
    def check(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'AGENTS.md'
            path.write_text(text)
            return subprocess.run([sys.executable, str(SCRIPT), str(path)],
                                  text=True, capture_output=True)

    def test_fenced_examples_do_not_duplicate_real_blocks(self):
        for opening, inside, closing in (
            ('~~~markdown', BLOCK, '~~~'),
            ('```markdown', BLOCK, '```'),
            ('````markdown', '```\n' + BLOCK + '```\n', '````'),
            ('~~~~', '~~~\n' + BLOCK, '~~~~~'),
            ('```markdown', '    ```\n' + BLOCK, '```'),
            ('- Example:\n\n    ```markdown',
             ''.join('    ' + line + '\n' for line in BLOCK.splitlines()), '    ```'),
        ):
            with self.subTest(opening=opening):
                result = self.check(opening + '\n' + inside + closing + '\n\n' + BLOCK)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: current', result.stdout)
                self.assertNotIn('execution: duplicate', result.stdout)

    def test_reports_ordinary_rules_after_marked_blocks(self):
        for rule in ('- Never deploy without owner approval.', 'Keep generated files local.', '> Preserve secrets.'):
            with self.subTest(rule=rule):
                result = self.check(BLOCK + '\n' + rule + '\n')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('order: repository rules after the first marked block', result.stdout)
                self.assertNotIn('order: repository rules precede marked blocks', result.stdout)

    def test_comment_openers_in_code_cannot_hide_later_rules(self):
        for snippet in ('```html\n<!--\n```\n', '    <!--\n'):
            with self.subTest(snippet=snippet):
                result = self.check(BLOCK + '\n' + snippet + '\n# Real repository rules\n'
                                    '- Preserve data.\n\n<!-- trailing comment -->\n')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('order: repository rules after the first marked block', result.stdout)
                self.assertNotIn('order: repository rules precede marked blocks', result.stdout)

    def test_reports_own_blocks_out_of_table_order(self):
        documentation = (SCRIPT.parent.parent / 'references/rule-blocks/documentation.md').read_text()
        result = self.check(documentation + '\n' + BLOCK)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("order: this skill's blocks are not in table order", result.stdout)
        self.assertNotIn('order: repository rules precede marked blocks', result.stdout)
        ordered = self.check(BLOCK + '\n' + documentation)
        self.assertIn('order: repository rules precede marked blocks', ordered.stdout)

    def test_examples_and_comments_after_blocks_do_not_reorder_rules(self):
        for suffix in (
            '```markdown\n- An example rule.\n```\n',
            '    - An example rule.\n',
            '<!-- An internal comment.\nContinued comment. -->\n\n---\n',
        ):
            with self.subTest(suffix=suffix):
                result = self.check(BLOCK + '\n' + suffix)
                self.assertIn('order: repository rules precede marked blocks', result.stdout)
                self.assertNotIn('order: repository rules after', result.stdout)

    def test_real_duplicate_still_blocks(self):
        result = self.check(BLOCK + '\n' + BLOCK)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('execution: duplicate', result.stdout)

    def test_unmatched_own_closing_marker_blocks(self):
        closing = BLOCK.splitlines()[-1] + "\n"
        for text in (closing, BLOCK + "\n" + closing):
            with self.subTest(text=text):
                result = self.check(text)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("unpaired marker", result.stdout)

    def test_indented_examples_do_not_duplicate_or_reorder_real_blocks(self):
        for prefix, indent in (
            ('# Example\n\n', '    '),
            ('# Example\n\n', '\t'),
            ('- Example:\n\n', '      '),
            ('10. Example:\n\n', '        '),
            ('- Outer:\n\n  - Example:\n\n', '        '),
        ):
            with self.subTest(prefix=prefix, indent=repr(indent)):
                example = ''.join(indent + line + '\n' for line in BLOCK.splitlines())
                result = self.check(prefix + example + '\n# Actual rules\n\n' + BLOCK)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: current', result.stdout)
                self.assertNotIn('duplicate', result.stdout)
                self.assertIn('order: repository rules precede marked blocks', result.stdout)

    def test_indented_unclosed_marker_is_only_example_content(self):
        result = self.check(BLOCK + '\n    ' + BLOCK.splitlines()[0] + '\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('unclosed marker', result.stdout)

    def test_thematic_break_does_not_create_a_list_margin(self):
        for separator, code_indent in (
            ('- - -', '    '), ('---', '    '),
            ('* * *', '    '), ('***', '    '),
            ('_ _ _', '    '), ('___', '    '),
            ('   -  - -  ', '    '), ('  *\t*\t*', '    '),
            ('- Outer:\n\n  - - -', '      '),
            ('10. Outer:\n\n    * * *', '        '),
        ):
            with self.subTest(separator=separator):
                example = indent(BLOCK, code_indent)
                result = self.check(separator + '\n\n' + example + '\n' + BLOCK)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: current', result.stdout)
                self.assertNotIn('duplicate', result.stdout)

    def test_unclosed_list_fence_ends_when_its_container_ends(self):
        for opening, example_indent, following in (
            ('- Example:\n\n  ```markdown\n', '  ', BLOCK),
            ('10. Example:\n\n    ~~~markdown\n', '    ', BLOCK),
            ('- Outer:\n\n  - ```markdown\n', '    ', indent(BLOCK, '  ')),
            ('- ```markdown\n', '  ', '- Actual:\n\n' + indent(BLOCK, '  ')),
        ):
            with self.subTest(opening=opening):
                text = opening + indent(BLOCK, example_indent) + '\n' + following
                result = self.check(text)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn('execution: absent', result.stdout)
                self.assertNotIn('duplicate', result.stdout)
                duplicate = self.check(BLOCK + '\n' + text)
                self.assertEqual(duplicate.returncode, 1, duplicate.stdout)
                self.assertIn('execution: duplicate', duplicate.stdout)

    def test_setext_underline_does_not_create_a_list_margin(self):
        for prefix, code_indent in (
            ('Example\n-\n\n', '    '),
            ('  Example\n   - \t\n\n', '    '),
            ('Example\n--\n\n', '    '),
            ('Example\n=\n\n', '    '),
            ('Example\n===\n\n', '    '),
            ('Example\nsecond line\n-\n\n', '    '),
            ('Example\n    continued line\n-\n\n', '    '),
            ('- Example\n  -\n\n', '      '),
            ('10. Example\n    -\n\n', '        '),
            ('- Example\n  =\n\n', '      '),
            ('# Example\n=\n-\n\n', '    '),
        ):
            with self.subTest(prefix=prefix):
                result = self.check(prefix + indent(BLOCK, code_indent) + '\n' + BLOCK)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: current', result.stdout)
                self.assertNotIn('duplicate', result.stdout)

    def test_list_cannot_interrupt_paragraph_without_valid_first_item(self):
        for marker in ('*', '+', '1.', '2.', '2. continued', '10) continued'):
            with self.subTest(marker=marker):
                result = self.check('Example\n' + marker + '\n\n' + indent(BLOCK, '    ') + '\n' + BLOCK)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: current', result.stdout)
                self.assertNotIn('duplicate', result.stdout)

    def test_indented_fence_does_not_hide_real_duplicate(self):
        result = self.check(BLOCK + '\n    ```\n\n' + BLOCK)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('execution: duplicate', result.stdout)

    def test_real_list_duplicates_still_block(self):
        for listed in (
            '- Rules:\n\n' + indent(BLOCK, '  '),
            '10. Rules:\n\n' + indent(BLOCK, '    '),
            '- Outer:\n\n  - Rules:\n\n' + indent(BLOCK, '    '),
            '- ' + indent(BLOCK, '  ').lstrip(),
            '-\n\n' + indent(BLOCK, '     '),
            '* Rules:\n\n' + indent(BLOCK, '  '),
            '+ Rules:\n\n' + indent(BLOCK, '  '),
            '- -\n\n' + indent(BLOCK, '  '),
            '- * -\n\n' + indent(BLOCK, '  '),
            '# Heading\n-\n\n' + indent(BLOCK, '  '),
            'Example\n\n-\n\n' + indent(BLOCK, '  '),
            '- Outer\n\n  -\n\n' + indent(BLOCK, '    '),
            '- Example\n-\n\n' + indent(BLOCK, '  '),
            'Example\n1. Rules:\n\n' + indent(BLOCK, '   '),
        ):
            with self.subTest(listed=listed[:30]):
                result = self.check(BLOCK + '\n' + listed)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn('execution: duplicate', result.stdout)

    def test_example_headings_are_not_reported_as_live_sections(self):
        for example in (
            '```markdown\n' + BLOCK + '```\n',
            ''.join('    ' + line + '\n' for line in BLOCK.splitlines()),
        ):
            with self.subTest(example=example[:20]):
                result = self.check(example)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('execution: absent\n', result.stdout)
                self.assertNotIn('section ', result.stdout)

    def test_unmarked_policy_blocks_install_and_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            policy = root / '.agents/policies/compound-engineering.md'
            policy.parent.mkdir(parents=True)
            policy.write_text('# Handwritten rules\n')
            for text in ('# Repo\n', '<!-- x9-context-files-generator:compound-engineering:start -->\n'
                          'Verification Contract\n<!-- x9-context-files-generator:compound-engineering:end -->\n'):
                with self.subTest(text=text):
                    path = root / 'AGENTS.md'
                    path.write_text(text)
                    result = subprocess.run([sys.executable, str(SCRIPT), str(path)], text=True, capture_output=True)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn('.agents/policies/compound-engineering.md exists but lacks', result.stdout)
                    self.assertNotIn('compound-engineering: absent', result.stdout)
                    self.assertNotIn('compound-engineering: migratable', result.stdout)

    def test_split_block_current_missing_orphan_outdated_and_migratable(self):
        stub = (SCRIPT.parent.parent / 'references/rule-blocks/compound-engineering.md').read_text()
        body = (SCRIPT.parent.parent / 'references/rule-blocks/compound-engineering.body.md').read_text()

        # 1. Current split pair
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'AGENTS.md').write_text(stub)
            pol = root / '.agents' / 'policies'
            pol.mkdir(parents=True)
            (pol / 'compound-engineering.md').write_text(body)
            res = subprocess.run([sys.executable, str(SCRIPT), str(root / 'AGENTS.md')], text=True, capture_output=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn('compound-engineering: current', res.stdout)

        # 2. Missing body fails
        res_missing = self.check(stub)
        self.assertEqual(res_missing.returncode, 1, res_missing.stdout)
        self.assertIn('compound-engineering: missing-body', res_missing.stdout)

        # 3. Orphan body fails
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'AGENTS.md').write_text('# Repo\n')
            pol = root / '.agents' / 'policies'
            pol.mkdir(parents=True)
            (pol / 'compound-engineering.md').write_text(body)
            res = subprocess.run([sys.executable, str(SCRIPT), str(root / 'AGENTS.md')], text=True, capture_output=True)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn('compound-engineering: orphan-body', res.stdout)

        # 4. Outdated body reported
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'AGENTS.md').write_text(stub)
            pol = root / '.agents' / 'policies'
            pol.mkdir(parents=True)
            (pol / 'compound-engineering.md').write_text(body.replace('Verification Contract', 'Old Contract'))
            res = subprocess.run([sys.executable, str(SCRIPT), str(root / 'AGENTS.md')], text=True, capture_output=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn('compound-engineering: outdated-body', res.stdout)

        # 5. Legacy inline block reported as migratable
        legacy = (
            '<!-- x9-context-files-generator:compound-engineering:start -->\n'
            '## Compound Engineering\n\n'
            '- For a planned delivery stage, the accepted Verification Contract names one stage acceptance command.\n'
            '<!-- x9-context-files-generator:compound-engineering:end -->\n'
        )
        res_mig = self.check(legacy)
        self.assertEqual(res_mig.returncode, 0, res_mig.stdout + res_mig.stderr)
        self.assertIn('compound-engineering: migratable (inline -> split', res_mig.stdout)

        # 6. Duplicate body fails
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'AGENTS.md').write_text(stub)
            pol = root / '.agents' / 'policies'
            pol.mkdir(parents=True)
            (pol / 'compound-engineering.md').write_text(body + '\n' + body)
            res = subprocess.run([sys.executable, str(SCRIPT), str(root / 'AGENTS.md')], text=True, capture_output=True)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn('compound-engineering: duplicate-body', res.stdout)

        # Frontmatter is part of the canonical split body.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            agents = root / 'AGENTS.md'
            agents.write_text(stub)
            policy = root / '.agents/policies/compound-engineering.md'
            policy.parent.mkdir(parents=True)
            for key, value in (('when', 'null'), ('when', 'other trigger'), ('runtimes', '[codex]')):
                with self.subTest(key=key, value=value):
                    changed = f'{key}: {value}'
                    policy.write_text('\n'.join(
                        changed if line.startswith(key + ':') else line for line in body.splitlines()
                    ) + '\n')
                    res = subprocess.run([sys.executable, str(SCRIPT), str(agents), '--diff'],
                                         text=True, capture_output=True)
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertIn('compound-engineering: outdated-body', res.stdout)
                    self.assertIn('-' + changed, res.stdout)

        # 8. Body file without markers gives clear missing-body diagnostic
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'AGENTS.md').write_text(stub)
            pol = root / '.agents' / 'policies'
            pol.mkdir(parents=True)
            (pol / 'compound-engineering.md').write_text('# Unmarked file\n')
            res = subprocess.run([sys.executable, str(SCRIPT), str(root / 'AGENTS.md')], text=True, capture_output=True)
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertIn('exists but lacks', res.stdout)


if __name__ == '__main__':
    unittest.main()
