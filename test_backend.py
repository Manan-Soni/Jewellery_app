import os
import unittest
import shutil
from datetime import datetime
import openpyxl

# Mock DB File and Excel Dir for testing
TEST_DB = "test_jewelry_ledger.db"
TEST_EXCEL_DIR = "test_excel_reports"

# Override DB_FILE in db_manager and REPORTS_DIR in excel_manager
import db_manager
db_manager.DB_FILE = TEST_DB

import excel_manager
excel_manager.REPORTS_DIR = TEST_EXCEL_DIR


class TestJewelryBackend(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Initialize Database
        db_manager.init_db(TEST_DB)
        
    @classmethod
    def tearDownClass(cls):
        # Delete test database
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)
        # Delete test excel reports folder
        if os.path.exists(TEST_EXCEL_DIR):
            shutil.rmtree(TEST_EXCEL_DIR)

    def setUp(self):
        # Clear tables before each test
        conn = db_manager.get_connection(TEST_DB)
        c = conn.cursor()
        c.execute("DELETE FROM sales_items;")
        c.execute("DELETE FROM sales;")
        c.execute("DELETE FROM payments;")
        c.execute("DELETE FROM purchases;")
        c.execute("DELETE FROM inventory;")
        c.execute("DELETE FROM customers;")
        c.execute("DELETE FROM suppliers;")
        conn.commit()
        conn.close()
        
        # Reset testing excel dir
        if os.path.exists(TEST_EXCEL_DIR):
            shutil.rmtree(TEST_EXCEL_DIR)
        os.makedirs(TEST_EXCEL_DIR)

    def test_customer_crud_and_payments(self):
        # 1. Add Customer
        c_id = db_manager.add_customer("John Doe", "1234567890", "john@example.com", "123 Street")
        self.assertIsNotNone(c_id)
        
        # 2. Get Customers
        custs = db_manager.get_customers()
        self.assertEqual(len(custs), 1)
        self.assertEqual(custs[0]['name'], "John Doe")
        
        # 3. Add Customer Payment
        db_manager.add_payment("2026-05-31", "customer", c_id, 150.0, "Cash", None, "Part payment")
        
        # Outstanding balance should be updated
        cust = db_manager.get_customer(c_id)
        self.assertEqual(cust['outstanding_balance'], -150.0) # Credit on account
        
        # 4. Check Customer Ledger
        ledger = db_manager.get_customer_ledger(c_id)
        self.assertEqual(len(ledger), 1)
        self.assertEqual(ledger[0]['credit'], 150.0)
        self.assertEqual(ledger[0]['balance'], -150.0)

    def test_supplier_crud_and_purchases(self):
        # 1. Add Supplier
        s_id = db_manager.add_supplier("Gold Wholesalers Inc", "0987654321", "gold@wholesale.com", "456 Avenue")
        self.assertIsNotNone(s_id)
        
        # 2. Add Product with payment_made (increases supplier payable balance by balance_due)
        # total_cost = 200.0 * 10 = 2000.0. We pay 500.0 upfront. Balance due = 1500.0.
        db_manager.add_product(
            "GOLD-RING-01", "Gold Engagement Ring", "Rings", "Gold", "22K", 5.5, 10, 200.0, 350.0, s_id,
            cost_costing_method='Percentage Labour', cost_labour_value=12.5, payment_made=500.0
        )
        
        # Verify product dictionary includes payment_made from purchases
        prod = db_manager.get_product("GOLD-RING-01")
        self.assertEqual(prod['cost_costing_method'], 'Percentage Labour')
        self.assertEqual(prod['cost_labour_value'], 12.5)
        self.assertEqual(prod['payment_made'], 500.0)
        
        # Supplier outstanding balance should increase only by balance_due (1500.0)
        sup = db_manager.get_supplier(s_id)
        self.assertEqual(sup['outstanding_balance'], 1500.0)
        
        # 3. Check Supplier Ledger
        ledger = db_manager.get_supplier_ledger(s_id)
        # There should be 1 purchase entry (credit 2000.0) and 1 payment entry (debit 500.0)
        self.assertEqual(len(ledger), 2)
        purchase_entry = next(item for item in ledger if item['type'] == 'Purchase')
        payment_entry = next(item for item in ledger if item['type'] == 'Payment')
        self.assertEqual(purchase_entry['credit'], 2000.0)
        self.assertEqual(payment_entry['debit'], 500.0)
        self.assertEqual(ledger[-1]['balance'], 1500.0)
        
        # 4. Edit Product (Fully Paid)
        # total_cost = 200.0 * 10 = 2000.0. We pay 2000.0 (fully paid). Balance due = 0.0.
        db_manager.update_product(
            "GOLD-RING-01", "Gold Engagement Ring", "Rings", "Gold", "22K", 5.5, 10, 200.0, 350.0, s_id,
            cost_costing_method='Percentage Labour', cost_labour_value=12.5, payment_made=2000.0
        )
        
        prod = db_manager.get_product("GOLD-RING-01")
        self.assertEqual(prod['payment_made'], 2000.0)
        
        sup = db_manager.get_supplier(s_id)
        self.assertEqual(sup['outstanding_balance'], 0.0)
        
        ledger = db_manager.get_supplier_ledger(s_id)
        self.assertEqual(ledger[-1]['balance'], 0.0)
        
        # 5. Record Manual Supplier Purchase
        # quantity = 5, cost_price = 200.0 (total = 1000.0). We pay 400.0. Balance due = 600.0.
        db_manager.record_supplier_purchase(s_id, "GOLD-RING-01", 5, 200.0, 400.0)
        
        sup = db_manager.get_supplier(s_id)
        self.assertEqual(sup['outstanding_balance'], 600.0)

    def test_sales_and_excel_integration(self):
        # Setup Customer
        c_id = db_manager.add_customer("Jane Smith", "555-5555", "", "")
        
        # Setup Product
        db_manager.add_product(
            "SILV-CHAIN-01", "Silver Anchor Chain", "Necklaces", "Silver", "925", 15.0, 5, 50.0, 90.0, None
        )
        
        # 1. Record Sale (Sale items: 2 quantities of Silver Anchor Chain)
        invoice_no = "INV-20260531-01"
        date_str = "2026-05-31"
        items = [{"product_code": "SILV-CHAIN-01", "quantity": 2, "unit_price": 90.0}]
        
        db_manager.add_sale(
            invoice_no, date_str, c_id, 180.0, 100.0, 80.0, "Test Notes", items
        )
        
        # Verify payment status is Partial
        sale_data, _ = db_manager.get_sale(invoice_no)
        self.assertEqual(sale_data['payment_status'], 'Partial')
        
        # Check stock reduction (5 - 2 = 3)
        prod = db_manager.get_product("SILV-CHAIN-01")
        self.assertEqual(prod['quantity'], 3)
        
        # Check customer balance (outstanding: 80.0)
        cust = db_manager.get_customer(c_id)
        # Jane had 0 balance. Now she has balance due of 80.0, BUT wait:
        # In add_sale:
        # - customer's balance is increased by balance_due (80.0).
        # - payment received of 100.0 triggers a payment row of 100.0. Wait!
        # If payment_received creates a payment row, does the payment row reduce balance due again?
        # Let's check: in get_customer_ledger, debit is sale total_amount (180.0), credit is payment amount (100.0).
        # So running ledger balance is 180 - 100 = 80.0.
        # But wait! In add_sale, `outstanding_balance` is increased by `balance_due` (80.0).
        # The payments table contains the 100.0 payment, but it doesn't reduce the customer's `outstanding_balance` field because it was already reduced during invoice creation!
        # That is exactly correct: in payments insert inside add_sale, we record the payment but we do NOT call `update customer outstanding_balance` again because `balance_due` already accounts for it!
        # Let's verify that the outstanding_balance field matches the ledger balance:
        self.assertEqual(cust['outstanding_balance'], 80.0)
        
        # 2. Check Excel Synchronization
        excel_manager.sync_sale_to_excel(invoice_no)
        excel_path = excel_manager.get_monthly_excel_path(date_str)
        self.assertTrue(os.path.exists(excel_path))
        
        # Validate row details inside excel
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
        self.assertEqual(ws.max_row, 2) # header + 1 data row
        self.assertEqual(ws.cell(row=2, column=2).value, invoice_no)
        self.assertEqual(ws.cell(row=2, column=3).value, "Jane Smith")
        self.assertEqual(ws.cell(row=2, column=5).value, 2) # Quantity
        self.assertEqual(ws.cell(row=2, column=6).value, 180.0) # Total
        self.assertEqual(ws.cell(row=2, column=8).value, 80.0) # Balance Due
        wb.close()
        
        # 3. Edit Sale Invoice (Reduce quantity to 1, and make it fully paid)
        items_edited = [{"product_code": "SILV-CHAIN-01", "quantity": 1, "unit_price": 90.0}]
        db_manager.update_sale(
            invoice_no, date_str, c_id, 90.0, 90.0, 0.0, "Updated Notes", items_edited
        )
        
        # Check stock (restores old 2, deducts new 1 -> 3 + 2 - 1 = 4)
        prod = db_manager.get_product("SILV-CHAIN-01")
        self.assertEqual(prod['quantity'], 4)
        
        # Check customer balance (0.0 outstanding)
        cust = db_manager.get_customer(c_id)
        self.assertEqual(cust['outstanding_balance'], 0.0)
        
        # Sync update to Excel
        excel_manager.sync_sale_to_excel(invoice_no)
        
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
        self.assertEqual(ws.max_row, 2)
        self.assertEqual(ws.cell(row=2, column=5).value, 1) # Updated Quantity
        self.assertEqual(ws.cell(row=2, column=6).value, 90.0) # Updated Total
        self.assertEqual(ws.cell(row=2, column=8).value, 0.0) # Updated Balance Due
        wb.close()
        
        # 4. Delete Sale
        db_manager.delete_sale(invoice_no)
        excel_manager.delete_sale_from_excel(invoice_no, date_str)
        
        # Check stock returned (4 + 1 = 5)
        prod = db_manager.get_product("SILV-CHAIN-01")
        self.assertEqual(prod['quantity'], 5)
        
        # Check customer balance (0.0 outstanding since invoice was deleted)
        cust = db_manager.get_customer(c_id)
        self.assertEqual(cust['outstanding_balance'], 0.0)
        
        # Check excel row deleted
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
        self.assertEqual(ws.max_row, 1) # only header row remaining
        wb.close()


if __name__ == "__main__":
    unittest.main()
