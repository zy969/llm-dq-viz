import os
import sys
import json
import pandas as pd
import logging
from typing import Dict, Any

# 添加项目根目录到系统路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

from llm_workflow.workflow_manager import WorkflowManager
from backend.data_processor import DataProcessor

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_and_process_data(file_path: str) -> Dict[str, Any]:
    """
    加载并处理数据，生成数据摘要
    
    Args:
        file_path: CSV文件路径
        
    Returns:
        Dict: 数据摘要
    """
    # 加载数据
    df = pd.read_csv(file_path)
    logger.info(f"数据加载成功: {df.shape[0]} 行, {df.shape[1]} 列")
    
    # 使用DataProcessor进行基本处理（如果存在）
    try:
        processor = DataProcessor()
        processor.load_csv_to_db(file_path)
        basic_info = processor.get_basic_info()
        basic_stats = {
            "shape": (basic_info['row_count'], basic_info['column_count']),
            "columns": basic_info['columns'],
            "dtypes": basic_info['dtypes'],
            "missing_values": basic_info['missing_values_per_column'],
            "missing_percentage": basic_info['missing_percentage_per_column']
        }
        processor.close_connection()
    except Exception as e:
        logger.warning(f"DataProcessor使用失败，使用基本方法: {str(e)}")
        # 如果DataProcessor不可用，使用基本方法
        basic_stats = {
            "shape": df.shape,
            "columns": list(df.columns),
            "dtypes": df.dtypes.to_dict(),
            "missing_values": df.isnull().sum().to_dict(),
            "numeric_stats": df.describe().to_dict() if not df.select_dtypes(include=['number']).empty else {}
        }
    
    # 构建数据摘要
    data_summary = {
        "file_name": os.path.basename(file_path),
        "total_rows": df.shape[0],
        "total_columns": df.shape[1],
        "columns_info": [],
        "basic_statistics": basic_stats,
        "sample_data": df.head(5).to_dict(orient='records')
    }
    
    # 添加列详细信息
    for col in df.columns:
        col_info = {
            "name": col,
            "dtype": str(df[col].dtype),
            "missing_count": int(df[col].isnull().sum()),
            "missing_percentage": float(df[col].isnull().sum() / len(df) * 100),
            "unique_count": int(df[col].nunique()),
            "sample_values": df[col].dropna().head(5).tolist() if df[col].notna().any() else []
        }
        
        # 对于数值列，添加统计信息
        if df[col].dtype in ['int64', 'float64']:
            col_info.update({
                "mean": float(df[col].mean()) if df[col].notna().any() else None,
                "std": float(df[col].std()) if df[col].notna().any() else None,
                "min": float(df[col].min()) if df[col].notna().any() else None,
                "max": float(df[col].max()) if df[col].notna().any() else None
            })
        
        data_summary["columns_info"].append(col_info)
    
    return data_summary


def test_workflow_manager():
    """测试工作流管理器的完整流程"""
    
    # 检查API密钥
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("请设置GEMINI_API_KEY环境变量")
        return
    
    logger.info("="*50)
    logger.info("开始测试工作流管理器")
    logger.info("="*50)
    
    # 1. 加载测试数据
    data_file = os.path.join(project_root, "data", "TMDB_test.csv")
    if not os.path.exists(data_file):
        logger.error(f"测试数据文件不存在: {data_file}")
        return
    
    logger.info(f"加载测试数据: {data_file}")
    data_summary = load_and_process_data(data_file)
    
    # 2. 创建工作流管理器
    logger.info("创建工作流管理器...")
    workflow_manager = WorkflowManager(api_key=api_key, max_evaluation_retries=2)
    
    # 3. 执行工作流
    logger.info("执行数据分析工作流...")
    result = workflow_manager.execute_workflow(
        initial_data_summary=data_summary,
        auto_select_first=True  # 自动选择第一个建议
    )
    
    # 4. 显示结果
    logger.info("="*50)
    logger.info("工作流执行结果")
    logger.info("="*50)
    
    # 显示摘要
    summary = workflow_manager.get_workflow_summary(result)
    print("\n工作流摘要:")
    print(summary)
    
    # 显示质量洞察
    if result.get('quality_insights'):
        print("\n\n数据质量洞察:")
        for i, insight in enumerate(result['quality_insights'].get('insights', [])[:5]):
            print(f"\n{i+1}. {insight.get('type', 'N/A')} ({insight.get('severity', 'N/A')})")
            print(f"   描述: {insight.get('description', 'N/A')}")
            print(f"   影响列: {', '.join(insight.get('affected_columns', []))}")
    
    # 显示推荐建议
    if result.get('recommendations'):
        print("\n\n分析建议:")
        for i, rec in enumerate(result['recommendations'].get('recommendations', [])[:5]):
            print(f"\n{i+1}. {rec.get('title', 'N/A')}")
            print(f"   类型: {rec.get('action_type', 'N/A')}")
            print(f"   描述: {rec.get('description', 'N/A')}")
            if rec.get('suggested_visualization'):
                print(f"   推荐可视化: {rec.get('suggested_visualization')}")
    
    # 显示最终生成的内容
    if result.get('final_content'):
        print("\n\n生成的分析内容:")
        print("-"*50)
        print(result['final_content'].get('analysis_markdown', '无内容'))
        print("-"*50)
        
        # 显示Plotly图表配置（简化显示）
        if result['final_content'].get('plotly_json_schema'):
            print("\n生成的可视化配置:")
            plotly_config = result['final_content']['plotly_json_schema']
            if isinstance(plotly_config, dict):
                print(f"  图表类型: {plotly_config.get('data', [{}])[0].get('type', 'N/A') if plotly_config.get('data') else 'N/A'}")
                print(f"  图表标题: {plotly_config.get('layout', {}).get('title', 'N/A')}")
    
    # 保存完整结果到文件
    output_file = os.path.join(project_root, "llm_workflow", "test_workflow_result.json")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    logger.info(f"\n完整结果已保存到: {output_file}")
    
    # 显示执行历史
    print("\n\n执行历史:")
    for history in workflow_manager.get_execution_history():
        print(f"  - {history['timestamp']}: {history['workflow_id']} - {history['status']}")


def test_specific_recommendation():
    """测试选择特定建议的工作流"""
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("请设置GEMINI_API_KEY环境变量")
        return
    
    logger.info("="*50)
    logger.info("测试选择特定建议的工作流")
    logger.info("="*50)
    
    # 加载数据
    data_file = os.path.join(project_root, "data", "TMDB_test.csv")
    data_summary = load_and_process_data(data_file)
    
    # 创建工作流管理器
    workflow_manager = WorkflowManager(api_key=api_key, max_evaluation_retries=1)
    
    # 首先执行一次获取建议
    temp_result = workflow_manager.execute_workflow(
        initial_data_summary=data_summary,
        auto_select_first=False  # 不自动选择
    )
    
    if temp_result.get('recommendations') and temp_result['recommendations'].get('recommendations'):
        # 显示所有建议
        print("\n可用的建议:")
        recommendations = temp_result['recommendations']['recommendations']
        for i, rec in enumerate(recommendations):
            print(f"{i+1}. [{rec['id']}] {rec['title']}")
        
        # 选择第二个建议（如果存在）
        if len(recommendations) > 1:
            selected_id = recommendations[1]['id']
            logger.info(f"\n选择建议: {selected_id}")
            
            # 执行工作流，指定选择的建议
            result = workflow_manager.execute_workflow(
                initial_data_summary=data_summary,
                selected_recommendation_id=selected_id,
                auto_select_first=False
            )
            
            # 显示结果
            print("\n工作流执行结果:")
            print(workflow_manager.get_workflow_summary(result))
        else:
            logger.info("只有一个建议可用")


if __name__ == "__main__":
    # 运行主测试
    test_workflow_manager()
    
    # 可选：测试特定建议选择
    # print("\n\n" + "="*70 + "\n")
    # test_specific_recommendation() 