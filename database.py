"""
Business Database Manager
SQLite database for storing sales, expenses, and inventory
Matches document architecture (Page 42)
"""
import sqlite3
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class BusinessDatabase:
    """
    SQLite database manager for business transactions
    Tables: sales, expenses, inventory, daily_summaries
    """
    
    def __init__(self, db_path: str = "data/business.db"):
        """
        Initialize database connection
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Create connection
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Enable column access by name
        
        # Create tables
        self._create_tables()
        
        logger.info(f"BusinessDatabase initialized: {self.db_path}")
    
    def _create_tables(self):
        """Create all required database tables"""
        
        cursor = self.conn.cursor()
        
        # Sales table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                item TEXT,
                quantity INTEGER DEFAULT 1,
                customer TEXT,
                date TEXT NOT NULL,
                payment_method TEXT DEFAULT 'cash',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Expenses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                vendor TEXT,
                date TEXT NOT NULL,
                payment_method TEXT DEFAULT 'cash',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Inventory table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_cost REAL,
                total_cost REAL,
                action TEXT DEFAULT 'purchase',
                date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Daily summaries table (for quick analytics)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                total_sales REAL DEFAULT 0,
                total_expenses REAL DEFAULT 0,
                net_profit REAL DEFAULT 0,
                transaction_count INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.commit()
        logger.info("✅ Database tables created/verified")
    
    def add_sale(self, sale_data: Dict[str, Any]) -> int:
        """
        Add a sale transaction
        
        Args:
            sale_data: {amount, item, quantity, customer, date, payment_method}
            
        Returns:
            sale_id: ID of inserted record
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO sales (amount, item, quantity, customer, date, payment_method, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            sale_data.get("amount", 0),
            sale_data.get("item", ""),
            sale_data.get("quantity", 1),
            sale_data.get("customer", ""),
            sale_data.get("date", datetime.now().strftime("%Y-%m-%d")),
            sale_data.get("payment_method", "cash"),
            json.dumps(sale_data.get("metadata", {}))
        ))
        
        self.conn.commit()
        sale_id = cursor.lastrowid
        
        # Update daily summary
        self._update_daily_summary(sale_data["date"])
        
        logger.info(f"✅ Sale added: ID={sale_id}, Amount={sale_data['amount']}")
        return sale_id
    
    def add_expense(self, expense_data: Dict[str, Any]) -> int:
        """
        Add an expense transaction
        
        Args:
            expense_data: {amount, category, description, vendor, date, payment_method}
            
        Returns:
            expense_id: ID of inserted record
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO expenses (amount, category, description, vendor, date, payment_method, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            expense_data.get("amount", 0),
            expense_data.get("category", "other"),
            expense_data.get("description", ""),
            expense_data.get("vendor", ""),
            expense_data.get("date", datetime.now().strftime("%Y-%m-%d")),
            expense_data.get("payment_method", "cash"),
            json.dumps(expense_data.get("metadata", {}))
        ))
        
        self.conn.commit()
        expense_id = cursor.lastrowid
        
        # Update daily summary
        self._update_daily_summary(expense_data["date"])
        
        logger.info(f"✅ Expense added: ID={expense_id}, Amount={expense_data['amount']}")
        return expense_id
    
    def add_inventory(self, inventory_data: Dict[str, Any]) -> int:
        """
        Add inventory transaction
        
        Args:
            inventory_data: {item, quantity, unit_cost, total_cost, action, date}
            
        Returns:
            inventory_id: ID of inserted record
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT INTO inventory (item, quantity, unit_cost, total_cost, action, date, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            inventory_data.get("item", ""),
            inventory_data.get("quantity", 0),
            inventory_data.get("unit_cost", 0),
            inventory_data.get("total_cost", 0),
            inventory_data.get("action", "purchase"),
            inventory_data.get("date", datetime.now().strftime("%Y-%m-%d")),
            json.dumps(inventory_data.get("metadata", {}))
        ))
        
        self.conn.commit()
        inventory_id = cursor.lastrowid
        
        logger.info(f"✅ Inventory added: ID={inventory_id}, Item={inventory_data['item']}")
        return inventory_id
    
    def _update_daily_summary(self, date: str):
        """Update daily summary statistics"""
        
        cursor = self.conn.cursor()
        
        # Calculate totals for the date
        cursor.execute("SELECT SUM(amount) FROM sales WHERE date = ?", (date,))
        total_sales = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT SUM(amount) FROM expenses WHERE date = ?", (date,))
        total_expenses = cursor.fetchone()[0] or 0
        
        cursor.execute("""
            SELECT COUNT(*) FROM (
                SELECT id FROM sales WHERE date = ?
                UNION ALL
                SELECT id FROM expenses WHERE date = ?
            )
        """, (date, date))
        transaction_count = cursor.fetchone()[0] or 0
        
        net_profit = total_sales - total_expenses
        
        # Insert or update summary
        cursor.execute("""
            INSERT INTO daily_summaries (date, total_sales, total_expenses, net_profit, transaction_count)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                total_sales = excluded.total_sales,
                total_expenses = excluded.total_expenses,
                net_profit = excluded.net_profit,
                transaction_count = excluded.transaction_count,
                updated_at = CURRENT_TIMESTAMP
        """, (date, total_sales, total_expenses, net_profit, transaction_count))
        
        self.conn.commit()
    
    def get_daily_summary(self, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Get summary for a specific date
        
        Args:
            date: YYYY-MM-DD format (default: today)
            
        Returns:
            {total_sales, total_expenses, net_profit, transaction_count}
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_summaries WHERE date = ?
        """, (date,))
        
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        else:
            return {
                "date": date,
                "total_sales": 0,
                "total_expenses": 0,
                "net_profit": 0,
                "transaction_count": 0
            }
    
    def get_sales(self, days: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get sales records
        
        Args:
            days: Number of days to look back (None = all)
            limit: Maximum records to return
            
        Returns:
            List of sale records
        """
        cursor = self.conn.cursor()
        
        if days:
            cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            cursor.execute("""
                SELECT * FROM sales 
                WHERE date >= ? 
                ORDER BY date DESC, created_at DESC 
                LIMIT ?
            """, (cutoff_date, limit))
        else:
            cursor.execute("""
                SELECT * FROM sales 
                ORDER BY date DESC, created_at DESC 
                LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_expenses(self, days: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get expense records"""
        cursor = self.conn.cursor()
        
        if days:
            cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            cursor.execute("""
                SELECT * FROM expenses 
                WHERE date >= ? 
                ORDER BY date DESC, created_at DESC 
                LIMIT ?
            """, (cutoff_date, limit))
        else:
            cursor.execute("""
                SELECT * FROM expenses 
                ORDER BY date DESC, created_at DESC 
                LIMIT ?
            """, (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_period_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Get summary for a period
        
        Args:
            days: Number of days (default: 30)
            
        Returns:
            {total_sales, total_expenses, net_profit, avg_daily_sales, ...}
        """
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        cursor = self.conn.cursor()
        
        # Total sales
        cursor.execute("""
            SELECT 
                SUM(amount) as total,
                COUNT(*) as count,
                AVG(amount) as avg
            FROM sales 
            WHERE date >= ?
        """, (cutoff_date,))
        sales_stats = dict(cursor.fetchone())
        
        # Total expenses
        cursor.execute("""
            SELECT 
                SUM(amount) as total,
                COUNT(*) as count,
                AVG(amount) as avg
            FROM expenses 
            WHERE date >= ?
        """, (cutoff_date,))
        expense_stats = dict(cursor.fetchone())
        
        total_sales = sales_stats['total'] or 0
        total_expenses = expense_stats['total'] or 0
        
        return {
            "period_days": days,
            "total_sales": total_sales,
            "total_expenses": total_expenses,
            "net_profit": total_sales - total_expenses,
            "profit_margin": (total_sales - total_expenses) / total_sales * 100 if total_sales > 0 else 0,
            "sales_count": sales_stats['count'] or 0,
            "expense_count": expense_stats['count'] or 0,
            "avg_daily_sales": total_sales / days if days > 0 else 0,
            "avg_transaction": sales_stats['avg'] or 0
        }
    
    def get_expense_by_category(self, days: int = 30) -> Dict[str, float]:
        """Get expenses grouped by category"""
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT category, SUM(amount) as total
            FROM expenses
            WHERE date >= ?
            GROUP BY category
            ORDER BY total DESC
        """, (cutoff_date,))
        
        return {row['category']: row['total'] for row in cursor.fetchall()}
    
    def get_top_selling_items(self, days: int = 30, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top selling items by revenue"""
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT 
                item,
                SUM(quantity) as total_quantity,
                SUM(amount) as total_revenue,
                COUNT(*) as transaction_count
            FROM sales
            WHERE date >= ? AND item != ''
            GROUP BY item
            ORDER BY total_revenue DESC
            LIMIT ?
        """, (cutoff_date, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


# Example usage
if __name__ == "__main__":
    print("\n" + "="*60)
    print("TESTING BUSINESS DATABASE")
    print("="*60 + "\n")
    
    # Initialize database
    db = BusinessDatabase("data/test_business.db")
    
    # Test data
    print("1. Adding sample transactions...")
    
    # Add sales
    db.add_sale({
        "amount": 5000,
        "item": "Soap",
        "quantity": 10,
        "customer": "Ali",
        "date": "2024-02-01"
    })
    
    db.add_sale({
        "amount": 3500,
        "item": "Shampoo",
        "quantity": 5,
        "date": "2024-02-01"
    })
    
    # Add expenses
    db.add_expense({
        "amount": 2000,
        "category": "utilities",
        "description": "Electricity bill",
        "date": "2024-02-01"
    })
    
    db.add_expense({
        "amount": 25000,
        "category": "rent",
        "description": "Monthly rent",
        "date": "2024-02-01"
    })
    
    print("✅ Transactions added\n")
    
    # Get daily summary
    print("2. Daily Summary:")
    summary = db.get_daily_summary("2024-02-01")
    print(f"   Sales: Rs. {summary['total_sales']:,.0f}")
    print(f"   Expenses: Rs. {summary['total_expenses']:,.0f}")
    print(f"   Profit: Rs. {summary['net_profit']:,.0f}")
    print(f"   Transactions: {summary['transaction_count']}\n")
    
    # Get period summary
    print("3. 30-Day Summary:")
    period = db.get_period_summary(30)
    print(f"   Total Sales: Rs. {period['total_sales']:,.0f}")
    print(f"   Total Expenses: Rs. {period['total_expenses']:,.0f}")
    print(f"   Net Profit: Rs. {period['net_profit']:,.0f}")
    print(f"   Margin: {period['profit_margin']:.1f}%\n")
    
    # Get expense breakdown
    print("4. Expense by Category:")
    categories = db.get_expense_by_category(30)
    for cat, amount in categories.items():
        print(f"   {cat}: Rs. {amount:,.0f}")
    
    print("\n" + "="*60 + "\n")
    
    db.close()
