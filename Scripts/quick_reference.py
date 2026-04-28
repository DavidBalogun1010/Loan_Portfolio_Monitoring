"""
QUICK REFERENCE CHECKLIST
==========================
Loan Portfolio Risk Monitoring - SQL Import Workflow
"""

# ============================================================================
# PRE-EXECUTION CHECKLIST
# ============================================================================

PRE_EXECUTION = {
    'Prerequisites': [
        '[ ] Python 3.8+ installed',
        '[ ] Required packages installed: pandas, numpy, scikit-learn, pyodbc',
        '[ ] Microsoft SQL Server 2016+ installed and running',
        '[ ] ODBC Driver 17 for SQL Server installed',
        '[ ] SQL Server is accessible from this machine',
        '[ ] Target database created (or permission to create)',
    ],
    
    'File & Configuration': [
        '[ ] Raw loan data in: C:\\Loan Portfolio Risk Monitoring\\Dataset\\loan.csv',
        '[ ] All Python scripts in: C:\\Loan Portfolio Risk Monitoring\\Scripts\\',
        '[ ] Reviewed data_preparation.py configuration',
        '[ ] Reviewed sql_import.py configuration',
        '[ ] Updated SQL_SERVER name in sql_import.py',
        '[ ] Updated SQL_DATABASE name in sql_import.py',
        '[ ] Confirmed authentication method (windows/sql)',
    ],
    
    'System': [
        '[ ] At least 5GB free disk space',
        '[ ] SQL Server has at least 5GB free space',
        '[ ] No other intensive processes running',
        '[ ] Windows Firewall allows SQL Server port 1433',
        '[ ] Network connection to SQL Server is stable',
    ]
}


# ============================================================================
# STEP-BY-STEP EXECUTION GUIDE
# ============================================================================

EXECUTION_STEPS = """
╔════════════════════════════════════════════════════════════════════════════╗
║           LOAN PORTFOLIO RISK MONITORING - EXECUTION GUIDE                 ║
╚════════════════════════════════════════════════════════════════════════════╝

PHASE 1: TEST SQL SERVER CONNECTION
────────────────────────────────────
[ ] Step 1.1: Open PowerShell as Administrator
    $ cd "C:\\Loan Portfolio Risk Monitoring\\Scripts"

[ ] Step 1.2: Run connection tester (RECOMMENDED)
    $ python test_sql_connection.py
    - Follow interactive prompts
    - Verify all tests pass
    - Note the recommended configuration

[ ] Step 1.3: If tests fail, troubleshoot:
    - Check SQL Server is running
    - Verify server name
    - Check ODBC driver installation
    - Refer to SQL_IMPORT_GUIDE.md troubleshooting section


PHASE 2: PREPARE & CLEAN DATA
──────────────────────────────
[ ] Step 2.1: Run data preparation script
    $ python data_preparation.py
    
    Expected output:
    ✓ Data loaded: XXXXX rows, XXX columns
    ✓ Removed high null columns
    ✓ Filtered loan_status
    ✓ Imputed missing values
    ✓ Created engineered features
    ✓ DATA PREPARATION COMPLETED SUCCESSFULLY

[ ] Step 2.2: Check output files
    - Clean_Loan_data.csv created ✓
    - data_preparation.log created ✓

[ ] Step 2.3: Review the log (optional)
    $ Get-Content data_preparation.log
    
    Look for:
    ✓ All steps completed
    ✓ No unexpected errors


PHASE 3: VALIDATE DATA (OPTIONAL BUT RECOMMENDED)
──────────────────────────────────────────────────
[ ] Step 3.1: Run validation script
    $ python data_validation.py
    
    Expected output:
    ✓ STARTING DATA VALIDATION
    ✓ [1] Checking dataset dimensions...
    ✓ [2] Checking null values...
    ✓ [3] Checking for duplicates...
    ✓ [4] Checking data types...
    ✓ [5] Checking numeric columns...
    ✓ [6] Checking categorical columns...
    ✓ [7] Checking date columns...
    ✓ [8] Checking business logic...
    ✓ VALIDATION COMPLETED SUCCESSFULLY

[ ] Step 3.2: Review validation report
    $ Start-Process "C:\\Loan Portfolio Risk Monitoring\\Dataset\\validation_report.html"
    
    Check for:
    ✓ No null values (or documented)
    ✓ No unexpected data types
    ✓ Row count matches expectations
    ✓ Business logic constraints satisfied

[ ] Step 3.3: Review validation statistics (optional)
    - validation_stats.csv contains column-level statistics
    - validation.log contains detailed checks


PHASE 4: IMPORT TO SQL SERVER
──────────────────────────────
[ ] Step 4.1: Update sql_import.py configuration
    Edit the following (top of file):
    
    SQL_SERVER = 'YOUR_SERVER_NAME'           ← FROM test results
    SQL_DATABASE = 'LoanPortfolioRiskMonitoring'
    SQL_TABLE = 'LoanData'
    AUTH_TYPE = 'windows'  or  'sql'         ← YOUR AUTH METHOD
    SQL_USERNAME = 'sa'           (if AUTH_TYPE='sql')
    SQL_PASSWORD = 'password'     (if AUTH_TYPE='sql')
    INPUT_CSV = r"C:\\Loan Portfolio Risk Monitoring\\Dataset\\Clean_Loan_data.csv"

[ ] Step 4.2: Run SQL import script
    $ python sql_import.py
    
    Expected output:
    ✓ Connected to SQL Server: YOUR_SERVER_NAME
    ✓ Dropped existing table: LoanData
    ✓ Created table: LoanData
    ✓ Inserted X/XXXXX rows (X.X%)
    ✓ Successfully inserted XXXXX rows
    ✓ Created indexes
    ✓ Table contains XXXXX rows and XX columns
    ✓ Row count matches source data!
    ✓ SQL IMPORT COMPLETED SUCCESSFULLY

[ ] Step 4.3: Monitor progress
    - Watch the terminal for progress updates
    - Check sql_import.log for any warnings
    
    If slow:
    - Check SQL Server resource usage
    - Reduce SQL_BATCH_SIZE if needed


PHASE 5: VERIFY IMPORT
──────────────────────
[ ] Step 5.1: Open SQL Server Management Studio (SSMS)

[ ] Step 5.2: Connect to SQL Server using connection details from test

[ ] Step 5.3: Run verification queries:
    
    -- Check row count
    SELECT COUNT(*) as total_rows FROM LoanData;
    Expected: Should match Clean_Loan_data.csv row count
    
    -- Check columns
    SELECT COUNT(*) as total_columns 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_NAME = 'LoanData';
    Expected: Should show XX columns
    
    -- Check loan_status
    SELECT loan_status, COUNT(*) as count 
    FROM LoanData 
    GROUP BY loan_status;
    Expected: Only 'Fully Paid' and 'Charged Off'
    
    -- Check for nulls
    SELECT COUNT(*) as null_count FROM LoanData 
    WHERE credit_score IS NULL;
    Expected: 0 (no nulls)

[ ] Step 5.4: Check indexes were created
    EXEC sp_helpindex 'LoanData';
    Expected: Indexes on loan_status, grade, purpose, addr_state


PHASE 6: POST-IMPORT STEPS
──────────────────────────
[ ] Step 6.1: Archive files
    - Copy Clean_Loan_data.csv to backup location
    - Archive all log files
    - Document import timestamp

[ ] Step 6.2: Create backups
    $ BACKUP DATABASE LoanPortfolioRiskMonitoring 
      TO DISK = 'C:\\Backups\\LoanPortfolioRiskMonitoring.bak'

[ ] Step 6.3: Review logs
    - Check for any warnings or errors
    - Document any issues encountered
    - Save logs for audit trail

[ ] Step 6.4: Update documentation
    - Record import date/time
    - Note row counts
    - Document any customizations made


═════════════════════════════════════════════════════════════════════════════

ESTIMATED TIMES:
────────────────
Connection Testing:        5-10 minutes
Data Preparation:          5-15 minutes
Data Validation:           2-5 minutes
SQL Import:                10-30 minutes (depends on server performance)
────────────────────────────────────────────
TOTAL:                     22-60 minutes

═════════════════════════════════════════════════════════════════════════════

COMMON ISSUES & QUICK FIXES:
───────────────────────────

Issue: "ODBC Driver not found"
Fix:   Install ODBC Driver 17 from: https://go.microsoft.com/fwlink/?linkid=2224176

Issue: "Connection to SQL Server failed"
Fix:   1. Verify SQL Server is running
       2. Check server name (use test_sql_connection.py)
       3. Check Windows firewall allows port 1433

Issue: "Authentication failed"
Fix:   1. Verify AUTH_TYPE setting (windows vs sql)
       2. Check username/password (if SQL auth)
       3. Ensure Windows account has SQL Server access

Issue: "Table already exists"
Fix:   Script automatically drops and recreates
       If error persists, manually drop table in SSMS

Issue: "Out of memory"
Fix:   1. Close other applications
       2. Reduce SQL_BATCH_SIZE (e.g., 500)
       3. Run during off-peak hours

═════════════════════════════════════════════════════════════════════════════

SCRIPTS OVERVIEW:
─────────────────

1. data_preparation.py
   - Cleans raw loan data
   - Handles missing values
   - Engineers features
   - Output: Clean_Loan_data.csv

2. data_validation.py
   - Validates data quality
   - Generates HTML report
   - Checks business logic
   - Output: validation_report.html

3. sql_import.py
   - Imports to SQL Server
   - Creates tables & indexes
   - Verifies row counts
   - Output: Data in SQL Server

4. test_sql_connection.py
   - Tests SQL Server connectivity
   - Helps troubleshoot connection issues
   - Provides recommended configuration

═════════════════════════════════════════════════════════════════════════════

SUPPORT RESOURCES:
──────────────────
- SQL_IMPORT_GUIDE.md        - Complete documentation
- data_preparation.log        - Transformation details
- data_validation.log         - Validation details
- sql_import.log             - Import progress
- validation_report.html     - Interactive validation report

═════════════════════════════════════════════════════════════════════════════
"""


def print_checklist():
    """Print the checklist."""
    print("\n" + "="*80)
    print("PRE-EXECUTION CHECKLIST")
    print("="*80)
    
    for category, items in PRE_EXECUTION.items():
        print(f"\n{category}:")
        print("-" * 80)
        for item in items:
            print(f"  {item}")
    
    print("\n" + "="*80)


def print_execution_guide():
    """Print the execution guide."""
    print(EXECUTION_STEPS)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--execution':
        print_execution_guide()
    else:
        print_checklist()
    
    print("\n\nFor detailed execution guide, run:")
    print("  python quick_reference.py --execution")
    print("\nFor full documentation, refer to:")
    print("  SQL_IMPORT_GUIDE.md")
