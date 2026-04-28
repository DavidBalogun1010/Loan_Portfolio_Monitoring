"""
Data Validation Report Script for Loan Portfolio Risk Monitoring
================================================================
Generates comprehensive validation report for cleaned loan data.
Checks data quality, distributions, and consistency.

Author: Data Validation Pipeline
Date: 2024
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
from html import escape

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_validation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION
# ============================================================================
INPUT_CSV = r"C:\Loan Portfolio Risk Monitoring\Dataset\Clean_Loan_data.csv"
OUTPUT_REPORT = r"C:\Loan Portfolio Risk Monitoring\Dataset\validation_report.html"
OUTPUT_STATS = r"C:\Loan Portfolio Risk Monitoring\Dataset\validation_stats.csv"

# ============================================================================
# DATA VALIDATION FUNCTIONS
# ============================================================================

class DataValidator:
    """Comprehensive data validation class."""
    
    def __init__(self, df):
        """Initialize with DataFrame."""
        self.df = df
        self.validation_results = {}
        self.warnings = []
        self.errors = []
        self.info_messages = []
    
    def validate_all(self):
        """Run all validation checks."""
        logger.info("\n" + "="*70)
        logger.info("STARTING DATA VALIDATION")
        logger.info("="*70)
        
        self.check_dimensions()
        self.check_null_values()
        self.check_duplicates()
        self.check_data_types()
        self.check_numeric_columns()
        self.check_categorical_columns()
        self.check_date_columns()
        self.check_business_logic()
        
        logger.info("\n✓ Validation completed")
        return self.validation_results
    
    def check_dimensions(self):
        """Check dataset dimensions."""
        logger.info("\n[1] Checking dataset dimensions...")
        result = {
            'rows': self.df.shape[0],
            'columns': self.df.shape[1],
            'memory_mb': self.df.memory_usage(deep=True).sum() / (1024**2)
        }
        self.validation_results['dimensions'] = result
        logger.info(f"✓ Rows: {result['rows']}, Columns: {result['columns']}, Memory: {result['memory_mb']:.2f} MB")
    
    def check_null_values(self):
        """Check for null values."""
        logger.info("\n[2] Checking null values...")
        null_summary = {}
        
        null_counts = self.df.isnull().sum()
        null_pctg = (null_counts / len(self.df) * 100).round(2)
        
        for col in self.df.columns:
            if null_counts[col] > 0:
                null_summary[col] = {
                    'count': int(null_counts[col]),
                    'percentage': float(null_pctg[col])
                }
        
        self.validation_results['null_values'] = null_summary
        
        if null_summary:
            logger.warning(f"⚠ Found null values in {len(null_summary)} columns")
            for col, info in null_summary.items():
                logger.warning(f"  - {col}: {info['count']} ({info['percentage']:.2f}%)")
                self.warnings.append(f"Null values in {col}: {info['count']} ({info['percentage']:.2f}%)")
        else:
            logger.info("✓ No null values found")
    
    def check_duplicates(self):
        """Check for duplicate rows."""
        logger.info("\n[3] Checking for duplicates...")
        
        total_rows = len(self.df)
        duplicate_count = self.df.duplicated().sum()
        duplicate_pctg = (duplicate_count / total_rows * 100)
        
        self.validation_results['duplicates'] = {
            'count': int(duplicate_count),
            'percentage': float(duplicate_pctg)
        }
        
        if duplicate_count > 0:
            logger.warning(f"⚠ Found {duplicate_count} duplicate rows ({duplicate_pctg:.2f}%)")
            self.warnings.append(f"Duplicate rows: {duplicate_count} ({duplicate_pctg:.2f}%)")
        else:
            logger.info("✓ No duplicate rows found")
    
    def check_data_types(self):
        """Check data types."""
        logger.info("\n[4] Checking data types...")
        
        dtype_summary = {}
        for col in self.df.columns:
            dtype_summary[col] = str(self.df[col].dtype)
        
        self.validation_results['data_types'] = dtype_summary
        logger.info(f"✓ Data types validated for {len(dtype_summary)} columns")
    
    def check_numeric_columns(self):
        """Check numeric columns for anomalies."""
        logger.info("\n[5] Checking numeric columns...")
        
        numeric_cols = self.df.select_dtypes(include=['number']).columns.tolist()
        numeric_summary = {}
        
        for col in numeric_cols:
            col_data = self.df[col]
            
            stats = {
                'dtype': str(col_data.dtype),
                'min': float(col_data.min()) if not np.isnan(col_data.min()) else None,
                'max': float(col_data.max()) if not np.isnan(col_data.max()) else None,
                'mean': float(col_data.mean()) if not np.isnan(col_data.mean()) else None,
                'median': float(col_data.median()) if not np.isnan(col_data.median()) else None,
                'std': float(col_data.std()) if not np.isnan(col_data.std()) else None,
                'null_count': int(col_data.isnull().sum())
            }
            
            # Check for outliers (values beyond 3 standard deviations)
            if stats['std'] and stats['std'] > 0:
                outliers = col_data[np.abs((col_data - stats['mean']) / stats['std']) > 3]
                stats['outlier_count'] = len(outliers)
            
            numeric_summary[col] = stats
            
            # Log range
            logger.info(f"  - {col}: min={stats['min']}, max={stats['max']}, mean={stats['mean']:.2f}")
        
        self.validation_results['numeric_columns'] = numeric_summary
        logger.info(f"✓ Validated {len(numeric_cols)} numeric columns")
    
    def check_categorical_columns(self):
        """Check categorical columns."""
        logger.info("\n[6] Checking categorical columns...")
        
        cat_cols = self.df.select_dtypes(include=['object']).columns.tolist()
        cat_summary = {}
        
        for col in cat_cols:
            unique_count = self.df[col].nunique()
            
            # Get top values
            top_values = self.df[col].value_counts().head(5).to_dict()
            
            cat_summary[col] = {
                'unique_count': int(unique_count),
                'most_common': str(self.df[col].mode()[0]) if len(self.df[col].mode()) > 0 else None,
                'top_5_values': {k: int(v) for k, v in top_values.items()}
            }
            
            # Flag high cardinality columns
            if unique_count > len(self.df) * 0.9:
                logger.warning(f"⚠ {col}: High cardinality ({unique_count} unique values)")
                self.warnings.append(f"High cardinality in {col}: {unique_count} unique values")
            
            logger.info(f"  - {col}: {unique_count} unique values, most common: {cat_summary[col]['most_common']}")
        
        self.validation_results['categorical_columns'] = cat_summary
        logger.info(f"✓ Validated {len(cat_cols)} categorical columns")
    
    def check_date_columns(self):
        """Check date/datetime columns."""
        logger.info("\n[7] Checking date columns...")
        
        # Try to identify date columns
        potential_date_cols = [col for col in self.df.columns if 'date' in col.lower() or 'day' in col.lower()]
        
        if potential_date_cols:
            logger.info(f"  Found {len(potential_date_cols)} potential date columns: {potential_date_cols}")
            self.validation_results['date_columns'] = potential_date_cols
        else:
            logger.info("  No date columns identified")
            self.validation_results['date_columns'] = []
    
    def check_business_logic(self):
        """Check business logic constraints."""
        logger.info("\n[8] Checking business logic...")
        
        business_checks = {}
        
        # Check loan_status values
        if 'loan_status' in self.df.columns:
            status_values = self.df['loan_status'].unique()
            business_checks['loan_status_values'] = list(status_values)
            
            if set(status_values).issubset({'Fully Paid', 'Charged Off'}):
                logger.info("✓ loan_status contains only valid values")
            else:
                logger.warning(f"⚠ Unexpected loan_status values: {status_values}")
                self.warnings.append(f"Unexpected loan_status values: {status_values}")
        
        # Check credit_score range
        if 'credit_score' in self.df.columns:
            cs_min = self.df['credit_score'].min()
            cs_max = self.df['credit_score'].max()
            
            if 0 <= cs_min and cs_max <= 1:
                logger.info(f"✓ credit_score in valid range [0, 1]")
            else:
                logger.warning(f"⚠ credit_score outside expected range: [{cs_min}, {cs_max}]")
                self.warnings.append(f"credit_score outside [0,1]: min={cs_min}, max={cs_max}")
        
        # Check loan amounts
        if 'loan_amnt' in self.df.columns:
            loan_min = self.df['loan_amnt'].min()
            loan_max = self.df['loan_amnt'].max()
            
            if loan_min > 0:
                logger.info(f"✓ All loan amounts are positive")
            else:
                logger.warning(f"⚠ Negative or zero loan amounts found")
                self.warnings.append("Negative or zero loan amounts found")
            
            business_checks['loan_amount_range'] = {'min': float(loan_min), 'max': float(loan_max)}
        
        # Check interest rates
        if 'int_rate' in self.df.columns:
            int_min = self.df['int_rate'].min()
            int_max = self.df['int_rate'].max()
            
            if 0 <= int_min and int_max <= 30:
                logger.info(f"✓ Interest rates in reasonable range: [{int_min}%, {int_max}%]")
            
            business_checks['interest_rate_range'] = {'min': float(int_min), 'max': float(int_max)}
        
        self.validation_results['business_logic'] = business_checks
    
    def get_summary(self):
        """Get validation summary."""
        return {
            'total_rows': self.validation_results.get('dimensions', {}).get('rows'),
            'total_columns': self.validation_results.get('dimensions', {}).get('columns'),
            'null_columns': len(self.validation_results.get('null_values', {})),
            'duplicate_rows': self.validation_results.get('duplicates', {}).get('count', 0),
            'warnings': len(self.warnings),
            'status': 'PASS' if not self.warnings else 'PASS WITH WARNINGS'
        }


# ============================================================================
# REPORT GENERATION
# ============================================================================

class ReportGenerator:
    """Generate HTML validation report."""
    
    def __init__(self, validator):
        """Initialize with validator."""
        self.validator = validator
        self.html_content = []
    
    def generate_html_report(self, output_path):
        """Generate HTML report."""
        logger.info("\nGenerating HTML report...")
        
        self.html_content.append(self._get_header())
        self.html_content.append(self._get_summary_section())
        self.html_content.append(self._get_dimensions_section())
        self.html_content.append(self._get_null_values_section())
        self.html_content.append(self._get_duplicates_section())
        self.html_content.append(self._get_data_types_section())
        self.html_content.append(self._get_numeric_section())
        self.html_content.append(self._get_categorical_section())
        self.html_content.append(self._get_business_logic_section())
        self.html_content.append(self._get_warnings_section())
        self.html_content.append(self._get_footer())
        
        html_string = '\n'.join(self.html_content)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_string)
        
        logger.info(f"✓ HTML report generated: {output_path}")
    
    def _get_header(self):
        """Get HTML header with styling."""
        return """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Validation Report</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
               background: #f5f5f5; color: #333; line-height: 1.6; }
        .container { max-width: 1200px; margin: 20px auto; padding: 0 20px; }
        header { background: #1e3a5f; color: white; padding: 30px; border-radius: 5px; margin-bottom: 30px; }
        h1 { font-size: 28px; margin-bottom: 10px; }
        .timestamp { font-size: 14px; opacity: 0.9; }
        .section { background: white; padding: 20px; margin-bottom: 20px; border-radius: 5px; 
                  box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h2 { color: #1e3a5f; border-bottom: 2px solid #1e3a5f; padding-bottom: 10px; margin-bottom: 15px; }
        h3 { color: #2c5aa0; margin-top: 15px; margin-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 15px; }
        th { background: #e8f0f7; color: #1e3a5f; padding: 12px; text-align: left; font-weight: 600; }
        td { padding: 10px; border-bottom: 1px solid #ddd; }
        tr:hover { background: #f9f9f9; }
        .stat-box { display: inline-block; background: #e8f0f7; padding: 20px; margin: 10px; 
                   border-radius: 5px; text-align: center; min-width: 150px; }
        .stat-value { font-size: 24px; font-weight: bold; color: #1e3a5f; }
        .stat-label { font-size: 12px; color: #666; margin-top: 5px; }
        .pass { color: #27ae60; font-weight: bold; }
        .warning { color: #f39c12; font-weight: bold; }
        .error { color: #e74c3c; font-weight: bold; }
        .info { background: #d1ecf1; border-left: 4px solid #0c5460; padding: 12px; 
               margin: 10px 0; border-radius: 3px; color: #0c5460; }
        .warning-box { background: #fff3cd; border-left: 4px solid #856404; padding: 12px; 
                      margin: 10px 0; border-radius: 3px; color: #856404; }
        footer { text-align: center; padding: 20px; color: #666; font-size: 12px; }
        .numeric-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
        .stat-card { background: #f0f4f8; padding: 15px; border-radius: 5px; border-left: 4px solid #1e3a5f; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 Data Validation Report</h1>
            <p class="timestamp">Loan Portfolio Risk Monitoring</p>
            <p class="timestamp">Generated: """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """</p>
        </header>
"""
    
    def _get_summary_section(self):
        """Get summary section."""
        summary = self.validator.get_summary()
        status_class = 'pass' if summary['status'] == 'PASS' else 'warning'
        
        return f"""
        <div class="section">
            <h2>Executive Summary</h2>
            <div class="info">
                <strong>Overall Status: <span class="{status_class}">{summary['status']}</span></strong>
            </div>
            <div style="margin-top: 20px;">
                <div class="stat-box">
                    <div class="stat-value">{summary['total_rows']}</div>
                    <div class="stat-label">Total Rows</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value">{summary['total_columns']}</div>
                    <div class="stat-label">Total Columns</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value">{summary['null_columns']}</div>
                    <div class="stat-label">Columns with Nulls</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value">{summary['duplicate_rows']}</div>
                    <div class="stat-label">Duplicate Rows</div>
                </div>
            </div>
        </div>
"""
    
    def _get_dimensions_section(self):
        """Get dimensions section."""
        dims = self.validator.validation_results.get('dimensions', {})
        return f"""
        <div class="section">
            <h2>Dataset Dimensions</h2>
            <table>
                <tr><th>Metric</th><th>Value</th></tr>
                <tr><td>Total Rows</td><td>{dims.get('rows', 'N/A')}</td></tr>
                <tr><td>Total Columns</td><td>{dims.get('columns', 'N/A')}</td></tr>
                <tr><td>Memory Usage (MB)</td><td>{dims.get('memory_mb', 0):.2f}</td></tr>
            </table>
        </div>
"""
    
    def _get_null_values_section(self):
        """Get null values section."""
        null_data = self.validator.validation_results.get('null_values', {})
        
        if not null_data:
            return """
        <div class="section">
            <h2>Null Values</h2>
            <div class="info">✓ No null values found in the dataset</div>
        </div>
"""
        
        rows = []
        for col, info in sorted(null_data.items()):
            rows.append(f"""
                <tr>
                    <td>{escape(col)}</td>
                    <td>{info['count']}</td>
                    <td>{info['percentage']:.2f}%</td>
                </tr>
""")
        
        return f"""
        <div class="section">
            <h2>Null Values</h2>
            <div class="warning-box">Found {len(null_data)} columns with null values</div>
            <table>
                <tr><th>Column</th><th>Null Count</th><th>Percentage</th></tr>
                {''.join(rows)}
            </table>
        </div>
"""
    
    def _get_duplicates_section(self):
        """Get duplicates section."""
        dup_data = self.validator.validation_results.get('duplicates', {})
        dup_count = dup_data.get('count', 0)
        
        status_class = 'pass' if dup_count == 0 else 'warning'
        status_text = '✓ No duplicates found' if dup_count == 0 else f'⚠ {dup_count} duplicate rows found'
        
        return f"""
        <div class="section">
            <h2>Duplicate Rows</h2>
            <div class="{status_class} info">
                {status_text} ({dup_data.get('percentage', 0):.2f}%)
            </div>
        </div>
"""
    
    def _get_data_types_section(self):
        """Get data types section."""
        dtype_data = self.validator.validation_results.get('data_types', {})
        
        dtype_counts = {}
        for dtype in dtype_data.values():
            dtype_counts[dtype] = dtype_counts.get(dtype, 0) + 1
        
        rows = []
        for dtype, count in sorted(dtype_counts.items()):
            rows.append(f"<tr><td>{dtype}</td><td>{count}</td></tr>")
        
        return f"""
        <div class="section">
            <h2>Data Types Summary</h2>
            <table>
                <tr><th>Data Type</th><th>Column Count</th></tr>
                {''.join(rows)}
            </table>
        </div>
"""
    
    def _get_numeric_section(self):
        """Get numeric columns section."""
        numeric_data = self.validator.validation_results.get('numeric_columns', {})
        
        if not numeric_data:
            return "<div class='section'><h2>Numeric Columns</h2><p>No numeric columns found</p></div>"
        
        rows = []
        for col, stats in sorted(numeric_data.items()):
            rows.append(f"""
                <tr>
                    <td>{escape(col)}</td>
                    <td>{stats.get('min', 'N/A')}</td>
                    <td>{stats.get('max', 'N/A')}</td>
                    <td>{stats.get('mean', 0):.2f}</td>
                    <td>{stats.get('std', 0):.2f}</td>
                    <td>{stats.get('null_count', 0)}</td>
                </tr>
""")
        
        return f"""
        <div class="section">
            <h2>Numeric Columns Statistics</h2>
            <table>
                <tr><th>Column</th><th>Min</th><th>Max</th><th>Mean</th><th>Std Dev</th><th>Nulls</th></tr>
                {''.join(rows)}
            </table>
        </div>
"""
    
    def _get_categorical_section(self):
        """Get categorical columns section."""
        cat_data = self.validator.validation_results.get('categorical_columns', {})
        
        if not cat_data:
            return "<div class='section'><h2>Categorical Columns</h2><p>No categorical columns found</p></div>"
        
        rows = []
        for col, stats in sorted(cat_data.items()):
            top_val = stats.get('most_common', 'N/A')
            rows.append(f"""
                <tr>
                    <td>{escape(col)}</td>
                    <td>{stats['unique_count']}</td>
                    <td>{escape(str(top_val))}</td>
                </tr>
""")
        
        return f"""
        <div class="section">
            <h2>Categorical Columns</h2>
            <table>
                <tr><th>Column</th><th>Unique Values</th><th>Most Common</th></tr>
                {''.join(rows)}
            </table>
        </div>
"""
    
    def _get_business_logic_section(self):
        """Get business logic section."""
        biz_logic = self.validator.validation_results.get('business_logic', {})
        
        content = "<div class='section'><h2>Business Logic Checks</h2>"
        
        if 'loan_status_values' in biz_logic:
            values = ', '.join([str(v) for v in biz_logic['loan_status_values']])
            content += f"<h3>Loan Status</h3><p>Valid values: {values}</p>"
        
        if 'loan_amount_range' in biz_logic:
            lr = biz_logic['loan_amount_range']
            content += f"<h3>Loan Amount Range</h3><p>Min: ${lr['min']:,.0f}, Max: ${lr['max']:,.0f}</p>"
        
        if 'interest_rate_range' in biz_logic:
            ir = biz_logic['interest_rate_range']
            content += f"<h3>Interest Rate Range</h3><p>Min: {ir['min']:.2f}%, Max: {ir['max']:.2f}%</p>"
        
        content += "</div>"
        return content
    
    def _get_warnings_section(self):
        """Get warnings section."""
        warnings = self.validator.warnings
        
        if not warnings:
            return """
        <div class="section">
            <h2>Warnings & Issues</h2>
            <div class="info">✓ No warnings or issues found</div>
        </div>
"""
        
        warning_items = '\n'.join([f"<li>{escape(w)}</li>" for w in warnings])
        
        return f"""
        <div class="section">
            <h2>Warnings & Issues</h2>
            <div class="warning-box">
                <strong>Found {len(warnings)} issue(s):</strong>
                <ul>
                    {warning_items}
                </ul>
            </div>
        </div>
"""
    
    def _get_footer(self):
        """Get HTML footer."""
        return """
    </div>
    <footer>
        <p>This report was automatically generated by the Data Validation Pipeline</p>
        <p>For issues or questions, please contact the data engineering team</p>
    </footer>
</body>
</html>
"""


# ============================================================================
# CSV STATISTICS EXPORT
# ============================================================================

def export_statistics_csv(validator, output_path):
    """Export detailed statistics to CSV."""
    logger.info(f"Exporting detailed statistics to CSV...")
    
    stats_data = []
    
    # Numeric columns stats
    for col, stats in validator.validation_results.get('numeric_columns', {}).items():
        stats_data.append({
            'column': col,
            'type': 'numeric',
            'unique_values': 'N/A',
            'min': stats.get('min'),
            'max': stats.get('max'),
            'mean': stats.get('mean'),
            'std_dev': stats.get('std'),
            'null_count': stats.get('null_count')
        })
    
    # Categorical columns stats
    for col, stats in validator.validation_results.get('categorical_columns', {}).items():
        stats_data.append({
            'column': col,
            'type': 'categorical',
            'unique_values': stats['unique_count'],
            'min': 'N/A',
            'max': 'N/A',
            'mean': 'N/A',
            'std_dev': 'N/A',
            'null_count': 'N/A'
        })
    
    if stats_data:
        stats_df = pd.DataFrame(stats_data)
        stats_df.to_csv(output_path, index=False)
        logger.info(f"✓ Statistics exported to {output_path}")
    else:
        logger.warning("No statistics to export")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Execute the validation pipeline."""
    logger.info("="*70)
    logger.info("DATA VALIDATION REPORT - LOAN PORTFOLIO RISK MONITORING")
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70)
    
    # Check if input file exists
    if not Path(INPUT_CSV).exists():
        logger.error(f"✗ Input file not found: {INPUT_CSV}")
        return False
    
    try:
        # Load data
        logger.info(f"\nLoading data from {INPUT_CSV}...")
        df = pd.read_csv(INPUT_CSV)
        logger.info(f"✓ Data loaded: {len(df)} rows, {len(df.columns)} columns")
        
        # Run validation
        validator = DataValidator(df)
        validator.validate_all()
        
        # Generate HTML report
        reporter = ReportGenerator(validator)
        reporter.generate_html_report(OUTPUT_REPORT)
        
        # Export statistics
        export_statistics_csv(validator, OUTPUT_STATS)
        
        # Print summary
        summary = validator.get_summary()
        logger.info("\n" + "="*70)
        logger.info("VALIDATION SUMMARY")
        logger.info("="*70)
        logger.info(f"Status: {summary['status']}")
        logger.info(f"Total Rows: {summary['total_rows']}")
        logger.info(f"Total Columns: {summary['total_columns']}")
        logger.info(f"Columns with Nulls: {summary['null_columns']}")
        logger.info(f"Duplicate Rows: {summary['duplicate_rows']}")
        logger.info(f"Warnings: {summary['warnings']}")
        logger.info("="*70)
        logger.info("✓ VALIDATION COMPLETED SUCCESSFULLY")
        logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*70)
        logger.info(f"\n📊 View the report: {OUTPUT_REPORT}")
        
        return True
    
    except Exception as e:
        logger.error(f"✗ ERROR during validation: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    success = main()
    import sys
    sys.exit(0 if success else 1)
