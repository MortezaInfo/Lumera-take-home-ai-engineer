import csv
import tempfile
from decimal import Decimal
import unittest
from pathlib import Path

import bill
import chat
import prices
import report
from ingest import process, run


class IngestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.inputs = self.root / 'in'
        self.inputs.mkdir()
        self.path = self.inputs / 'renamed.csv'
        self.header = 'Line;Material;Plant batch;Posting date;UoM;Qty;Prod. order;Entered by\n'
        self.row = 'B;SKU;batch;02/11/2026;L;19896,0;123;operator\n'

    def test_exact_duplicate_retains_both_places(self):
        self.path.write_text(self.header + self.row * 2)
        f, summary = process(self.path)
        self.assertEqual((f.value, f.period_start, f.source_place, f.status), ('19896.0', '2026-11-02', 'CSV lines 2, 3', 'documented'))
        self.assertEqual((summary.status, summary.value), ('read', '1'))

    def test_conflicting_versions_not_overwritten(self):
        self.path.write_text(self.header + self.row + self.row.replace('19896,0', '12.5'))
        self.assertEqual([f.status for f in process(self.path)], ['conflicting', 'conflicting', 'read'])

    def test_malformed_file_never_emits_partial_total(self):
        for bad in ['UoM', '31/02/2026', '1,234']:
            with self.subTest(bad=bad):
                row = self.row.replace({'UoM': ';L;', '31/02/2026': '02/11/2026', '1,234': '19896,0'}[bad], bad if bad != 'UoM' else ';kg;')
                self.path.write_text(self.header + self.row + row)
                summary, = process(self.path)
                self.assertEqual((summary.value, summary.status), ('0', 'refused'))
                self.assertIn('line 3', summary.source_place)

    def test_unrecognized_header(self):
        self.path.write_text('Qty,UoM\n22,L\n')
        self.assertEqual(process(self.path)[0].status, 'refused')

    def test_cannot_overwrite_input(self):
        self.path.write_text(self.header)
        with self.assertRaises(ValueError):
            run(self.inputs, self.path)
        self.assertEqual(self.path.read_text(), self.header)

    def test_real_pack_repeatable(self):
        data = Path(__file__).resolve().parents[2] / 'data'
        output = self.root / 'out.csv'
        run(data, output)
        first = output.read_bytes()
        run(data, output)
        self.assertEqual(first, output.read_bytes())
        with output.open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        summaries = [r for r in rows if r['fact'] == 'file']
        self.assertEqual(len(summaries), 6)
        self.assertEqual([r['status'] for r in summaries], ['read'] * 6)
        self.assertEqual({r['source_file']: r['value'] for r in summaries}, {
            'ERP_export_packing_Nov2026.csv': '107', 'Halvorsen_price_list_2026.xlsx': '28',
            'IMG_4471.jpg': '10', 'IMG_4502.jpg': '10', 'scan_20261130_0912.pdf': '15',
            'shift-leads-group-chat.txt': '51'})
        planning = [r for r in rows if r['fact'].startswith('packed.')]
        self.assertEqual(len(planning), 107)
        self.assertEqual(sum(r['status'] == 'documented' for r in planning), 107)
        self.assertTrue(any(r['source_place'] == 'CSV lines 6, 109' and r['value'] == '19880.5' for r in rows))


class BillTests(unittest.TestCase):
    """The two bills must differ: one actual reading, one estimated."""

    @classmethod
    def setUpClass(cls):
        data = Path(__file__).resolve().parents[2] / 'data'
        cls.october = {f.fact: f for f in bill.extract(data / 'IMG_4471.jpg')}
        cls.november = {f.fact: f for f in bill.extract(data / 'IMG_4502.jpg')}

    def test_totals_are_proved_by_their_charge_lines(self):
        self.assertEqual(self.october['elec.bill.total_usd'].value, '56238.89')
        self.assertEqual(self.november['elec.bill.total_usd'].value, '54956.00')

    def test_estimated_reading_is_not_promoted_to_documented(self):
        self.assertEqual(self.october['elec.bill.total_usd'].status, 'documented')
        self.assertEqual(self.november['elec.bill.total_usd'].status, 'estimated')

    def test_period_comes_from_the_bill_not_the_file_date(self):
        self.assertEqual(self.october['elec.bill.period'].period_start, '2026-10-01')
        self.assertEqual(self.october['elec.bill.period'].period_end, '2026-10-31')

    def test_quantity_times_rate_matches_printed_amount(self):
        for facts in (self.october, self.november):
            checks = [f for name, f in facts.items() if 'arithmetic_check' in name]
            self.assertTrue(checks)
            self.assertTrue(all(f.status == 'documented' for f in checks))

    def test_rotated_photo_is_read(self):
        self.assertEqual(self.november['elec.bill.number'].value, '26-120-0388')

    def test_merged_rows_are_reported_by_rate_not_mislabelled(self):
        """OCR put the day quantity on the "Night energy" line; do not trust the label."""
        self.assertNotIn('elec.bill.night_energy', self.november)
        self.assertEqual(self.november['elec.bill.energy_at_rate.0.138'].value, '293600')
        self.assertEqual(self.november['elec.bill.energy_at_rate.0.088'].value, '68900')
        self.assertEqual(self.october['elec.bill.day_energy'].value, '299808')



class PriceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(__file__).resolve().parents[2] / 'data'
        cls.facts = prices.extract(data / 'Halvorsen_price_list_2026.xlsx')

    def test_float_artefact_is_rounded(self):
        values = {(f.fact, f.period_start): f.value for f in self.facts}
        self.assertEqual(values['price.CAN-330-B', '2026-04-01'], '96.4000')
        self.assertEqual(values['price.PRE-38-15', '2026-12-01'], '99.3500')

    def test_december_price_does_not_replace_april_price(self):
        values = {(f.fact, f.period_start): f.value for f in self.facts}
        self.assertEqual(values['price.BTL-G33', '2026-04-01'], '248.0000')
        self.assertEqual(values['price.BTL-G33', '2026-12-01'], '270.3200')

    def test_blank_price_is_absent_not_zero(self):
        blanks = [f for f in self.facts if f.status == 'absent']
        self.assertEqual([(f.fact, f.value) for f in blanks],
                         [('price.END-202-T.blank_in_source', '')])

    def test_april_agreement_states_its_end_date(self):
        periods = [f for f in self.facts if f.fact == 'price.sheet_period']
        self.assertEqual({(f.period_start, f.period_end) for f in periods},
                         {('2026-04-01', '2027-03-31'), ('2026-12-01', 'open')})


class ChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(__file__).resolve().parents[2] / 'data'
        cls.facts = chat.extract(data / 'shift-leads-group-chat.txt')

    def test_every_message_keeps_speaker_and_time(self):
        self.assertEqual(len(self.facts), 51)
        self.assertTrue(all(f.status == 'reported' for f in self.facts))
        first = self.facts[0]
        self.assertEqual((first.stated_by, first.stated_on, first.period_start),
                         ('Nell Okafor', '2026-10-05', '2026-10-05'))

    def test_contradicting_policy_both_survive(self):
        texts = ' '.join(f.value for f in self.facts)
        self.assertIn('every product keeps two weeks of cover', texts)
        self.assertIn('Glass has no cover target', texts)

    def test_invalid_calendar_date_is_refused(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'chat.txt'
            path.write_text('31/02/2026, 09:30 - Nell: impossible\n')
            result = process(path)
            self.assertEqual(result[-1].status, 'refused')


class CrossFileTests(unittest.TestCase):
    """Two files describe the same October electricity; they must agree."""

    @classmethod
    def setUpClass(cls):
        data = Path(__file__).resolve().parents[2] / 'data'
        cls.bill = {f.fact: f for f in bill.extract(data / 'IMG_4471.jpg')}
        cls.report = [f for f in report.extract(data / 'scan_20261130_0912.pdf')]

    def test_report_kwh_equals_bill_day_plus_night(self):
        day = Decimal(self.bill['elec.bill.day_energy'].value)
        night = Decimal(self.bill['elec.bill.night_energy'].value)
        claimed = next(f for f in self.report if f.fact == 'elec.bill.october_kwh')
        self.assertEqual(day + night, Decimal(claimed.value))

    def test_saving_claim_is_secondary_not_a_measurement(self):
        claim = next(f for f in self.report if f.fact == 'cold.cooling_job.saving_claim')
        self.assertEqual(claim.status, 'reported_secondary')

    def test_unreadable_file_is_refused_not_guessed(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'broken.jpg'
            path.write_bytes(b'not an image')
            summary, = process(path)
            self.assertEqual((summary.fact, summary.value, summary.status),
                             ('file', '0', 'refused'))
            self.assertTrue(summary.source_place)

