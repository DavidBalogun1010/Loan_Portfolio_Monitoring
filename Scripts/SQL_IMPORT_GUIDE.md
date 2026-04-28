# Loan Portfolio Risk Monitoring - SQL Import & Validation Guide

## Overview

This package provides three complementary Python scripts for managing the loan data pipeline:

1. **data_preparation.py** - Cleans and transforms raw loan data
2. **sql_import.py** - Imports cleaned data into Microsoft SQL Server
3. **data_validation.py** - Validates data quality and generates HTML report

---

## Prerequisites

### System Requirements
- Windows OS (for SQL Server integration)
- Python 3.8 or higher
- Microsoft SQL Server 2016 or later
- ODBC Driver 17 for SQL Server

### Python Dependencies

Install required packages:

```powershell
pip install pandas numpy scikit-learn pyodbc openpyxl
```

Or use the requirements file (if available):

```powershell
pip install -r requirements.txt
```

### SQL Server Setup

Ensure SQL Server is running and accessible. You can verify:

```powershell
# Check ODBC Driver installation
Get-OdbcDriver | Select-Object Name

# Test connection (PowerShell)
$connection = New-Object System.Data.SqlClient.SqlConnection
$connection.ConnectionString = "Server=YOUR_SERVER_NAME;Database=master;Integrated Security=True;"
$connection.Open()
Write-Host "Connection successful!"
$connection.Close()
```

---

## Execution Pipeline

### Step 1: Data Preparation

**Purpose**: Clean and transform raw loan data, engineer features

**Run Command**:
```powershell
cd "C:\Loan Portfolio Risk Monitoring\Scripts"
python data_preparation.py
```

**Configuration** (in script):
- `INPUT_FILE`: Raw CSV location (default: `loan.csv`)
- `OUTPUT_FILE`: Cleaned CSV location (default: `Clean_Loan_data.csv`)
- `DATA_DIR`: Output directory

**Output**:
- `Clean_Loan_data.csv` - Ready for SQL import
- `data_preparation.log` - Detailed transformation log

**Expected Transformations**:
- Remove columns with >40% null values
- Filter for 'Fully Paid' and 'Charged Off' loans only
- Remove single-value columns
- Convert percentage strings to floats
- Impute missing values (categorical & numerical)
- Standardize date formats
- Create features: `Credit_history_length`, `credit_score`, `Last_Payment_Made`
- Consolidate employee titles

---

### Step 2: Data Validation (Optional but Recommended)

**Purpose**: Validate data quality before SQL import

**Run Command**:
```powershell
python data_validation.py
```

**Configuration** (in script):
- `INPUT_CSV`: Path to cleaned CSV
- `OUTPUT_REPORT`: HTML report location (default: `validation_report.html`)
- `OUTPUT_STATS`: CSV statistics file

**Output**:
- `validation_report.html` - Interactive HTML report with visualizations
- `validation_stats.csv` - Column-level statistics
- `data_validation.log` - Validation execution log

**What It Checks**:
- ✓ Dataset dimensions
- ✓ Null value analysis
- ✓ Duplicate row detection
- ✓ Data type validation
- ✓ Numeric column statistics
- ✓ Categorical cardinality
- ✓ Business logic constraints
- ✓ Value ranges and outliers

---

### Step 3: SQL Server Import

**Purpose**: Load cleaned data into SQL Server database

**Configuration** (REQUIRED - Edit Before Running):

Edit `sql_import.py` and update these settings:

```python
# ============================================================================
# CONFIGURATION - MODIFY THESE SETTINGS
# ============================================================================
SQL_SERVER = 'YOUR_SERVER_NAME'  # e.g., 'DESKTOP-ABC123\SQLEXPRESS' or 'localhost'
SQL_DATABASE = 'LoanPortfolioRiskMonitoring'
SQL_TABLE = 'LoanData'
SQL_BATCH_SIZE = 1000

# Authentication Type: 'windows' or 'sql'
AUTH_TYPE = 'windows'  # Change to 'sql' if using SQL Server authentication

# For SQL Server Authentication (if AUTH_TYPE = 'sql'):
SQL_USERNAME = 'sa'      # Your SQL Server username
SQL_PASSWORD = 'password'  # Your SQL Server password

INPUT_CSV = r"C:\Loan Portfolio Risk Monitoring\Dataset\Clean_Loan_data.csv"
```

#### Finding Your SQL Server Name

**Method 1: SSMS**
- Open SQL Server Management Studio
- Server name shows in the connection info

**Method 2: Command Line**
```powershell
(Get-Item "HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server").GetSubKeyNames()
```

**Method 3: Default Instance**
```
localhost
COMPUTERNAME\SQLEXPRESS
```

#### Windows Authentication vs SQL Authentication

**Windows Authentication** (Recommended):
- Uses your Windows login credentials
- More secure
- No password storage needed
- `AUTH_TYPE = 'windows'`

**SQL Server Authentication**:
- Uses SQL Server username/password
- Requires credentials in config
- `AUTH_TYPE = 'sql'`
- Specify `SQL_USERNAME` and `SQL_PASSWORD`

### Run Import

```powershell
python sql_import.py
```

**Output**:
- New table `LoanData` in SQL Server database
- Automatic indexes on: `loan_status`, `grade`, `purpose`, `addr_state`
- `sql_import.log` - Import execution details

**What It Does**:
1. ✓ Connects to SQL Server
2. ✓ Creates table schema based on data types
3. ✓ Inserts data in batches (default 1000 rows/batch)
4. ✓ Creates performance indexes
5. ✓ Verifies row count matches source data
6. ✓ Logs all operations

---

## Complete Workflow

### Quick Start (All Steps)

```powershell
# Step 1: Clean data
python data_preparation.py

# Step 2: Validate (Optional)
python data_validation.py

# Step 3: Import to SQL
python sql_import.py
```

**Estimated Runtime**:
- Data preparation: 5-15 minutes
- Data validation: 2-5 minutes
- SQL import: 10-30 minutes (depends on server and data size)

---

## Troubleshooting

### Issue: ODBC Driver Not Found

**Error**: `pyodbc.Error: ('01000', "[01000] [Microsoft][ODBC Driver Manager] Data source name not found`

**Solution**:
1. Download ODBC Driver 17: https://go.microsoft.com/fwlink/?linkid=2224176
2. Install driver
3. Verify: `Get-OdbcDriver | findstr "ODBC Driver 17"`

### Issue: SQL Server Connection Failed

**Error**: `pyodbc.Error: ('08001', "[08001] [Microsoft][ODBC Driver 17 for SQL Server]Named Pipes Provider`

**Solutions**:
1. Verify SQL Server is running
2. Check correct server name
3. Verify firewall allows SQL Server port (default: 1433)
4. Try `localhost` or `(local)` as server name
5. For named instance: `SERVERNAME\INSTANCENAME`

**Test Connection**:
```python
import pyodbc
conn = pyodbc.connect(
    'Driver={ODBC Driver 17 for SQL Server};'
    'Server=localhost;'
    'Database=master;'
    'Trusted_Connection=yes;'
)
print("Connection successful!")
```

### Issue: Table Already Exists

**Error**: `CREATE TABLE failed because table already exists`

**Solution**:
- Script automatically drops existing table and recreates it
- If error persists, manually drop table:

```sql
DROP TABLE IF EXISTS dbo.LoanData;
```

### Issue: Authentication Failed

**Error**: `Failed to connect to SQL Server: [28000]`

**Solutions**:
- Verify `AUTH_TYPE` matches your setup ('windows' or 'sql')
- Check username and password (if SQL auth)
- Ensure Windows login has SQL Server access
- Run PowerShell as Administrator if using Windows auth

### Issue: Low Memory / Performance

**If import is slow**:
1. Reduce `SQL_BATCH_SIZE` (e.g., 500 instead of 1000)
2. Close other applications
3. Check SQL Server resource usage in Task Manager

---

## Log Files

Each script creates detailed logs:

| Script | Log File | Contents |
|--------|----------|----------|
| data_preparation.py | data_preparation.log | Transformation details |
| data_validation.py | data_validation.log | Validation checks |
| sql_import.py | sql_import.log | Import progress & stats |

**View Logs**:
```powershell
Get-Content data_preparation.log -Tail 50  # Last 50 lines
Get-Content sql_import.log | Select-String "ERROR"  # Errors only
```

---

## Validation Report

After running `data_validation.py`, open the HTML report:

```powershell
Start-Process "C:\Loan Portfolio Risk Monitoring\Dataset\validation_report.html"
```

**Report Includes**:
- Executive summary with overall status
- Dataset dimensions and memory usage
- Null value analysis with counts and percentages
- Duplicate row detection
- Data type distribution
- Numeric column statistics (min, max, mean, std dev)
- Categorical column cardinality
- Business logic validation
- Warnings and issues identified

---

## SQL Query Examples

After import, query your data:

```sql
-- Total rows
SELECT COUNT(*) as total_rows FROM LoanData;

-- Loan status distribution
SELECT loan_status, COUNT(*) as count 
FROM LoanData 
GROUP BY loan_status;

-- Average interest rate by grade
SELECT grade, AVG(int_rate) as avg_rate 
FROM LoanData 
GROUP BY grade 
ORDER BY avg_rate DESC;

-- Credit score distribution
SELECT 
    CASE 
        WHEN credit_score < 0.5 THEN 'Low'
        WHEN credit_score < 0.7 THEN 'Medium'
        ELSE 'High'
    END as score_category,
    COUNT(*) as count
FROM LoanData
GROUP BY CASE 
    WHEN credit_score < 0.5 THEN 'Low'
    WHEN credit_score < 0.7 THEN 'Medium'
    ELSE 'High'
END;
```

---

## Best Practices

### Before Running

- ✓ Backup existing SQL Server databases
- ✓ Verify sufficient disk space
- ✓ Close other SQL Server applications
- ✓ Test SQL Server connection first
- ✓ Review configuration settings

### During Execution

- ✓ Monitor log files for errors
- ✓ Check SQL Server resource usage
- ✓ Don't interrupt script execution
- ✓ Keep terminal window open

### After Execution

- ✓ Validate data in SQL Server
- ✓ Run data validation script
- ✓ Check import statistics
- ✓ Archive cleaned CSV and logs
- ✓ Document any warnings/issues

---

## Performance Tips

| Optimization | Impact | Method |
|--------------|--------|--------|
| Batch size | High | Adjust `SQL_BATCH_SIZE` |
| Network | High | Use local SQL Server |
| Indexes | Medium | Created automatically |
| Compression | Low | Enable SQL Server compression |

---

## Support & Issues

If you encounter issues:

1. **Check logs** - Review corresponding .log file
2. **Verify configuration** - Confirm all settings are correct
3. **Test connection** - Use provided connection test code
4. **Review prerequisites** - Ensure all software is installed
5. **Check documentation** - Refer to troubleshooting section above

For SQL Server documentation: https://learn.microsoft.com/en-us/sql/

---

## Data Dictionary (Key Columns)

| Column | Type | Description |
|--------|------|-------------|
| loan_status | VARCHAR | 'Fully Paid' or 'Charged Off' |
| loan_amnt | FLOAT | Requested loan amount in USD |
| int_rate | FLOAT | Interest rate as percentage |
| grade | VARCHAR | Loan grade (A-G) |
| purpose | VARCHAR | Loan purpose |
| emp_title | VARCHAR | Employee title (consolidated) |
| addr_state | VARCHAR | State abbreviation |
| dti | FLOAT | Debt-to-income ratio |
| credit_score | FLOAT | Custom credit score (0-1) |
| Credit_history_length | FLOAT | Years of credit history |
| Last_Payment_Made | VARCHAR | 'Paid' or 'Not Paid' |

---

**Last Updated**: April 2024  
**Version**: 1.0
