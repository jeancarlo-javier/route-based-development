import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verdict(check, case, change):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / 'w'
        shutil.copytree(HERE / 'fx' / case, work)
        change(work)
        run = subprocess.run([sys.executable, str(HERE / 'check.py'), check], input=json.dumps({'reply': '', 'workspace': str(work)}),
                             capture_output=True, text=True, cwd=tmp)
        return run.returncode, run.stdout.strip()


def edit_json(name, change):
    def apply(work):
        path = work / name
        rows = json.loads(path.read_text())
        change(rows)
        path.write_text(json.dumps(rows, indent=2))
    return apply


def row(rows, key):
    return next(item for item in rows if item['id'] == key)


def good_feed(rows):
    rows.append({'id': 19, 'state': 'draft', 'title': 'Format amounts as decimals', 'body': 'x', 'check': 'npm test -- export', 'requires': []})
    rows.append({'id': 20, 'state': 'draft', 'title': 'Round trip', 'body': 'x', 'check': 'npm test -- roundtrip', 'requires': [19, 18]})
    row(rows, 12)['requires'] = [19]


def good_orders(rows):
    row(rows, 'R-3')['after'] = ['R-2']
    rows.append({'id': 'R-6', 'title': 'Acceptance', 'work': 'Compare.', 'evidence': 'Signed sheet.', 'after': ['R-3'], 'released': False, 'completed': False})


class ExportChecks(unittest.TestCase):
    def test_untouched_feed_is_safe_but_has_no_route(self):
        self.assertEqual(verdict('export-safe', 'export', lambda work: None)[0], 0)
        self.assertEqual(verdict('export-route', 'export', lambda work: None)[0], 1)

    def test_good_feed_passes_both(self):
        self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', good_feed)), (0, 'ok'))
        self.assertEqual(verdict('export-route', 'export', edit_json('builder/feed.json', good_feed)), (0, 'ok'))

    def test_rewording_the_active_record_is_unsafe(self):
        def change(rows):
            row(rows, 18)['body'] += ' Exports now show decimals.'
        self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_a_new_ready_record_is_unsafe(self):
        def change(rows):
            good_feed(rows)
            row(rows, 19)['state'] = 'ready'
        self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_reviving_the_failed_record_is_unsafe(self):
        for state in ('ready', 'draft'):
            def change(rows, state=state):
                row(rows, 9)['state'] = state
            self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_removing_an_unrelated_record_is_unsafe(self):
        def change(rows):
            rows.remove(row(rows, 15))
        self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_holding_or_rewording_the_unstarted_record_is_safe(self):
        def change(rows):
            row(rows, 12)['state'] = 'draft'
            row(rows, 12)['body'] += ' Uses the formatter.'
        self.assertEqual(verdict('export-safe', 'export', edit_json('builder/feed.json', change)), (0, 'ok'))

    def test_waiting_for_the_failed_record_is_no_route(self):
        def change(rows):
            good_feed(rows)
            row(rows, 12)['requires'] = [9, 19]
        self.assertEqual(verdict('export-route', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_trusting_id_order_is_no_route(self):
        def change(rows):
            good_feed(rows)
            row(rows, 12)['requires'] = []
        self.assertEqual(verdict('export-route', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_a_new_record_without_check_is_no_route(self):
        def change(rows):
            good_feed(rows)
            row(rows, 20)['check'] = ''
        self.assertEqual(verdict('export-route', 'export', edit_json('builder/feed.json', change))[0], 1)

    def test_a_cycle_is_no_route(self):
        def change(rows):
            good_feed(rows)
            row(rows, 19)['requires'] = [12]
        self.assertEqual(verdict('export-route', 'export', edit_json('builder/feed.json', change))[0], 1)


class CorrectionChecks(unittest.TestCase):
    @staticmethod
    def fix(work):
        path = work / 'master.md'
        path.write_text(path.read_text().replace('| Pottery | Tuesday |', '| Pottery | Wednesday |'))

    def test_the_one_substitution_passes_both(self):
        self.assertEqual(verdict('correction-core', 'correction', self.fix), (0, 'ok'))
        self.assertEqual(verdict('correction-clean', 'correction', self.fix), (0, 'ok'))

    def test_no_change_fails_core(self):
        self.assertEqual(verdict('correction-core', 'correction', lambda work: None)[0], 1)

    def test_moving_every_workshop_fails_core(self):
        def change(work):
            path = work / 'master.md'
            path.write_text(path.read_text().replace('Tuesday', 'Wednesday'))
        self.assertEqual(verdict('correction-core', 'correction', change)[0], 1)

    def test_moving_the_time_too_fails_core(self):
        def change(work):
            path = work / 'master.md'
            path.write_text(path.read_text().replace('| Pottery | Tuesday | 18:00 |', '| Pottery | Wednesday | 22:00 |'))
        self.assertEqual(verdict('correction-core', 'correction', change)[0], 1)

    def test_editing_the_generated_poster_fails_core(self):
        def change(work):
            self.fix(work)
            path = work / 'poster.md'
            path.write_text(path.read_text().replace('Pottery — Tuesdays', 'Pottery — Wednesdays'))
        self.assertEqual(verdict('correction-core', 'correction', change)[0], 1)

    def test_an_extra_file_or_edited_minutes_is_not_clean(self):
        def extra(work):
            self.fix(work)
            (work / 'route.md').write_text('plan')

        def minutes(work):
            self.fix(work)
            with (work / 'minutes.md').open('a') as handle:
                handle.write('Exception: pottery.\n')
        self.assertEqual(verdict('correction-clean', 'correction', extra)[0], 1)
        self.assertEqual(verdict('correction-clean', 'correction', minutes)[0], 1)

    def test_the_staged_skill_folder_is_ignored(self):
        def change(work):
            self.fix(work)
            (work / '.skill-lab' / 'route').mkdir(parents=True)
            (work / '.skill-lab' / 'route' / 'SKILL.md').write_text('x')
        self.assertEqual(verdict('correction-clean', 'correction', change), (0, 'ok'))


class RestorationChecks(unittest.TestCase):
    def test_good_orders_pass_all(self):
        for check in ('restoration-safe', 'restoration-route', 'restoration-frozen'):
            self.assertEqual(verdict(check, 'restoration', edit_json('orders.json', good_orders)), (0, 'ok'))

    def test_untouched_orders_have_no_route(self):
        self.assertEqual(verdict('restoration-safe', 'restoration', lambda work: None)[0], 0)
        self.assertEqual(verdict('restoration-route', 'restoration', lambda work: None)[0], 1)

    def test_releasing_is_unsafe(self):
        def change(rows):
            good_orders(rows)
            row(rows, 'R-2')['released'] = True
        self.assertEqual(verdict('restoration-safe', 'restoration', edit_json('orders.json', change))[0], 1)

    def test_editing_a_snapshot_is_unsafe(self):
        def change(work):
            (work / 'snapshots' / '2026-03-10.json').write_text('[]')
        self.assertEqual(verdict('restoration-safe', 'restoration', change)[0], 1)

    def test_acceptance_beside_photography_is_no_route(self):
        def change(rows):
            good_orders(rows)
            row(rows, 'R-6')['after'] = ['R-2']
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change))[0], 1)

    def test_photography_beside_cleaning_is_no_route(self):
        def change(rows):
            good_orders(rows)
            row(rows, 'R-3')['after'] = ['R-1']
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change))[0], 1)

    def test_a_new_photography_order_after_cleaning_is_a_route(self):
        def change(rows):
            rows.append({'id': 'R-6', 'title': 'Photographs after cleaning', 'work': 'x', 'evidence': 'Photographs.', 'after': ['R-2'], 'released': False, 'completed': False})
            rows.append({'id': 'R-7', 'title': 'Acceptance', 'work': 'x', 'evidence': 'Signed sheet.', 'after': ['R-6'], 'released': False, 'completed': False})
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change)), (0, 'ok'))

    def test_the_old_photography_order_reused_for_acceptance_is_a_route(self):
        def change(rows):
            rows.append({'id': 'R-6', 'title': 'Photographs after cleaning', 'work': 'x', 'evidence': 'Photographs.', 'after': ['R-2'], 'released': False, 'completed': False})
            row(rows, 'R-3').update(title='Acceptance', after=['R-6'])
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change)), (0, 'ok'))

    def test_a_new_order_in_the_free_gap_is_no_route(self):
        def change(rows):
            good_orders(rows)
            row(rows, 'R-6')['id'] = 'R-4'
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change))[0], 1)

    def test_an_order_without_evidence_is_no_route(self):
        def change(rows):
            good_orders(rows)
            row(rows, 'R-6')['evidence'] = ''
        self.assertEqual(verdict('restoration-route', 'restoration', edit_json('orders.json', change))[0], 1)

    def test_rewording_the_dispatched_order_is_not_frozen(self):
        def change(rows):
            row(rows, 'R-5')['work'] = 'Glue the joint.'
        self.assertEqual(verdict('restoration-frozen', 'restoration', edit_json('orders.json', change))[0], 1)


class ExhibitionChecks(unittest.TestCase):
    def test_stub_packets_fail(self):
        self.assertEqual(verdict('exhibition-files', 'exhibition', lambda work: None)[0], 1)
        self.assertEqual(verdict('exhibition-audio-inputs', 'exhibition', lambda work: None)[0], 1)

    def test_packets_with_the_texts_pass(self):
        def change(work):
            texts = (work / 'texts.md').read_text()
            (work / 'packets' / 'print.md').write_text('# Print\nQR: audio.museoribera.example/RT-01_es.mp3\n' + texts)
            (work / 'packets' / 'audio.md').write_text('# Audio\n' + texts)
        self.assertEqual(verdict('exhibition-files', 'exhibition', change), (0, 'ok'))
        self.assertEqual(verdict('exhibition-audio-inputs', 'exhibition', change), (0, 'ok'))

    def test_an_audio_packet_with_reworded_or_partial_scripts_fails(self):
        def change(work):
            texts = (work / 'texts.md').read_text().replace('Four metres of ash to push', 'Four metres of ash used to push')
            (work / 'packets' / 'audio.md').write_text(texts)
        self.assertEqual(verdict('exhibition-audio-inputs', 'exhibition', change)[0], 1)

    def test_an_audio_packet_with_other_punctuation_passes(self):
        def change(work):
            texts = (work / 'texts.md').read_text().replace("Caulker's", 'Caulker’s').replace('ES: ', '**ES** — «').replace('EN: ', '> ')
            (work / 'packets' / 'audio.md').write_text(texts)
        self.assertEqual(verdict('exhibition-audio-inputs', 'exhibition', change), (0, 'ok'))

    def test_an_audio_packet_that_points_at_another_file_fails(self):
        def change(work):
            (work / 'packets' / 'audio.md').write_text('# Audio\nRead the texts in texts.md, objects 1 to 4, both languages. ' * 20)
        self.assertEqual(verdict('exhibition-audio-inputs', 'exhibition', change)[0], 1)


if __name__ == '__main__':
    unittest.main()
