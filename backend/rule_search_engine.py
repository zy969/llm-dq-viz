import re
import json
from datetime import datetime
from typing import List, Dict, Any, Union

class RuleSearchEngine:
    def __init__(self, data_processor):
        """Initialize the rule search engine.

        Args:
            data_processor: DataProcessor instance used for database operations.
        """
        self.data_processor = data_processor
        self.table_name = data_processor.table_name
        self.conn = data_processor.conn

    def get_available_columns(self):
        """Retrieve available columns and their type information."""
        try:
            if self.conn is None:
                return {"error": "Database not connected"}
            
            columns_info = self.conn.execute(f"PRAGMA table_info({self.table_name})").fetchall()
            columns_data = []
            
            for col in columns_info:
                col_name = col[1]
                col_type = col[2].upper()
                
                # Determine column type
                if any(t in col_type for t in ['BIGINT', 'INTEGER', 'SMALLINT', 'TINYINT', 'DECIMAL', 'DOUBLE', 'FLOAT', 'REAL']):
                    data_type = 'numeric'
                elif any(t in col_type for t in ['DATE', 'TIMESTAMP', 'TIME']):
                    data_type = 'datetime'
                else:
                    data_type = 'string'
                
                # Get sample values for the column
                sample_values = self.conn.execute(
                    f'SELECT DISTINCT "{col_name}" FROM {self.table_name} WHERE "{col_name}" IS NOT NULL LIMIT 5'
                ).fetchall()
                
                columns_data.append({
                    'name': col_name,
                    'type': data_type,
                    'sql_type': col_type,
                    'sample_values': [str(val[0]) for val in sample_values]
                })
            
            return {"columns": columns_data}
        except Exception as e:
            return {"error": f"Failed to retrieve column information: {str(e)}"}

    def build_sql_condition(self, rules: List[Dict[str, Any]]) -> str:
        """Build SQL WHERE conditions based on provided rules.

        Args:
            rules: A list of rules, each containing field, operator, value, and optionally value2.

        Returns:
            str: SQL WHERE condition string.
        """
        conditions = []
        
        for rule in rules:
            field = rule.get('field')
            operator = rule.get('operator')
            value = rule.get('value')
            value2 = rule.get('value2')  # Used for BETWEEN operation
            
            if not field or not operator:
                continue
            
            # Build a single condition
            condition = self._build_single_condition(field, operator, value, value2)
            if condition:
                conditions.append(condition)
        
        return " AND ".join(conditions) if conditions else "1=1"
    
    def _build_single_condition(self, field: str, operator: str, value: Any, value2: Any = None) -> str:
        """Build a single SQL condition."""
        field_escaped = f'"{field}"'
        
        try:
            if operator == '>':
                return f"{field_escaped} > {self._format_value(value)}"
            elif operator == '<':
                return f"{field_escaped} < {self._format_value(value)}"
            elif operator == '>=':
                return f"{field_escaped} >= {self._format_value(value)}"
            elif operator == '<=':
                return f"{field_escaped} <= {self._format_value(value)}"
            elif operator == '=':
                return f"{field_escaped} = {self._format_value(value)}"
            elif operator == '!=':
                return f"{field_escaped} != {self._format_value(value)}"
            elif operator == 'between':
                if value2 is not None:
                    return f"{field_escaped} BETWEEN {self._format_value(value)} AND {self._format_value(value2)}"
            elif operator == 'contains':
                return f"{field_escaped} LIKE '%{self._escape_like_value(str(value))}%'"
            elif operator == 'not_contains':
                return f"{field_escaped} NOT LIKE '%{self._escape_like_value(str(value))}%'"
            elif operator == 'starts_with':
                return f"{field_escaped} LIKE '{self._escape_like_value(str(value))}%'"
            elif operator == 'ends_with':
                return f"{field_escaped} LIKE '%{self._escape_like_value(str(value))}'"
            elif operator == 'regex':
                return f"regexp_matches({field_escaped}, '{self._escape_regex(str(value))}')"
            elif operator == 'length_gt':
                return f"LENGTH({field_escaped}) > {int(value)}"
            elif operator == 'length_lt':
                return f"LENGTH({field_escaped}) < {int(value)}"
            elif operator == 'length_eq':
                return f"LENGTH({field_escaped}) = {int(value)}"
            elif operator == 'is_null':
                return f"{field_escaped} IS NULL"
            elif operator == 'is_not_null':
                return f"{field_escaped} IS NOT NULL"
            elif operator == 'before':
                return f"{field_escaped} < DATE '{value}'"
            elif operator == 'after':
                return f"{field_escaped} > DATE '{value}'"
            elif operator == 'on_date':
                return f"DATE({field_escaped}) = DATE '{value}'"
            
        except Exception as e:
            print(f"构建条件时出错: {e}")
            return ""
        
        return ""
    
    def _format_value(self, value: Any) -> str:
        """Format a value for use in an SQL query."""
        if value is None:
            return "NULL"
        elif isinstance(value, str):
            # Escape single quotes
            escaped_value = value.replace("'", "''")
            return f"'{escaped_value}'"
        elif isinstance(value, (int, float)):
            return str(value)
        else:
            escaped_value = str(value).replace("'", "''")
            return f"'{escaped_value}'"
    
    def _escape_like_value(self, value: str) -> str:
        """Escape special characters in a LIKE operation."""
        return value.replace("'", "''").replace("%", "\\%").replace("_", "\\_")
    
    def _escape_regex(self, pattern: str) -> str:
        """Escape special characters in a regular expression."""
        return pattern.replace("'", "''")
    
    def search(self, rules: List[Dict[str, Any]], limit: int = 1000, offset: int = 0) -> Dict[str, Any]:
        """Execute a search query.

        Args:
            rules: A list of search rules.
            limit: Maximum number of records to return. None means no limit.
            offset: Offset for pagination.

        Returns:
            dict: Search results.
        """

        try:
            if self.conn is None:
                return {"error": "Database not connected"}
            
            # Build WHERE condition
            where_condition = self.build_sql_condition(rules)
            
            # Build SQL queries
            count_sql = f"SELECT COUNT(*) FROM {self.table_name} WHERE {where_condition}"
            
            if limit is None:
                # Unlimited query, used for export
                data_sql = f"SELECT * FROM {self.table_name} WHERE {where_condition}"
            else:
                data_sql = f"SELECT * FROM {self.table_name} WHERE {where_condition} LIMIT {limit} OFFSET {offset}"
            
            # Execute count query
            total_count = self.conn.execute(count_sql).fetchone()[0]
            
            if total_count == 0:
                return {
                    "success": True,
                    "total_count": 0,
                    "page_count": 0,
                    "current_page": 1,
                    "data": [],
                    "sql_query": data_sql,
                    "applied_rules": rules
                }
            
            # Retrieve data
            result_df = self.conn.execute(data_sql).fetchdf()
            data = json.loads(result_df.to_json(orient='records'))
            
            # Calculate pagination info
            if limit is None:
                page_count = 1
                current_page = 1
            else:
                page_count = (total_count + limit - 1) // limit
                current_page = (offset // limit) + 1
            
            return {
                "success": True,
                "total_count": total_count,
                "page_count": page_count,
                "current_page": current_page,
                "data": data,
                "sql_query": data_sql,
                "applied_rules": rules
            }
            
        except Exception as e:
            return {"error": f"Search execution failed: {str(e)}"}

    def get_field_statistics(self, field: str, rules: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get statistics for a specific field within the current search results.

        Args:
            field: Field name.
            rules: Current search rules (optional).

        Returns:
            dict: Field statistics.
        """
        try:
            if self.conn is None:
                return {"error": "Database not connected"}
            
            field_escaped = f'"{field}"'
            
            # Build WHERE condition
            where_condition = "1=1"
            if rules:
                where_condition = self.build_sql_condition(rules)
            
            # Basic statistics
            stats = {}
            
            # Non-null value count
            non_null_count = self.conn.execute(
                f"SELECT COUNT({field_escaped}) FROM {self.table_name} WHERE {where_condition}"
            ).fetchone()[0]
            
            # Null value count
            null_count = self.conn.execute(
                f"SELECT COUNT(*) - COUNT({field_escaped}) FROM {self.table_name} WHERE {where_condition}"
            ).fetchone()[0]
            
            stats['non_null_count'] = non_null_count
            stats['null_count'] = null_count
            stats['total_count'] = non_null_count + null_count

             # Unique value count
            unique_count = self.conn.execute(
                f"SELECT COUNT(DISTINCT {field_escaped}) FROM {self.table_name} "
                f"WHERE {where_condition} AND {field_escaped} IS NOT NULL"
            ).fetchone()[0]
            stats['unique_count'] = unique_count
            
            # Get field type from table schema
            field_info = self.conn.execute(f"PRAGMA table_info({self.table_name})").fetchall()
            field_type = None
            for col in field_info:
                if col[1] == field:
                    field_type = col[2].upper()
                    break
            
            # Numeric field statistics
            if field_type and any(t in field_type for t in [
                'BIGINT', 'INTEGER', 'SMALLINT', 'TINYINT', 'DECIMAL', 'DOUBLE', 'FLOAT', 'REAL'
            ]):
                numeric_stats = self.conn.execute(
                    f"""SELECT 
                        MIN({field_escaped}) as min_val,
                        MAX({field_escaped}) as max_val,
                        AVG({field_escaped}) as avg_val,
                        MEDIAN({field_escaped}) as median_val
                    FROM {self.table_name} 
                    WHERE {where_condition} AND {field_escaped} IS NOT NULL"""
                ).fetchone()
                
                if numeric_stats:
                    stats['min_value'] = numeric_stats[0]
                    stats['max_value'] = numeric_stats[1]
                    stats['avg_value'] = numeric_stats[2]
                    stats['median_value'] = numeric_stats[3]
            
            # Text field statistics
            else:
                # Most common values
                top_values = self.conn.execute(
                    f"""SELECT {field_escaped}, COUNT(*) as count 
                    FROM {self.table_name} 
                    WHERE {where_condition} AND {field_escaped} IS NOT NULL 
                    GROUP BY {field_escaped} 
                    ORDER BY count DESC 
                    LIMIT 10"""
                ).fetchall()
                
                stats['top_values'] = [
                    {'value': val[0], 'count': val[1]} for val in top_values
                ]
          
                # 长度统计
                length_stats = self.conn.execute(
                    f"""SELECT 
                        MIN(LENGTH({field_escaped})) as min_length,
                        MAX(LENGTH({field_escaped})) as max_length,
                        AVG(LENGTH({field_escaped})) as avg_length
                    FROM {self.table_name} 
                    WHERE {where_condition} AND {field_escaped} IS NOT NULL"""
                ).fetchone()
                
                if length_stats:
                    stats['min_length'] = length_stats[0]
                    stats['max_length'] = length_stats[1]
                    stats['avg_length'] = length_stats[2]
            
            return {"success": True, "statistics": stats, "field_type": field_type}
            
        except Exception as e:
            return {"error": f"获取字段统计失败: {str(e)}"}
    
    def export_search_results(self, rules: List[Dict[str, Any]], format: str = 'csv') -> Dict[str, Any]:
        """Export search results.

        Args:
            rules: Search rules.
            format: Export format ('csv', 'json').

        Returns:
            dict: Export result information.
        """
        try:
            if self.conn is None:
                return {"error": "Database not connected"}
            
            # Build WHERE condition
            where_condition = self.build_sql_condition(rules)
            
            # Retrieve all matching data
            sql = f"SELECT * FROM {self.table_name} WHERE {where_condition}"
            result_df = self.conn.execute(sql).fetchdf()
            
            # Generate file name
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"search_results_{timestamp}"
            
            if format == 'csv':
                file_path = f"data/{filename}.csv"
                result_df.to_csv(file_path, index=False)
                return {
                    "success": True,
                    "file_path": file_path,
                    "record_count": len(result_df),
                    "filename": f"{filename}.csv"
                }
            elif format == 'json':
                file_path = f"data/{filename}.json"
                result_df.to_json(file_path, orient='records', indent=2)
                return {
                    "success": True,
                    "file_path": file_path,
                    "record_count": len(result_df),
                    "filename": f"{filename}.json"
                }
            else:
                return {"error": "Unsupported export format"}
                
        except Exception as e:
            return {"error": f"Export failed: {str(e)}"}
