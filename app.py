from flask import Flask, render_template, request, jsonify, Response
import os
import atexit # 新增导入
import traceback # 新增导入
# import pandas as pd # Pandas 可能在其他地方仍需使用，暂时保留
from backend.data_processor import DataProcessor
from backend.visualization import Visualization
from backend.rule_search_engine import RuleSearchEngine
from backend.llm_interpreter import LLMInterpreter

# 添加LLM工作流相关导入
try:
    from llm_workflow.workflow_manager import WorkflowManager
    LLM_WORKFLOW_AVAILABLE = True
except ImportError as e:
    LLM_WORKFLOW_AVAILABLE = False
    print(f"LLM工作流不可用: {e}")

app = Flask(__name__, 
            static_folder='frontend/static',
            template_folder='frontend')

# 初始化数据处理器和可视化模块
# DataProcessor 不再接收 file_path，而是在上传后加载数据
_data_processor_instance = None # 修改：初始为 None
visualizer = None # Visualizer 的初始化也可能需要调整
_workflow_manager_instance = None  # 新增工作流管理器实例
_search_engine_instance = None  # 新增搜索引擎实例
_llm_interpreter_instance = None  # 新增LLM解读器实例

UPLOAD_FOLDER = 'data'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# 新增：DataProcessor 的懒加载函数
def get_data_processor():
    global _data_processor_instance
    if _data_processor_instance is None:
        _data_processor_instance = DataProcessor()
        # 注册关闭连接的函数，以便在程序退出时调用
        atexit.register(_data_processor_instance.close_connection)
    return _data_processor_instance

# 新增：WorkflowManager 的懒加载函数
def get_workflow_manager():
    global _workflow_manager_instance
    if not LLM_WORKFLOW_AVAILABLE:
        return None
    if _workflow_manager_instance is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return None
        _workflow_manager_instance = WorkflowManager(api_key=api_key, max_evaluation_retries=3)
    return _workflow_manager_instance

# 新增：SearchEngine 的懒加载函数
def get_search_engine():
    global _search_engine_instance
    if _search_engine_instance is None:
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return None
        _search_engine_instance = RuleSearchEngine(data_processor)
    return _search_engine_instance

# 新增：LLMInterpreter 的懒加载函数
def get_llm_interpreter():
    global _llm_interpreter_instance
    if _llm_interpreter_instance is None:
        try:
            _llm_interpreter_instance = LLMInterpreter()
        except Exception as e:
            print(f"Failed to initialize LLM interpreter: {e}")
            return None
    return _llm_interpreter_instance

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    global visualizer, _search_engine_instance # data_processor 现在通过 get_data_processor() 获取
    
    data_processor = get_data_processor() # 修改：使用函数获取实例

    if 'file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.endswith('.csv'):
        try:
            file_path = os.path.join(UPLOAD_FOLDER, 'uploaded.csv') # 仍然保存文件，以便 DataProcessor 读取
            file.save(file_path)
            
            # 加载数据到 DuckDB
            data_processor.load_csv_to_db(file_path)
            
            # 初始化可视化模块 (如果它依赖 DataProcessor 的特定状态)
            # 这里的 visualizer 初始化可能需要根据其内部实现来调整，
            # 因为 DataProcessor 不再直接持有 DataFrame。
            # 暂时假设 visualizer 可以直接使用 data_processor (它内部有 conn)
            visualizer = Visualization(data_processor) 
            
            # 重置搜索引擎实例，确保使用新数据
            _search_engine_instance = None
            
            # 获取基本信息
            basic_info = data_processor.get_basic_info()
            if 'error' in basic_info:
                 return jsonify(basic_info), 500
            return jsonify(basic_info)
        except Exception as e:
            return jsonify({'error': f'Failed to process file: {str(e)}'}), 500
    
    return jsonify({'error': 'Only CSV files are supported'}), 400

@app.route('/basic_info')
def get_basic_info_route(): # 重命名以避免与 data_processor 方法冲突
    data_processor = get_data_processor() # 修改：使用函数获取实例
    if data_processor is None or data_processor.conn is None: # 检查 DuckDB 连接
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    basic_info = data_processor.get_basic_info()
    if 'error' in basic_info:
        return jsonify(basic_info), 500
    return jsonify(basic_info)

@app.route('/dashboard_counts')
def get_dashboard_counts_route():
    data_processor = get_data_processor() # 修改：使用函数获取实例
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    dashboard_data = data_processor.get_dashboard_counts()
    if 'error' in dashboard_data:
        return jsonify(dashboard_data), 500
    return jsonify(dashboard_data)

@app.route('/column_types_summary')
def get_column_types_summary_route():
    data_processor = get_data_processor() # 修改：使用函数获取实例
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    types_summary = data_processor.get_column_types_summary()
    if 'error' in types_summary:
        return jsonify(types_summary), 500
    return jsonify(types_summary)

@app.route('/preprocess')
def preprocess_data_route(): # 重命名
    data_processor = get_data_processor() # 修改：使用函数获取实例
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    # 执行数据预处理 (调用 DataProcessor 中的占位符方法)
    processed_info = data_processor.preprocess_data()
    return jsonify(processed_info)

@app.route('/visualizations')
def get_visualizations():
    # visualizer 依赖于 data_processor, data_processor 通过 get_data_processor() 获取
    # 如果 visualizer 未初始化 (通常在 /upload 后)，则会出错
    data_processor = get_data_processor() # 确保 data_processor 初始化过程被触发 (如果还没的话)
    if visualizer is None or data_processor.conn is None : # Visualizer 可能也需要检查 data_processor 的状态
        return jsonify({'error': 'Please upload a data file and initialize visualization module first'}), 400
    
    # 调用 generate_all_visualizations，它现在只包含缺失值分析
    viz_data = visualizer.generate_all_visualizations() 
    if 'error' in viz_data:
        return jsonify(viz_data), 500
    return jsonify(viz_data)

@app.route('/llm_analysis')
def llm_analysis():
    """重定向到新的LLM工作流API"""
    return jsonify({
        'message': 'Please use the new LLM workflow endpoints: /api/llm_workflow, /api/llm_workflow/recommendations, /api/llm_workflow/execute'
    })

@app.route('/api/llm_workflow', methods=['POST'])
def start_llm_workflow():
    """启动LLM多智能体工作流"""
    try:
        # 检查LLM工作流是否可用
        if not LLM_WORKFLOW_AVAILABLE:
            return jsonify({
                'error': 'LLM工作流模块不可用。请检查相关依赖是否正确安装。',
                'available': False
            }), 500
        
        # 检查API密钥是否配置
        workflow_manager = get_workflow_manager()
        if workflow_manager is None:
            return jsonify({
                'error': 'GEMINI_API_KEY环境变量未设置。请配置后重试。',
                'available': False
            }), 400
        
        # 检查是否有数据已上传
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({
                'error': '请先上传数据文件',
                'available': False
            }), 400
        
        # 获取数据摘要用于工作流
        basic_info = data_processor.get_basic_info()
        if 'error' in basic_info:
            return jsonify({
                'error': f'获取数据摘要失败: {basic_info["error"]}',
                'available': False
            }), 500
        
        # 准备数据摘要格式以适配工作流
        data_summary = {
            'total_rows': basic_info.get('row_count', 0),
            'total_columns': basic_info.get('column_count', 0),
            'columns': basic_info.get('columns', []),
            'dtypes': basic_info.get('dtypes', {}),
            'missing_values_per_column': basic_info.get('missing_values_per_column', {}),
            'missing_percentage_per_column': basic_info.get('missing_percentage_per_column', {}),
            'sample_data': basic_info.get('sample_data', [])[:50],  # 增加到50行样本
            'file_name': 'uploaded.csv'
        }
        
        # 转换为工作流需要的格式
        columns_info = []
        for col in basic_info.get('columns', []):
            col_info = {
                'name': col,
                'dtype': basic_info.get('dtypes', {}).get(col, 'unknown'),
                'missing_count': basic_info.get('missing_values_per_column', {}).get(col, 0),
                'missing_percentage': basic_info.get('missing_percentage_per_column', {}).get(col, 0),
                'unique_count': len(set([row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None])) if basic_info.get('sample_data') else 0
            }
            
            # 为数值列添加统计信息
            dtype = col_info['dtype']
            if dtype in ['int64', 'float64', 'int32', 'float32'] or any(t in dtype.upper() for t in ['BIGINT', 'INTEGER', 'DOUBLE', 'FLOAT', 'REAL']):
                numeric_values = [row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None and isinstance(row.get(col), (int, float))]
                if numeric_values:
                    col_info.update({
                        'min': min(numeric_values),
                        'max': max(numeric_values),
                        'mean': sum(numeric_values) / len(numeric_values),
                        'std': (sum((x - sum(numeric_values) / len(numeric_values))**2 for x in numeric_values) / len(numeric_values))**0.5 if len(numeric_values) > 1 else 0
                    })
            
            # 为分类列添加top_values信息
            elif dtype in ['object', 'category'] or any(t in dtype.upper() for t in ['VARCHAR', 'TEXT', 'STRING']):
                categorical_values = [row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None]
                if categorical_values:
                    from collections import Counter
                    value_counts = Counter(categorical_values)
                    col_info['top_values'] = dict(value_counts.most_common(5))  # 前5个最常见的值
            
            columns_info.append(col_info)
        
        data_summary['columns_info'] = columns_info
        
        # 启动工作流（只生成洞察和建议，不执行选定建议）
        result = workflow_manager.execute_workflow(
            initial_data_summary=data_summary,
            selected_recommendation_id=None,
            auto_select_first=False
        )
        
        if result.get('status') == 'failed':
            return jsonify({
                'error': f'工作流执行失败: {result.get("error", "未知错误")}',
                'available': True
            }), 500
        
        # 返回洞察和建议
        response_data = {
            'workflow_id': result.get('workflow_id'),
            'status': result.get('status'),
            'available': True,
            'insights': result.get('quality_insights', {}),
            'recommendations': result.get('recommendations', {}),
            'data_summary': {
                'total_rows': data_summary['total_rows'],
                'total_columns': data_summary['total_columns'],
                'missing_columns': len([col for col in columns_info if col['missing_percentage'] > 0])
            }
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        error_msg = f'LLM工作流启动失败: {str(e)}'
        print(f"LLM工作流错误详情: {traceback.format_exc()}")
        return jsonify({
            'error': error_msg,
            'available': LLM_WORKFLOW_AVAILABLE
        }), 500

@app.route('/api/llm_workflow/recommendations', methods=['GET'])
def get_recommendations():
    """获取工作流生成的建议列表"""
    try:
        workflow_manager = get_workflow_manager()
        if workflow_manager is None:
            return jsonify({'error': 'LLM工作流不可用'}), 400
        
        # 获取最近的工作流执行历史
        history = workflow_manager.get_execution_history()
        if not history:
            return jsonify({'error': '没有找到工作流执行历史'}), 404
        
        # 获取最近一次成功的执行结果（这里简化处理，实际应用中可能需要更复杂的状态管理）
        # 由于当前设计，我们建议前端将建议存储在客户端，或者重新执行工作流
        return jsonify({
            'message': '请重新启动工作流以获取最新建议',
            'execution_history': history
        })
        
    except Exception as e:
        return jsonify({'error': f'获取建议失败: {str(e)}'}), 500

@app.route('/api/llm_workflow/execute', methods=['POST'])
def execute_selected_recommendation():
    """执行用户选择的建议"""
    try:
        # 检查请求数据
        request_data = request.get_json()
        if not request_data:
            return jsonify({'error': '请求数据为空'}), 400
        
        selected_recommendation = request_data.get('recommendation')
        if not selected_recommendation:
            return jsonify({'error': '未提供选定的建议'}), 400
        
        # 检查工作流是否可用
        workflow_manager = get_workflow_manager()
        if workflow_manager is None:
            return jsonify({'error': 'LLM工作流不可用'}), 400
        
        # 检查数据处理器
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({'error': '请先上传数据文件'}), 400
        
        # 重新获取数据摘要
        basic_info = data_processor.get_basic_info()
        if 'error' in basic_info:
            return jsonify({'error': f'获取数据摘要失败: {basic_info["error"]}'}), 500
        
        # 准备数据摘要（与启动工作流时相同的逻辑）
        data_summary = {
            'total_rows': basic_info.get('row_count', 0),
            'total_columns': basic_info.get('column_count', 0),
            'columns': basic_info.get('columns', []),
            'dtypes': basic_info.get('dtypes', {}),
            'missing_values_per_column': basic_info.get('missing_values_per_column', {}),
            'missing_percentage_per_column': basic_info.get('missing_percentage_per_column', {}),
            'sample_data': basic_info.get('sample_data', [])[:50],
            'file_name': 'uploaded.csv'
        }
        
        # 转换为工作流需要的格式
        columns_info = []
        for col in basic_info.get('columns', []):
            col_info = {
                'name': col,
                'dtype': basic_info.get('dtypes', {}).get(col, 'unknown'),
                'missing_count': basic_info.get('missing_values_per_column', {}).get(col, 0),
                'missing_percentage': basic_info.get('missing_percentage_per_column', {}).get(col, 0),
                'unique_count': len(set([row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None])) if basic_info.get('sample_data') else 0
            }
            
            # 为数值列添加统计信息
            dtype = col_info['dtype']
            if dtype in ['int64', 'float64', 'int32', 'float32'] or any(t in dtype.upper() for t in ['BIGINT', 'INTEGER', 'DOUBLE', 'FLOAT', 'REAL']):
                numeric_values = [row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None and isinstance(row.get(col), (int, float))]
                if numeric_values:
                    col_info.update({
                        'min': min(numeric_values),
                        'max': max(numeric_values),
                        'mean': sum(numeric_values) / len(numeric_values),
                        'std': (sum((x - sum(numeric_values) / len(numeric_values))**2 for x in numeric_values) / len(numeric_values))**0.5 if len(numeric_values) > 1 else 0
                    })
            
            # 为分类列添加top_values信息
            elif dtype in ['object', 'category'] or any(t in dtype.upper() for t in ['VARCHAR', 'TEXT', 'STRING']):
                categorical_values = [row.get(col) for row in basic_info.get('sample_data', []) if row.get(col) is not None]
                if categorical_values:
                    from collections import Counter
                    value_counts = Counter(categorical_values)
                    col_info['top_values'] = dict(value_counts.most_common(5))  # 前5个最常见的值
            
            columns_info.append(col_info)
        
        data_summary['columns_info'] = columns_info
        
        # 执行完整的工作流，包括生成内容和可视化
        from llm_workflow.agents import ContentVisualizationGenerationAgent, EvaluationAgent
        
        # 直接使用内容生成智能体
        content_agent = ContentVisualizationGenerationAgent()
        generated_content = content_agent.run(
            selected_recommendation=selected_recommendation,
            data_info=data_summary
        )
        
        # 使用评估智能体验证结果
        eval_agent = EvaluationAgent()
        evaluation_result = eval_agent.run(
            generated_content=generated_content,
            original_recommendation=selected_recommendation,
            data_reference=data_summary
        )
        
        # 返回生成的内容和评估结果
        response_data = {
            'selected_recommendation': selected_recommendation,
            'generated_content': generated_content,
            'evaluation_result': evaluation_result,
            'success': True
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        error_msg = f'执行建议失败: {str(e)}'
        print(f"执行建议错误详情: {traceback.format_exc()}")
        return jsonify({
            'error': error_msg,
            'success': False
        }), 500

@app.route('/outlier-analysis/<field>')
def analyze_outliers(field):
    data_processor = get_data_processor()
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
        
    # 获取查询参数中的方法列表，如果没有则使用默认方法
    methods = request.args.get('methods')
    methods_list = methods.split(',') if methods else None
    
    # 分析离群值
    outlier_analysis = visualizer.analyze_outliers(field, methods_list)
    if 'error' in outlier_analysis:
        return jsonify(outlier_analysis), 500
    return jsonify(outlier_analysis)

@app.route('/duplicate-analysis')
def analyze_duplicates():
    data_processor = get_data_processor()
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
        
    # 获取查询参数中的字段，如果没有则分析整行重复
    field = request.args.get('field')
    
    # 分析重复值
    duplicate_analysis = visualizer.analyze_duplicates(field)
    if 'error' in duplicate_analysis:
        return jsonify(duplicate_analysis), 500
    return jsonify(duplicate_analysis)

@app.route('/time-series-analysis')
def analyze_time_series():
    data_processor = get_data_processor()
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
        
    # 获取查询参数
    date_field = request.args.get('date_field')
    if not date_field:
        return jsonify({'error': 'Date field is required (date_field)'}), 400
        
    value_field = request.args.get('value_field')  # 可选
    interval = request.args.get('interval', 'month')  # 默认为'month'
    
    # 分析时间序列
    time_series_analysis = visualizer.analyze_time_series(date_field, value_field, interval)
    if 'error' in time_series_analysis:
        return jsonify(time_series_analysis), 500
    return jsonify(time_series_analysis)

@app.route('/data-drift-analysis')
def analyze_data_drift():
    data_processor = get_data_processor()
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
        
    # 获取查询参数
    date_field = request.args.get('date_field')
    if not date_field:
        return jsonify({'error': 'Date field is required (date_field)'}), 400
        
    fields = request.args.get('fields')  # 可选，逗号分隔的字段列表
    fields_list = fields.split(',') if fields else None
    
    time_period = request.args.get('time_period', 'month')  # 默认为'month'
    
    # 分析数据漂移
    data_drift_analysis = visualizer.analyze_data_drift(date_field, fields_list, time_period)
    if 'error' in data_drift_analysis:
        return jsonify(data_drift_analysis), 500
    return jsonify(data_drift_analysis)

@app.route('/fairness-analysis')
def analyze_fairness():
    data_processor = get_data_processor()
    if data_processor is None or data_processor.conn is None:
        return jsonify({'error': 'Please upload a data file first'}), 400
    
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
        
    # 获取查询参数
    group_field = request.args.get('group_field')
    if not group_field:
        return jsonify({'error': 'Group field is required (group_field)'}), 400
        
    value_field = request.args.get('value_field')
    if not value_field:
        return jsonify({'error': 'Value field is required (value_field)'}), 400
    
    # 分析公平性
    fairness_analysis = visualizer.analyze_fairness(group_field, value_field)
    if 'error' in fairness_analysis:
        return jsonify(fairness_analysis), 500
    return jsonify(fairness_analysis)

@app.route('/compare-datasets')
def compare_two_datasets():
    """比较两个数据集的API端点"""
    # 获取查询参数
    dataset1 = request.args.get('dataset1')
    dataset2 = request.args.get('dataset2')
    fields = request.args.get('fields')  # 可选，逗号分隔的字段列表
    
    if not dataset1:
        return jsonify({'error': 'Dataset1 parameter is required'}), 400
    if not dataset2:
        return jsonify({'error': 'Dataset2 parameter is required'}), 400
    
    # 检查是否有可视化器
    if visualizer is None:
        return jsonify({'error': 'Please initialize visualization module first'}), 400
    
    # 构建文件路径
    import os
    dataset1_path = os.path.join('data', dataset1)
    dataset2_path = os.path.join('data', dataset2)
    
    # 解析字段列表
    fields_list = fields.split(',') if fields else None
    
    # 执行比较
    comparison_result = visualizer.compare_two_datasets(dataset1_path, dataset2_path, fields_list)
    
    if 'error' in comparison_result:
        return jsonify(comparison_result), 500
    
    return jsonify(comparison_result)

@app.route('/list-available-datasets')
def list_available_datasets():
    """列出data目录下可用的CSV文件"""
    import os
    
    data_dir = 'data'
    if not os.path.exists(data_dir):
        return jsonify({'error': 'Data directory not found'}), 404
    
    try:
        # 获取所有CSV文件
        csv_files = []
        for file in os.listdir(data_dir):
            if file.endswith('.csv'):
                file_path = os.path.join(data_dir, file)
                file_size = os.path.getsize(file_path)
                csv_files.append({
                    'filename': file,
                    'size_bytes': file_size,
                    'size_mb': round(file_size / (1024 * 1024), 2)
                })
        
        # 按文件名排序
        csv_files.sort(key=lambda x: x['filename'])
        
        return jsonify({
            'datasets': csv_files,
            'count': len(csv_files)
        })
        
    except Exception as e:
        return jsonify({'error': f'Error listing datasets: {str(e)}'}), 500

# === 自定义规则搜索引擎 API ===

@app.route('/api/search/columns', methods=['GET'])
def get_search_columns():
    """获取可用于搜索的列信息"""
    search_engine = get_search_engine()
    if search_engine is None:
        return jsonify({'error': '请先上传数据文件'}), 400
    
    columns_info = search_engine.get_available_columns()
    return jsonify(columns_info)

@app.route('/api/search/statistics/<field>', methods=['GET'])
def get_field_statistics(field):
    """获取指定字段的统计信息"""
    search_engine = get_search_engine()
    if search_engine is None:
        return jsonify({'error': '请先上传数据文件'}), 400
    
    try:
        # 获取字段统计
        stats_result = search_engine.get_field_statistics(field)
        return jsonify({'statistics': stats_result})
        
    except Exception as e:
        return jsonify({'error': f'获取统计信息失败: {str(e)}'}), 500

@app.route('/api/search', methods=['POST'])
def execute_search():
    """执行自定义规则搜索"""
    search_engine = get_search_engine()
    if search_engine is None:
        return jsonify({'error': '请先上传数据文件'}), 400
    
    try:
        data = request.get_json()
        rules = data.get('rules', [])
        page = int(data.get('page', 1))
        per_page = int(data.get('per_page', 50))
        
        # 计算offset
        offset = (page - 1) * per_page
        
        # 执行搜索
        search_result = search_engine.search(rules, per_page, offset)
        
        if 'error' in search_result:
            return jsonify(search_result), 500
        
        # 格式化返回结果
        return jsonify({
            'data': search_result.get('data', []),
            'total': search_result.get('total_count', 0),
            'page': page,
            'per_page': per_page,
            'sql_query': search_result.get('sql_query', ''),
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'搜索执行失败: {str(e)}'}), 500

@app.route('/api/search/export', methods=['POST'])
def export_search_results():
    """导出搜索结果"""
    from flask import Response
    import io
    
    search_engine = get_search_engine()
    if search_engine is None:
        return jsonify({'error': '请先上传数据文件'}), 400
    
    try:
        data = request.get_json()
        rules = data.get('rules', [])
        
        # 执行搜索获取所有结果（不分页）
        search_result = search_engine.search(rules, limit=None, offset=0)
        
        if 'error' in search_result:
            return jsonify(search_result), 500
        
        # 将结果转换为CSV
        import pandas as pd
        df = pd.DataFrame(search_result.get('data', []))
        
        if df.empty:
            return jsonify({'error': '没有数据可导出'}), 400
        
        # 创建CSV字符串
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8')
        csv_data = output.getvalue()
        output.close()
        
        # 返回CSV文件
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={
                'Content-Disposition': 'attachment; filename=search_results.csv',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )
        
    except Exception as e:
        return jsonify({'error': f'导出失败: {str(e)}'}), 500

# === LLM 可视化解读 API ===

@app.route('/api/llm_interpret/data_statistics', methods=['POST'])
def interpret_data_statistics():
    """使用LLM解读数据统计摘要"""
    try:
        llm_interpreter = get_llm_interpreter()
        if llm_interpreter is None:
            return jsonify({'error': 'LLM解读器初始化失败，请检查GEMINI_API_KEY环境变量'}), 500
        
        # 获取数据统计信息
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({'error': '请先上传数据文件'}), 400
        
        # 获取基本信息和仪表盘统计
        basic_info = data_processor.get_basic_info()
        dashboard_counts = data_processor.get_dashboard_counts()
        
        if 'error' in basic_info:
            return jsonify({'error': f'获取数据信息失败: {basic_info["error"]}'}), 500
        
        # 合并统计数据
        stats_data = {
            'row_count': basic_info.get('row_count', 0),
            'column_count': basic_info.get('column_count', 0),
            'total_missing_cells': basic_info.get('total_missing_cells', 0),
            'numeric_column_count': dashboard_counts.get('numeric_column_count', 0),
            'categorical_column_count': dashboard_counts.get('categorical_column_count', 0),
        }
        
        # 生成解读
        interpretation = llm_interpreter.interpret_data_statistics(stats_data)
        
        return jsonify({
            'interpretation': interpretation,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': f'LLM解读失败: {str(e)}',
            'success': False
        }), 500

@app.route('/api/llm_interpret/missing_values', methods=['POST'])
def interpret_missing_values():
    """使用LLM解读缺失值分析结果"""
    try:
        llm_interpreter = get_llm_interpreter()
        if llm_interpreter is None:
            return jsonify({'error': 'LLM解读器初始化失败，请检查GEMINI_API_KEY环境变量'}), 500
        
        # 检查数据和可视化器
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({'error': '请先上传数据文件'}), 400
        
        if visualizer is None:
            return jsonify({'error': 'Please generate visualization charts first'}), 400
        
        # 获取缺失值分析数据
        column_summary = data_processor.get_column_types_summary()
        if 'error' in column_summary:
            return jsonify({'error': f'获取列类型信息失败: {column_summary["error"]}'}), 500
        
        missing_values_data = visualizer._visualize_missing_values(column_summary)
        if 'error' in missing_values_data:
            return jsonify({'error': f'获取缺失值数据失败: {missing_values_data["error"]}'}), 500
        
        # 生成解读
        interpretation = llm_interpreter.interpret_missing_values_analysis(missing_values_data)
        
        return jsonify({
            'interpretation': interpretation,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': f'LLM解读失败: {str(e)}',
            'success': False
        }), 500

@app.route('/api/llm_interpret/box_plots', methods=['POST'])
def interpret_box_plots():
    """使用LLM解读箱线图分析结果"""
    try:
        llm_interpreter = get_llm_interpreter()
        if llm_interpreter is None:
            return jsonify({'error': 'LLM interpreter initialization failed, please check GEMINI_API_KEY environment variable'}), 500
        
        # 检查数据和可视化器
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({'error': 'Please upload a data file first'}), 400
        
        if visualizer is None:
            return jsonify({'error': 'Please generate visualization charts first'}), 400
        
        # 获取箱线图数据
        column_summary = data_processor.get_column_types_summary()
        if 'error' in column_summary:
            return jsonify({'error': f'Failed to get column type information: {column_summary["error"]}'}), 500
        
        box_data = visualizer.get_box_diagram_data(column_summary)
        if 'error' in box_data:
            return jsonify({'error': f'Failed to get box plot data: {box_data["error"]}'}), 500
        
        # 生成解读
        interpretation = llm_interpreter.interpret_box_plots_analysis(box_data)
        
        return jsonify({
            'interpretation': interpretation,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': f'LLM analysis failed: {str(e)}',
            'success': False
        }), 500

@app.route('/api/llm_interpret/outlier_detection', methods=['POST'])
def interpret_outlier_detection():
    """使用LLM解读异常值检测结果"""
    try:
        llm_interpreter = get_llm_interpreter()
        if llm_interpreter is None:
            return jsonify({'error': 'LLM interpreter initialization failed, please check GEMINI_API_KEY environment variable'}), 500
        
        # 获取请求数据
        request_data = request.get_json()
        if not request_data or 'outlier_data' not in request_data:
            return jsonify({'error': 'Please provide outlier detection data'}), 400
        
        outlier_data = request_data['outlier_data']
        
        # 生成解读
        interpretation = llm_interpreter.interpret_outlier_detection(outlier_data)
        
        return jsonify({
            'interpretation': interpretation,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': f'LLM analysis failed: {str(e)}',
            'success': False
        }), 500

@app.route('/api/llm_interpret/correlation_heatmap', methods=['POST'])
def interpret_correlation_heatmap():
    """使用LLM解读相关性热力图结果"""
    try:
        llm_interpreter = get_llm_interpreter()
        if llm_interpreter is None:
            return jsonify({'error': 'LLM interpreter initialization failed, please check GEMINI_API_KEY environment variable'}), 500
        
        # 检查数据和可视化器
        data_processor = get_data_processor()
        if data_processor is None or data_processor.conn is None:
            return jsonify({'error': 'Please upload a data file first'}), 400
        
        if visualizer is None:
            return jsonify({'error': 'Please generate visualization charts first'}), 400
        
        # 获取列类型信息
        column_summary = data_processor.get_column_types_summary()
        if 'error' in column_summary:
            return jsonify({'error': f'Failed to get column type information: {column_summary["error"]}'}), 500
        
        # 获取相关性热力图数据
        correlation_data = visualizer._generate_correlations(column_summary)
        if 'error' in correlation_data:
            return jsonify({'error': f'Failed to get correlation data: {correlation_data["error"]}'}), 500
        
        # 生成解读
        interpretation = llm_interpreter.interpret_correlation_heatmap(correlation_data)
        
        return jsonify({
            'interpretation': interpretation,
            'success': True
        })
        
    except Exception as e:
        return jsonify({
            'error': f'LLM analysis failed: {str(e)}',
            'success': False
        }), 500

if __name__ == '__main__':
    # 确保在应用退出时关闭 DuckDB 连接
    # try-finally 块不再需要，因为 atexit 会处理关闭
    app.run(debug=True, port=8080)
    # finally: # 移除
    #     dp = get_data_processor() # 移除
    #     if dp: # 移除
    #         dp.close_connection() # 移除 