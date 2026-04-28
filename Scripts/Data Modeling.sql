SELECT TOP 5 * FROM LoanData;

SELECT COUNT(loan_ids) FROM LoanData;

SELECT COUNT(*) FROM LoanData;

SELECT DISTINCT COUNT(Loan_ids) FROM LoanData;

SELECT DISTINCT COUNT(member_id) FROM LoanData;

SELECT DISTINCT COUNT(issue_d) FROM LoanData;

-- Data Modeling: Creating Fact and Dimensional table
CREATE TABLE Fact_loan_performance AS  
( SELECT 
	loan_ids,
	member_id,
	issue_dd AS Issue_date,
	last_pymnt_d AS last_payment_date,
	last_credit_pull_d AS Credit_pull_date,
	loan_amnt AS Loan_Amount,
	funded_amnt AS Funded_Amount,
	Funded_amnt_inv AS Funded_Amount_Investor,
	installment AS Installment_Amount,
	int_rate AS Interest_rate,
	annual_inc AS Borrower_Annual_income,
	dti AS dti,
	revol_bal,
	total_acc AS Total_acc_lines,
	out_prncp,
	total_pymnt AS total_payment,
	total_rec_prncp,
	total_rec_int,
	total_rec_late_fee,
	recoveries,
	collection_recovery_fee,
	last_pymnt_amnt as Last_payment_amount
FROM LoanData
);

WITH cte1 AS (
SELECT 
	loan_ids,
	member_id,
	issue_dd AS Issue_date,
	last_pymnt_d AS last_payment_date,
	last_credit_pull_d AS Credit_pull_date,
	loan_amnt AS Loan_Amount,
	funded_amnt AS Funded_Amount,
	Funded_amnt_inv AS Funded_Amount_Investor,
	installment AS Installment_Amount,
	int_rate AS Interest_rate,
	annual_inc AS Borrower_Annual_income,
	dti AS dti,
	revol_bal,
	total_acc AS Total_acc_lines,
	out_prncp,
	total_pymnt AS total_payment,
	total_rec_prncp,
	total_rec_int,
	total_rec_late_fee,
	recoveries,
	collection_recovery_fee,
	last_pymnt_amnt as Last_payment_amount
FROM LoanData

)
SELECT * 
INTO Fact_loan_performance
FROM cte1;

SELECT TOP 10 * FROM Fact_loan_performance;


----------------------------------------------------------------------
--- Modifying the Fact_loan_performance table to add primary Key
ALTER TABLE Fact_loan_performance
ADD CONSTRAINT pk_id PRIMARY KEY (loan_ids);

---------------------------------------------------------------------
-- CREATING DIMENSIONAL TABLE DIM_DATE
SELECT 
	issue_dd AS Issue_date,
	last_pymnt_d,
	earliest_cr_line,
	YEAR(issue_dd) AS Issue_year,
	MONTH(issue_dd) AS issue_month,
	DATENAME(MONTH,issue_dd) AS Month_Name,
	DATEPART(quarter,issue_dd) AS Quarters
FROM LoanData
ORDER BY Quarters DESC;



------------------------------------------------------------------
-- Getting an understanding of the earliest credit line:: Min 1949
SELECT MIN(earliest_cr_line) FROM LoanData;
-------------------------------------------------------------------

--- Creating a Date Dim from the generated date series.
WITH CTE1 AS (
SELECT DATEADD(day, value, '2000-01-01') AS date_column
FROM GENERATE_SERIES(0, DATEDIFF(day, '2000-01-01', '2027-01-10'))
),cte2 AS (
SELECT	
	date_column AS date_pk,
	CAST(date_column AS DATE) as Full_date,
	YEAR(date_column) AS Issue_year,
	MONTH(date_column) AS issue_month,
	DATENAME(MONTH,date_column) AS Month_Name,
	DATEPART(quarter,date_column) AS Quarters
FROM CTE1 )
SELECT * 
INTO Date_Dim
FROM cte2;
--  --------------------------------------------------------------------
------------------------------------------------------------------------
SELECT * FROM Date_Dim;

-- CREATING DIM_BORROWER

WITH dim_borrower AS (
SELECT 
	member_id,
	emp_length AS Employeed_length,
	emp_title AS Employment_Title,
	home_ownership AS Home_ownership,
	verification_status,
	addr_state AS Address_State
FROM LoanData)
select  *
INTO dim_customers
FROM dim_borrower;

SELECT * FROM dim_customers;
----------------------------------------------------------------------------
----------------------------------------------------------------------------
WITH dim_loan AS (
SELECT
	loan_ids,
	term,
	grade,
	sub_grade,
	purpose,
	title 
FROM LoanData)
select *
INTO DIM_loans
FROM dim_loan;

SELECT * FROM dim_loans;
-------------------------------------------------------------------------------
-------------------------------------------------------------------------------

SELECT
	credit_score,
	Credit_history_length,
	delinq_2yrs,
	inq_last_6mths,
	pub_rec,
	pub_rec_bankruptcies,
	open_acc
FROM LoanData;





