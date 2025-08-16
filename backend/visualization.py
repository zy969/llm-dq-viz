import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import base64
from io import BytesIO
from scipy import stats
import os

class Visualization:
    def __init__(self, data_processor):
        """初始化可视化模块
        
        Args:
            data_processor: 数据处理器实例, 现在它内部有一个 DuckDB 连接
        """
        self.data_processor = data_processor
        self.conn = self.data_processor.conn # 获取 DuckDB 连接
        self.table_name = self.data_processor.table_name # 获取表名
    
    def generate_all_visualizations(self):
        """生成所有可视化图表"""
        if self.conn is None:
            return {"error": "数据库未连接或数据未加载"}
        
        # 获取列类型信息，供后续多个分析函数使用
        column_summary = self.data_processor.get_column_types_summary()
        if 'error' in column_summary:
            return column_summary # 如果获取列类型失败，则提前返回错误

        result = {
            "missing_values_analysis": self._visualize_missing_values(column_summary),
            "box_diagram_data": self.get_box_diagram_data(column_summary),
            "distributions": self._generate_distributions(column_summary),
            "correlations": self._generate_correlations(column_summary),
            "categorical_analysis": self._analyze_categorical(column_summary),
            # 其他分析后续添加
        }
        return result
    
    def get_box_diagram_data(self, column_summary=None):
        """为数值列准备生成箱线图的数据，类似 main_ref.py /boxDiagram"""
        if self.conn is None:
            return {"error": "数据库未连接"}
        try:
            if column_summary is None: # 如果没有传入，则自己获取
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary
            
            numeric_columns = column_summary.get("numeric_columns", [])
            if not numeric_columns:
                return {"message": "没有可用于生成箱线图的数值列"}

            box_data = {}
            # 为了性能和可读性，限制要获取的列数和数据点数
            # main_ref.py 中 /boxDiagram 限制了 LIMIT 1000
            # 我们也对每个数值列获取最多1000个非空值
            max_cols_for_boxplot = 15 # 限制箱线图的列数
            sample_limit = 1000

            for col_name in numeric_columns[:max_cols_for_boxplot]:
                # DuckDB 不直接支持 percentile_cont, 但可以用 approx_quantile
                # 或者，如果需要精确的百分位数，可以获取数据到 pandas 中计算，但要注意数据量
                # 这里我们选择获取样本数据，让前端 Plotly.js 计算箱线图的统计量
                query = f'SELECT "{col_name}" FROM {self.table_name} WHERE "{col_name}" IS NOT NULL LIMIT {sample_limit}'
                data_values_df = self.conn.execute(query).fetchdf()
                if not data_values_df.empty:
                    box_data[col_name] = data_values_df[col_name].tolist()
                else:
                    box_data[col_name] = []
            
            return {
                "numeric_columns": numeric_columns[:max_cols_for_boxplot],
                "data_for_boxplot": box_data # 每个数值列对应一个值列表
            }

        except Exception as e:
            print(f"Error in get_box_diagram_data: {e}")
            return {"error": f"获取箱线图数据失败: {str(e)}"}
    
    def _visualize_missing_values(self, column_summary=None):
        """可视化缺失值 (从 DuckDB 获取数据)"""
        if self.conn is None:
            return {"error": "数据库未连接"}
        try:
            if column_summary is None:
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary
            
            columns = column_summary.get("all_columns", [])
            if not columns:
                return {"message": "表中没有列"}

            query_parts = []
            for col in columns:
                # DuckDB需要用双引号处理可能包含特殊字符或关键字的列名
                query_parts.append(f"SUM(CASE WHEN \"{col}\" IS NULL THEN 1 ELSE 0 END) AS \"{col}_null_count\"")
            
            query = f"SELECT {', '.join(query_parts)} FROM {self.table_name}"
            
            result_row = self.conn.execute(query).fetchone() # fetchone क्योंकि我们期望一行结果

            if result_row is None:
                return {"message": "Unable to get missing value counts"}

            # 获取总行数用于计算百分比
            total_rows_result = self.conn.execute(f"SELECT COUNT(*) FROM {self.table_name}").fetchone()
            total_rows = total_rows_result[0] if total_rows_result else 0
            if total_rows == 0:
                return {"message": "No data in table", "raw_counts": {}, "raw_percentages": {}}

            missing_counts = {col: (result_row[i] if result_row[i] is not None else 0) for i, col in enumerate(columns)}
            missing_percentages = {col: (count / total_rows) * 100 if total_rows > 0 else 0 for col, count in missing_counts.items()}
            
            # 过滤掉没有缺失值的列
            missing_counts_filtered = {k: v for k, v in missing_counts.items() if v > 0}
            missing_percentages_filtered = {k: v for k, v in missing_percentages.items() if v > 0}
            
            if not missing_counts_filtered:
                return {"message": "No missing values in data", "raw_counts": missing_counts, "raw_percentages": missing_percentages, "count_chart": None, "percentage_chart": None}

            # 准备数据给 Plotly (与之前类似，但数据源变了)
            missing_df = pd.DataFrame(list(missing_counts_filtered.items()), columns=['Feature', 'Missing Count']).sort_values(by='Missing Count', ascending=False)
            missing_percent_df = pd.DataFrame(list(missing_percentages_filtered.items()), columns=['Feature', 'Missing Percentage (%)']).sort_values(by='Missing Percentage (%)', ascending=False)
            
            # 缺失值条形图
            fig_count = px.bar(
                missing_df,
                x='Feature', 
                y='Missing Count',
                labels={'x': 'Feature', 'y': 'Missing Count'},
                title="Missing Values by Feature",
                color='Missing Count',
                color_continuous_scale='Viridis'
            )
            
            # 缺失值百分比
            fig_percent = px.bar(
                missing_percent_df,
                x='Feature', 
                y='Missing Percentage (%)',
                labels={'x': 'Feature', 'y': 'Missing Percentage (%)'},
                title="Missing Values Percentage by Feature",
                color='Missing Percentage (%)',
                color_continuous_scale='Viridis'
            )
            
            return {
                "count_chart": self._fig_to_json(fig_count),
                "percentage_chart": self._fig_to_json(fig_percent),
                "raw_counts": missing_counts_filtered,
                "raw_percentages": missing_percentages_filtered
            }
            
        except Exception as e:
            print(f"Error visualizing missing values from DuckDB: {e}")
            return {"error": f"Failed to visualize missing values: {str(e)}"}
    
    def _generate_distributions(self, column_summary=None):
        """生成数值特征的分布图 (直方图和箱线图组合)"""
        if self.conn is None:
            return {"error": "Database not connected"}
        try:
            if column_summary is None:
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary

            numeric_columns = column_summary.get("numeric_columns", [])
            if not numeric_columns:
                return {"message": "No numeric columns available for distribution analysis"}

            distributions = {}
            max_cols_for_dist = 10 # 限制列数
            sample_limit = 1000

            for col_name in numeric_columns[:max_cols_for_dist]:
                # 从DuckDB获取样本数据
                query = f'SELECT "{col_name}" FROM {self.table_name} WHERE "{col_name}" IS NOT NULL LIMIT {sample_limit}'
                sample_df_col = self.conn.execute(query).fetchdf()

                if not sample_df_col.empty:
                    # 确保数据是Python原生类型，避免序列化问题
                    data_values = sample_df_col[col_name].astype(float).tolist()
                    
                    # 手动创建图表以确保数据格式正确
                    fig = go.Figure()
                    
                    # 添加直方图
                    fig.add_trace(go.Histogram(
                        x=data_values,
                        name="Distribution",
                        opacity=0.7,
                        nbinsx=30
                    ))
                    
                    # 添加箱线图作为边缘图
                    fig.add_trace(go.Box(
                        x=data_values,
                        name="Box Plot",
                        yaxis="y2",
                        boxpoints="outliers"
                    ))
                    
                    # 更新布局
                    fig.update_layout(
                        title=f"Distribution of {col_name} (based on up to {sample_limit} samples)",
                        xaxis_title=col_name,
                        yaxis_title="Frequency",
                        yaxis2=dict(
                            title="Box Plot",
                            overlaying="y",
                            side="right",
                            showgrid=False
                        ),
                        template="plotly_white",
                        showlegend=True,
                        height=400
                    )
                    
                    distributions[col_name] = self._fig_to_json(fig)
                else:
                    distributions[col_name] = {"message": f"Column {col_name} has insufficient data or all NULL values"}
            
            if not distributions:
                 return {"message": "Unable to generate distribution plots for any numeric columns"}
            return distributions
        except Exception as e:
            print(f"Error in _generate_distributions: {e}")
            return {"error": f"Failed to generate distribution plots: {str(e)}"}
    
    def _generate_correlations(self, column_summary=None):
        """生成数值特征的相关性热图和原始相关矩阵数据"""
        if self.conn is None:
            return {"error": "Database not connected"}
        try:
            if column_summary is None:
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary

            numeric_columns = column_summary.get("numeric_columns", [])
            if len(numeric_columns) < 2: 
                return {"message": "At least two numeric columns are required to calculate correlations"}

            # 限制用于相关性分析的列数和样本数，以提高性能
            # 注意：我们限制样本数为2000是为了提高计算速度和稳定性，对于大型数据集这是一个合理的折衷
            max_cols_for_corr = 15  # 减少列数以简化图表
            sample_limit_for_corr = 2000 # 合理的样本量已足够计算准确的相关性
            
            selected_numeric_cols = numeric_columns[:max_cols_for_corr]
            
            # 构建查询以获取所有选定数值列的数据
            cols_to_select_str = ", ".join([f'"{col}"' for col in selected_numeric_cols])
            query = f"SELECT {cols_to_select_str} FROM {self.table_name} LIMIT {sample_limit_for_corr}"
            
            numeric_df = self.conn.execute(query).fetchdf()
            
            if numeric_df.empty or numeric_df.shape[1] < 2:
                return {"message": "Insufficient numeric data to calculate correlations"}

            # 过滤掉含有NaN或无限值的列，这些可能导致相关性计算失败
            numeric_df = numeric_df.select_dtypes(include=['number'])
            numeric_df = numeric_df.replace([np.inf, -np.inf], np.nan)
            
            # 只保留有足够非缺失值的列
            valid_cols = numeric_df.columns[numeric_df.notna().sum() > 10]
            if len(valid_cols) < 2:
                return {"message": "Insufficient valid numeric data to calculate correlations"}
            
            numeric_df = numeric_df[valid_cols]
            
            # 计算相关系数
            corr_matrix = numeric_df.corr().round(2) # 四舍五入到两位小数
            
            # 确保没有NaN值
            corr_matrix = corr_matrix.fillna(0)
            
            # 手动创建热力图数据，确保数据格式正确
            feature_names = corr_matrix.columns.tolist()
            
            # 创建热力图 - 使用 go.Heatmap 而不是 px.imshow 以确保数据格式正确
            fig_heatmap = go.Figure(data=go.Heatmap(
                z=corr_matrix.values.tolist(),  # 确保是列表格式
                x=feature_names,
                y=feature_names,
                colorscale='RdBu_r',
                zmin=-1,
                zmax=1,
                text=corr_matrix.values.round(2),  # 显示数值
                texttemplate="%{text}",
                textfont={"size": 10},
                hoverongaps=False,
                hovertemplate='<b>%{y}</b> vs <b>%{x}</b><br>Correlation: %{z:.2f}<extra></extra>'
            ))
            
            # 改进布局配置，确保足够大的显示区域
            num_features = len(corr_matrix.columns)
            dynamic_size = max(500, min(800, num_features * 50))  # 根据特征数量动态调整大小
            
            fig_heatmap.update_layout(
                title=f"Correlation Heatmap (based on {sample_limit_for_corr} samples)",
                height=dynamic_size,
                width=dynamic_size,
                xaxis_title="Features",
                yaxis_title="Features",
                xaxis=dict(
                    tickangle=45,
                    side='bottom'
                ),
                yaxis=dict(
                    tickangle=0
                ),
                margin=dict(l=120, r=50, t=80, b=120),
                font=dict(size=10)
            )
            
            # 转换为前端可用的格式
            return {
                "heatmap_chart": self._fig_to_json(fig_heatmap),
                "correlation_matrix": {
                    "index": corr_matrix.index.tolist(),
                    "columns": corr_matrix.columns.tolist(),
                    "data": corr_matrix.values.tolist()
                }
            }

        except Exception as e:
            print(f"Error in _generate_correlations: {e}")
            return {"error": f"Failed to generate correlation analysis: {str(e)}"}
    
    def _analyze_categorical(self, column_summary=None):
        """分析分类特征"""
        if self.conn is None:
            return {"error": "Database not connected"}
        try:
            if column_summary is None:
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary

            categorical_columns = column_summary.get("string_columns", [])
            if not categorical_columns:
                return {"message": "No categorical/string columns available for analysis"}

            analysis_results = {}
            max_cols_to_analyze = 10 
            top_n_values = 10      

            for col_name in categorical_columns[:max_cols_to_analyze]:
                query = f'''
                    SELECT "{col_name}", COUNT(*) as count 
                    FROM {self.table_name} 
                    WHERE "{col_name}" IS NOT NULL
                    GROUP BY "{col_name}" 
                    ORDER BY count DESC 
                    LIMIT {top_n_values}
                '''
                value_counts_df = self.conn.execute(query).fetchdf()

                if not value_counts_df.empty:
                    fig = px.bar(
                        value_counts_df, 
                        x=col_name, 
                        y='count',
                        title=f'Top {top_n_values} Values Distribution for {col_name}',
                        labels={col_name: col_name, 'count': 'Frequency'},
                        color='count',
                        color_continuous_scale='Viridis'
                    )
                    analysis_results[col_name] = {
                        "bar_chart": self._fig_to_json(fig),
                        "top_values": json.loads(value_counts_df.to_json(orient="records"))
                    }
                else:
                    analysis_results[col_name] = {"message": f"Column {col_name} has insufficient data, all NULL values, or only unique values"} 
            
            if not analysis_results:
                return {"message": "Unable to generate analysis charts for any categorical columns"}
            return analysis_results
        except Exception as e:
            print(f"Error in _analyze_categorical: {e}")
            return {"error": f"Failed to analyze categorical features: {str(e)}"}
    
    def analyze_time_series(self, date_field, value_field=None, interval='month'):
        """分析时间序列数据
        
        Args:
            date_field: 日期/时间字段名
            value_field: 要分析的数值字段名，如果为None则尝试分析所有数值字段
            interval: 时间聚合间隔，可选 'day', 'week', 'month', 'quarter', 'year'
            
        Returns:
            包含时间序列分析结果的字典
        """
        if self.conn is None:
            return {"error": "数据库未连接"}
            
        try:
            # 验证字段是否存在
            column_summary = self.data_processor.get_column_types_summary()
            if 'error' in column_summary:
                return column_summary
                
            all_columns = column_summary.get("all_columns", [])
            if date_field not in all_columns:
                return {"error": f"Date field '{date_field}' does not exist"}
                
            # 检查日期字段类型
            datetime_columns = column_summary.get("datetime_columns", [])
            
            # 如果日期字段不在已识别的日期时间字段中，尝试进行转换
            if date_field not in datetime_columns:
                # 使用DuckDB的日期解析函数尝试将字段转换为日期
                try:
                    sample_query = f'SELECT "{date_field}" FROM {self.table_name} WHERE "{date_field}" IS NOT NULL LIMIT 5'
                    sample_df = self.conn.execute(sample_query).fetchdf()
                    
                    if sample_df.empty:
                        return {"error": f"Date field '{date_field}' has no valid data"}
                    
                    # 尝试解析为日期格式
                    try_date_query = f'''
                        SELECT TRY_CAST("{date_field}" AS DATE) AS date_value
                        FROM {self.table_name}
                        WHERE TRY_CAST("{date_field}" AS DATE) IS NOT NULL
                        LIMIT 5
                    '''
                    date_sample = self.conn.execute(try_date_query).fetchdf()
                    
                    if date_sample.empty:
                        return {"error": f"Field '{date_field}' cannot be converted to date type"}
                        
                except Exception as e:
                    return {"error": f"Error validating date field: {str(e)}"}
        
            # 确定要分析的数值字段
            numeric_columns = column_summary.get("numeric_columns", [])
            
            if value_field:
                if value_field not in all_columns:
                    return {"error": f"Value field '{value_field}' does not exist"}
                if value_field not in numeric_columns:
                    return {"error": f"Field '{value_field}' is not numeric type"}
                fields_to_analyze = [value_field]
            else:
                # 如果未指定数值字段，使用所有数值字段（最多5个，避免过多分析）
                fields_to_analyze = numeric_columns[:5]
            
            if not fields_to_analyze:
                return {"error": "No numeric fields available for time series analysis"}
            
            # 定义时间间隔的DuckDB日期提取函数
            interval_functions = {
                'day': f'CAST("{date_field}" AS DATE)',
                'week': f'DATE_TRUNC(\'week\', CAST("{date_field}" AS DATE))',
                'month': f'DATE_TRUNC(\'month\', CAST("{date_field}" AS DATE))',
                'quarter': f'DATE_TRUNC(\'quarter\', CAST("{date_field}" AS DATE))',
                'year': f'DATE_TRUNC(\'year\', CAST("{date_field}" AS DATE))'
            }
            
            if interval not in interval_functions:
                return {"error": f"Invalid time interval '{interval}', supported intervals are: {', '.join(interval_functions.keys())}"}
                
            interval_func = interval_functions[interval]
            
            # 保存各个数值字段的分析结果
            result = {
                "date_field": date_field,
                "interval": interval,
                "series": {}
            }
            
            for field in fields_to_analyze:
                # 按时间间隔聚合数据
                query = f'''
                    SELECT
                        {interval_func} AS time_point,
                        COUNT(*) AS count,
                        AVG("{field}") AS avg_value,
                        MIN("{field}") AS min_value,
                        MAX("{field}") AS max_value,
                        STDDEV("{field}") AS std_value
                    FROM {self.table_name}
                    WHERE "{field}" IS NOT NULL
                    AND TRY_CAST("{date_field}" AS DATE) IS NOT NULL
                    GROUP BY time_point
                    ORDER BY time_point
                '''
                
                try:
                    time_series_df = self.conn.execute(query).fetchdf()
                    
                    if time_series_df.empty:
                        result["series"][field] = {
                            "message": f"No valid time series data available for analyzing '{field}'"
                        }
                        continue
                    
                    # 转换时间点为字符串，以便JSON序列化
                    time_series_df['time_point'] = time_series_df['time_point'].astype(str)
                        
                    # 创建时间序列折线图
                    fig = go.Figure()
                    
                    # 添加平均值折线
                    fig.add_trace(go.Scatter(
                        x=time_series_df['time_point'],
                        y=time_series_df['avg_value'],
                        mode='lines+markers',
                        name=f'{field} Average',
                        line=dict(color='blue', width=2)
                    ))
                    
                    # 添加最大值和最小值范围
                    fig.add_trace(go.Scatter(
                        x=time_series_df['time_point'],
                        y=time_series_df['max_value'],
                        mode='lines',
                        name=f'{field} Max',
                        line=dict(color='rgba(0,100,80,0.2)', width=1, dash='dash')
                    ))
                    
                    fig.add_trace(go.Scatter(
                        x=time_series_df['time_point'],
                        y=time_series_df['min_value'],
                        mode='lines',
                        name=f'{field} Min',
                        line=dict(color='rgba(0,100,80,0.2)', width=1, dash='dash'),
                        fill='tonexty'  # 填充最大值和最小值之间的区域
                    ))
                    
                    # 更新布局
                    interval_display = {
                        'day': 'Daily',
                        'week': 'Weekly', 
                        'month': 'Monthly',
                        'quarter': 'Quarterly',
                        'year': 'Yearly'
                    }
                    fig.update_layout(
                        title=f"{field} Trend Over Time ({interval_display.get(interval, interval)} Aggregation)",
                        xaxis_title="Time",
                        yaxis_title=field,
                        hovermode="x unified",
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                    )
                    
                    # 针对不同时间间隔调整x轴刻度显示
                    if interval in ['day', 'week']:
                        fig.update_xaxes(tickangle=45)
                    
                    # 计算变化率和趋势
                    trends = self._analyze_time_series_trends(time_series_df, 'avg_value')
                    
                    # 添加季节性分析（如果数据点足够）
                    seasonality = None
                    if len(time_series_df) >= 12 and interval in ['day', 'week', 'month']:
                        seasonality = self._analyze_seasonality(time_series_df, 'avg_value', interval)
                    
                    # 保存结果
                    result["series"][field] = {
                        "chart": self._fig_to_json(fig),
                        "data_points": len(time_series_df),
                        "time_range": {
                            "start": time_series_df['time_point'].iloc[0],
                            "end": time_series_df['time_point'].iloc[-1]
                        },
                        "trends": trends,
                        "seasonality": seasonality,
                        "raw_data": json.loads(time_series_df.to_json(orient="records"))
                    }
                    
                except Exception as e:
                    print(f"Error analyzing time series for field '{field}': {e}")
                    result["series"][field] = {
                        "error": f"Error analyzing time series: {str(e)}"
                    }
            
            return result
            
        except Exception as e:
            print(f"Error in analyze_time_series: {e}")
            return {"error": f"Failed to analyze time series: {str(e)}"}
    
    def _analyze_time_series_trends(self, df, value_column):
        """分析时间序列的趋势"""
        try:
            # 计算总体变化
            first_value = df[value_column].iloc[0]
            last_value = df[value_column].iloc[-1]
            
            if first_value == 0:
                total_change_pct = float('inf') if last_value > 0 else float('-inf') if last_value < 0 else 0
            else:
                total_change_pct = (last_value - first_value) / first_value * 100
            
            # 简单线性回归
            x = np.arange(len(df))
            y = df[value_column].values
            
            # 移除无效值
            mask = ~np.isnan(y)
            x = x[mask]
            y = y[mask]
            
            if len(x) < 2:
                return {
                    "total_change": float(last_value - first_value),
                    "total_change_percentage": float(total_change_pct),
                    "trend": "Data points insufficient for trend analysis"
                }
            
            slope, intercept = np.polyfit(x, y, 1)
            
            # 确定趋势方向
            if slope > 0.01:  # 正斜率（上升趋势）
                trend = "Up"
                strength = "Strong" if slope > 0.05 else "Medium" if slope > 0.02 else "Weak"
            elif slope < -0.01:  # 负斜率（下降趋势）
                trend = "Down"
                strength = "Strong" if slope < -0.05 else "Medium" if slope < -0.02 else "Weak"
            else:  # 接近水平
                trend = "Stable"
                strength = "Very strong"
            
            # 计算R²（拟合优度）
            y_pred = slope * x + intercept
            ss_total = np.sum((y - np.mean(y)) ** 2)
            ss_residual = np.sum((y - y_pred) ** 2)
            r_squared = 1 - (ss_residual / ss_total) if ss_total != 0 else 0
            
            return {
                "total_change": float(last_value - first_value),
                "total_change_percentage": float(total_change_pct),
                "slope": float(slope),
                "trend_direction": trend,
                "trend_strength": strength,
                "r_squared": float(r_squared),
                "fit_quality": "High" if r_squared > 0.7 else "Medium" if r_squared > 0.4 else "Low"
            }
            
        except Exception as e:
            print(f"Error analyzing time series trends: {e}")
            return {"error": f"Error analyzing time series trends: {str(e)}"}
    
    def _analyze_seasonality(self, df, value_column, interval):
        """分析时间序列的季节性模式"""
        try:
            # 根据不同的时间间隔确定季节性周期
            if interval == 'day':
                # 假设一周为周期
                period = 7
            elif interval == 'week':
                # 假设一季度（约13周）为周期
                period = 13
            elif interval == 'month':
                # 假设一年（12个月）为周期
                period = 12
            else:
                return {"message": f"Interval '{interval}' not suitable for seasonality analysis"}
            
            # 数据点必须至少是周期的两倍，才能进行有意义的季节性分析
            if len(df) < period * 2:
                return {"message": f"Data points insufficient for seasonality analysis (at least {period * 2} points required)"}
            
            # 简单的季节性分析：计算每个周期位置的平均值
            y = df[value_column].values
            seasonal_means = []
            
            for i in range(period):
                indices = np.arange(i, len(y), period)
                if len(indices) > 0:
                    seasonal_means.append(float(np.mean(y[indices])))
                else:
                    seasonal_means.append(None)
            
            # 计算季节性强度
            if len(seasonal_means) > 0 and not any(x is None for x in seasonal_means):
                seasonal_min = min(seasonal_means)
                seasonal_max = max(seasonal_means)
                seasonal_range = seasonal_max - seasonal_min
                
                overall_mean = np.mean(y)
                seasonal_strength = seasonal_range / overall_mean if overall_mean != 0 else 0
                
                return {
                    "period": period,
                    "seasonal_pattern": seasonal_means,
                    "seasonal_range": float(seasonal_range),
                    "seasonal_strength": float(seasonal_strength),
                    "strength_category": "Strong" if seasonal_strength > 0.3 else "Medium" if seasonal_strength > 0.1 else "Weak"
                }
            
            return {"message": "Unable to determine seasonality pattern"}
            
        except Exception as e:
            print(f"Error analyzing seasonality: {e}")
            return {"error": f"Error analyzing seasonality: {str(e)}"}
    
    def _fig_to_json(self, fig):
        """将Plotly图表转换为JSON"""
        return json.loads(fig.to_json()) 
    
    def analyze_outliers(self, field, methods=None):
        """针对指定字段的离群值分析，支持多种算法
        
        Args:
            field: 要分析的字段名
            methods: 使用的离群值检测方法列表，默认全部使用
            
        Returns:
            包含多种离群值检测方法结果的字典
        """
        if self.conn is None:
            return {"error": "Database not connected"}

        try:
            # 验证字段是否存在
            column_summary = self.data_processor.get_column_types_summary()
            if 'error' in column_summary:
                return column_summary
                
            all_columns = column_summary.get("all_columns", [])
            if field not in all_columns:
                return {"error": f"Field '{field}' does not exist"}
                
            # 检查字段是否为数值型
            numeric_columns = column_summary.get("numeric_columns", [])
            if field not in numeric_columns:
                return {"error": f"Field '{field}' is not numeric, not suitable for outlier analysis"}
                
            # 设置默认方法
            if methods is None:
                methods = ["z_score", "iqr", "percentile", "modified_z"]
                
            # 从数据库获取该字段的所有非空值
            query = f'SELECT "{field}" FROM {self.table_name} WHERE "{field}" IS NOT NULL'
            df = self.conn.execute(query).fetchdf()
            
            if df.empty:
                return {"message": f"Field '{field}' has no valid data for analysis"}
                
            values = df[field].values
            result = {"field": field, "methods": {}}
            
            # 1. Z-score方法 (标准分数法)
            if "z_score" in methods:
                z_scores = (values - np.mean(values)) / np.std(values)
                z_threshold = 3.0  # 通常将绝对值大于3的视为离群值
                outliers_z = np.abs(z_scores) > z_threshold
                outlier_indices_z = np.where(outliers_z)[0]
                
                if len(outlier_indices_z) > 0:
                    outlier_values_z = values[outlier_indices_z]
                    fig_z = self._create_outlier_histogram(values, outlier_values_z, f"{field} Z-score outlier analysis (threshold: {z_threshold})")
                    result["methods"]["z_score"] = {
                        "name": "Z-score method",
                        "description": "Using standard deviation to identify outliers, values deviating from the mean by more than 3 standard deviations are considered outliers",
                        "threshold": z_threshold,
                        "count": len(outlier_indices_z),
                        "percentage": float(len(outlier_indices_z) / len(values) * 100),
                        "min_value": float(np.min(outlier_values_z)) if len(outlier_values_z) > 0 else None,
                        "max_value": float(np.max(outlier_values_z)) if len(outlier_values_z) > 0 else None,
                        "chart": self._fig_to_json(fig_z) if fig_z is not None else None
                    }
                else:
                    result["methods"]["z_score"] = {
                        "name": "Z-score method",
                        "description": "Using standard deviation to identify outliers, values deviating from the mean by more than 3 standard deviations are considered outliers",
                        "count": 0,
                        "message": "No outliers detected"
                    }
            
            # 2. IQR方法 (四分位距法)
            if "iqr" in methods:
                q1 = np.percentile(values, 25)
                q3 = np.percentile(values, 75)
                iqr = q3 - q1
                iqr_factor = 1.5  # 通常使用1.5倍IQR作为阈值
                
                lower_bound = q1 - iqr_factor * iqr
                upper_bound = q3 + iqr_factor * iqr
                
                outliers_iqr = (values < lower_bound) | (values > upper_bound)
                outlier_indices_iqr = np.where(outliers_iqr)[0]
                
                if len(outlier_indices_iqr) > 0:
                    outlier_values_iqr = values[outlier_indices_iqr]
                    fig_iqr = self._create_outlier_histogram(values, outlier_values_iqr, f"{field} IQR outlier analysis (factor: {iqr_factor})")
                    result["methods"]["iqr"] = {
                        "name": "IQR method",
                        "description": "Using interquartile range to identify outliers, values outside 1.5 times the IQR range are considered outliers",
                        "threshold": f"Lower bound: {float(lower_bound)}, Upper bound: {float(upper_bound)}",
                        "count": len(outlier_indices_iqr),
                        "percentage": float(len(outlier_indices_iqr) / len(values) * 100),
                        "min_value": float(np.min(outlier_values_iqr)) if len(outlier_values_iqr) > 0 else None,
                        "max_value": float(np.max(outlier_values_iqr)) if len(outlier_values_iqr) > 0 else None,
                        "chart": self._fig_to_json(fig_iqr) if fig_iqr is not None else None
                    }
                else:
                    result["methods"]["iqr"] = {
                        "name": "IQR method", 
                        "description": "Using interquartile range to identify outliers, values outside 1.5 times the IQR range are considered outliers",
                        "count": 0,
                        "message": "No outliers detected"
                    }
            
            # 3. 百分位数方法
            if "percentile" in methods:
                lower_percentile = 1  # 底部1%
                upper_percentile = 99  # 顶部1%
                
                lower_bound_perc = np.percentile(values, lower_percentile)
                upper_bound_perc = np.percentile(values, upper_percentile)
                
                outliers_perc = (values < lower_bound_perc) | (values > upper_bound_perc)
                outlier_indices_perc = np.where(outliers_perc)[0]
                
                if len(outlier_indices_perc) > 0:
                    outlier_values_perc = values[outlier_indices_perc]
                    fig_perc = self._create_outlier_histogram(values, outlier_values_perc, f"{field} Percentile outlier analysis ({lower_percentile}%-{upper_percentile}%)")
                    result["methods"]["percentile"] = {
                        "name": "Percentile method",
                        "description": f"Extremely high or low values are considered outliers (less than {lower_percentile}% or greater than {upper_percentile}%)",
                        "threshold": f"Lower bound: {float(lower_bound_perc)}, Upper bound: {float(upper_bound_perc)}",
                        "count": len(outlier_indices_perc),
                        "percentage": float(len(outlier_indices_perc) / len(values) * 100),
                        "min_value": float(np.min(outlier_values_perc)) if len(outlier_values_perc) > 0 else None,
                        "max_value": float(np.max(outlier_values_perc)) if len(outlier_values_perc) > 0 else None,
                        "chart": self._fig_to_json(fig_perc) if fig_perc is not None else None
                    }
                else:
                    result["methods"]["percentile"] = {
                        "name": "Percentile method",
                        "description": f"Extremely high or low values are considered outliers (less than {lower_percentile}% or greater than {upper_percentile}%)",
                        "count": 0,
                        "message": "No outliers detected"
                    }
            
            # 4. 修正Z-score (Modified Z-score)，对偏斜数据更有效
            if "modified_z" in methods:
                # 使用中位数和MAD代替均值和标准差
                median_val = np.median(values)
                mad = np.median(np.abs(values - median_val)) * 1.4826  # 常数因子使MAD与标准正态分布的标准差一致
                
                if mad == 0:  # 防止除零错误
                    modified_z_scores = np.zeros_like(values)
                else:
                    modified_z_scores = 0.6745 * (values - median_val) / mad
                
                mod_z_threshold = 3.5  # 通常使用3.5作为阈值
                outliers_mod_z = np.abs(modified_z_scores) > mod_z_threshold
                outlier_indices_mod_z = np.where(outliers_mod_z)[0]
                
                if len(outlier_indices_mod_z) > 0:
                    outlier_values_mod_z = values[outlier_indices_mod_z]
                    fig_mod_z = self._create_outlier_histogram(values, outlier_values_mod_z, f"{field} Modified Z-score outlier analysis (threshold: {mod_z_threshold})")
                    result["methods"]["modified_z"] = {
                        "name": "Modified Z-score method",
                        "description": "Using median and median absolute deviation (MAD) instead of mean and standard deviation, more effective for skewed data",
                        "threshold": mod_z_threshold,
                        "count": len(outlier_indices_mod_z),
                        "percentage": float(len(outlier_indices_mod_z) / len(values) * 100),
                        "min_value": float(np.min(outlier_values_mod_z)) if len(outlier_values_mod_z) > 0 else None,
                        "max_value": float(np.max(outlier_values_mod_z)) if len(outlier_values_mod_z) > 0 else None,
                        "chart": self._fig_to_json(fig_mod_z) if fig_mod_z is not None else None
                    }
                else:
                    result["methods"]["modified_z"] = {
                        "name": "Modified Z-score method",
                        "description": "Using median and median absolute deviation (MAD) instead of mean and standard deviation, more effective for skewed data",
                        "count": 0,
                        "message": "No outliers detected"
                    }
            
            # 添加汇总图表
            try:
                # 创建一个箱线图以直观显示数据分布和潜在离群值
                fig_box = px.box(
                    df,
                    y=field,
                    title=f"{field} Box plot (showing outliers)",
                    points="outliers"  # 只显示离群值点
                )
                result["summary_chart"] = self._fig_to_json(fig_box)
                
                # 添加数据统计信息
                result["stats"] = {
                    "count": len(values),
                    "mean": float(np.mean(values)),
                    "median": float(np.median(values)),
                    "std": float(np.std(values)),
                    "min": float(np.min(values)),
                    "max": float(np.max(values)),
                    "q1": float(np.percentile(values, 25)),
                    "q3": float(np.percentile(values, 75))
                }
            except Exception as e:
                print(f"Error creating summary chart: {e}")
                
            return result
            
        except Exception as e:
            print(f"Error in analyze_outliers: {e}")
            return {"error": f"Error analyzing outliers: {str(e)}"}
            
    def _create_outlier_histogram(self, all_values, outlier_values, title):
        """创建带有离群值标记的直方图"""
        try:
            # 创建基本直方图
            fig = go.Figure()
            
            # 添加所有值的直方图
            fig.add_trace(go.Histogram(
                x=all_values,
                name="All data",
                opacity=0.6,
                marker_color='blue',
                nbinsx=30
            ))
            
            # 添加离群值的直方图
            fig.add_trace(go.Histogram(
                x=outlier_values,
                name="Outliers",
                opacity=0.8,
                marker_color='red',
                nbinsx=30
            ))
            
            # 更新布局
            fig.update_layout(
                title=title,
                xaxis_title="Values",
                yaxis_title="Frequency",
                barmode='overlay',
                legend=dict(
                    yanchor="top",
                    y=0.99,
                    xanchor="right",
                    x=0.99
                )
            )
            
            return fig
        except Exception as e:
            print(f"Error creating outlier histogram: {e}")
            return None
    
    def analyze_duplicates(self, field=None):
        """分析数据中的重复值
        
        Args:
            field: 要分析的字段名，如果为None则分析整行重复
            
        Returns:
            包含重复值分析结果的字典
        """
        if self.conn is None:
            return {"error": "Database not connected"}
            
        try:
            # 获取总行数，用于计算百分比
            total_rows_result = self.conn.execute(f"SELECT COUNT(*) FROM {self.table_name}").fetchone()
            total_rows = total_rows_result[0] if total_rows_result else 0
            
            if total_rows == 0:
                return {"message": "No data in the table"}
            
            result = {}
            
            # 如果指定了字段，分析该字段的重复值
            if field:
                # 验证字段是否存在
                column_summary = self.data_processor.get_column_types_summary()
                if 'error' in column_summary:
                    return column_summary
                    
                all_columns = column_summary.get("all_columns", [])
                if field not in all_columns:
                    return {"error": f"Field '{field}' does not exist"}
                
                # 计算指定字段的重复值
                query = f'''
                    SELECT "{field}", COUNT(*) as count
                    FROM {self.table_name}
                    WHERE "{field}" IS NOT NULL
                    GROUP BY "{field}"
                    HAVING COUNT(*) > 1
                    ORDER BY count DESC
                    LIMIT 100
                '''
                duplicate_values_df = self.conn.execute(query).fetchdf()
                
                if duplicate_values_df.empty:
                    return {"field": field, "message": "No duplicates found", "duplicate_count": 0, "duplicate_percentage": 0}
                
                # 计算有重复值的总行数
                duplicate_rows = duplicate_values_df['count'].sum()
                duplicate_percentage = float(duplicate_rows / total_rows * 100)
                
                # 创建重复值分布的条形图
                try:
                    fig = px.bar(
                        duplicate_values_df,
                        x=field,
                        y='count',
                        title=f"Duplicate Value Distribution for {field} (Top 100 Only)",
                        labels={field: field, 'count': 'Occurrence Count'},
                        color='count',
                        color_continuous_scale='Viridis'
                    )
                    chart_json = self._fig_to_json(fig)
                except Exception as e:
                    print(f"Error creating duplicate value chart: {e}")
                    chart_json = None
                
                # 按出现次数统计重复值的频率分布
                freq_distribution = duplicate_values_df['count'].value_counts().sort_index()
                freq_dist_df = pd.DataFrame({
                    'Occurrence Count': freq_distribution.index,
                    'Value Count': freq_distribution.values
                })
                
                try:
                    freq_fig = px.bar(
                        freq_dist_df,
                        x='Occurrence Count',
                        y='Value Count',
                        title=f"{field} Frequency Distribution of Duplicate Values",
                        labels={'Occurrence Count': 'Number of Times a Value Appears', 'Value Count': 'Number of Different Values with This Occurrence Count'},
                        color='Value Count',
                        color_continuous_scale='Viridis'
                    )
                    freq_chart_json = self._fig_to_json(freq_fig)
                except Exception as e:
                    print(f"Error creating frequency distribution chart: {e}")
                    freq_chart_json = None
                
                result = {
                    "field": field,
                    "unique_count": len(duplicate_values_df),
                    "duplicate_count": int(duplicate_rows),
                    "duplicate_percentage": duplicate_percentage,
                    "duplicate_values": json.loads(duplicate_values_df.to_json(orient="records")),
                    "chart": chart_json,
                    "frequency_distribution_chart": freq_chart_json
                }
            else:
                # 分析整行重复
                # 计算每行出现的次数
                columns = self.data_processor.get_column_types_summary().get("all_columns", [])
                cols_str = ", ".join([f'"{col}"' for col in columns])
                
                # 使用ROW函数计算整行的哈希值，然后计算重复次数
                # 注意：DuckDB的ROW构造在部分版本中可能有所不同，这里使用字符串连接作为替代
                row_hash_query = f'''
                    WITH RowHashes AS (
                        SELECT CONCAT({cols_str}) AS row_hash
                        FROM {self.table_name}
                    )
                    SELECT row_hash, COUNT(*) as count
                    FROM RowHashes
                    GROUP BY row_hash
                    HAVING COUNT(*) > 1
                    ORDER BY count DESC
                    LIMIT 100
                '''
                
                try:
                    duplicate_rows_df = self.conn.execute(row_hash_query).fetchdf()
                    
                    if duplicate_rows_df.empty:
                        return {"message": "No identical rows found", "duplicate_count": 0, "duplicate_percentage": 0}
                    
                    # 计算有重复的总行数 (减去唯一行)
                    duplicate_row_count = int(duplicate_rows_df['count'].sum() - len(duplicate_rows_df))
                    duplicate_row_percentage = float(duplicate_row_count / total_rows * 100)
                    
                    # 按出现次数统计重复行的频率分布
                    freq_distribution = duplicate_rows_df['count'].value_counts().sort_index()
                    freq_dist_df = pd.DataFrame({
                        'Occurrence Count': freq_distribution.index,
                        'Row Count': freq_distribution.values
                    })
                    
                    try:
                        freq_fig = px.bar(
                            freq_dist_df,
                            x='Occurrence Count',
                            y='Row Count',
                            title="Frequency Distribution of Duplicate Rows",
                            labels={'Occurrence Count': 'Number of Times a Row Appears', 'Row Count': 'Number of Different Rows with This Occurrence Count'},
                            color='Row Count',
                            color_continuous_scale='Viridis'
                        )
                        freq_chart_json = self._fig_to_json(freq_fig)
                    except Exception as e:
                        print(f"Error creating row frequency distribution chart: {e}")
                        freq_chart_json = None
                    
                    result = {
                        "duplicate_pattern_count": len(duplicate_rows_df),
                        "duplicate_row_count": duplicate_row_count,
                        "duplicate_row_percentage": duplicate_row_percentage,
                        "duplicate_patterns": [
                            {"count": int(row['count']), "percentage": float(row['count'] / total_rows * 100)}
                            for _, row in duplicate_rows_df.iterrows()
                        ],
                        "frequency_distribution_chart": freq_chart_json
                    }
                    
                except Exception as e:
                    print(f"Error in row duplication analysis: {e}")
                    return {"error": f"Error analyzing row duplicates: {str(e)}"}
            
            return result
            
        except Exception as e:
            print(f"Error in analyze_duplicates: {e}")
            return {"error": f"Error analyzing duplicates: {str(e)}"}
    
    def analyze_data_drift(self, date_field, fields=None, time_period='month'):
        """分析数据漂移
        
        分析数据随时间的分布变化，计算不同时间段之间的分布差异
        
        Args:
            date_field: 日期/时间字段名
            fields: 要分析的字段列表，如果为None则使用所有数值字段
            time_period: 时间分割方式，可选 'month', 'quarter', 'year'
            
        Returns:
            包含数据漂移分析结果的字典
        """
        if self.conn is None:
            return {"error": "Database not connected"}    
            
        try:
            # 验证字段是否存在
            column_summary = self.data_processor.get_column_types_summary()
            if 'error' in column_summary:
                return column_summary
                
            all_columns = column_summary.get("all_columns", [])
            if date_field not in all_columns:
                return {"error": f"Date field '{date_field}' does not exist"}
            
            # 确定要分析的字段
            numeric_columns = column_summary.get("numeric_columns", [])
            if fields:
                # 验证所有指定的字段是否存在且为数值型
                for field in fields:
                    if field not in all_columns:
                        return {"error": f"Field '{field}' does not exist"}
                    if field not in numeric_columns:
                        return {"error": f"Field '{field}' is not numeric, not suitable for drift analysis"}
                fields_to_analyze = fields
            else:
                # 使用所有数值字段（最多10个，避免过多分析）
                fields_to_analyze = numeric_columns[:10]
                
            if not fields_to_analyze:
                return {"error": "No numeric fields suitable for drift analysis"}
            
            # 定义时间分割的DuckDB函数
            time_funcs = {
                'month': f'DATE_TRUNC(\'month\', CAST("{date_field}" AS DATE))',
                'quarter': f'DATE_TRUNC(\'quarter\', CAST("{date_field}" AS DATE))',
                'year': f'DATE_TRUNC(\'year\', CAST("{date_field}" AS DATE))'
            }
            
            if time_period not in time_funcs:
                return {"error": f"Invalid time period '{time_period}', supported periods are: {', '.join(time_funcs.keys())}"}
                
            time_func = time_funcs[time_period]
            
            # 获取数据的时间范围
            time_range_query = f'''
                SELECT 
                    MIN({time_func}) AS min_date,
                    MAX({time_func}) AS max_date
                FROM {self.table_name}
                WHERE TRY_CAST("{date_field}" AS DATE) IS NOT NULL
            '''
            
            time_range_df = self.conn.execute(time_range_query).fetchdf()
            if time_range_df.empty or time_range_df['min_date'].iloc[0] is None:
                return {"error": "Unable to determine data time range"}
            
            min_date = time_range_df['min_date'].iloc[0]
            max_date = time_range_df['max_date'].iloc[0]
            
            # 识别不同的时间段
            time_periods_query = f'''
                SELECT DISTINCT {time_func} AS period
                FROM {self.table_name}
                WHERE TRY_CAST("{date_field}" AS DATE) IS NOT NULL
                ORDER BY period
            '''
            
            time_periods_df = self.conn.execute(time_periods_query).fetchdf()
            if time_periods_df.empty or len(time_periods_df) < 2:
                return {"error": "Less than 2 periods in data, cannot perform drift analysis"}
            
            time_periods = time_periods_df['period'].tolist()
            time_periods_str = [str(period) for period in time_periods]
            
            # 设置参考期间（第一个时间段）和比较期间（最后一个时间段）
            reference_period = time_periods[0]
            compare_period = time_periods[-1]
            
            result = {
                "date_field": date_field,
                "time_period": time_period,
                "reference_period": str(reference_period),
                "compare_period": str(compare_period),
                "total_periods": len(time_periods),
                "fields": {}
            }
            
            # 对每个字段进行漂移分析
            for field in fields_to_analyze:
                # 对各时间段的数据进行汇总统计
                summary_query = f'''
                    SELECT 
                        {time_func} AS period,
                        COUNT(*) AS count,
                        AVG("{field}") AS mean,
                        STDDEV("{field}") AS std,
                        MIN("{field}") AS min,
                        MAX("{field}") AS max,
                        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{field}") AS q1,
                        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "{field}") AS median,
                        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{field}") AS q3
                    FROM {self.table_name}
                    WHERE "{field}" IS NOT NULL
                    AND TRY_CAST("{date_field}" AS DATE) IS NOT NULL
                    GROUP BY period
                    ORDER BY period
                '''
                
                summary_df = self.conn.execute(summary_query).fetchdf()
                if summary_df.empty:
                    result["fields"][field] = {
                        "message": f"Field '{field}' does not have enough data for drift analysis"
                    }
                    continue
                
                # 转换时间点为字符串，以便JSON序列化
                summary_df['period'] = summary_df['period'].astype(str)
                
                # 计算不同时间段之间的统计值变化
                ref_rows = summary_df[summary_df['period'] == str(reference_period)]
                comp_rows = summary_df[summary_df['period'] == str(compare_period)]
                
                # 检查是否有参考期间和比较期间的数据
                if ref_rows.empty or comp_rows.empty:
                    result["fields"][field] = {
                        "message": f"Field '{field}' does not have enough data for drift analysis in reference or comparison periods"
                    }
                    continue
                
                ref_stats = ref_rows.iloc[0]
                comp_stats = comp_rows.iloc[0]
                
                # 计算统计量的变化率
                mean_change = ((comp_stats['mean'] - ref_stats['mean']) / ref_stats['mean'] * 100) if ref_stats['mean'] != 0 else float('inf')
                std_change = ((comp_stats['std'] - ref_stats['std']) / ref_stats['std'] * 100) if ref_stats['std'] != 0 else float('inf')
                
                # 计算分布相似度（简化版PSI - Population Stability Index）
                # 为简化计算，这里使用标准化后的均值和标准差的绝对差异之和作为相似度指标
                # 完整的PSI计算需要更复杂的分箱操作
                if ref_stats['std'] != 0 and comp_stats['std'] != 0:
                    mean_diff_normalized = abs(comp_stats['mean'] - ref_stats['mean']) / ref_stats['std']
                    std_ratio = max(comp_stats['std'] / ref_stats['std'], ref_stats['std'] / comp_stats['std'])
                    similarity_index = mean_diff_normalized + (std_ratio - 1)
                    drift_category = "Severe" if similarity_index > 1.0 else "Medium" if similarity_index > 0.5 else "Slight" if similarity_index > 0.1 else "No significant drift"
                else:
                    similarity_index = float('inf')
                    drift_category = "Cannot calculate (std is 0)"
                
                # 创建漂移趋势图
                fig = go.Figure()
                
                # 添加均值变化趋势线
                fig.add_trace(go.Scatter(
                    x=summary_df['period'],
                    y=summary_df['mean'],
                    mode='lines+markers',
                    name='Mean',
                    line=dict(color='blue', width=2)
                ))
                
                # 添加标准差范围（均值±标准差）
                fig.add_trace(go.Scatter(
                    x=summary_df['period'],
                    y=summary_df['mean'] + summary_df['std'],
                    mode='lines',
                    name='Mean + Std',
                    line=dict(color='rgba(0,0,255,0.2)', width=1, dash='dash')
                ))
                
                fig.add_trace(go.Scatter(
                    x=summary_df['period'],
                    y=summary_df['mean'] - summary_df['std'],
                    mode='lines',
                    name='Mean - Std',
                    line=dict(color='rgba(0,0,255,0.2)', width=1, dash='dash'),
                    fill='tonexty'
                ))
                
                # 更新布局
                fig.update_layout(
                    title=f"{field} Data Drift Analysis (by {time_period})",
                    xaxis_title="Period",
                    yaxis_title=field,
                    hovermode="x unified",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                
                # 添加箱线图比较
                box_data = []
                
                # 为不同时间段获取数据样本
                for period in time_periods:
                    period_str = str(period)
                    sample_query = f'''
                        SELECT "{field}"
                        FROM {self.table_name}
                        WHERE "{field}" IS NOT NULL
                        AND {time_func} = CAST('{period_str}' AS DATE)
                        ORDER BY RANDOM()
                        LIMIT 1000
                    '''
                    
                    try:
                        sample_df = self.conn.execute(sample_query).fetchdf()
                        if not sample_df.empty:
                            box_data.append({
                                "period": period_str,
                                "values": sample_df[field].tolist()
                            })
                    except Exception as e:
                        print(f"Error getting sample data for period {period_str}: {e}")
                
                # 创建箱线图
                fig_box = go.Figure()
                
                for period_data in box_data:
                    fig_box.add_trace(go.Box(
                        y=period_data["values"],
                        name=period_data["period"],
                        boxpoints='outliers'
                    ))
                
                fig_box.update_layout(
                    title=f"{field} Distribution Comparison Across Time Periods",
                    yaxis_title=field,
                    showlegend=False
                )
                
                # 保存结果
                result["fields"][field] = {
                    "trend_chart": self._fig_to_json(fig),
                    "distribution_chart": self._fig_to_json(fig_box),
                    "summary_stats": json.loads(summary_df.to_json(orient="records")),
                    "drift_metrics": {
                        "mean_change_percent": float(mean_change),
                        "std_change_percent": float(std_change),
                        "similarity_index": float(similarity_index),
                        "drift_category": drift_category
                    },
                    "reference_vs_current": {
                        "reference_mean": float(ref_stats['mean']),
                        "reference_std": float(ref_stats['std']),
                        "current_mean": float(comp_stats['mean']),
                        "current_std": float(comp_stats['std'])
                    }
                }
            
            return result
            
        except Exception as e:
            print(f"Error in analyze_data_drift: {e}")
            return {"error": f"Error analyzing data drift: {str(e)}"}
    
    def analyze_fairness(self, group_field, value_field):
        """分析不同群体间的公平性
        
        Args:
            group_field: 分组字段名（类别型）
            value_field: 分析字段名（数值型）
            
        Returns:
            包含公平性分析结果的字典
        """
        if self.conn is None:
            return {"error": "Database not connected"}
            
        try:
            # 验证字段是否存在
            column_summary = self.data_processor.get_column_types_summary()
            if 'error' in column_summary:
                return column_summary
                
            all_columns = column_summary.get("all_columns", [])
            if group_field not in all_columns:
                return {"error": f"Group field '{group_field}' does not exist"}
                
            if value_field not in all_columns:
                return {"error": f"Value field '{value_field}' does not exist"}
            
            # 确保分析字段是数值型
            numeric_columns = column_summary.get("numeric_columns", [])
            if value_field not in numeric_columns:
                return {"error": f"Value field '{value_field}' is not numeric, not suitable for fairness analysis"}
            
            # 获取分组字段的唯一值
            groups_query = f'SELECT DISTINCT "{group_field}" FROM {self.table_name} WHERE "{group_field}" IS NOT NULL'
            groups_df = self.conn.execute(groups_query).fetchdf()
            
            if groups_df.empty:
                return {"error": f"Group field '{group_field}' has no valid data"}
                
            unique_groups = groups_df[group_field].tolist()
            
            # 对每个分组计算统计数据
            boxplot_stats = {}
            statistic_data = {}
            
            for group in unique_groups:
                # 处理不同类型的分组值
                if isinstance(group, str):
                    group_val_str = f"'{group}'"
                else:
                    group_val_str = str(group)
                
                # 查询该分组的值
                query = f'SELECT "{value_field}" FROM {self.table_name} WHERE "{group_field}" = {group_val_str} AND "{value_field}" IS NOT NULL'
                values_df = self.conn.execute(query).fetchdf()
                
                if len(values_df) >= 5:  # 确保有足够的数据点进行分析
                    values = values_df[value_field].values
                    values.sort()
                    
                    # 计算统计量
                    min_val = float(np.min(values))
                    q1 = float(np.percentile(values, 25))
                    median = float(np.median(values))
                    q3 = float(np.percentile(values, 75))
                    max_val = float(np.max(values))
                    mean = float(np.mean(values))
                    std = float(np.std(values))
                    count = len(values)
                    
                    # 保存箱线图数据
                    boxplot_stats[str(group)] = [round(min_val, 2), round(q1, 2), round(median, 2), round(q3, 2), round(max_val, 2)]
                    
                    # 保存统计数据
                    statistic_data[str(group)] = {
                        "count": count,
                        "mean": round(mean, 2),
                        "std": round(std, 2),
                        "min": round(min_val, 2),
                        "q1": round(q1, 2),
                        "median": round(median, 2),
                        "q3": round(q3, 2),
                        "max": round(max_val, 2),
                        "iqr": round(q3 - q1, 2)
                    }
                else:
                    boxplot_stats[str(group)] = "Data insufficient"
                    statistic_data[str(group)] = {"message": "Less than 5 data points, not enough for effective analysis"}
            
            # 创建箱线图
            fig = go.Figure()
            for group in unique_groups:
                group_str = str(group)
                if group_str in boxplot_stats and boxplot_stats[group_str] != "Data insufficient":
                    stats = boxplot_stats[group_str]
                    fig.add_trace(go.Box(
                        name=group_str,
                        q1=[stats[1]],
                        median=[stats[2]],
                        q3=[stats[3]],
                        lowerfence=[stats[0]],
                        upperfence=[stats[4]],
                        boxpoints='outliers',
                        marker_color=f'hsl({hash(group_str) % 360}, 70%, 50%)'
                    ))
            
            # 更新布局
            fig.update_layout(
                title=f"{value_field} Distribution Across {group_field} Groups",
                xaxis_title=group_field,
                yaxis_title=value_field,
                boxmode='group'
            )
            
            # 计算统计分析和公平性指标
            fairness_metrics = {}
            
            # 只在有两个或更多有效分组时计算
            valid_groups = [g for g in unique_groups if str(g) in statistic_data and "message" not in statistic_data[str(g)]]
            if len(valid_groups) >= 2:
                # 计算组间均值的最大差异
                means = [statistic_data[str(g)]["mean"] for g in valid_groups]
                max_mean_diff = max(means) - min(means)
                mean_ratio = max(means) / min(means) if min(means) != 0 else float('inf')
                
                # 计算组间分布相似性（使用变异系数比较）
                cvs = [statistic_data[str(g)]["std"] / statistic_data[str(g)]["mean"] for g in valid_groups 
                      if statistic_data[str(g)]["mean"] != 0]
                max_cv_diff = max(cvs) - min(cvs) if cvs else 0
                
                # 判断公平性级别
                if mean_ratio < 1.1 and max_cv_diff < 0.1:
                    fairness_level = "High"
                elif mean_ratio < 1.3 and max_cv_diff < 0.2:
                    fairness_level = "Medium"
                else:
                    fairness_level = "Low"
                
                fairness_metrics = {
                    "max_mean_difference": round(max_mean_diff, 2),
                    "mean_ratio": round(mean_ratio, 2),
                    "distribution_similarity": round(1 - min(1, max_cv_diff), 2),
                    "fairness_level": fairness_level,
                    "analysis": f"The fairness level of {value_field} across different {group_field} groups is {fairness_level}."
                }
            else:
                fairness_metrics = {
                    "message": "Insufficient valid groups, cannot calculate fairness metrics"
                }
            
            # 创建密度图
            density_fig = None
            try:
                # 为每个分组创建核密度估计图
                density_fig = go.Figure()
                for group in valid_groups:
                    group_str = str(group)
                    query = f'SELECT "{value_field}" FROM {self.table_name} WHERE "{group_field}" = {group_val_str if isinstance(group, str) else group} AND "{value_field}" IS NOT NULL'
                    values_df = self.conn.execute(query).fetchdf()
                    values = values_df[value_field].values
                    
                    kde = stats.gaussian_kde(values)
                    x_range = np.linspace(min(values), max(values), 1000)
                    y_vals = kde(x_range)
                    
                    density_fig.add_trace(go.Scatter(
                        x=x_range,
                        y=y_vals,
                        mode='lines',
                        name=f'{group_str}',
                        line=dict(color=f'hsl({hash(group_str) % 360}, 70%, 50%)')
                    ))
                
                density_fig.update_layout(
                    title=f"{value_field} Density Distribution Across {group_field} Groups",
                    xaxis_title=value_field,
                    yaxis_title="Density",
                    legend_title=group_field
                )
            except Exception as e:
                print(f"Error creating density plot: {e}")
            
            result = {
                "group_field": group_field,
                "value_field": value_field,
                "groups": [str(g) for g in unique_groups],
                "boxplot_stats": boxplot_stats,
                "statistic_data": statistic_data,
                "fairness_metrics": fairness_metrics,
                "boxplot_chart": self._fig_to_json(fig),
                "density_chart": self._fig_to_json(density_fig) if density_fig is not None else None
            }
            
            return result
            
        except Exception as e:
            print(f"Error in analyze_fairness: {e}")
            return {"error": f"Error analyzing fairness: {str(e)}"}
    
    def compare_two_datasets(self, dataset1_path, dataset2_path, focus_fields=None):
        """比较两个数据集，重点关注缺失值和分布差异
        
        Args:
            dataset1_path: 第一个数据集的文件路径
            dataset2_path: 第二个数据集的文件路径
            focus_fields: 要分析的字段列表，如果为None则分析所有共同字段
            
        Returns:
            包含两个数据集比较结果的字典
        """
        try:
            # 读取两个数据集
            import pandas as pd
            
            # 检查文件是否存在
            if not os.path.exists(dataset1_path):
                return {"error": f"Dataset 1 file not found: {dataset1_path}"}
            if not os.path.exists(dataset2_path):
                return {"error": f"Dataset 2 file not found: {dataset2_path}"}
            
            df1 = pd.read_csv(dataset1_path)
            df2 = pd.read_csv(dataset2_path)
            
            # 获取数据集基本信息
            dataset1_info = {
                "name": os.path.basename(dataset1_path),
                "rows": len(df1),
                "columns": len(df1.columns),
                "column_names": df1.columns.tolist()
            }
            
            dataset2_info = {
                "name": os.path.basename(dataset2_path),
                "rows": len(df2),
                "columns": len(df2.columns),
                "column_names": df2.columns.tolist()
            }
            
            # 找到共同的列
            common_columns = list(set(df1.columns) & set(df2.columns))
            
            if not common_columns:
                return {
                    "error": "No common columns found between the two datasets",
                    "dataset1_columns": df1.columns.tolist(),
                    "dataset2_columns": df2.columns.tolist()
                }
            
            # 确定要分析的字段
            if focus_fields:
                # 验证指定的字段是否都在共同列中
                invalid_fields = [f for f in focus_fields if f not in common_columns]
                if invalid_fields:
                    return {"error": f"Following fields not found in both datasets: {invalid_fields}"}
                fields_to_analyze = focus_fields
            else:
                # 使用所有共同列，最多15个以提高性能
                fields_to_analyze = common_columns[:15]
            
            # 分析结果字典
            result = {
                "dataset1_info": dataset1_info,
                "dataset2_info": dataset2_info,
                "common_columns": common_columns,
                "analyzed_fields": fields_to_analyze,
                "missing_values_comparison": {},
                "distribution_comparison": {},
                "summary_charts": {}
            }
            
            # 1. 缺失值比较分析
            missing_data_1 = {}
            missing_data_2 = {}
            missing_comparison = {}
            
            for col in fields_to_analyze:
                # 计算缺失值统计
                missing_1 = df1[col].isnull().sum()
                missing_2 = df2[col].isnull().sum()
                
                missing_pct_1 = (missing_1 / len(df1)) * 100
                missing_pct_2 = (missing_2 / len(df2)) * 100
                
                missing_data_1[col] = {"count": int(missing_1), "percentage": float(missing_pct_1)}
                missing_data_2[col] = {"count": int(missing_2), "percentage": float(missing_pct_2)}
                
                # 计算缺失值差异
                missing_diff = missing_pct_2 - missing_pct_1
                missing_comparison[col] = {
                    "difference_percentage": float(missing_diff),
                    "dataset1_missing": float(missing_pct_1),
                    "dataset2_missing": float(missing_pct_2),
                    "significance": "High" if abs(missing_diff) > 10 else "Medium" if abs(missing_diff) > 5 else "Low"
                }
            
            result["missing_values_comparison"] = {
                "dataset1": missing_data_1,
                "dataset2": missing_data_2,
                "comparison": missing_comparison
            }
            
            # 创建缺失值比较图表
            missing_comparison_chart = self._create_missing_values_comparison_chart(
                missing_data_1, missing_data_2, dataset1_info["name"], dataset2_info["name"]
            )
            result["summary_charts"]["missing_values_comparison"] = missing_comparison_chart
            
            # 2. 数值字段的分布比较
            numeric_columns = []
            for col in fields_to_analyze:
                if pd.api.types.is_numeric_dtype(df1[col]) and pd.api.types.is_numeric_dtype(df2[col]):
                    numeric_columns.append(col)
            
            # 限制数值列数量以提高性能
            numeric_columns = numeric_columns[:10]
            
            for col in numeric_columns:
                # 获取非空数值数据，并过滤无穷大和非数值
                data1 = df1[col].dropna()
                data2 = df2[col].dropna()
                
                # 进一步过滤无穷大和非有限值
                data1 = data1[np.isfinite(data1)]
                data2 = data2[np.isfinite(data2)]
                
                # 过滤掉零值或负值（对于某些字段可能需要）
                if col in ['budget', 'revenue', 'runtime']:
                    data1 = data1[data1 > 0]
                    data2 = data2[data2 > 0]
                
                if len(data1) < 5 or len(data2) < 5:
                    result["distribution_comparison"][col] = {
                        "message": f"Insufficient valid data for distribution comparison (less than 5 finite positive values)"
                    }
                    continue
                
                # 计算统计量
                stats1 = {
                    "count": len(data1),
                    "mean": float(data1.mean()),
                    "std": float(data1.std()),
                    "min": float(data1.min()),
                    "max": float(data1.max()),
                    "median": float(data1.median()),
                    "q1": float(data1.quantile(0.25)),
                    "q3": float(data1.quantile(0.75))
                }
                
                stats2 = {
                    "count": len(data2),
                    "mean": float(data2.mean()),
                    "std": float(data2.std()),
                    "min": float(data2.min()),
                    "max": float(data2.max()),
                    "median": float(data2.median()),
                    "q1": float(data2.quantile(0.25)),
                    "q3": float(data2.quantile(0.75))
                }
                
                # 计算分布差异指标
                mean_diff_pct = ((stats2["mean"] - stats1["mean"]) / stats1["mean"] * 100) if stats1["mean"] != 0 else float('inf')
                std_diff_pct = ((stats2["std"] - stats1["std"]) / stats1["std"] * 100) if stats1["std"] != 0 else float('inf')
                
                # 使用Wasserstein距离计算分布差异
                try:
                    from scipy.stats import wasserstein_distance
                    # 对数据进行采样以提高计算效率
                    sample1 = data1.sample(min(1000, len(data1))).values
                    sample2 = data2.sample(min(1000, len(data2))).values
                    wasserstein_dist = float(wasserstein_distance(sample1, sample2))
                except ImportError:
                    wasserstein_dist = None
                except Exception as e:
                    print(f"Error calculating Wasserstein distance for {col}: {e}")
                    wasserstein_dist = None
                
                # 添加调试信息
                print(f"Processing field '{col}': data1 shape={len(data1)}, data2 shape={len(data2)}")
                print(f"Data1 range: {data1.min():.2f} - {data1.max():.2f}")
                print(f"Data2 range: {data2.min():.2f} - {data2.max():.2f}")
                
                # 创建密度分布比较图
                density_chart = self._create_density_comparison_chart(
                    data1.values, data2.values, col, dataset1_info["name"], dataset2_info["name"]
                )
                
                # 创建累积分布比较图
                cumulative_chart = self._create_cumulative_distribution_chart(
                    data1.values, data2.values, col, dataset1_info["name"], dataset2_info["name"]
                )
                
                print(f"Charts created for '{col}': density={'OK' if density_chart else 'FAILED'}, cumulative={'OK' if cumulative_chart else 'FAILED'}")
                
                result["distribution_comparison"][col] = {
                    "dataset1_stats": stats1,
                    "dataset2_stats": stats2,
                    "comparison_metrics": {
                        "mean_difference_percent": float(mean_diff_pct) if mean_diff_pct != float('inf') else None,
                        "std_difference_percent": float(std_diff_pct) if std_diff_pct != float('inf') else None,
                        "wasserstein_distance": wasserstein_dist
                    },
                    "density_chart": density_chart,
                    "cumulative_chart": cumulative_chart
                }
            
            # 3. 创建总体概述图表
            overview_chart = self._create_datasets_overview_chart(
                dataset1_info, dataset2_info, missing_data_1, missing_data_2
            )
            result["summary_charts"]["overview"] = overview_chart
            
            return result
            
        except Exception as e:
            print(f"Error in compare_two_datasets: {e}")
            return {"error": f"Failed to compare datasets: {str(e)}"}
    
    def _create_missing_values_comparison_chart(self, missing_data_1, missing_data_2, name1, name2):
        """创建缺失值比较图表"""
        try:
            fields = list(missing_data_1.keys())
            percentages_1 = [missing_data_1[field]["percentage"] for field in fields]
            percentages_2 = [missing_data_2[field]["percentage"] for field in fields]
            
            fig = go.Figure()
            
            # 添加第一个数据集的缺失值百分比
            fig.add_trace(go.Bar(
                name=name1,
                x=fields,
                y=percentages_1,
                marker_color='#1f77b4',
                opacity=0.7
            ))
            
            # 添加第二个数据集的缺失值百分比
            fig.add_trace(go.Bar(
                name=name2,
                x=fields,
                y=percentages_2,
                marker_color='#ff7f0e',
                opacity=0.7
            ))
            
            fig.update_layout(
                title="Missing Values Comparison Between Datasets",
                xaxis_title="Fields",
                yaxis_title="Missing Percentage (%)",
                barmode='group',
                template="plotly_white",
                height=400,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )
            
            return self._fig_to_json(fig)
            
        except Exception as e:
            print(f"Error creating missing values comparison chart: {e}")
            return None
    
    def _create_density_comparison_chart(self, data1, data2, field_name, name1, name2):
        """创建密度分布比较图"""
        try:
            # 验证数据
            if len(data1) == 0 or len(data2) == 0:
                print(f"Empty data for {field_name}")
                return None
                
            # 确保数据是数值类型且有限
            data1_clean = np.array(data1)
            data2_clean = np.array(data2)
            
            # 过滤无效值
            data1_clean = data1_clean[np.isfinite(data1_clean)]
            data2_clean = data2_clean[np.isfinite(data2_clean)]
            
            if len(data1_clean) == 0 or len(data2_clean) == 0:
                print(f"No valid data after filtering for {field_name}")
                return None
            
            fig = go.Figure()
            
            # 计算合适的bins数量
            bins1 = min(30, max(10, len(data1_clean) // 10))
            bins2 = min(30, max(10, len(data2_clean) // 10))
            
            # 添加第一个数据集的密度分布
            fig.add_trace(go.Histogram(
                x=data1_clean.tolist(),
                name=name1,
                opacity=0.6,
                histnorm='probability density',
                nbinsx=bins1,
                marker_color='#1f77b4'
            ))
            
            # 添加第二个数据集的密度分布
            fig.add_trace(go.Histogram(
                x=data2_clean.tolist(),
                name=name2,
                opacity=0.6,
                histnorm='probability density',
                nbinsx=bins2,
                marker_color='#ff7f0e'
            ))
            
            fig.update_layout(
                title=f"Density Distribution Comparison of {field_name}",
                xaxis_title=field_name,
                yaxis_title="Density",
                barmode='overlay',
                template="plotly_white",
                height=400,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )
            
            return self._fig_to_json(fig)
            
        except Exception as e:
            print(f"Error creating density comparison chart for {field_name}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_cumulative_distribution_chart(self, data1, data2, field_name, name1, name2):
        """创建累积分布比较图"""
        try:
            # 验证数据
            if len(data1) == 0 or len(data2) == 0:
                print(f"Empty data for cumulative chart {field_name}")
                return None
                
            # 确保数据是数值类型且有限
            data1_clean = np.array(data1)
            data2_clean = np.array(data2)
            
            # 过滤无效值
            data1_clean = data1_clean[np.isfinite(data1_clean)]
            data2_clean = data2_clean[np.isfinite(data2_clean)]
            
            if len(data1_clean) == 0 or len(data2_clean) == 0:
                print(f"No valid data after filtering for cumulative chart {field_name}")
                return None
            
            fig = go.Figure()
            
            # 计算累积分布
            sorted_data1 = np.sort(data1_clean)
            sorted_data2 = np.sort(data2_clean)
            
            n1 = len(sorted_data1)
            n2 = len(sorted_data2)
            
            y1 = np.arange(1, n1 + 1) / n1
            y2 = np.arange(1, n2 + 1) / n2
            
            # 添加累积分布线
            fig.add_trace(go.Scatter(
                x=sorted_data1.tolist(),
                y=y1.tolist(),
                mode='lines',
                name=name1,
                line=dict(color='#1f77b4', width=2)
            ))
            
            fig.add_trace(go.Scatter(
                x=sorted_data2.tolist(),
                y=y2.tolist(),
                mode='lines',
                name=name2,
                line=dict(color='#ff7f0e', width=2)
            ))
            
            fig.update_layout(
                title=f"Cumulative Distribution Comparison of {field_name}",
                xaxis_title=field_name,
                yaxis_title="Cumulative Probability",
                template="plotly_white",
                height=400,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )
            
            return self._fig_to_json(fig)
            
        except Exception as e:
            print(f"Error creating cumulative distribution chart for {field_name}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_datasets_overview_chart(self, dataset1_info, dataset2_info, missing_data_1, missing_data_2):
        """创建数据集概览对比图"""
        try:
            # 计算总体缺失值比例
            total_missing_1 = sum(missing_data_1[field]["percentage"] for field in missing_data_1) / len(missing_data_1)
            total_missing_2 = sum(missing_data_2[field]["percentage"] for field in missing_data_2) / len(missing_data_2)
            
            # 创建概览数据
            metrics = ['Rows', 'Columns', 'Avg Missing %']
            dataset1_values = [dataset1_info["rows"], dataset1_info["columns"], total_missing_1]
            dataset2_values = [dataset2_info["rows"], dataset2_info["columns"], total_missing_2]
            
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                name=dataset1_info["name"],
                x=metrics,
                y=dataset1_values,
                marker_color='#1f77b4',
                opacity=0.7
            ))
            
            fig.add_trace(go.Bar(
                name=dataset2_info["name"],
                x=metrics,
                y=dataset2_values,
                marker_color='#ff7f0e',
                opacity=0.7
            ))
            
            fig.update_layout(
                title="Datasets Overview Comparison",
                xaxis_title="Metrics",
                yaxis_title="Values",
                barmode='group',
                template="plotly_white",
                height=400,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )
            
            return self._fig_to_json(fig)
            
        except Exception as e:
            print(f"Error creating datasets overview chart: {e}")
            return None 