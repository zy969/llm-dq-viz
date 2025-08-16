import pandas as pd
import numpy as np
from sklearn.impute import SimpleImputer
import json
import duckdb
import os

# Define upload directory and database file path
UPLOAD_DIR = "data"
DB_FILE = os.path.join(UPLOAD_DIR, "identifier.db")

class DataProcessor:
    def __init__(self, table_name="db01"):
        """Initialize the data processor
        
        Args:
            table_name: DuckDB中的表名
        """
        self.table_name = table_name
        self.conn = None
        self._connect_db()
    
    def _connect_db(self):
        """Connect to DuckDB database"""
        if not os.path.exists(UPLOAD_DIR):
            os.makedirs(UPLOAD_DIR)
        self.conn = duckdb.connect(database=DB_FILE, read_only=False)
    
    def load_csv_to_db(self, file_path):
        """Load CSV data into a DuckDB table"""
        if self.conn is None:
            self._connect_db()
        
        try:
            # Drop the table if it exists
            self.conn.execute(f"DROP TABLE IF EXISTS {self.table_name}")
            # Create table from CSV
            self.conn.execute(f"CREATE TABLE {self.table_name} AS SELECT * FROM read_csv_auto('{file_path}')")
            print(f"Data from {file_path} loaded into table {self.table_name} successfully.")
        except Exception as e:
            print(f"Error loading CSV to DuckDB: {e}")
            raise
    
    def get_basic_info(self):
        """Get basic information of the data (from DuckDB)"""
        if self.conn is None:
            return {"error": "Database not connected"}

        try:
            # Get number of rows and columns
            row_count = self.conn.execute(f"SELECT COUNT(*) FROM {self.table_name}").fetchone()[0]
            columns_info_raw = self.conn.execute(f"PRAGMA table_info({self.table_name})").fetchall()
            # PRAGMA table_info returns: cid, name, type, notnull, dflt_value, pk
            column_count = len(columns_info_raw)
            columns = [col[1] for col in columns_info_raw]
            dtypes = {col[1]: col[2] for col in columns_info_raw}

            # Get missing values information
            missing_values = {}
            missing_percentage = {}
            total_null_cells = 0
            for col_name in columns:
                null_count_result = self.conn.execute(f"SELECT SUM(CASE WHEN \"{col_name}\" IS NULL THEN 1 ELSE 0 END) FROM {self.table_name}").fetchone()
                null_count = null_count_result[0] if null_count_result and null_count_result[0] is not None else 0
                missing_values[col_name] = int(null_count)
                missing_percentage[col_name] = float(null_count / row_count * 100) if row_count > 0 else 0
                total_null_cells += int(null_count)
            
            # Get sample data (first 100 rows)
            sample_data_df = self.conn.execute(f"SELECT * FROM {self.table_name} LIMIT 100").fetchdf()
            sample_data_json = json.loads(sample_data_df.to_json(orient='records'))

            info = {
                "row_count": row_count,
                "column_count": column_count,
                "columns": columns,
                "dtypes": dtypes,
                "missing_values_per_column": missing_values,
                "missing_percentage_per_column": missing_percentage,
                "total_missing_cells": total_null_cells,
                "sample_data": sample_data_json
            }

            # Add statistics for numeric columns 
            # numeric_columns = [col[1] for col in columns_info if col[2].upper() in ['BIGINT', 'DOUBLE', 'DECIMAL', 'FLOAT', 'INTEGER', 'REAL', 'SMALLINT', 'TINYINT']]
            # if len(numeric_columns) > 0:
            #     # For simplicity, using pandas on sample data for now. Can be replaced with SQL queries.
            #     stats_df = self.conn.execute(f"SELECT {', '.join(numeric_columns)} FROM {self.table_name}").fetchdf()
            #     if not stats_df.empty:
            #         info["numeric_stats"] = stats_df.describe().to_dict()
            #     else:
            #         info["numeric_stats"] = {}
            
            # Add statistics for categorical columns
            # categorical_columns = [col[1] for col in columns_info if col[2].upper() in ['VARCHAR', 'TEXT', 'CHAR', 'STRING']]
            # if len(categorical_columns) > 0:
            #     cat_stats = {}
            #     for col in categorical_columns:
            #         # Example: SELECT col, COUNT(*) FROM table_name GROUP BY col ORDER BY COUNT(*) DESC LIMIT 10
            #         # This part can be more complex and might be better handled in specific analysis functions
            #         value_counts_df = self.conn.execute(f"SELECT \"{col}\", COUNT(*) as count FROM {self.table_name} GROUP BY \"{col}\" ORDER BY count DESC LIMIT 10").fetchdf()
            #         if not value_counts_df.empty:
            #             cat_stats[col] = dict(zip(value_counts_df.iloc[:,0], value_counts_df.iloc[:,1]))
            #         else:
            #             cat_stats[col] = {}
            #     info["categorical_stats"] = cat_stats
                
            return info
        except Exception as e:
            print(f"Error getting basic info from DuckDB: {e}")
            return {"error": f"Failed to get basic data info {str(e)}"}
    
    def get_dashboard_counts(self):
        """Get dashboard statistics."""
        if self.conn is None:
            return {"error": "Database not connected"}

        try:
            res = {}

            # Columns meta
            columns_info_raw = self.conn.execute(f"PRAGMA table_info({self.table_name})").fetchall()
            columns = [col[1] for col in columns_info_raw]
            column_types = {col[1]: col[2].upper() for col in columns_info_raw}

            variables = len(columns)
            res["variables"] = variables

            # Row count
            row_count_result = self.conn.execute(f"SELECT COUNT(*) FROM {self.table_name}").fetchone()
            row_count = row_count_result[0] if row_count_result else 0
            res["observations_total_cells"] = row_count * variables  # Total cells in the table
            res["rows"] = row_count

            # Missing cells (total)
            total_null_count = 0
            for column_name in columns:
                query = f'SELECT SUM(CASE WHEN "{column_name}" IS NULL THEN 1 ELSE 0 END) FROM {self.table_name}'
                null_count_result = self.conn.execute(query).fetchone()
                null_count = null_count_result[0] if null_count_result and null_count_result[0] is not None else 0
                total_null_count += int(null_count)
            res["missing_cells"] = total_null_count

            # Database file size
            try:
                if os.path.exists(DB_FILE):
                    file_size_bytes = os.path.getsize(DB_FILE)

                    if file_size_bytes < 1024:
                        res["database_file_size"] = f"{file_size_bytes} B"
                    elif file_size_bytes < 1024 * 1024:
                        res["database_file_size"] = f"{(file_size_bytes / 1024):.2f} KB"
                    elif file_size_bytes < 1024 * 1024 * 1024:
                        res["database_file_size"] = f"{(file_size_bytes / 1024 / 1024):.2f} MB"
                    else:
                        res["database_file_size"] = f"{(file_size_bytes / 1024 / 1024 / 1024):.2f} GB"

                    # Keep raw bytes for future use
                    res["database_file_size_bytes"] = file_size_bytes
                else:
                    res["database_file_size"] = "In-memory database"
            except Exception as e:
                print(f"Could not get database size: {e}")
                res["database_file_size"] = "Unable to get size"

            # Numeric vs categorical columns (approximation)
            numeric_types_duckdb = [
                "BIGINT", "INTEGER", "SMALLINT", "TINYINT", "UBIGINT", "UINTEGER", "HUGEINT",
                "DECIMAL", "DOUBLE", "FLOAT", "REAL"
            ]
            numeric_count = 0
            categorical_count = 0

            for col_name in columns:
                col_type = column_types.get(col_name, "")
                is_numeric = any(num_type in col_type for num_type in numeric_types_duckdb)
                if is_numeric:
                    numeric_count += 1
                else:
                    categorical_count += 1

            res["numeric_column_count"] = numeric_count
            res["categorical_column_count"] = categorical_count

            return res

        except Exception as e:
            print(f"Error in get_dashboard_counts: {e}")
            return {"error": f"Failed to get dashboard statistics: {str(e)}"}

    def get_column_types_summary(self):
        """Get lists of numeric, date, categorical, and other column types."""
        if self.conn is None:
            return {"error": "Database not connected"}
        try:

            columns_info_raw = self.conn.execute(f"PRAGMA table_info({self.table_name})").fetchall()
            numeric_cols = []
            datetime_cols = []
            string_cols = [] # Generic text/categorical
            other_cols = []

            duckdb_numeric_types = ['BIGINT', 'INTEGER', 'SMALLINT', 'TINYINT', 'UBIGINT', 'UINTEGER', 'HUGEINT', 'DECIMAL', 'DOUBLE', 'FLOAT', 'REAL']
            duckdb_datetime_types = ['DATE', 'TIMESTAMP', 'TIME', 'TIMESTAMP WITH TIME ZONE', 'TIMESTAMP_TZ', 'INTERVAL']
            duckdb_string_types = ['VARCHAR', 'TEXT', 'STRING', 'CHAR', 'UUID']

            for col_info in columns_info_raw:
                col_name = col_info[1]
                col_type = col_info[2].upper()
                is_numeric = any(num_type in col_type for num_type in duckdb_numeric_types)
                is_datetime = any(dt_type in col_type for dt_type in duckdb_datetime_types)
                is_string = any(str_type in col_type for str_type in duckdb_string_types)

                if is_numeric:
                    numeric_cols.append(col_name)
                elif is_datetime:
                    datetime_cols.append(col_name)
                elif is_string:
                    string_cols.append(col_name)
                else:
                    other_cols.append(col_name)
            
            return {
                "numeric_columns": numeric_cols,
                "datetime_columns": datetime_cols,
                "string_columns": string_cols,
                "other_columns": other_cols,
                "all_columns": [c[1] for c in columns_info_raw]
            }
        except Exception as e:
            print(f"Error in get_column_types_summary: {e}")
            return {"error": f"获取列类型摘要失败: {str(e)}"}

    def preprocess_data(self):
        """Preprocess the data (this function needs redesign to fit DuckDB or be handled as needed)."""
        
        # Temporarily return a message indicating this function needs reevaluation.
        print("Data preprocessing with DuckDB needs specific design. This function is currently a placeholder.")
        return {"message": "Preprocessing function is being redesigned for DuckDB."}

    def get_processed_info(self):
        """Get information of processed data (currently same as get_basic_info since preprocessing logic is pending)."""
        
        print("get_processed_info called. Returning basic info as preprocessing is a placeholder.")
        return self.get_basic_info()

    def close_connection(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
            print("DuckDB connection closed.")

    def __del__(self):
        """Ensure the connection is closed when the object is destroyed."""
        self.close_connection()
