"""
Loan Portfolio Risk Monitoring - Data Preparation Script
========================================================
This script performs comprehensive data cleaning, transformation, and feature engineering
on the raw loan dataset. It prepares the data for SQL database import and modeling.

"""
 
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime
import logging
import os

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_preparation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION
# ============================================================================
INPUT_FILE = r"C:\Loan Portfolio Risk Monitoring\Dataset\loan.csv"
OUTPUT_FILE = r"C:\Loan Portfolio Risk Monitoring\Dataset\Processed_Loan_data.csv"
DATA_DIR = r"C:\Loan Portfolio Risk Monitoring\Dataset"

# ============================================================================
# MAIN PROCESSING FUNCTIONS
# ============================================================================

def load_data(file_path):
    """Load raw dataset from CSV."""
    logger.info(f"Loading data from {file_path}")
    data = pd.read_csv(file_path, low_memory=False)
    logger.info(f"Data loaded: {data.shape[0]} rows, {data.shape[1]} columns")
    return data


def remove_high_null_columns(df, threshold=40):
    """Remove columns with more than threshold% null values."""
    logger.info(f"\n{'='*70}")
    logger.info(f"First Approach: Removing columns with >{threshold}% null values")
    logger.info(f"{'='*70}")
    
    null_pctg = df.isnull().sum() / len(df) * 100
    high_null_cols = null_pctg[null_pctg > threshold].index.tolist()
    
    logger.info(f"Found {len(high_null_cols)} columns with >{threshold}% nulls")
    logger.info(f"Columns to drop: {high_null_cols}")
    
    df_clean = df.drop(columns=high_null_cols)
    logger.info(f"Data shape after removal: {df_clean.shape}")
    
    return df_clean, high_null_cols


def filter_loan_status(df):
    """Filter for only 'Fully Paid' and 'Charged Off' loans."""
    logger.info(f"\n{'='*70}")
    logger.info("Second Approach: Filtering loan_status")
    logger.info(f"{'='*70}")
    
    logger.info(f"Original loan_status distribution:\n{df['loan_status'].value_counts()}")
    
    df_filtered = df[df['loan_status'].isin(['Fully Paid', 'Charged Off','Current'])].copy()
    
    logger.info(f"Filtered loan_status distribution:\n{df_filtered['loan_status'].value_counts()}")
    logger.info(f"Data shape after filtering: {df_filtered.shape}")
    
    return df_filtered


def remove_single_value_columns(df):
    """Remove columns with only one unique value."""
    logger.info(f"\n{'='*70}")
    logger.info("Third Approach: Removing columns with single unique value")
    logger.info(f"{'='*70}")
    
    single_value_cols = df.columns[df.nunique() == 1].tolist()
    
    if single_value_cols:
        logger.info(f"Found {len(single_value_cols)} columns with single value: {single_value_cols}")
        df = df.drop(columns=single_value_cols)
    else:
        logger.info("No columns with single unique value found")
    
    return df


def drop_redundant_columns(df):
    """Drop redundant columns."""
    logger.info(f"\n{'='*70}")
    logger.info("Fourth Approach: Removing redundant columns")
    logger.info(f"{'='*70}")
    
    cols_to_drop = ['url', 'desc']
    cols_to_drop = [col for col in cols_to_drop if col in df.columns]
    logger.info(f"Renaming 'id' to 'loan_ids' for clarity")
    df.rename(columns={'id': 'loan_ids'}, inplace=True)
    
    logger.info(f"Dropping redundant columns: {cols_to_drop}")
    df = df.drop(columns=cols_to_drop)
    logger.info(f"Data shape after removal: {df.shape}")
    
    return df


def convert_percentage_columns(df):
    """Convert percentage string columns to float."""
    logger.info(f"\n{'='*70}")
    logger.info("Fifth Approach: Converting percentage columns to float")
    logger.info(f"{'='*70}")
    
    # Convert int_rate
    if 'int_rate' in df.columns:
        df['int_rate'] = df['int_rate'].str.replace('%', '').astype(float)
        logger.info("Converted int_rate")
    
    # Convert revol_util
    if 'revol_util' in df.columns:
        df['revol_util'] = df['revol_util'].str.replace('%', '').astype(float)
        logger.info("Converted revol_util")
    
    return df


def convert_emp_length(df):
    """Convert emp_length to numeric values."""
    logger.info(f"\n{'='*70}")
    logger.info("Sixth Approach: Converting emp_length to numeric")
    logger.info(f"{'='*70}")
    
    if 'emp_length' in df.columns:
        df['emp_length'] = (df['emp_length']
                          .str.replace(' years', '')
                          .str.replace(' year', '')
                          .str.replace('< 1', '0.5')
                          .str.replace('10+', '10')
                          .astype(float))
        logger.info("Converted emp_length")
    
    return df


def handle_categorical_missing_values(df):
    """Impute missing values in categorical columns."""
    logger.info(f"\n{'='*70}")
    logger.info("Seventh Approach: Handling categorical missing values")
    logger.info(f"{'='*70}")
    
    # Fill emp_title with 'Unknown'
    if 'emp_title' in df.columns:
        missing_count = df['emp_title'].isnull().sum()
        df['emp_title'] = df['emp_title'].fillna('Unknown')
        logger.info(f"Filled {missing_count} missing emp_title values with 'Unknown'")
    
    # Fill last_pymnt_d with 'Not Paid'
    if 'last_pymnt_d' in df.columns:
        missing_count = df['last_pymnt_d'].isnull().sum()
        df['last_pymnt_d'] = df['last_pymnt_d'].fillna('Not Paid')
        logger.info(f"Filled {missing_count} missing last_pymnt_d values with 'Not Paid'")
    
    # Fill last_credit_pull_d with mode
    if 'last_credit_pull_d' in df.columns:
        missing_count = df['last_credit_pull_d'].isnull().sum()
        if missing_count > 0:
            mode_value = df['last_credit_pull_d'].mode()[0]
            df['last_credit_pull_d'] = df['last_credit_pull_d'].fillna(mode_value)
            logger.info(f"Filled {missing_count} missing last_credit_pull_d values with mode: {mode_value}")
    
    return df


def handle_numerical_missing_values(df):
    """Impute missing values in numerical columns."""
    logger.info(f"\n{'='*70}")
    logger.info("Eighth Approach: Handling numerical missing values")
    logger.info(f"{'='*70}")
    
    # Fill pub_rec_bankruptcies with 0 (absence means no bankruptcy)
    if 'pub_rec_bankruptcies' in df.columns:
        missing_count = df['pub_rec_bankruptcies'].isnull().sum()
        df['pub_rec_bankruptcies'] = df['pub_rec_bankruptcies'].fillna(0)
        logger.info(f"Filled {missing_count} missing pub_rec_bankruptcies values with 0")
    
    # Fill emp_length with median
    if 'emp_length' in df.columns:
        missing_count = df['emp_length'].isnull().sum()
        if missing_count > 0:
            median_value = df['emp_length'].median()
            df['emp_length'] = df['emp_length'].fillna(median_value)
            logger.info(f"Filled {missing_count} missing emp_length values with median: {median_value}")
    
    # Fill revol_util with median
    if 'revol_util' in df.columns:
        missing_count = df['revol_util'].isnull().sum()
        if missing_count > 0:
            median_value = df['revol_util'].median()
            df['revol_util'] = df['revol_util'].fillna(median_value)
            logger.info(f"Filled {missing_count} missing revol_util values with median: {median_value}")
    
    return df


def convert_dates(df):
    """Convert and standardize date columns."""
    logger.info(f"\n{'='*70}")
    logger.info("Ninth Approach: Converting and standardizing date columns")
    logger.info(f"{'='*70}")
    
    # Convert issue_d
    if 'issue_d' in df.columns:
        df['issue_dd'] = pd.to_datetime(df['issue_d'], format='%b-%y')
        logger.info("Converted issue_d to datetime")
    
    # Convert last_credit_pull_d
    if 'last_credit_pull_d' in df.columns:
        df['last_credit_pull_d'] = pd.to_datetime(df['last_credit_pull_d'], format='%b-%y')
        logger.info("Converted last_credit_pull_d to datetime")
    
    # Adjust earliest_cr_line with year correction
    if 'earliest_cr_line' in df.columns:
        df['earliest_cr_line'] = df.apply(adjust_earliest_cr_line, axis=1)
        df['earliest_cr_line'] = pd.to_datetime(df['earliest_cr_line'], format='%b-%Y', errors='coerce')
        logger.info("Adjusted and converted earliest_cr_line to datetime")
    
    return df


def adjust_earliest_cr_line(row):
    """Helper function to adjust year in earliest_cr_line."""
    month, year = row['earliest_cr_line'].split('-')
    year = int(year)
    
    if year > 11:
        adjusted_year = year + 1900
    else:
        adjusted_year = year + 2000
        temp_date = pd.to_datetime(f"{month}-{adjusted_year}", format='%b-%Y', errors='coerce')
        
        if temp_date > row['issue_dd']:
            adjusted_year = year + 1900
    
    return f"{month}-{adjusted_year}"


def create_credit_history_length(df):
    """Create credit history length feature in years."""
    logger.info(f"\n{'='*70}")
    logger.info("Tenth Approach: Creating Credit_history_length feature")
    logger.info(f"{'='*70}")
    
    if 'earliest_cr_line' in df.columns:
        df['Credit_history_length'] = (pd.to_datetime('today') - df['earliest_cr_line']).dt.days / 365.25
        logger.info(f"Created Credit_history_length")
        logger.info(f"Range: {df['Credit_history_length'].min():.2f} to {df['Credit_history_length'].max():.2f} years")
    
    return df


def create_credit_score(df):
    """Create custom credit score based on multiple factors."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 11: Creating credit_score feature")
    logger.info(f"{'='*70}")
    
    # Prepare columns for normalization
    columns_to_normalize = [
        'delinq_2yrs', 'pub_rec_bankruptcies', 'total_rec_late_fee',
        'collection_recovery_fee', 'revol_util', 'Credit_history_length', 'total_acc'
    ]
    
    # Check if all columns exist
    missing_cols = [col for col in columns_to_normalize if col not in df.columns]
    if missing_cols:
        logger.warning(f"Missing columns for credit_score: {missing_cols}")
    
    # Normalize using MinMaxScaler
    scaler = MinMaxScaler()
    df_normalized = scaler.fit_transform(df[columns_to_normalize])
    
    normalized_df = pd.DataFrame(df_normalized, columns=[f"{col}_norm" for col in columns_to_normalize])
    
    # Calculate credit score
    df['credit_score'] = (
        (1 - normalized_df['delinq_2yrs_norm']) * 0.35 +
        (1 - normalized_df['pub_rec_bankruptcies_norm']) * 0.35 +
        (1 - normalized_df['total_rec_late_fee_norm']) * 0.35 +
        (1 - normalized_df['collection_recovery_fee_norm']) * 0.35 +
        (1 - normalized_df['revol_util_norm']) * 0.30 +
        (normalized_df['Credit_history_length_norm'] * 0.15) +
        (normalized_df['total_acc_norm'] * 0.10)
    )
    
    # Normalize credit score to [0, 1]
    df['credit_score'] = df['credit_score'] / df['credit_score'].max()
    
    logger.info(f"Created credit_score")
    logger.info(f"Range: {df['credit_score'].min():.4f} to {df['credit_score'].max():.4f}")
    
    return df


def standardize_emp_title(df):
    """Standardize and consolidate employee titles."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 12: Standardizing emp_title and creating new_emp_title")
    logger.info(f"{'='*70}")
    
    if 'emp_title' not in df.columns:
        logger.warning("emp_title column not found")
        return df
    
    # Standardize synonymous titles
    replacements = {
        'walmart': 'Walmart',
        'WALMART': 'Walmart',
        'WalMart': 'Walmart',
        'self': 'Self',
        'U.S. Army': 'US Army',
        'US ARMY': 'US Army',
        'us army': 'US Army',
        'United States Army': 'US Army',
        'United States Postal Service': 'US Postal Service',
        'USPS': 'US Postal Service',
        'USAF': 'US Air Force',
        'United States Air Force': 'US Air Force',
        'UPS': 'United Parcel Service',
        'JPMorgan Chase': 'JP Morgan Chase'
    }
    
    df['emp_title'] = df['emp_title'].replace(replacements)
    logger.info(f"Standardized {len(replacements)} title variations")
    
    # Group infrequent titles under 'Other'
    emp_title_counts = df['emp_title'].value_counts()
    mapper = {title: title if count >= 20 else 'Other' for title, count in emp_title_counts.items()}
    df['new_emp_title'] = df['emp_title'].map(mapper)
    
    unique_titles = df['new_emp_title'].nunique()
    logger.info(f"Created new_emp_title with {unique_titles} unique categories")
    
    return df


def create_payment_status(df):
    """Create a simplified payment status indicator."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 13: Creating Last Payment Made indicator")
    logger.info(f"{'='*70}")
    
    if 'last_pymnt_d' in df.columns:
        df['Last_Payment_Made'] = np.where(df['last_pymnt_d'] == 'Not Paid', 'Not Paid', 'Paid')
        logger.info(f"Created Last_Payment_Made")
        logger.info(f"Distribution:\n{df['Last_Payment_Made'].value_counts()}")
    
    return df


"""def remove_date_columns(df):
    emove original date columns that have been processed.
    logger.info(f"\n{'='*70}")
    logger.info("STEP 14: Removing original date columns")
    logger.info(f"{'='*70}")
    
    cols_to_remove = ['last_credit_pull_d', 'earliest_cr_line', 'last_pymnt_d', 'issue_dd', 'issue_d']
    cols_to_remove = [col for col in cols_to_remove if col in df.columns]
    
    if cols_to_remove:
        logger.info(f"Removing columns: {cols_to_remove}")
        df = df.drop(columns=cols_to_remove)
    
    return df"""


def clean_up_employee_title(df):
    """Clean up by dropping old emp_title and keeping only new_emp_title."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 15: Cleaning up employee title columns")
    logger.info(f"{'='*70}")
    
    if 'emp_title' in df.columns:
        df = df.drop(columns=['emp_title'])
        logger.info("Dropped original emp_title column")
    
    if 'new_emp_title' in df.columns:
        df = df.rename(columns={'new_emp_title': 'emp_title'})
        logger.info("Renamed new_emp_title to emp_title")
    
    return df


def validate_data(df):
    """Validate the final dataset."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 16: Data Validation")
    logger.info(f"{'='*70}")
    
    logger.info(f"\nFinal Dataset Info:")
    logger.info(f"Shape: {df.shape}")
    logger.info(f"Columns: {df.shape[1]}")
    logger.info(f"Rows: {df.shape[0]}")
    
    # Check for remaining null values
    null_counts = df.isnull().sum()
    if null_counts.sum() > 0:
        logger.warning(f"\nRemaining null values:\n{null_counts[null_counts > 0]}")
    else:
        logger.info("\n✓ No null values found!")
    
    # Data types
    logger.info(f"\nData Types Summary:")
    logger.info(f"Numerical columns: {df.select_dtypes(include=['number']).shape[1]}")
    logger.info(f"Categorical columns: {df.select_dtypes(include=['object']).shape[1]}")
    
    # Loan status distribution
    if 'loan_status' in df.columns:
        logger.info(f"\nLoan Status Distribution:")
        logger.info(f"\n{df['loan_status'].value_counts()}")
    
    return df


def export_data(df, output_path):
    """Export processed data to CSV."""
    logger.info(f"\n{'='*70}")
    logger.info("STEP 17: Exporting data")
    logger.info(f"{'='*70}")
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    df.to_csv(output_path, index=False)
    
    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
    logger.info(f"Data exported successfully to: {output_path}")
    logger.info(f"File size: {file_size_mb:.2f} MB")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Execute the data preparation pipeline."""
    logger.info("\n" + "="*70)
    logger.info("LOAN PORTFOLIO RISK MONITORING - DATA PREPARATION")
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70 + "\n")
    
    try:
        # Load data
        data = load_data(INPUT_FILE)
        
        # Apply transformations in sequence
        data, _ = remove_high_null_columns(data)
        data = filter_loan_status(data)
        data = remove_single_value_columns(data)
        data = drop_redundant_columns(data)
        data = convert_percentage_columns(data)
        data = convert_emp_length(data)
        data = handle_categorical_missing_values(data)
        data = handle_numerical_missing_values(data)
        data = convert_dates(data)
        data = create_credit_history_length(data)
        data = create_credit_score(data)
        data = standardize_emp_title(data)
        data = create_payment_status(data)
        #data = remove_date_columns(data)
        data = clean_up_employee_title(data)
        
        # Validate and export
        data = validate_data(data)
        export_data(data, OUTPUT_FILE)
        
        logger.info("\n" + "="*70)
        logger.info("✓ DATA PREPARATION COMPLETED SUCCESSFULLY")
        logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*70)
        
        return data
    
    except Exception as e:
        logger.error(f"\n✗ ERROR during data preparation: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    processed_df = main()
    print("\n✓ Script execution completed. Check 'data_preparation.log' for details.")
