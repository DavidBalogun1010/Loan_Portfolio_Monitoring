"""
SQL Server Connection Tester
=============================
Quick utility to test SQL Server connectivity before running imports.
Helps diagnose connection issues.

Author: Database Integration Team
Date: 2024
"""

import pyodbc
import sys
import logging
from datetime import datetime

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# CONNECTION TESTER
# ============================================================================

def test_odbc_driver():
    """Test if ODBC Driver 17 is installed."""
    logger.info("\n[1/4] Checking ODBC Driver 17 Installation...")
    try:
        drivers = pyodbc.drivers()
        
        if 'ODBC Driver 17 for SQL Server' in drivers:
            logger.info("✓ ODBC Driver 17 for SQL Server is installed")
            return True
        else:
            logger.error("✗ ODBC Driver 17 for SQL Server NOT found")
            logger.error(f"Available drivers: {drivers}")
            logger.error("\nTo install: https://go.microsoft.com/fwlink/?linkid=2224176")
            return False
    except Exception as e:
        logger.error(f"✗ Error checking ODBC drivers: {str(e)}")
        return False


def test_windows_authentication(server, database='master'):
    """Test Windows Authentication connection."""
    logger.info(f"\n[2/4] Testing Windows Authentication...")
    logger.info(f"      Server: {server}")
    logger.info(f"      Database: {database}")
    
    try:
        connection_string = (
            f'Driver={{ODBC Driver 17 for SQL Server}};'
            f'Server={server};'
            f'Database={database};'
            f'Trusted_Connection=yes;'
        )
        
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Test query
        cursor.execute("SELECT @@VERSION as version")
        version = cursor.fetchone()[0]
        
        logger.info("✓ Windows Authentication successful!")
        logger.info(f"  SQL Server Version: {version.split(',')[0]}")
        
        # Get server info
        cursor.execute("SELECT @@SERVERNAME as server_name")
        server_name = cursor.fetchone()[0]
        logger.info(f"  Server Name: {server_name}")
        
        # List databases
        cursor.execute("""
            SELECT name FROM sys.databases 
            WHERE database_id > 4 
            ORDER BY name
        """)
        databases = [row[0] for row in cursor.fetchall()]
        logger.info(f"  Available Databases ({len(databases)}): {', '.join(databases[:5])}")
        if len(databases) > 5:
            logger.info(f"                    ... and {len(databases)-5} more")
        
        conn.close()
        return True
    
    except pyodbc.Error as e:
        logger.error(f"✗ Windows Authentication failed")
        logger.error(f"  Error: {str(e)}")
        logger.error(f"\nTroubleshooting:")
        logger.error(f"  1. Verify SQL Server is running")
        logger.error(f"  2. Check server name (try 'localhost' or '(local)')")
        logger.error(f"  3. For named instance, use: SERVERNAME\\INSTANCENAME")
        logger.error(f"  4. Ensure firewall allows port 1433")
        return False
    except Exception as e:
        logger.error(f"✗ Unexpected error: {str(e)}")
        return False


def test_sql_authentication(server, username, password, database='master'):
    """Test SQL Server Authentication connection."""
    logger.info(f"\n[3/4] Testing SQL Server Authentication...")
    logger.info(f"      Server: {server}")
    logger.info(f"      Username: {username}")
    logger.info(f"      Database: {database}")
    
    try:
        connection_string = (
            f'Driver={{ODBC Driver 17 for SQL Server}};'
            f'Server={server};'
            f'Database={database};'
            f'UID={username};'
            f'PWD={password};'
        )
        
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Test query
        cursor.execute("SELECT @@VERSION as version")
        version = cursor.fetchone()[0]
        
        logger.info("✓ SQL Server Authentication successful!")
        logger.info(f"  SQL Server Version: {version.split(',')[0]}")
        
        conn.close()
        return True
    
    except pyodbc.Error as e:
        logger.error(f"✗ SQL Server Authentication failed")
        logger.error(f"  Error: {str(e)}")
        logger.error(f"\nTroubleshooting:")
        logger.error(f"  1. Verify username and password")
        logger.error(f"  2. Ensure login exists on SQL Server")
        logger.error(f"  3. Verify database access permissions")
        return False
    except Exception as e:
        logger.error(f"✗ Unexpected error: {str(e)}")
        return False


def test_database_creation(server, database, auth_type='windows', username=None, password=None):
    """Test ability to create a database."""
    logger.info(f"\n[4/4] Testing Database Operations...")
    logger.info(f"      Test Database: {database}")
    
    try:
        if auth_type == 'windows':
            connection_string = (
                f'Driver={{ODBC Driver 17 for SQL Server}};'
                f'Server={server};'
                f'Database=master;'
                f'Trusted_Connection=yes;'
            )
        else:
            connection_string = (
                f'Driver={{ODBC Driver 17 for SQL Server}};'
                f'Server={server};'
                f'Database=master;'
                f'UID={username};'
                f'PWD={password};'
            )
        
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute(f"""
            SELECT COUNT(*) as db_count 
            FROM sys.databases 
            WHERE name = '{database}'
        """)
        db_exists = cursor.fetchone()[0] > 0
        
        if db_exists:
            logger.info(f"✓ Database '{database}' exists and is accessible")
        else:
            logger.warning(f"⚠ Database '{database}' does not exist")
            logger.info(f"  It will be created during import (if CREATE permission available)")
        
        # Check create permission by querying
        cursor.execute("SELECT HAS_DBACCESS('master') as has_access")
        has_access = cursor.fetchone()[0]
        
        if has_access:
            logger.info("✓ You have database access permissions")
        else:
            logger.warning("⚠ Limited database access permissions")
        
        conn.close()
        return True
    
    except Exception as e:
        logger.error(f"✗ Database check failed: {str(e)}")
        return False


def print_summary(results):
    """Print test summary."""
    logger.info("\n" + "="*70)
    logger.info("CONNECTION TEST SUMMARY")
    logger.info("="*70)
    
    if all(results.values()):
        logger.info("✓ ALL TESTS PASSED - Ready to run sql_import.py")
        return True
    else:
        logger.error("✗ SOME TESTS FAILED - Please review errors above")
        return False


def interactive_mode():
    """Interactive testing mode."""
    logger.info("\n" + "="*70)
    logger.info("SQL SERVER CONNECTION TESTER - INTERACTIVE MODE")
    logger.info("="*70)
    
    # Get connection details
    print("\nPlease provide connection details:")
    
    server = input("SQL Server name (e.g., 'localhost', 'DESKTOP-ABC\\SQLEXPRESS'): ").strip()
    if not server:
        server = 'localhost'
        logger.info(f"Using default: {server}")
    
    auth_type = input("Authentication type (windows/sql) [default: windows]: ").strip().lower()
    if auth_type not in ['windows', 'sql']:
        auth_type = 'windows'
        logger.info(f"Using default: {auth_type}")
    
    username = None
    password = None
    if auth_type == 'sql':
        username = input("SQL Server username: ").strip()
        password = input("SQL Server password: ").strip()
    
    database = input("Database name [default: LoanPortfolioRiskMonitoring]: ").strip()
    if not database:
        database = 'LoanPortfolioRiskMonitoring'
        logger.info(f"Using default: {database}")
    
    # Run tests
    results = {}
    
    results['odbc_driver'] = test_odbc_driver()
    
    if results['odbc_driver']:
        if auth_type == 'windows':
            results['windows_auth'] = test_windows_authentication(server, database)
        else:
            results['sql_auth'] = test_sql_authentication(server, username, password, database)
        
        results['database_ops'] = test_database_creation(server, database, auth_type, username, password)
    
    # Print summary
    success = print_summary(results)
    
    # Save config if successful
    if success:
        config = {
            'SQL_SERVER': server,
            'SQL_DATABASE': database,
            'AUTH_TYPE': auth_type,
            'SQL_USERNAME': username if username else 'N/A',
            'SQL_PASSWORD': '***' if password else 'N/A'
        }
        
        logger.info("\n" + "="*70)
        logger.info("RECOMMENDED CONFIGURATION FOR sql_import.py:")
        logger.info("="*70)
        for key, value in config.items():
            if key != 'SQL_PASSWORD':
                logger.info(f"{key} = '{value}'")
        
        save = input("\nSave these settings? (y/n): ").strip().lower()
        if save == 'y':
            logger.info("\nUpdate the following in sql_import.py:")
            for key, value in config.items():
                if key != 'SQL_PASSWORD':
                    logger.info(f"  {key} = r'{value}'")
                else:
                    logger.info(f"  {key} = '{value}'")
    
    return success


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main function."""
    logger.info("\n" + "="*70)
    logger.info("SQL SERVER CONNECTION TESTER")
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70)
    
    print("\nSelect mode:")
    print("1. Interactive (guided setup)")
    print("2. Quick test with default values")
    print("3. Custom test with specific values")
    
    mode = input("\nChoice (1-3) [default: 1]: ").strip()
    
    if mode == '2':
        # Quick test with defaults
        results = {}
        results['odbc_driver'] = test_odbc_driver()
        if results['odbc_driver']:
            results['windows_auth'] = test_windows_authentication('localhost')
            results['database_ops'] = test_database_creation('localhost', 'LoanPortfolioRiskMonitoring')
        print_summary(results)
    
    elif mode == '3':
        # Custom test
        logger.info("\nCustom Test Mode:")
        server = input("SQL Server name: ").strip()
        auth = input("Auth type (windows/sql): ").strip()
        
        results = {}
        results['odbc_driver'] = test_odbc_driver()
        
        if results['odbc_driver']:
            if auth == 'sql':
                user = input("Username: ").strip()
                pwd = input("Password: ").strip()
                results['sql_auth'] = test_sql_authentication(server, user, pwd)
            else:
                results['windows_auth'] = test_windows_authentication(server)
        
        print_summary(results)
    
    else:
        # Interactive mode (default)
        interactive_mode()
    
    logger.info("\n" + "="*70)
    logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n\n✗ Test cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n✗ Unexpected error: {str(e)}", exc_info=True)
        sys.exit(1)
