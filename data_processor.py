"""
Business Data Processor - IMPROVED VERSION
With validation, error handling, and caching
"""
import pandas as pd
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
import functools

logger = logging.getLogger(__name__)


class BusinessDataProcessor:
    """
    Enhanced Business Data Processor
    - Data validation
    - Error handling
    - Caching for performance
    """
    
    def __init__(self, snr_file: Optional[str] = None, sales_file: Optional[str] = None):
        """
        Args:
            snr_file: Path to SNR inventory Excel
            sales_file: Path to Sales report Excel
        """
        from config import settings
        
        self.snr_file = Path(snr_file) if snr_file else Path(settings.SNR_FILE)
        self.sales_file = Path(sales_file) if sales_file else Path(settings.SALES_FILE)
        
        self.inventory_df = None
        self.sales_df = None
        
        # Cache for expensive operations
        self._cache = {}
        self._cache_timeout = timedelta(minutes=5)
        
        # Load and validate data
        self._load_data()
        
        logger.info("✓ BusinessDataProcessor initialized")
    
    def _load_data(self) -> bool:
        """Load and validate Excel files"""
        try:
            # Load SNR (Inventory)
            if self.snr_file.exists():
                logger.info(f"Loading SNR: {self.snr_file}")
                self.inventory_df = pd.read_excel(self.snr_file)
                
                # Validate inventory columns
                required_cols = ['item', 'cost', 'age']
                self._validate_dataframe(
                    self.inventory_df, 
                    required_cols, 
                    'SNR Inventory'
                )
                
                logger.info(f"✓ SNR: {len(self.inventory_df)} items")
            else:
                logger.warning(f"⚠️  SNR file not found: {self.snr_file}")
                self.inventory_df = pd.DataFrame()
            
            # Load Sales
            if self.sales_file.exists():
                logger.info(f"Loading Sales: {self.sales_file}")
                self.sales_df = pd.read_excel(self.sales_file)
                
                # Validate sales columns
                required_cols = ['item', 'qty', 'total']
                self._validate_dataframe(
                    self.sales_df, 
                    required_cols, 
                    'Sales Report'
                )
                
                # Convert date column
                if 'adddate' in self.sales_df.columns:
                    self.sales_df['adddate'] = pd.to_datetime(
                        self.sales_df['adddate'], 
                        errors='coerce'
                    )
                
                logger.info(f"✓ Sales: {len(self.sales_df)} transactions")
            else:
                logger.warning(f"⚠️  Sales file not found: {self.sales_file}")
                self.sales_df = pd.DataFrame()
            
            return True
        
        except Exception as e:
            logger.exception(f"❌ Data loading failed: {e}")
            # Initialize empty DataFrames on error
            self.inventory_df = pd.DataFrame()
            self.sales_df = pd.DataFrame()
            return False
    
    def _validate_dataframe(
        self, 
        df: pd.DataFrame, 
        required_columns: List[str], 
        name: str
    ):
        """
        Validate DataFrame structure
        Raises ValueError if validation fails
        """
        if df is None or df.empty:
            raise ValueError(f"{name} is empty!")
        
        missing_cols = set(required_columns) - set(df.columns)
        if missing_cols:
            available = ', '.join(df.columns.tolist())
            raise ValueError(
                f"{name} missing columns: {missing_cols}\n"
                f"Available: {available}"
            )
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get value from cache if valid"""
        if key not in self._cache:
            return None
        
        cached_time, value = self._cache[key]
        if datetime.now() - cached_time < self._cache_timeout:
            logger.debug(f"Cache hit: {key}")
            return value
        
        # Cache expired
        del self._cache[key]
        return None
    
    def _set_cache(self, key: str, value: Any):
        """Set cache value"""
        self._cache[key] = (datetime.now(), value)
    
    def get_total_revenue(self, days: Optional[int] = None) -> float:
        """Calculate total revenue (with caching)"""
        cache_key = f"revenue_{days}"
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        if self.sales_df is None or len(self.sales_df) == 0:
            return 0.0
        
        try:
            df = self._filter_by_days(self.sales_df, days)
            revenue = float(df['total'].sum()) if 'total' in df.columns else 0.0
            
            self._set_cache(cache_key, revenue)
            return revenue
        
        except Exception as e:
            logger.error(f"Revenue calculation error: {e}")
            return 0.0
    
    def get_total_profit(self, days: Optional[int] = None) -> float:
        """Calculate total profit (with caching)"""
        cache_key = f"profit_{days}"
        cached = self._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        if self.sales_df is None or len(self.sales_df) == 0:
            return 0.0
        
        try:
            df = self._filter_by_days(self.sales_df, days)
            
            if 'total' in df.columns and 'cost' in df.columns and 'qty' in df.columns:
                total_revenue = df['total'].sum()
                total_cost = (df['cost'] * df['qty']).sum()
                profit = float(total_revenue - total_cost)
                
                self._set_cache(cache_key, profit)
                return profit
            
            return 0.0
        
        except Exception as e:
            logger.error(f"Profit calculation error: {e}")
            return 0.0
    
    def get_profit_margin(self, days: Optional[int] = None) -> float:
        """Calculate profit margin %"""
        revenue = self.get_total_revenue(days)
        if revenue == 0:
            return 0.0
        
        profit = self.get_total_profit(days)
        return (profit / revenue) * 100
    
    def get_inventory_summary(self) -> Dict[str, Any]:
        """Get inventory statistics"""
        if self.inventory_df is None or len(self.inventory_df) == 0:
            return {
                'total_items': 0,
                'total_value': 0.0,
                'old_stock_items': 0,
                'old_stock_value': 0.0,
                'avg_age': 0.0
            }
        
        try:
            from config import settings
            
            total_items = len(self.inventory_df)
            total_value = float(self.inventory_df['cost'].sum()) if 'cost' in self.inventory_df.columns else 0.0
            
            # Old stock
            if 'age' in self.inventory_df.columns:
                old_stock_mask = self.inventory_df['age'] > settings.OLD_STOCK_DAYS
                old_stock_items = old_stock_mask.sum()
                old_stock_value = float(
                    self.inventory_df[old_stock_mask]['cost'].sum()
                ) if 'cost' in self.inventory_df.columns else 0.0
                avg_age = float(self.inventory_df['age'].mean())
            else:
                old_stock_items = 0
                old_stock_value = 0.0
                avg_age = 0.0
            
            return {
                'total_items': int(total_items),
                'total_value': total_value,
                'old_stock_items': int(old_stock_items),
                'old_stock_value': old_stock_value,
                'avg_age': avg_age
            }
        
        except Exception as e:
            logger.error(f"Inventory summary error: {e}")
            return {
                'total_items': 0,
                'total_value': 0.0,
                'old_stock_items': 0,
                'old_stock_value': 0.0,
                'avg_age': 0.0
            }
    
    def get_top_selling_items(self, top_n: int = 10) -> Dict[str, Dict[str, float]]:
        """Get top selling items"""
        if self.sales_df is None or len(self.sales_df) == 0:
            return {}
        
        try:
            grouped = self.sales_df.groupby('item').agg({
                'qty': 'sum',
                'total': 'sum'
            }).sort_values('qty', ascending=False).head(top_n)
            
            result = {}
            for item, row in grouped.iterrows():
                item_desc = self.sales_df[
                    self.sales_df['item'] == item
                ]['itmdesc'].iloc[0] if 'itmdesc' in self.sales_df.columns else str(item)
                
                result[item_desc] = {
                    'quantity': float(row['qty']),
                    'revenue': float(row['total'])
                }
            
            return result
        
        except Exception as e:
            logger.error(f"Top items error: {e}")
            return {}
    
    def get_old_inventory_items(self, age_threshold: int = 90) -> Dict[str, Dict[str, Any]]:
        """Get items older than threshold"""
        if self.inventory_df is None or len(self.inventory_df) == 0:
            return {}
        
        try:
            if 'age' not in self.inventory_df.columns:
                return {}
            
            old_items = self.inventory_df[self.inventory_df['age'] > age_threshold]
            
            if len(old_items) == 0:
                return {}
            
            grouped = old_items.groupby('item').agg({
                'cost': 'sum',
                'age': 'mean',
                'itmdesc': 'first'
            }).sort_values('cost', ascending=False)
            
            result = {}
            for item, row in grouped.iterrows():
                item_desc = row['itmdesc'] if pd.notna(row['itmdesc']) else str(item)
                result[item_desc] = {
                    'total_cost': float(row['cost']),
                    'avg_age': float(row['age']),
                    'count': len(old_items[old_items['item'] == item])
                }
            
            return result
        
        except Exception as e:
            logger.error(f"Old inventory error: {e}")
            return {}
    
    def get_low_stock_items(self) -> List[Dict[str, Any]]:
        """Get items with low stock"""
        if self.inventory_df is None or len(self.inventory_df) == 0:
            return []
        
        try:
            # Items older than 300 days (slow-moving proxy)
            if 'age' not in self.inventory_df.columns:
                return []
            
            very_old = self.inventory_df[self.inventory_df['age'] > 300]
            
            result = []
            for _, row in very_old.head(10).iterrows():
                result.append({
                    'item': row['item'],
                    'description': row.get('itmdesc', ''),
                    'age': int(row['age']),
                    'store': row.get('store', '')
                })
            
            return result
        
        except Exception as e:
            logger.error(f"Low stock error: {e}")
            return []
    
    def get_sales_trend(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get daily sales trend"""
        if self.sales_df is None or 'adddate' not in self.sales_df.columns:
            return []
        
        try:
            df = self._filter_by_days(self.sales_df, days)
            
            if len(df) == 0:
                return []
            
            df['date'] = df['adddate'].dt.date
            trend = df.groupby('date').agg({
                'total': 'sum',
                'qty': 'sum'
            }).reset_index().sort_values('date')
            
            result = []
            for _, row in trend.iterrows():
                result.append({
                    'date': row['date'],
                    'revenue': float(row['total']),
                    'quantity': float(row['qty'])
                })
            
            return result
        
        except Exception as e:
            logger.error(f"Sales trend error: {e}")
            return []
    
    def _filter_by_days(self, df: pd.DataFrame, days: Optional[int]) -> pd.DataFrame:
        """Filter by number of days"""
        if days is None or 'adddate' not in df.columns:
            return df
        
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            return df[df['adddate'] >= cutoff_date]
        except Exception as e:
            logger.error(f"Date filter error: {e}")
            return df
    
    def get_summary_text(self) -> str:
        """Get readable summary"""
        revenue = self.get_total_revenue()
        profit = self.get_total_profit()
        margin = self.get_profit_margin()
        inventory = self.get_inventory_summary()
        
        return f"""
📊 BUSINESS SUMMARY:
💰 Revenue: Rs. {revenue:,.0f}
📈 Profit: Rs. {profit:,.0f} ({margin:.1f}%)
📦 Inventory: {inventory['total_items']} items
⏰ Old Stock: {inventory['old_stock_items']} items (Rs. {inventory['old_stock_value']:,.0f})
"""
    
    def reload_data(self):
        """Reload data from Excel files"""
        logger.info("Reloading data...")
        self._cache.clear()  # Clear cache
        self._load_data()