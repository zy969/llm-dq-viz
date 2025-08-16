import os
import sys
import json
import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime

# 添加项目根目录到系统路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

# 导入智能体类
from llm_workflow.agents import (
    DataQualityInsightAgent,
    RecommendationAgent,
    ContentVisualizationGenerationAgent,
    EvaluationAgent
)

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WorkflowManager:
    """
    工作流管理器类，用于编排和控制整个数据分析流程
    """
    
    def __init__(self, api_key: Optional[str] = None, max_evaluation_retries: int = 3):
        """
        初始化工作流管理器
        max_evaluation_retries: int = 3,反馈次数默认为3，你可以自己设置不同的数字，然后做实验
        
        Args:
            api_key: Gemini API密钥
            max_evaluation_retries: 评估智能体的最大反馈重试次数
        """
        # 实例化所有四个智能体
        self.data_quality_insight_agent = DataQualityInsightAgent(api_key)
        self.recommendation_agent = RecommendationAgent(api_key)
        self.content_visualization_agent = ContentVisualizationGenerationAgent(api_key)
        self.evaluation_agent = EvaluationAgent(api_key)
        
        # 设置配置参数
        self.max_evaluation_retries = max_evaluation_retries
        
        # 存储工作流执行历史
        self.execution_history = []
        
        logger.info(f"工作流管理器初始化完成，最大评估重试次数: {self.max_evaluation_retries}")
    
    def execute_workflow(
        self, 
        initial_data_summary: Dict[str, Any], 
        selected_recommendation_id: Optional[str] = None,
        auto_select_first: bool = True
    ) -> Dict[str, Any]:
        """
        执行完整的数据分析工作流
        
        Args:
            initial_data_summary: 初步处理后的数据摘要
            selected_recommendation_id: 用户选择的建议ID（可选）
            auto_select_first: 如果没有指定建议ID，是否自动选择第一个建议
            
        Returns:
            Dict: 包含最终分析结果的字典
        """
        workflow_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        logger.info(f"开始执行工作流: {workflow_id}")
        
        try:
            # 步骤1: 调用数据质量洞察智能体
            logger.info("步骤1: 分析数据质量...")
            quality_insights = self.data_quality_insight_agent.run(initial_data_summary)
            logger.info(f"发现 {len(quality_insights.get('insights', []))} 个数据质量问题")
            
            # 步骤2: 调用建议推荐智能体
            logger.info("步骤2: 生成分析建议...")
            recommendations = self.recommendation_agent.run(quality_insights, initial_data_summary)
            logger.info(f"生成 {len(recommendations.get('recommendations', []))} 个分析建议")
            
            # 步骤3: 处理用户选择
            if not recommendations.get('recommendations'):
                logger.warning("没有生成任何建议，工作流终止")
                return {
                    "workflow_id": workflow_id,
                    "status": "no_recommendations",
                    "quality_insights": quality_insights,
                    "recommendations": recommendations,
                    "final_result": None
                }
            
            # 选择建议
            selected_recommendation = None
            if selected_recommendation_id:
                # 查找用户指定的建议
                for rec in recommendations['recommendations']:
                    if rec['id'] == selected_recommendation_id:
                        selected_recommendation = rec
                        break
                if not selected_recommendation:
                    logger.warning(f"未找到ID为 {selected_recommendation_id} 的建议")
            
            if not selected_recommendation and auto_select_first:
                # 自动选择第一个建议
                selected_recommendation = recommendations['recommendations'][0] # 自动选择第一个建议：0，1，2，3
                logger.info(f"自动选择第一个建议: {selected_recommendation['id']}")
            
            if not selected_recommendation:
                logger.warning("没有选择任何建议，工作流终止")
                return {
                    "workflow_id": workflow_id,
                    "status": "no_selection",
                    "quality_insights": quality_insights,
                    "recommendations": recommendations,
                    "final_result": None
                }
            
            # 步骤4: 生成与评估循环
            logger.info(f"步骤4: 开始生成与评估循环（选择的建议: {selected_recommendation['id']}）")
            
            final_content = None
            evaluation_result = None
            feedback_history = []
            
            for retry_count in range(self.max_evaluation_retries):
                logger.info(f"生成尝试 {retry_count + 1}/{self.max_evaluation_retries}")
                
                # 准备反馈信息
                feedback = None
                if feedback_history:
                    # 将之前的反馈整合为改进建议
                    feedback = "\n".join([
                        f"第{i+1}次反馈: {fb['evaluation_result'].get('feedback', '无反馈')}" 
                        for i, fb in enumerate(feedback_history)
                        if 'evaluation_result' in fb and fb['evaluation_result']
                    ])
                
                # 调用内容与可视化生成智能体
                generated_content = self.content_visualization_agent.run(
                    selected_recommendation=selected_recommendation,
                    data_info=initial_data_summary,
                    feedback=feedback
                )
                
                # 调用评估智能体
                evaluation_result = self.evaluation_agent.run(
                    generated_content=generated_content,
                    original_recommendation=selected_recommendation,
                    data_reference=initial_data_summary
                )
                
                logger.info(f"评估结果: 通过={evaluation_result.get('evaluation_passed')}, "
                          f"评分={evaluation_result.get('score', 0)}")
                
                # 记录反馈历史
                feedback_history.append({
                    "attempt": retry_count + 1,
                    "evaluation_result": evaluation_result,
                    "generated_content": generated_content
                })
                
                # 检查是否通过评估或达到最大重试次数
                if evaluation_result.get('evaluation_passed', False):
                    logger.info("评估通过，生成成功")
                    final_content = generated_content
                    break
                elif retry_count == self.max_evaluation_retries - 1:
                    logger.warning("达到最大重试次数，使用最后一次生成的内容")
                    final_content = generated_content
                    break
                else:
                    logger.info(f"评估未通过，准备重试。反馈: {evaluation_result.get('feedback', '无')}")
            
            # 构建最终结果
            final_result = {
                "workflow_id": workflow_id,
                "status": "completed",
                "quality_insights": quality_insights,
                "recommendations": recommendations,
                "selected_recommendation": selected_recommendation,
                "final_content": final_content,
                "evaluation_result": evaluation_result,
                "feedback_history": feedback_history,
                "total_attempts": len(feedback_history)
            }
            
            # 记录到执行历史
            self.execution_history.append({
                "workflow_id": workflow_id,
                "timestamp": datetime.now().isoformat(),
                "status": "completed",
                "selected_recommendation_id": selected_recommendation['id']
            })
            
            logger.info(f"工作流 {workflow_id} 执行完成")
            return final_result
            
        except Exception as e:
            logger.error(f"工作流执行失败: {str(e)}", exc_info=True)
            
            # 记录失败到执行历史
            self.execution_history.append({
                "workflow_id": workflow_id,
                "timestamp": datetime.now().isoformat(),
                "status": "failed",
                "error": str(e)
            })
            
            return {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "quality_insights": None,
                "recommendations": None,
                "final_result": None
            }
    
    def get_execution_history(self) -> List[Dict[str, Any]]:
        """
        获取工作流执行历史
        
        Returns:
            List[Dict]: 执行历史记录列表
        """
        return self.execution_history
    
    def clear_execution_history(self):
        """清空执行历史"""
        self.execution_history = []
        logger.info("执行历史已清空")
    
    def get_workflow_summary(self, workflow_result: Dict[str, Any]) -> str:
        """
        生成工作流执行摘要
        
        Args:
            workflow_result: 工作流执行结果
            
        Returns:
            str: 格式化的摘要文本
        """
        summary_lines = [
            f"工作流ID: {workflow_result.get('workflow_id', 'N/A')}",
            f"状态: {workflow_result.get('status', 'N/A')}",
            ""
        ]
        
        # 添加质量洞察摘要
        if workflow_result.get('quality_insights'):
            insights = workflow_result['quality_insights'].get('insights', [])
            summary_lines.append(f"数据质量问题: {len(insights)}个")
            for insight in insights[:3]:  # 只显示前3个
                summary_lines.append(f"  - {insight.get('type', 'N/A')}: {insight.get('description', 'N/A')[:50]}...")
            if len(insights) > 3:
                summary_lines.append(f"  ... 还有 {len(insights) - 3} 个问题")
            summary_lines.append("")
        
        # 添加建议摘要
        if workflow_result.get('recommendations'):
            recs = workflow_result['recommendations'].get('recommendations', [])
            summary_lines.append(f"生成建议: {len(recs)}个")
            for rec in recs[:3]:  # 只显示前3个
                summary_lines.append(f"  - {rec.get('title', 'N/A')}")
            if len(recs) > 3:
                summary_lines.append(f"  ... 还有 {len(recs) - 3} 个建议")
            summary_lines.append("")
        
        # 添加选择的建议和结果
        if workflow_result.get('selected_recommendation'):
            selected = workflow_result['selected_recommendation']
            summary_lines.append(f"选择的建议: {selected.get('title', 'N/A')}")
            summary_lines.append("")
        
        # 添加评估结果
        if workflow_result.get('evaluation_result'):
            eval_result = workflow_result['evaluation_result']
            summary_lines.append(f"评估结果: {'通过' if eval_result.get('evaluation_passed') else '未通过'}")
            summary_lines.append(f"评分: {eval_result.get('score', 0)}/100")
            summary_lines.append(f"尝试次数: {workflow_result.get('total_attempts', 0)}")
        
        return "\n".join(summary_lines)


# 便捷函数
def create_workflow_manager(api_key: Optional[str] = None, max_retries: int = 3) -> WorkflowManager:
    """
    创建工作流管理器实例
    
    Args:
        api_key: Gemini API密钥
        max_retries: 最大评估重试次数
        
    Returns:
        WorkflowManager: 工作流管理器实例
    """
    return WorkflowManager(api_key=api_key, max_evaluation_retries=max_retries) 