"""
SQL Server Import Script for Loan Portfolio Risk Monitoring
===========================================================
This script imports the cleaned loan data into Microsoft SQL Server.
Supports both Windows Authentication and SQL Server Authentication.

Author: Database Import Pipeline
Date: 2024
"""

import pandas as pd
import pyodbc
import logging
import sys
from datetime import datetime
from pathlib import Path

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sql_import.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION - MODIFY THESE SETTINGS
# ============================================================================
# SQL Server Connection Settings
SQL_SERVER = 'localhost\SQLEXPRESS01'  # e.g., 'DESKTOP-ABC123\SQLEXPRESS' or 'localhost'
SQL_DATABASE = 'LoanPortfolioRiskMonitoring'
SQL_TABLE = 'LoanData'
SQL_BATCH_SIZE = 1000  # Number of rows per batch insert

# Authentication Type: 'windows' or 'sql'
AUTH_TYPE = 'windows'  # Change to 'sql' if using SQL Server authentication

# For SQL Server Authentication (if AUTH_TYPE = 'sql'):
SQL_USERNAME = 'OLATECH\DELL'  # Your SQL Server username
SQL_PASSWORD = ''    # Your SQL Server password

# Input CSV File
INPUT_CSV = r"C:\Loan Portfolio Risk Monitoring\Dataset\Processed_Loan_data.csv"

# ============================================================================
# DATA TYPE MAPPING
# ============================================================================
# Maps pandas dtypes to SQL Server types
DTYPE_MAPPING = {
    'int64': 'BIGINT',
    'int32': 'INT',
    'float64': 'FLOAT',
    'float32': 'FLOAT',
    'object': 'NVARCHAR(MAX)',
    'datetime64[ns]': 'DATETIME2',
    'bool': 'BIT'
}

# ============================================================================
# CONNECTION MANAGEMENT
# ============================================================================

class SQLServerConnection:
    """Manages SQL Server connection with error handling."""
    
    def __init__(self, server, database, auth_type='windows', username=None, password=None):
        """
        Initialize SQL Server connection.
        
        Args:
            server: SQL Server instance name
            database: Database name
            auth_type: 'windows' or 'sql'
            username: SQL username (if auth_type='sql')
            password: SQL password (if auth_type='sql')
        """
        self.server = server
        self.database = database
        self.auth_type = auth_type
        self.username = username
        self.password = password
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """Establish connection to SQL Server."""
        try:
            if self.auth_type == 'windows':
                connection_string = (
                    f'Driver={{ODBC Driver 17 for SQL Server}};'
                    f'Server={self.server};'
                    f'Database={self.database};'
                    f'Trusted_Connection=yes;'
                )
            elif self.auth_type == 'sql':
                connection_string = (
                    f'Driver={{ODBC Driver 17 for SQL Server}};'
                    f'Server={self.server};'
                    f'Database={self.database};'
                    f'UID={self.username};'
                    f'PWD={self.password};'
                )
            else:
                raise ValueError(f"Unknown auth_type: {self.auth_type}")
            
            self.connection = pyodbc.connect(connection_string)
            self.cursor = self.connection.cursor()
            logger.info(f"✓ Connected to SQL Server: {self.server}")
            return True
        
        except pyodbc.Error as e:
            logger.error(f"✗ Failed to connect to SQL Server: {str(e)}")
            return False
    
    def close(self):
        """Close connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        logger.info("Connection closed")
    
    def execute(self, query):
        """Execute SQL query."""
        try:
            self.cursor.execute(query)
            self.connection.commit()
            return True
        except pyodbc.Error as e:
            logger.error(f"Query execution error: {str(e)}")
            self.connection.rollback()
            return False
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# ============================================================================
# TABLE OPERATIONS
# ============================================================================

def table_exists(cursor, table_name):
    """Check if table exists in database."""
    query = f"""
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_NAME = '{table_name}'
    """
    cursor.execute(query)
    return cursor.fetchone()[0] > 0


def drop_table(cursor, table_name):
    """Drop existing table."""
    try:
        cursor.execute(f"DROP TABLE [{table_name}]")
        cursor.connection.commit()
        logger.info(f"✓ Dropped existing table: {table_name}")
        return True
    except pyodbc.Error as e:
        logger.error(f"Failed to drop table: {str(e)}")
        return False


def create_table(cursor, table_name, df):
    """
    Create table schema based on DataFrame dtypes.
    
    Args:
        cursor: Database cursor
        table_name: Name of table to create
        df: Pandas DataFrame
    """
    try:
        # Build CREATE TABLE statement
        columns = []
        for col_name, dtype in zip(df.columns, df.dtypes):
            sql_dtype = DTYPE_MAPPING.get(str(dtype), 'NVARCHAR(MAX)')
            
            # Handle special columns
            if col_name == 'id' or col_name.lower().endswith('_ids'):
                columns.append(f"[{col_name}] BIGINT PRIMARY KEY")
            elif col_name == 'loan_status':
                columns.append(f"[{col_name}] VARCHAR(50)")
            elif col_name in ['int_rate', 'revol_util', 'dti', 'credit_score', 'Credit_history_length']:
                columns.append(f"[{col_name}] FLOAT")
            elif dtype == 'object':
                # Check max length in data
                max_len = df[col_name].astype(str).str.len().max()
                max_len = min(max_len + 10, 500)  # Add buffer, max 500
                columns.append(f"[{col_name}] VARCHAR({max_len})")
            else:
                columns.append(f"[{col_name}] {sql_dtype}")
        
        columns_str = ',\n'.join(columns)
        create_sql = f"CREATE TABLE [LoanData] (\n{columns_str}\n)"
        
        cursor.execute(create_sql)
        cursor.connection.commit()
        logger.info(f"✓ Created table: {table_name}")
        return True
    
    except pyodbc.Error as e:
        logger.error(f"Failed to create table: {str(e)}")
        return False


def insert_data_batch(cursor, table_name, df, batch_size=1000):
    """
    Insert data into table in batches for better performance.
    
    Args:
        cursor: Database cursor
        table_name: Target table name
        df: DataFrame with data to insert
        batch_size: Number of rows per batch
    """
    total_rows = len(df)
    inserted_rows = 0
    
    try:
        for i in range(0, total_rows, batch_size):
            batch = df.iloc[i:i + batch_size]
            
            # Build INSERT statement
            cols = ', '.join([f'[{col}]' for col in batch.columns])
            
            for _, row in batch.iterrows():
                # Prepare values with proper escaping
                values = []
                for val in row:
                    if pd.isna(val):
                        values.append('NULL')
                    elif isinstance(val, str):
                        # Escape single quotes
                        escaped_val = val.replace("'", "''")
                        values.append(f"'{escaped_val}'")
                    elif isinstance(val, bool):
                        values.append('1' if val else '0')
                    elif isinstance(val, (int, float)):
                        values.append(str(val))
                    else:
                        values.append(f"'{str(val)}'")
                
                values_str = ', '.join(values)
                insert_sql = f"INSERT INTO [{table_name}] ({cols}) VALUES ({values_str})"
                
                cursor.execute(insert_sql)
            
            # Commit batch
            cursor.connection.commit()
            inserted_rows += len(batch)
            
            percent = (inserted_rows / total_rows) * 100
            logger.info(f"Inserted {inserted_rows}/{total_rows} rows ({percent:.1f}%)")
        
        logger.info(f"✓ Successfully inserted {inserted_rows} rows")
        return inserted_rows
    
    except pyodbc.Error as e:
        logger.error(f"Batch insert error: {str(e)}")
        cursor.connection.rollback()
        return inserted_rows


def create_indexes(cursor, table_name):
    """Create useful indexes on common query columns."""
    try:
        indexes = [
            f"CREATE INDEX idx_loan_status ON [{table_name}] ([loan_status])",
            f"CREATE INDEX idx_grade ON [{table_name}] ([grade])",
            f"CREATE INDEX idx_purpose ON [{table_name}] ([purpose])",
            f"CREATE INDEX idx_addr_state ON [{table_name}] ([addr_state])",
        ]
        
        for idx_sql in indexes:
            try:
                cursor.execute(idx_sql)
                cursor.connection.commit()
                logger.info(f"✓ {idx_sql.split('idx_')[1].split(' ')[0]} index created")
            except pyodbc.Error:
                logger.warning(f"Index may already exist: {idx_sql}")
        
        return True
    
    except Exception as e:
        logger.error(f"Failed to create indexes: {str(e)}")
        return False


def get_table_stats(cursor, table_name):
    """Get row count and column count from imported table."""
    try:
        cursor.execute(f"SELECT COUNT(*) FROM [{table_name}]")
        row_count = cursor.fetchone()[0]
        
        cursor.execute(f"""
            SELECT COUNT(*)
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = '{table_name}'
        """)
        col_count = cursor.fetchone()[0]
        
        return row_count, col_count
    
    except pyodbc.Error as e:
        logger.error(f"Failed to get table stats: {str(e)}")
        return None, None


# ============================================================================
# MAIN IMPORT FUNCTION
# ============================================================================

def main():
    """Execute the SQL import pipeline."""
    logger.info("\n" + "="*70)
    logger.info("SQL SERVER IMPORT - LOAN PORTFOLIO RISK MONITORING")
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70 + "\n")
    
    # Check if input file exists
    if not Path(INPUT_CSV).exists():
        logger.error(f"✗ Input file not found: {INPUT_CSV}")
        return False
    
    logger.info(f"Input CSV: {INPUT_CSV}")
    logger.info(f"Target Server: {SQL_SERVER}")
    logger.info(f"Target Database: {SQL_DATABASE}")
    logger.info(f"Target Table: {SQL_TABLE}")
    logger.info(f"Authentication: {AUTH_TYPE}")
    
    try:
        # Load CSV data
        logger.info("\n[1/5] Loading CSV data...")
        df = pd.read_csv(INPUT_CSV)
        logger.info(f"✓ Loaded {len(df)} rows, {len(df.columns)} columns")
        
        # Connect to SQL Server
        logger.info("\n[2/5] Connecting to SQL Server...")
        with SQLServerConnection(SQL_SERVER, SQL_DATABASE, AUTH_TYPE, SQL_USERNAME, SQL_PASSWORD) as conn:
            if not conn.connection:
                logger.error("✗ Failed to establish SQL Server connection")
                return False
            
            # Check if table exists
            logger.info("\n[3/5] Creating table...")
            if table_exists(conn.cursor, SQL_TABLE):
                logger.warning(f"Table {SQL_TABLE} already exists. Dropping it...")
                if not drop_table(conn.cursor, SQL_TABLE):
                    logger.error("Failed to drop existing table")
                    return False
            
            if not create_table(conn.cursor, SQL_TABLE, df):
                logger.error("Failed to create table")
                return False
            
            # Import data
            logger.info("\n[4/5] Inserting data...")
            inserted = insert_data_batch(conn.cursor, SQL_TABLE, df, SQL_BATCH_SIZE)
            if inserted == 0:
                logger.error("Failed to insert data")
                return False
            
            # Create indexes
            logger.info("\n[5/5] Creating indexes...")
            create_indexes(conn.cursor, SQL_TABLE)
            
            # Verify import
            logger.info("\nVerifying import...")
            row_count, col_count = get_table_stats(conn.cursor, SQL_TABLE)
            
            if row_count and col_count:
                logger.info(f"✓ Table contains {row_count} rows and {col_count} columns")
                
                if row_count == len(df):
                    logger.info("✓ Row count matches source data!")
                else:
                    logger.warning(f"⚠ Row count mismatch: Expected {len(df)}, got {row_count}")
        
        logger.info("\n" + "="*70)
        logger.info("✓ SQL IMPORT COMPLETED SUCCESSFULLY")
        logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*70)
        return True
    
    except Exception as e:
        logger.error(f"\n✗ ERROR during import: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
