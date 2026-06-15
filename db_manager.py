import os
import sqlite3
import shutil
from datetime import datetime

DB_FILE = "jewelry_ledger.db"

def get_connection(db_path=None):
    """Returns a SQLite connection with foreign keys enabled."""
    if db_path is None:
        db_path = DB_FILE
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path=None):
    """Initializes the database schema if it doesn't exist."""
    if db_path is None:
        db_path = DB_FILE
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Create Customers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        address TEXT,
        outstanding_balance REAL DEFAULT 0.0
    );
    """)

    # Create Suppliers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        address TEXT,
        outstanding_balance REAL DEFAULT 0.0
    );
    """)

    # Create Inventory Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        product_code TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        metal TEXT NOT NULL,
        purity TEXT NOT NULL,
        weight REAL NOT NULL,
        quantity INTEGER NOT NULL,
        cost_price REAL NOT NULL,
        selling_price REAL NOT NULL,
        supplier_id INTEGER,
        status TEXT NOT NULL,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
    );
    """)

    # Create Purchases Table (Supplier purchases history)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        supplier_id INTEGER,
        product_code TEXT,
        quantity INTEGER NOT NULL,
        cost_price REAL NOT NULL,
        total_amount REAL NOT NULL,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL,
        FOREIGN KEY (product_code) REFERENCES inventory(product_code) ON DELETE SET NULL
    );
    """)

    # Create Sales Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        invoice_no TEXT PRIMARY KEY,
        date TEXT NOT NULL,
        customer_id INTEGER,
        total_amount REAL NOT NULL,
        payment_received REAL NOT NULL,
        balance_due REAL NOT NULL,
        notes TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL
    );
    """)

    # Create Sales Items Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no TEXT NOT NULL,
        product_code TEXT,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        total_price REAL NOT NULL,
        FOREIGN KEY (invoice_no) REFERENCES sales(invoice_no) ON DELETE CASCADE,
        FOREIGN KEY (product_code) REFERENCES inventory(product_code) ON DELETE SET NULL
    );
    """)

    # Create Payments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        party_type TEXT CHECK(party_type IN ('customer', 'supplier')) NOT NULL,
        party_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        payment_method TEXT NOT NULL,
        invoice_no TEXT,
        notes TEXT
    );
    """)

    # Create Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """)

    # Alter Inventory table to add labour and margin (if they don't exist)
    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN labour_charge REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass # Column likely already exists
        
    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN margin_percent REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    # Add dynamic costing support columns
    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN purity_ratio REAL DEFAULT 1.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN costing_method TEXT DEFAULT 'Fixed Price Labour';")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN labour_value REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN metal_rate REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN fine_weight REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN cost_costing_method TEXT DEFAULT 'Fixed Price Labour';")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE inventory ADD COLUMN cost_labour_value REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    # Alter Sales table to add payment_status
    try:
        cursor.execute("ALTER TABLE sales ADD COLUMN payment_status TEXT DEFAULT 'Unpaid';")
    except sqlite3.OperationalError:
        pass

    # Alter Purchases table to add payment_made, balance_due, and payment_status
    try:
        cursor.execute("ALTER TABLE purchases ADD COLUMN payment_made REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE purchases ADD COLUMN balance_due REAL DEFAULT 0.0;")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE purchases ADD COLUMN payment_status TEXT DEFAULT 'Unpaid';")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()

# --- SETTINGS ---
def get_setting(key, default_value=None):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT value FROM settings WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    return float(row['value']) if row else default_value

def set_setting(key, value):
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

# --- BACKUP & RESTORE ---

def backup_db(backup_dir="backups", db_path=None):
    """Backs up the SQLite database to the specified directory with a timestamp."""
    if db_path is None:
        db_path = DB_FILE
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"backup_{timestamp}.db")
    
    # Simple file copy is safe if database is closed or using SQLite online backup
    # For simplicity and safety in offline desktop apps, we can use backup API:
    src_conn = get_connection(db_path)
    dest_conn = sqlite3.connect(backup_file)
    src_conn.backup(dest_conn)
    dest_conn.close()
    src_conn.close()
    return backup_file

def restore_db(backup_path, db_path=None):
    """Restores the database from a backup file."""
    if db_path is None:
        db_path = DB_FILE
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Backup file not found: {backup_path}")
    
    src_conn = sqlite3.connect(backup_path)
    dest_conn = get_connection(db_path)
    src_conn.backup(dest_conn)
    dest_conn.close()
    src_conn.close()

# --- CUSTOMERS CRUD & LEDGER ---

def add_customer(name, phone, email, address):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO customers (name, phone, email, address, outstanding_balance) VALUES (?, ?, ?, ?, 0.0)",
        (name, phone, email, address)
    )
    customer_id = c.lastrowid
    conn.commit()
    conn.close()
    return customer_id

def update_customer(customer_id, name, phone, email, address):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "UPDATE customers SET name=?, phone=?, email=?, address=? WHERE id=?",
        (name, phone, email, address, customer_id)
    )
    conn.commit()
    conn.close()

def delete_customer(customer_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM customers WHERE id=?", (customer_id,))
    conn.commit()
    conn.close()

def get_customers(search_query=None):
    conn = get_connection()
    c = conn.cursor()
    if search_query:
        query = "%" + search_query + "%"
        c.execute("SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name ASC", (query, query, query))
    else:
        c.execute("SELECT * FROM customers ORDER BY name ASC")
    rows = c.fetchall()
    conn.close()
    return rows

def get_customer(customer_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM customers WHERE id=?", (customer_id,))
    row = c.fetchone()
    conn.close()
    return row

def get_customer_ledger(customer_id):
    """
    Constructs a customer ledger dynamically.
    Returns list of dicts: [ {date, type, ref, debit (sales), credit (payments), balance, notes} ]
    """
    conn = get_connection()
    c = conn.cursor()
    
    # 1. Fetch Sales (Debits customer account)
    c.execute("""
        SELECT date, 'Sale' as type, invoice_no as ref, total_amount as debit, payment_received as credit, notes 
        FROM sales 
        WHERE customer_id = ?
    """, (customer_id,))
    sales_rows = c.fetchall()
    
    # 2. Fetch Payments (Credits customer account)
    # Exclude payments directly linked to invoices to avoid double-crediting if the invoice itself already shows payment_received
    # Actually, a cleaner ledger design is:
    # Debit is total invoice amount.
    # Credit is payments received. This includes the payment received at the time of sale, and any later payments.
    # Let's verify: In sales, payment_received is recorded. In payments table, we record any payment.
    # To prevent double counting, whenever a sale is created with payment_received > 0, we can add a payment row linked to that sale,
    # OR we can keep payments separate.
    # If we add a payment row for EVERY payment (including the sale payment), then:
    # - Debit: Sale Total Amount (total_amount)
    # - Credit: Payment Amount (from payments table)
    # This is standard accounting! Let's do exactly this: when a sale is created, we record the sale total in sales,
    # and if payment_received > 0, we also insert a row in payments.
    # Then the ledger is simply:
    # Debits: Sales total_amount
    # Credits: Payments amount
    # Let's make sure that's how it's implemented.
    c.execute("""
        SELECT date, 'Payment' as type, 
               CASE WHEN invoice_no IS NOT NULL AND invoice_no != '' THEN 'Inv: ' || invoice_no ELSE 'Recpt: #' || id END as ref, 
               0.0 as debit, amount as credit, notes 
        FROM payments 
        WHERE party_type = 'customer' AND party_id = ?
    """, (customer_id,))
    payment_rows = c.fetchall()
    
    # Combine and sort
    entries = []
    for r in sales_rows:
        entries.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'debit': r['debit'],
            'credit': 0.0,  # We only record debit here, the credit comes from payments table!
            'notes': r['notes']
        })
    for r in payment_rows:
        entries.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'debit': 0.0,
            'credit': r['credit'],
            'notes': r['notes']
        })
        
    entries.sort(key=lambda x: (x['date'], x['ref']))
    
    # Calculate running balance
    running_balance = 0.0
    for entry in entries:
        running_balance += (entry['debit'] - entry['credit'])
        entry['balance'] = running_balance
        
    conn.close()
    return entries

# --- SUPPLIERS CRUD & LEDGER ---

def add_supplier(name, phone, email, address):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO suppliers (name, phone, email, address, outstanding_balance) VALUES (?, ?, ?, ?, 0.0)",
        (name, phone, email, address)
    )
    supplier_id = c.lastrowid
    conn.commit()
    conn.close()
    return supplier_id

def update_supplier(supplier_id, name, phone, email, address):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "UPDATE suppliers SET name=?, phone=?, email=?, address=? WHERE id=?",
        (name, phone, email, address, supplier_id)
    )
    conn.commit()
    conn.close()

def delete_supplier(supplier_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM suppliers WHERE id=?", (supplier_id,))
    conn.commit()
    conn.close()

def get_suppliers(search_query=None):
    conn = get_connection()
    c = conn.cursor()
    if search_query:
        query = "%" + search_query + "%"
        c.execute("SELECT * FROM suppliers WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name ASC", (query, query, query))
    else:
        c.execute("SELECT * FROM suppliers ORDER BY name ASC")
    rows = c.fetchall()
    conn.close()
    return rows

def get_supplier(supplier_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM suppliers WHERE id=?", (supplier_id,))
    row = c.fetchone()
    conn.close()
    return row

def get_supplier_ledger(supplier_id):
    """
    Constructs a supplier ledger dynamically.
    Returns list of dicts: [ {date, type, ref, debit (payments made), credit (purchases), balance, notes} ]
    """
    conn = get_connection()
    c = conn.cursor()
    
    # 1. Purchases (Credits supplier account - we owe them)
    c.execute("""
        SELECT date, 'Purchase' as type, 'Prod: ' || product_code as ref, 
               0.0 as debit, total_amount as credit, 
               'Qty: ' || quantity || ' @ ' || cost_price as notes 
        FROM purchases 
        WHERE supplier_id = ?
    """, (supplier_id,))
    purchase_rows = c.fetchall()
    
    # 2. Payments (Debits supplier account - we paid them)
    c.execute("""
        SELECT date, 'Payment' as type, 'Recpt: #' || id as ref, 
               amount as debit, 0.0 as credit, notes 
        FROM payments 
        WHERE party_type = 'supplier' AND party_id = ?
    """, (supplier_id,))
    payment_rows = c.fetchall()
    
    entries = []
    for r in purchase_rows:
        entries.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'debit': 0.0,
            'credit': r['credit'],
            'notes': r['notes']
        })
    for r in payment_rows:
        entries.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'debit': r['debit'],
            'credit': 0.0,
            'notes': r['notes']
        })
        
    entries.sort(key=lambda x: (x['date'], x['ref']))
    
    running_balance = 0.0
    for entry in entries:
        # For supplier, credit increases outstanding balance (we owe them more), debit decreases it (we paid them)
        running_balance += (entry['credit'] - entry['debit'])
        entry['balance'] = running_balance
        
    conn.close()
    return entries

# --- INVENTORY CRUD ---

def add_product(product_code, name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, labour_charge=0.0, margin_percent=0.0, purity_ratio=1.0, costing_method='Fixed Price Labour', labour_value=0.0, metal_rate=0.0, fine_weight=0.0, cost_costing_method='Fixed Price Labour', cost_labour_value=0.0, payment_made=0.0):
    conn = get_connection()
    c = conn.cursor()
    
    status = "In Stock" if quantity > 0 else "Out of Stock"
    
    # Create product
    c.execute("""
        INSERT INTO inventory (product_code, name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, status, labour_charge, margin_percent, purity_ratio, costing_method, labour_value, metal_rate, fine_weight, cost_costing_method, cost_labour_value)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (product_code, name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, status, labour_charge, margin_percent, purity_ratio, costing_method, labour_value, metal_rate, fine_weight, cost_costing_method, cost_labour_value))
    
    # Create Purchase record for supplier ledger if supplier is specified
    if supplier_id:
        total_cost = cost_price * quantity
        balance_due = total_cost - payment_made
        payment_status = 'Paid' if balance_due <= 0.0 else ('Unpaid' if payment_made == 0.0 else 'Partial')
        c.execute("""
            INSERT INTO purchases (date, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, product_code, quantity, cost_price, total_cost, payment_made, balance_due, payment_status))
        
        # Increase supplier's outstanding balance
        c.execute("""
            UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
        """, (balance_due, supplier_id))
        
        if payment_made > 0.0:
            c.execute("""
                INSERT INTO payments (date, party_type, party_id, amount, payment_method, notes)
                VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?)
            """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, payment_made, f"Payment for product: {product_code}"))
        
    conn.commit()
    conn.close()

def update_product(product_code, name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, labour_charge=0.0, margin_percent=0.0, purity_ratio=1.0, costing_method='Fixed Price Labour', labour_value=0.0, metal_rate=0.0, fine_weight=0.0, cost_costing_method='Fixed Price Labour', cost_labour_value=0.0, payment_made=0.0):
    conn = get_connection()
    c = conn.cursor()
    
    # Fetch old product info to calculate ledger adjustments if quantity/supplier changes
    c.execute("SELECT quantity, cost_price, supplier_id FROM inventory WHERE product_code=?", (product_code,))
    old_prod = c.fetchone()
    
    status = "In Stock" if quantity > 0 else "Out of Stock"
    
    # Update product
    c.execute("""
        UPDATE inventory 
        SET name=?, category=?, metal=?, purity=?, weight=?, quantity=?, cost_price=?, selling_price=?, supplier_id=?, status=?, labour_charge=?, margin_percent=?, purity_ratio=?, costing_method=?, labour_value=?, metal_rate=?, fine_weight=?, cost_costing_method=?, cost_labour_value=?
        WHERE product_code=?
    """, (name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, status, labour_charge, margin_percent, purity_ratio, costing_method, labour_value, metal_rate, fine_weight, cost_costing_method, cost_labour_value, product_code))
    
    # Handle Supplier Ledger adjustment:
    if old_prod:
        old_sup = old_prod['supplier_id']
        
        # Get old purchase record
        c.execute("SELECT id, total_amount, payment_made, balance_due, payment_status FROM purchases WHERE product_code = ? ORDER BY id ASC LIMIT 1", (product_code,))
        old_purchase = c.fetchone()
        
        new_total_cost = cost_price * quantity
        new_balance_due = new_total_cost - payment_made
        new_payment_status = 'Paid' if new_balance_due <= 0.0 else ('Unpaid' if payment_made == 0.0 else 'Partial')
        
        if old_sup == supplier_id and supplier_id is not None:
            if old_purchase:
                # Update first purchase record
                c.execute("""
                    UPDATE purchases 
                    SET quantity = ?, cost_price = ?, total_amount = ?, payment_made = ?, balance_due = ?, payment_status = ?
                    WHERE id = ?
                """, (quantity, cost_price, new_total_cost, payment_made, new_balance_due, new_payment_status, old_purchase['id']))
                
                # Adjust supplier balance by the difference in balance due
                bal_diff = new_balance_due - old_purchase['balance_due']
                c.execute("""
                    UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
                """, (bal_diff, supplier_id))
                
                # Update payment record
                c.execute("DELETE FROM payments WHERE party_type = 'supplier' AND party_id = ? AND notes LIKE ?", (supplier_id, f"Payment for product: {product_code}"))
                if payment_made > 0.0:
                    c.execute("""
                        INSERT INTO payments (date, party_type, party_id, amount, payment_method, notes)
                        VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?)
                    """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, payment_made, f"Payment for product: {product_code}"))
            else:
                # Create a new purchase if none existed
                c.execute("""
                    INSERT INTO purchases (date, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, product_code, quantity, cost_price, new_total_cost, payment_made, new_balance_due, new_payment_status))
                
                c.execute("""
                    UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
                """, (new_balance_due, supplier_id))
                
                if payment_made > 0.0:
                    c.execute("""
                        INSERT INTO payments (date, party_type, party_id, amount, payment_method, notes)
                        VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?)
                    """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, payment_made, f"Payment for product: {product_code}"))
                    
        elif old_sup != supplier_id:
            # 1. Revert from old supplier
            if old_sup is not None:
                old_bal_due = old_purchase['balance_due'] if old_purchase else 0.0
                c.execute("""
                    UPDATE suppliers SET outstanding_balance = outstanding_balance - ? WHERE id = ?
                """, (old_bal_due, old_sup))
                c.execute("DELETE FROM payments WHERE party_type = 'supplier' AND party_id = ? AND notes LIKE ?", (old_sup, f"Payment for product: {product_code}"))
                
            # 2. Add to new supplier
            if supplier_id is not None:
                if old_purchase:
                    c.execute("""
                        UPDATE purchases 
                        SET supplier_id = ?, quantity = ?, cost_price = ?, total_amount = ?, payment_made = ?, balance_due = ?, payment_status = ?
                        WHERE id = ?
                    """, (supplier_id, quantity, cost_price, new_total_cost, payment_made, new_balance_due, new_payment_status, old_purchase['id']))
                else:
                    c.execute("""
                        INSERT INTO purchases (date, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, product_code, quantity, cost_price, new_total_cost, payment_made, new_balance_due, new_payment_status))
                
                c.execute("""
                    UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
                """, (new_balance_due, supplier_id))
                
                if payment_made > 0.0:
                    c.execute("""
                        INSERT INTO payments (date, party_type, party_id, amount, payment_method, notes)
                        VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?)
                    """, (datetime.now().strftime("%Y-%m-%d"), supplier_id, payment_made, f"Payment for product: {product_code}"))
            else:
                # If new supplier is None, delete the purchase
                if old_purchase:
                    c.execute("DELETE FROM purchases WHERE id = ?", (old_purchase['id'],))

    conn.commit()
    conn.close()

def delete_product(product_code):
    conn = get_connection()
    c = conn.cursor()
    
    # Fetch product info before delete to revert supplier outstanding balance
    c.execute("SELECT quantity, cost_price, supplier_id FROM inventory WHERE product_code=?", (product_code,))
    prod = c.fetchone()
    
    if prod and prod['supplier_id']:
        c.execute("SELECT SUM(balance_due) FROM purchases WHERE product_code = ? AND supplier_id = ?", (product_code, prod['supplier_id']))
        balance_due_sum = c.fetchone()[0] or 0.0
        
        c.execute("""
            UPDATE suppliers SET outstanding_balance = outstanding_balance - ? WHERE id = ?
        """, (balance_due_sum, prod['supplier_id']))
        
        # Clean up payments
        c.execute("DELETE FROM payments WHERE party_type = 'supplier' AND notes LIKE ?", (f"Payment for product: {product_code}",))
        
        # Clean up purchase records
        c.execute("DELETE FROM purchases WHERE product_code = ?", (product_code,))
        
    c.execute("DELETE FROM inventory WHERE product_code=?", (product_code,))
    conn.commit()
    conn.close()

def get_inventory(search_query=None):
    conn = get_connection()
    c = conn.cursor()
    if search_query:
        query = "%" + search_query + "%"
        c.execute("""
            SELECT i.*, s.name as supplier_name 
            FROM inventory i
            LEFT JOIN suppliers s ON i.supplier_id = s.id
            WHERE i.product_code LIKE ? OR i.name LIKE ? OR i.category LIKE ? OR i.metal LIKE ?
            ORDER BY i.product_code ASC
        """, (query, query, query, query))
    else:
        c.execute("""
            SELECT i.*, s.name as supplier_name 
            FROM inventory i
            LEFT JOIN suppliers s ON i.supplier_id = s.id
            ORDER BY i.product_code ASC
        """)
    rows = c.fetchall()
    conn.close()
    return rows

def get_product(product_code):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM inventory WHERE product_code=?", (product_code,))
    row = c.fetchone()
    if row:
        row_dict = dict(row)
        c.execute("SELECT payment_made FROM purchases WHERE product_code = ? ORDER BY id ASC LIMIT 1", (product_code,))
        p_row = c.fetchone()
        row_dict['payment_made'] = p_row['payment_made'] if (p_row and p_row['payment_made'] is not None) else 0.0
        conn.close()
        return row_dict
    conn.close()
    return None


# --- SALES & PAYMENTS TRANSACTIONS ---

def add_sale(invoice_no, date, customer_id, total_amount, payment_received, balance_due, notes, items):
    """
    Saves a sale. Updates:
    - sales table
    - sales_items table
    - inventory (quantity & status)
    - customers (outstanding balance)
    - payments (if payment_received > 0)
    
    items format: [ {"product_code": str, "quantity": int, "unit_price": float} ]
    """
    conn = get_connection()
    c = conn.cursor()
    try:
        # Check stock availability
        for item in items:
            c.execute("SELECT quantity, name, category FROM inventory WHERE product_code=?", (item['product_code'],))
            prod = c.fetchone()
            # We don't strictly block custom items if they are not in DB, but we do if they are stock items
            if prod and prod['quantity'] < item['quantity'] and prod['category'] != "Custom":
                raise Exception(f"Insufficient stock for {prod['name']}. Available: {prod['quantity']}")
        
        payment_status = 'Paid' if balance_due <= 0.0 else ('Unpaid' if payment_received == 0.0 else 'Partial')
        
        # 1. Insert Sales Record
        c.execute("""
            INSERT INTO sales (invoice_no, date, customer_id, total_amount, payment_received, balance_due, notes, payment_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (invoice_no, date, customer_id, total_amount, payment_received, balance_due, notes, payment_status))
        
        # 2. Insert Sales Items and Decrement Inventory
        for item in items:
            total_price = item['quantity'] * item['unit_price']
            c.execute("""
                INSERT INTO sales_items (invoice_no, product_code, quantity, unit_price, total_price)
                VALUES (?, ?, ?, ?, ?)
            """, (invoice_no, item['product_code'], item['quantity'], item['unit_price'], total_price))
            
            c.execute("UPDATE inventory SET quantity = quantity - ? WHERE product_code=?", (item['quantity'], item['product_code']))
            
            # Check status
            c.execute("SELECT quantity FROM inventory WHERE product_code=?", (item['product_code'],))
            new_q = c.fetchone()['quantity']
            if new_q <= 0:
                c.execute("UPDATE inventory SET status='Out of Stock' WHERE product_code=?", (item['product_code'],))
            
        # 3. Update Customer's Outstanding Balance
        c.execute("""
            UPDATE customers 
            SET outstanding_balance = outstanding_balance + ? 
            WHERE id = ?
        """, (balance_due, customer_id))
        
        # 4. Insert Payment record if payment received
        if payment_received > 0:
            c.execute("""
                INSERT INTO payments (date, party_type, party_id, amount, payment_method, invoice_no, notes)
                VALUES (?, 'customer', ?, ?, 'Cash/Online', ?, ?)
            """, (date, customer_id, payment_received, invoice_no, f"Initial payment for Invoice {invoice_no}"))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_sale(invoice_no, date, customer_id, total_amount, payment_received, balance_due, notes, items):
    """
    Edits an existing sale. Updates sales, sales_items, inventory, customer ledger, and payments.
    Runs in a single transaction to ensure consistency.
    """
    conn = get_connection()
    c = conn.cursor()
    try:
        # Retrieve old sale details to revert them
        c.execute("SELECT customer_id, total_amount, payment_received, balance_due FROM sales WHERE invoice_no=?", (invoice_no,))
        old_sale = c.fetchone()
        if not old_sale:
            raise ValueError(f"Invoice {invoice_no} not found.")
            
        # Retrieve old items to restore inventory
        c.execute("SELECT product_code, quantity FROM sales_items WHERE invoice_no=?", (invoice_no,))
        old_items = c.fetchall()
        
        # 1. Restore inventory quantities
        for old_item in old_items:
            c.execute("""
                UPDATE inventory 
                SET quantity = quantity + ?,
                    status = CASE WHEN (quantity + ?) <= 0 THEN 'Out of Stock' ELSE 'In Stock' END
                WHERE product_code = ?
            """, (old_item['quantity'], old_item['quantity'], old_item['product_code']))
            
        # 2. Deduct old balance due from old customer
        c.execute("""
            UPDATE customers 
            SET outstanding_balance = outstanding_balance - ? 
            WHERE id = ?
        """, (old_sale['balance_due'], old_sale['customer_id']))
        
        # 3. Check stock availability for new items (using restored stock)
        for item in items:
            c.execute("SELECT quantity, name FROM inventory WHERE product_code=?", (item['product_code'],))
            row = c.fetchone()
            if not row:
                raise ValueError(f"Product {item['product_code']} not found.")
            if row['quantity'] < item['quantity']:
                raise ValueError(f"Insufficient stock for {row['name']} ({item['product_code']}). Available: {row['quantity']}, Requested: {item['quantity']}")
                
        payment_status = 'Paid' if balance_due <= 0.0 else ('Unpaid' if payment_received == 0.0 else 'Partial')
        
        # 4. Update sales table
        c.execute("""
            UPDATE sales 
            SET date=?, customer_id=?, total_amount=?, payment_received=?, balance_due=?, notes=?, payment_status=?
            WHERE invoice_no=?
        """, (date, customer_id, total_amount, payment_received, balance_due, notes, payment_status, invoice_no))
        
        # 5. Delete old sales items and insert new ones, and deduct new inventory quantities
        c.execute("DELETE FROM sales_items WHERE invoice_no=?", (invoice_no,))
        for item in items:
            total_price = item['quantity'] * item['unit_price']
            c.execute("""
                INSERT INTO sales_items (invoice_no, product_code, quantity, unit_price, total_price)
                VALUES (?, ?, ?, ?, ?)
            """, (invoice_no, item['product_code'], item['quantity'], item['unit_price'], total_price))
            
            c.execute("""
                UPDATE inventory 
                SET quantity = quantity - ?,
                    status = CASE WHEN (quantity - ?) <= 0 THEN 'Out of Stock' ELSE 'In Stock' END
                WHERE product_code = ?
            """, (item['quantity'], item['quantity'], item['product_code']))
            
        # 6. Add new balance due to new customer
        c.execute("""
            UPDATE customers 
            SET outstanding_balance = outstanding_balance + ? 
            WHERE id = ?
        """, (balance_due, customer_id))
        
        # 7. Update payments linked to this invoice
        # Delete old payments linked to this invoice, and insert a new payment record if payment_received > 0
        c.execute("DELETE FROM payments WHERE invoice_no=?", (invoice_no,))
        if payment_received > 0:
            c.execute("""
                INSERT INTO payments (date, party_type, party_id, amount, payment_method, invoice_no, notes)
                VALUES (?, 'customer', ?, ?, ?, ?, ?)
            """, (date, customer_id, payment_received, 'Cash/Online', invoice_no, f"Updated payment for Invoice {invoice_no}"))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_sale(invoice_no):
    """
    Deletes a sale and restores inventory, and reverts customer ledger updates.
    """
    conn = get_connection()
    c = conn.cursor()
    try:
        # Retrieve sale details
        c.execute("SELECT customer_id, balance_due FROM sales WHERE invoice_no=?", (invoice_no,))
        sale = c.fetchone()
        if not sale:
            return
            
        # Retrieve items
        c.execute("SELECT product_code, quantity FROM sales_items WHERE invoice_no=?", (invoice_no,))
        items = c.fetchall()
        
        # 1. Restore inventory quantities
        for item in items:
            c.execute("""
                UPDATE inventory 
                SET quantity = quantity + ?,
                    status = CASE WHEN (quantity + ?) <= 0 THEN 'Out of Stock' ELSE 'In Stock' END
                WHERE product_code = ?
            """, (item['quantity'], item['quantity'], item['product_code']))
            
        # 2. Revert customer balance
        c.execute("""
            UPDATE customers 
            SET outstanding_balance = outstanding_balance - ? 
            WHERE id = ?
        """, (sale['balance_due'], sale['customer_id']))
        
        # 3. Delete sale (cascades to sales_items)
        c.execute("DELETE FROM sales WHERE invoice_no=?", (invoice_no,))
        
        # 4. Delete payments linked to this invoice
        c.execute("DELETE FROM payments WHERE invoice_no=?", (invoice_no,))
        
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_sales(search_query=None):
    conn = get_connection()
    c = conn.cursor()
    if search_query:
        query = "%" + search_query + "%"
        c.execute("""
            SELECT s.*, cust.name as customer_name 
            FROM sales s
            LEFT JOIN customers cust ON s.customer_id = cust.id
            WHERE s.invoice_no LIKE ? OR cust.name LIKE ? OR s.date LIKE ?
            ORDER BY s.date DESC, s.invoice_no DESC
        """, (query, query, query))
    else:
        c.execute("""
            SELECT s.*, cust.name as customer_name 
            FROM sales s
            LEFT JOIN customers cust ON s.customer_id = cust.id
            ORDER BY s.date DESC, s.invoice_no DESC
        """)
    rows = c.fetchall()
    conn.close()
    return rows

def get_sale(invoice_no):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT s.*, cust.name as customer_name, cust.phone as customer_phone, cust.address as customer_address 
        FROM sales s
        LEFT JOIN customers cust ON s.customer_id = cust.id
        WHERE s.invoice_no=?
    """, (invoice_no,))
    sale = c.fetchone()
    
    if sale:
        c.execute("""
            SELECT si.*, i.name as product_name, i.metal, i.purity, i.weight, i.category, i.metal_rate
            FROM sales_items si
            LEFT JOIN inventory i ON si.product_code = i.product_code
            WHERE si.invoice_no=?
        """, (invoice_no,))
        items = c.fetchall()
        conn.close()
        return sale, items
        
    conn.close()
    return None, []


# --- GENERAL PAYMENTS ---

def add_purchase_bulk(invoice_no, date, supplier_id, total_amount, payment_paid, balance_due, notes, items):
    """
    Saves a bulk purchase (e.g. from scanned bill). Updates:
    - purchases table
    - inventory (quantity & status, cost_price, creates new if not exist)
    - suppliers (outstanding balance)
    - payments (if payment_paid > 0)
    
    items format: [ {"product_code": str, "name": str, "quantity": int, "unit_price": float} ]
    """
    conn = get_connection()
    c = conn.cursor()
    try:
        for item in items:
            item_total = item['quantity'] * item['unit_price']
            item_payment_made = (payment_paid * (item_total / total_amount)) if total_amount > 0 else 0.0
            item_balance_due = item_total - item_payment_made
            item_payment_status = 'Paid' if item_balance_due <= 0.0 else ('Unpaid' if item_payment_made == 0.0 else 'Partial')
            
            # 1. Insert Purchase Record
            c.execute("""
                INSERT INTO purchases (date, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (date, supplier_id, item['product_code'], item['quantity'], item['unit_price'], item_total, item_payment_made, item_balance_due, item_payment_status))
            
            # 2. Update Inventory
            c.execute("SELECT * FROM inventory WHERE product_code=?", (item['product_code'],))
            row = c.fetchone()
            if row:
                # Update existing
                c.execute("""
                    UPDATE inventory 
                    SET quantity = quantity + ?,
                        cost_price = ?,
                        status = 'In Stock'
                    WHERE product_code = ?
                """, (item['quantity'], item['unit_price'], item['product_code']))
            else:
                # Insert new placeholder product
                c.execute("""
                    INSERT INTO inventory (product_code, name, category, metal, purity, weight, quantity, cost_price, selling_price, supplier_id, status)
                    VALUES (?, ?, 'Scanned', 'Unknown', 'Unknown', 0.0, ?, ?, ?, ?, 'In Stock')
                """, (item['product_code'], item['name'], item['quantity'], item['unit_price'], item['unit_price']*1.2, supplier_id))
                
        # 3. Update Supplier's Outstanding Balance
        c.execute("""
            UPDATE suppliers 
            SET outstanding_balance = outstanding_balance + ? 
            WHERE id = ?
        """, (balance_due, supplier_id))
        
        # 4. Insert Payment record if payment paid
        if payment_paid > 0:
            c.execute("""
                INSERT INTO payments (date, party_type, party_id, amount, payment_method, invoice_no, notes)
                VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?, ?)
            """, (date, supplier_id, payment_paid, invoice_no, notes))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def add_payment(date, party_type, party_id, amount, payment_method, invoice_no=None, notes=None):
    """Adds a payment and updates customer/supplier outstanding balance."""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("""
            INSERT INTO payments (date, party_type, party_id, amount, payment_method, invoice_no, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (date, party_type, party_id, amount, payment_method, invoice_no, notes))
        
        if party_type == 'customer':
            c.execute("""
                UPDATE customers SET outstanding_balance = outstanding_balance - ? WHERE id = ?
            """, (amount, party_id))
        elif party_type == 'supplier':
            c.execute("""
                UPDATE suppliers SET outstanding_balance = outstanding_balance - ? WHERE id = ?
            """, (amount, party_id))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_payment(payment_id):
    """Deletes a payment and restores the balance to outstanding_balance."""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("SELECT party_type, party_id, amount FROM payments WHERE id=?", (payment_id,))
        payment = c.fetchone()
        if not payment:
            return
            
        if payment['party_type'] == 'customer':
            c.execute("""
                UPDATE customers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
            """, (payment['amount'], payment['party_id']))
        elif payment['party_type'] == 'supplier':
            c.execute("""
                UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
            """, (payment['amount'], payment['party_id']))
            
        c.execute("DELETE FROM payments WHERE id=?", (payment_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_payments(party_type=None, party_id=None):
    conn = get_connection()
    c = conn.cursor()
    if party_type and party_id:
        c.execute("SELECT * FROM payments WHERE party_type=? AND party_id=? ORDER BY date DESC", (party_type, party_id))
    elif party_type:
        c.execute("SELECT * FROM payments WHERE party_type=? ORDER BY date DESC", (party_type,))
    else:
        c.execute("SELECT * FROM payments ORDER BY date DESC")
    rows = c.fetchall()
    conn.close()
    return rows


# --- DASHBOARD STATISTICS ---

def get_dashboard_stats():
    """Calculates summary statistics for the dashboard view."""
    conn = get_connection()
    c = conn.cursor()
    
    today = datetime.now().strftime("%Y-%m-%d")
    current_month = datetime.now().strftime("%Y-%m")
    
    # Today's Sales
    c.execute("SELECT SUM(total_amount) FROM sales WHERE date = ?", (today,))
    today_sales = c.fetchone()[0] or 0.0
    
    # Monthly Sales
    c.execute("SELECT SUM(total_amount) FROM sales WHERE date LIKE ?", (f"{current_month}%",))
    monthly_sales = c.fetchone()[0] or 0.0
    
    # Total Receivables (from customers)
    c.execute("SELECT SUM(outstanding_balance) FROM customers WHERE outstanding_balance > 0")
    receivables = c.fetchone()[0] or 0.0
    
    # Total Payables (to suppliers)
    c.execute("SELECT SUM(outstanding_balance) FROM suppliers WHERE outstanding_balance > 0")
    payables = c.fetchone()[0] or 0.0
    
    # Inventory Valuation
    c.execute("SELECT SUM(quantity * cost_price) FROM inventory")
    inventory_val = c.fetchone()[0] or 0.0
    
    # Recent Transactions (mix of sales and payments)
    recent = []
    
    # Recent 5 Sales
    c.execute("""
        SELECT s.date, 'Sale' as type, s.invoice_no as ref, cust.name as party, s.total_amount as amount, s.balance_due 
        FROM sales s
        LEFT JOIN customers cust ON s.customer_id = cust.id
        ORDER BY s.date DESC, s.invoice_no DESC LIMIT 5
    """)
    for r in c.fetchall():
        recent.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'party': r['party'] or "Unknown Customer",
            'amount': r['amount'],
            'status': "Pending" if r['balance_due'] > 0 else "Paid"
        })
        
    # Recent 5 Payments
    c.execute("""
        SELECT p.date, 'Payment' as type, 
               CASE WHEN p.party_type = 'customer' THEN 'Cust Pay: #' || p.id ELSE 'Sup Pay: #' || p.id END as ref, 
               CASE WHEN p.party_type = 'customer' THEN cust.name ELSE sup.name END as party, 
               p.amount, '' as balance_due
        FROM payments p
        LEFT JOIN customers cust ON p.party_type = 'customer' AND p.party_id = cust.id
        LEFT JOIN suppliers sup ON p.party_type = 'supplier' AND p.party_id = sup.id
        ORDER BY p.date DESC, p.id DESC LIMIT 5
    """)
    for r in c.fetchall():
        recent.append({
            'date': r['date'],
            'type': r['type'],
            'ref': r['ref'],
            'party': r['party'] or "Unknown Party",
            'amount': r['amount'],
            'status': "Payment"
        })
        
    recent.sort(key=lambda x: x['date'], reverse=True)
    recent = recent[:8] # top 8
    
    conn.close()
    
    return {
        'today_sales': today_sales,
        'monthly_sales': monthly_sales,
        'receivables': receivables,
        'payables': payables,
        'inventory_val': inventory_val,
        'recent_transactions': recent
    }

def record_supplier_purchase(supplier_id, product_code, quantity, cost_price, payment_made=0.0):
    conn = get_connection()
    c = conn.cursor()
    try:
        total_amount = quantity * cost_price
        balance_due = total_amount - payment_made
        payment_status = 'Paid' if balance_due <= 0.0 else ('Unpaid' if payment_made == 0.0 else 'Partial')
        date_str = datetime.now().strftime("%Y-%m-%d")
        
        # Log Purchase
        c.execute("""
            INSERT INTO purchases (date, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (date_str, supplier_id, product_code, quantity, cost_price, total_amount, payment_made, balance_due, payment_status))
        
        # Update Supplier Balance
        c.execute("""
            UPDATE suppliers SET outstanding_balance = outstanding_balance + ? WHERE id = ?
        """, (balance_due, supplier_id))
        
        # Update Inventory Stock
        c.execute("""
            UPDATE inventory SET quantity = quantity + ?, status = 'In Stock'
            WHERE product_code = ?
        """, (quantity, product_code))
        
        # Add payment record
        if payment_made > 0.0:
            c.execute("""
                INSERT INTO payments (date, party_type, party_id, amount, payment_method, notes)
                VALUES (?, 'supplier', ?, ?, 'Cash/Online', ?)
            """, (date_str, supplier_id, payment_made, f"Payment for purchase of product: {product_code}"))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
