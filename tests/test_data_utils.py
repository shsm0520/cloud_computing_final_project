import unittest
import pandas as pd
from data_utils import filterTransactions, loadLocalTables, joinRetailData

class DataTests(unittest.TestCase):
    def test_calendar_boundaries(self):
        dates = pd.date_range('2018-01-01', '2020-12-31')
        df = filterTransactions(pd.DataFrame({'PURCHASE_DATE': dates}))
        self.assertEqual(len(df), 105)
        self.assertEqual(set(df.PURCHASE_DATE.dt.month), {8, 9, 10, 11, 12})
        self.assertTrue((df.PURCHASE_DATE.dt.day > df.PURCHASE_DATE.dt.days_in_month - 7).all())

    def test_original_data(self):
        tables = loadLocalTables()
        df = joinRetailData(tables)
        self.assertEqual(len(df), len(tables['transactions']))
        self.assertEqual(set(df.YEAR), {2018, 2019})
        self.assertTrue((df.PURCHASE_DATE.dt.day > df.PURCHASE_DATE.dt.days_in_month - 7).all())
        self.assertGreater(len(df[df.HSHD_NUM == 10]), 0)

if __name__ == '__main__':
    unittest.main()
