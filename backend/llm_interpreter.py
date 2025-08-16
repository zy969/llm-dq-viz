from google import genai
from google.genai import types
import json
import os
from typing import Dict, Any, Optional


class LLMInterpreter:
    """使用Gemini 2.0 Flash对数据可视化结果进行自然语言解读"""
    
    def __init__(self, api_key: Optional[str] = None):
        """初始化LLM解读器
        
        Args:
            api_key: Gemini API密钥，如果为None则从环境变量获取
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        # 使用新版API初始化客户端
        self.client = genai.Client(api_key=self.api_key)
        self.model = "gemini-2.0-flash"
        
    def interpret_data_statistics(self, stats_data: Dict[str, Any]) -> str:
        """解读数据统计摘要
        
        Args:
            stats_data: 包含数据统计信息的字典
            
        Returns:
            str: 自然语言解读结果（约200字英文）
        """
        prompt = f"""
Analyze the following dataset statistics and provide key insights in approximately 200 words in English:

Dataset Overview:
- Total Rows: {stats_data.get('row_count', 'N/A')}
- Total Columns: {stats_data.get('column_count', 'N/A')}
- Missing Cells: {stats_data.get('total_missing_cells', 'N/A')}
- Numeric Columns: {stats_data.get('numeric_column_count', 'N/A')}
- Categorical Columns: {stats_data.get('categorical_column_count', 'N/A')}

Please provide insights about:
1. Dataset size and complexity
2. Data completeness and quality
3. Column type distribution
4. Potential data quality concerns
5. Recommendations for analysis

Focus on actionable insights and keep the response concise and professional.
"""
        
        try:
            # 创建生成配置
            config = types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
                top_p=0.8,
                top_k=40
            )
            
            # 调用新版API
            response = self.client.models.generate_content(
                model=self.model,
                config=config,
                contents=prompt
            )
            
            if response.candidates:
                return response.candidates[0].content.parts[0].text.strip()
            return "Unable to generate interpretation"
        except Exception as e:
            return f"Error generating interpretation: {str(e)}"
    
    def interpret_missing_values_analysis(self, missing_data: Dict[str, Any]) -> str:
        """解读缺失值分析结果
        
        Args:
            missing_data: 缺失值分析数据
            
        Returns:
            str: 自然语言解读结果（约200字英文）
        """
        missing_counts = missing_data.get('raw_counts', {})
        missing_percentages = missing_data.get('raw_percentages', {})
        
        if not missing_counts:
            return "No missing values detected in the dataset. This indicates good data quality and completeness, which is excellent for analysis. All features have complete information, reducing the need for imputation strategies and ensuring reliable statistical analysis results."
        
        # 找出缺失值最多的字段
        top_missing = sorted(missing_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        prompt = f"""
Analyze the missing values pattern in this dataset and provide insights in approximately 200 words in English:

Missing Values Summary:
- Total columns with missing values: {len(missing_counts)}
- Top columns with missing data: {', '.join([f"{col}: {count} ({missing_percentages.get(col, 0):.1f}%)" for col, count in top_missing])}

Missing Values Details:
{json.dumps(missing_percentages, indent=2)}

Please analyze:
1. Missing data pattern and severity
2. Which columns are most affected
3. Potential impact on analysis
4. Recommended strategies for handling missing values
5. Data quality assessment

Provide actionable insights for data preprocessing and analysis planning.
"""
        
        try:
            # 创建生成配置
            config = types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
                top_p=0.8,
                top_k=40
            )
            
            # 调用新版API
            response = self.client.models.generate_content(
                model=self.model,
                config=config,
                contents=prompt
            )
            
            if response.candidates:
                return response.candidates[0].content.parts[0].text.strip()
            return "Unable to generate missing values interpretation"
        except Exception as e:
            return f"Error generating missing values interpretation: {str(e)}"
    
    def interpret_box_plots_analysis(self, box_data: Dict[str, Any]) -> str:
        """解读箱线图分析结果
        
        Args:
            box_data: 箱线图数据
            
        Returns:
            str: 自然语言解读结果（约200字英文）
        """
        numeric_columns = box_data.get('numeric_columns', [])
        data_for_boxplot = box_data.get('data_for_boxplot', {})
        
        if not numeric_columns:
            return "No numeric columns available for box plot analysis. Consider converting categorical variables to numeric if appropriate, or focus on categorical analysis methods for this dataset."
        
        # 分析数值分布特征
        analysis_summary = []
        for col in numeric_columns[:5]:  # 分析前5个数值列
            if col in data_for_boxplot and data_for_boxplot[col]:
                values = data_for_boxplot[col]
                if len(values) > 0:
                    analysis_summary.append(f"{col}: {len(values)} values, range {min(values):.2f} to {max(values):.2f}")
        
        prompt = f"""
Analyze the box plot results for these numeric columns and provide insights in approximately 200 words in English:

Numeric Columns Analyzed: {len(numeric_columns)}
Columns: {', '.join(numeric_columns[:10])}  # Show first 10

Sample Analysis:
{chr(10).join(analysis_summary)}

Please provide insights about:
1. Distribution characteristics and patterns
2. Potential outliers and anomalies
3. Data spread and variability
4. Recommendations for statistical analysis
5. Quality of numeric data

Focus on practical implications for data analysis and modeling.
"""
        
        try:
            # 创建生成配置
            config = types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
                top_p=0.8,
                top_k=40
            )
            
            # 调用新版API
            response = self.client.models.generate_content(
                model=self.model,
                config=config,
                contents=prompt
            )
            
            if response.candidates:
                return response.candidates[0].content.parts[0].text.strip()
            return "Unable to generate box plot interpretation"
        except Exception as e:
            return f"Error generating box plot interpretation: {str(e)}"
    
    def interpret_outlier_detection(self, outlier_data: Dict[str, Any]) -> str:
        """解读异常值检测结果
        
        Args:
            outlier_data: 异常值检测数据
            
        Returns:
            str: 自然语言解读结果（约200字英文）
        """
        field_name = outlier_data.get('field', 'Unknown')
        methods_used = outlier_data.get('methods_used', [])
        total_outliers = outlier_data.get('total_outliers', 0)
        total_points = outlier_data.get('total_data_points', 0)
        outlier_percentage = outlier_data.get('outlier_percentage', 0)
        
        method_results = outlier_data.get('method_results', {})
        
        prompt = f"""
Analyze the outlier detection results and provide insights in approximately 200 words in English:

Field Analyzed: {field_name}
Methods Used: {', '.join(methods_used)}
Total Data Points: {total_points}
Total Outliers Found: {total_outliers}
Outlier Percentage: {outlier_percentage:.2f}%

Method-specific Results:
{json.dumps(method_results, indent=2)}

Please analyze:
1. Severity of outlier problem
2. Consistency across detection methods
3. Potential causes of outliers
4. Impact on data analysis
5. Recommended actions (remove, transform, or investigate)

Provide practical guidance for handling these anomalies in analysis.
"""
        
        try:
            # 创建生成配置
            config = types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
                top_p=0.8,
                top_k=40
            )
            
            # 调用新版API
            response = self.client.models.generate_content(
                model=self.model,
                config=config,
                contents=prompt
            )
            
            if response.candidates:
                return response.candidates[0].content.parts[0].text.strip()
            return "Unable to generate outlier detection interpretation"
        except Exception as e:
            return f"Error generating outlier detection interpretation: {str(e)}"
    
    def interpret_correlation_heatmap(self, correlation_data: Dict[str, Any]) -> str:
        """解读相关性热力图结果
        
        Args:
            correlation_data: 相关性矩阵数据
            
        Returns:
            str: 自然语言解读结果（约200字英文）
        """
        # 适配实际的数据结构
        correlation_matrix_info = correlation_data.get('correlation_matrix', {})
        
        if not correlation_matrix_info:
            return "Unable to compute correlation matrix. This may be due to insufficient numeric data or data quality issues. Please ensure the dataset contains numeric variables for correlation analysis."
        
        numeric_columns = correlation_matrix_info.get('columns', [])
        correlation_values = correlation_matrix_info.get('data', [])
        
        if not numeric_columns or not correlation_values:
            return "No numeric columns available for correlation analysis. Consider converting categorical variables to numeric if appropriate, or focus on categorical association analysis methods for this dataset."
        
        # 分析强相关性对
        strong_correlations = []
        for i, col1 in enumerate(numeric_columns):
            for j, col2 in enumerate(numeric_columns):
                if i != j and i < len(correlation_values) and j < len(correlation_values[i]):
                    corr_value = correlation_values[i][j]
                    if abs(corr_value) >= 0.7:  # 强相关性阈值
                        strong_correlations.append(f"{col1} - {col2}: {corr_value:.3f}")
        
        # 取前5个最强的相关性
        strong_correlations = strong_correlations[:5]
        
        prompt = f"""
Analyze the correlation heatmap results and provide insights in approximately 200 words in English:

Variables Analyzed: {len(numeric_columns)}
Numeric Columns: {', '.join(numeric_columns[:10])}  # Show first 10

Strong Correlations (|r| >= 0.7):
{chr(10).join(strong_correlations) if strong_correlations else "No strong correlations found"}

Correlation Matrix Summary:
- Total variable pairs: {len(numeric_columns) * (len(numeric_columns) - 1) // 2}
- Variables with strong correlations: {len(set([pair.split(' - ')[0] for pair in strong_correlations] + [pair.split(' - ')[1] for pair in strong_correlations]))}

Please analyze:
1. Key correlation patterns and relationships
2. Multicollinearity concerns for modeling
3. Feature selection implications
4. Potential causal relationships (with appropriate caveats)
5. Recommendations for statistical analysis

Focus on practical insights for data analysis and modeling decisions.
"""
        
        try:
            # 创建生成配置
            config = types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=300,
                top_p=0.8,
                top_k=40
            )
            
            # 调用新版API
            response = self.client.models.generate_content(
                model=self.model,
                config=config,
                contents=prompt
            )
            
            if response.candidates:
                return response.candidates[0].content.parts[0].text.strip()
            return "Unable to generate correlation heatmap interpretation"
        except Exception as e:
            return f"Error generating correlation heatmap interpretation: {str(e)}" 