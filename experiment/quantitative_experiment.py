"""
量化实验测试模块
用于对LLM智能体工作流进行系统性的性能量化评估
"""

import os
import sys
import json
import time
import re
import pandas as pd
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from collections import Counter
import statistics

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


class TechnicalQualityMetrics:
    """技术质量指标评估器"""
    
    def __init__(self):
        self.metrics = {}
    
    def evaluate_json_quality(self, plotly_json: Dict[str, Any]) -> Dict[str, float]:
        """评估Plotly JSON输出的技术质量"""
        metrics = {}
        
        try:
            # 1. JSON结构完整性检查
            required_fields = ['data', 'layout']
            present_fields = [f for f in required_fields if f in plotly_json]
            metrics['structure_completeness'] = len(present_fields) / len(required_fields)
            
            # 2. Plotly规范符合度
            if 'data' in plotly_json and isinstance(plotly_json['data'], list):
                valid_traces = 0
                for trace in plotly_json['data']:
                    if isinstance(trace, dict) and 'type' in trace:
                        # 检查基本的trace属性
                        if trace.get('x') or trace.get('y') or trace.get('z'):
                            valid_traces += 1
                
                total_traces = len(plotly_json['data'])
                metrics['plotly_compliance'] = valid_traces / max(total_traces, 1) if total_traces > 0 else 0
            else:
                metrics['plotly_compliance'] = 0.0
            
            # 3. 布局配置完整性
            layout_score = 0
            if 'layout' in plotly_json:
                layout = plotly_json['layout']
                if layout.get('title'):
                    layout_score += 0.5
                if layout.get('xaxis') or layout.get('yaxis'):
                    layout_score += 0.5
            metrics['layout_completeness'] = layout_score
            
            # 4. 数据字段有效性
            data_validity = 0
            if plotly_json.get('data'):
                for trace in plotly_json['data']:
                    if isinstance(trace, dict):
                        # 检查数据字段是否非空
                        has_valid_data = any(
                            trace.get(field) and len(trace[field]) > 0 
                            for field in ['x', 'y', 'z', 'values', 'text']
                        )
                        if has_valid_data:
                            data_validity += 1
                
                data_validity = data_validity / len(plotly_json['data'])
            metrics['data_validity'] = data_validity
            
        except Exception as e:
            logger.error(f"JSON质量评估失败: {str(e)}")
            metrics = {
                'structure_completeness': 0.0,
                'plotly_compliance': 0.0, 
                'layout_completeness': 0.0,
                'data_validity': 0.0
            }
        
        return metrics
    
    def evaluate_content_quality(self, markdown_content: str) -> Dict[str, float]:
        """评估Markdown内容的结构质量"""
        metrics = {}
        
        try:
            # 1. 内容长度适宜性
            word_count = len(markdown_content.split())
            optimal_range = (100, 1000)  # 适宜的词汇数量范围
            if optimal_range[0] <= word_count <= optimal_range[1]:
                metrics['length_appropriateness'] = 1.0
            else:
                deviation = min(
                    abs(word_count - optimal_range[0]),
                    abs(word_count - optimal_range[1])
                )
                max_deviation = optimal_range[1] - optimal_range[0]
                metrics['length_appropriateness'] = max(0, 1 - deviation / max_deviation)
            
            # 2. 结构化程度（标题层级）
            lines = markdown_content.split('\n')
            header_count = sum(1 for line in lines if line.strip().startswith('#'))
            metrics['structural_organization'] = min(1.0, header_count / 3)  # 期望至少3个标题
            
            # 3. 关键术语覆盖度
            key_terms = ['数据', '分析', '发现', '建议', '结论', '可视化', '趋势', '分布']
            covered_terms = sum(1 for term in key_terms if term in markdown_content)
            metrics['keyword_coverage'] = covered_terms / len(key_terms)
            
            # 4. 段落组织合理性
            paragraphs = [p.strip() for p in markdown_content.split('\n\n') if p.strip()]
            avg_paragraph_length = sum(len(p.split()) for p in paragraphs) / max(len(paragraphs), 1)
            optimal_paragraph_length = 50  # 适宜的段落长度
            metrics['paragraph_organization'] = min(1.0, optimal_paragraph_length / max(avg_paragraph_length, 1))
            
        except Exception as e:
            logger.error(f"内容质量评估失败: {str(e)}")
            metrics = {
                'length_appropriateness': 0.0,
                'structural_organization': 0.0,
                'keyword_coverage': 0.0,
                'paragraph_organization': 0.0
            }
        
        return metrics


class DataConsistencyMetrics:
    """数据一致性指标评估器"""
    
    def __init__(self):
        self.metrics = {}
    
    def evaluate_agent_consistency(self, workflow_result: Dict[str, Any]) -> Dict[str, float]:
        """评估智能体间输出的一致性"""
        metrics = {}
        
        try:
            insights = workflow_result.get('quality_insights', {}).get('insights', [])
            recommendations = workflow_result.get('recommendations', {}).get('recommendations', [])
            final_content = workflow_result.get('final_content', {})
            
            # 1. 目标列一致性
            insight_columns = set()
            for insight in insights:
                insight_columns.update(insight.get('affected_columns', []))
            
            rec_columns = set()
            for rec in recommendations:
                rec_columns.update(rec.get('target_columns', []))
            
            if insight_columns or rec_columns:
                common_columns = insight_columns & rec_columns
                all_columns = insight_columns | rec_columns
                metrics['column_consistency'] = len(common_columns) / len(all_columns) if all_columns else 0
            else:
                metrics['column_consistency'] = 1.0  # 如果都没有列信息，认为一致
            
            # 2. 问题类型与建议类型匹配度
            insight_types = [insight.get('type', '') for insight in insights]
            action_types = [rec.get('action_type', '') for rec in recommendations]
            
            # 定义问题类型与动作类型的匹配规则
            type_mapping = {
                'missing_values': ['data_cleaning', 'statistical_analysis'],
                'outliers': ['visualization', 'statistical_analysis'],
                'distribution_anomaly': ['visualization', 'statistical_analysis'],
                'data_type_inconsistency': ['data_cleaning'],
                'potential_duplicates': ['data_cleaning']
            }
            
            matches = 0
            for itype in insight_types:
                expected_actions = type_mapping.get(itype, [])
                if any(atype in expected_actions for atype in action_types):
                    matches += 1
            
            metrics['type_mapping_consistency'] = matches / max(len(insight_types), 1)
            
            # 3. 严重性与优先级一致性
            insight_severities = [insight.get('severity', '') for insight in insights]
            rec_priorities = [rec.get('priority', '') for rec in recommendations]
            
            # 检查高严重性问题是否对应高优先级建议
            high_severity_count = insight_severities.count('high')
            high_priority_count = rec_priorities.count('high')
            
            if high_severity_count > 0:
                metrics['severity_priority_consistency'] = min(1.0, high_priority_count / high_severity_count)
            else:
                metrics['severity_priority_consistency'] = 1.0
            
        except Exception as e:
            logger.error(f"智能体一致性评估失败: {str(e)}")
            metrics = {
                'column_consistency': 0.0,
                'type_mapping_consistency': 0.0,
                'severity_priority_consistency': 0.0
            }
        
        return metrics
    
    def evaluate_data_reference_accuracy(self, final_content: Dict[str, Any], 
                                       data_summary: Dict[str, Any]) -> Dict[str, float]:
        """评估数据引用准确性"""
        metrics = {}
        
        try:
            # 获取实际的列名
            actual_columns = set(col['name'] for col in data_summary.get('columns_info', []))
            content_text = final_content.get('analysis_markdown', '')
            
            # 1. 列名引用准确性
            mentioned_columns = set()
            for col in actual_columns:
                if col in content_text:
                    mentioned_columns.add(col)
            
            if actual_columns:
                metrics['column_reference_accuracy'] = len(mentioned_columns) / len(actual_columns)
            else:
                metrics['column_reference_accuracy'] = 1.0
            
            # 2. 数值引用合理性
            numeric_columns = [col for col in data_summary.get('columns_info', []) 
                             if col.get('dtype') in ['int64', 'float64']]
            
            plausible_references = 0
            for col in numeric_columns:
                col_name = col['name']
                if col_name in content_text:
                    # 检查是否提到了合理的统计信息
                    if any(term in content_text for term in ['平均', '最大', '最小', '标准差', '中位数']):
                        plausible_references += 1
            
            metrics['numerical_reference_plausibility'] = (
                plausible_references / len(numeric_columns) if numeric_columns else 1.0
            )
            
            # 3. 数据量级引用准确性
            total_rows = data_summary.get('total_rows', 0)
            total_cols = data_summary.get('total_columns', 0)
            
            # 检查是否正确引用了数据规模
            mentions_correct_scale = False
            if str(total_rows) in content_text or str(total_cols) in content_text:
                mentions_correct_scale = True
            else:
                # 也接受近似值（如"约1000行"）
                numbers_in_text = re.findall(r'\d+', content_text)
                if numbers_in_text and total_rows > 0:
                    for num_str in numbers_in_text[:3]:  # 只检查前3个数字
                        try:
                            num = int(num_str)
                            # 如果数字在总行数的10%误差范围内，认为是正确引用
                            if abs(num - total_rows) < total_rows * 0.1:
                                mentions_correct_scale = True
                                break
                        except ValueError:
                            continue
            
            metrics['scale_reference_accuracy'] = 1.0 if mentions_correct_scale else 0.0
            
        except Exception as e:
            logger.error(f"数据引用准确性评估失败: {str(e)}")
            metrics = {
                'column_reference_accuracy': 0.0,
                'numerical_reference_plausibility': 0.0,
                'scale_reference_accuracy': 0.0
            }
        
        return metrics


class UserExperienceMetrics:
    """用户体验指标评估器"""
    
    def __init__(self):
        self.execution_times = {}
        self.start_time = None
        self.end_time = None
    
    def start_timing(self):
        """开始计时"""
        self.start_time = time.time()
    
    def end_timing(self):
        """结束计时"""
        self.end_time = time.time()
    
    def record_agent_time(self, agent_name: str, execution_time: float):
        """记录各智能体的执行时间"""
        self.execution_times[agent_name] = execution_time
    
    def calculate_performance_metrics(self) -> Dict[str, float]:
        """计算性能指标"""
        metrics = {}
        
        try:
            # 1. 总体执行效率
            total_time = self.end_time - self.start_time if self.start_time and self.end_time else 0
            # 定义预期的总执行时间阈值（秒）
            expected_total_time = 60.0  # 期望1分钟内完成
            metrics['overall_efficiency'] = max(0, min(1, expected_total_time / max(total_time, 1)))
            
            # 2. 各智能体效率
            expected_times = {
                'DataQualityInsightAgent': 15.0,
                'RecommendationAgent': 10.0,
                'ContentVisualizationGenerationAgent': 20.0,
                'EvaluationAgent': 8.0
            }
            
            for agent, expected_time in expected_times.items():
                actual_time = self.execution_times.get(agent, expected_time)
                efficiency = max(0, min(1, expected_time / max(actual_time, 1)))
                metrics[f'{agent.lower()}_efficiency'] = efficiency
            
            # 3. 负载均衡度
            if self.execution_times:
                times = list(self.execution_times.values())
                time_variance = statistics.variance(times) if len(times) > 1 else 0
                avg_time = statistics.mean(times)
                metrics['load_balance'] = max(0, 1 - (time_variance / max(avg_time**2, 1)))
            else:
                metrics['load_balance'] = 1.0
                
        except Exception as e:
            logger.error(f"性能指标计算失败: {str(e)}")
            metrics = {
                'overall_efficiency': 0.0,
                'load_balance': 0.0
            }
        
        return metrics
    
    def evaluate_iteration_convergence(self, feedback_history: List[Dict]) -> Dict[str, float]:
        """评估迭代收敛效率"""
        metrics = {}
        
        try:
            if len(feedback_history) < 1:
                return {'convergence_rate': 1.0, 'improvement_trend': 1.0}
            
            # 1. 评分改善趋势
            scores = []
            for attempt in feedback_history:
                eval_result = attempt.get('evaluation_result', {})
                score = eval_result.get('score', 0)
                scores.append(score)
            
            if len(scores) >= 2:
                improvements = [scores[i] - scores[i-1] for i in range(1, len(scores))]
                positive_improvements = [imp for imp in improvements if imp > 0]
                metrics['improvement_trend'] = len(positive_improvements) / len(improvements) if improvements else 1.0
            else:
                metrics['improvement_trend'] = 1.0
            
            # 2. 收敛速度
            target_score = 75.0  # 及格分数
            converged_at = None
            for i, score in enumerate(scores):
                if score >= target_score:
                    converged_at = i + 1
                    break
            
            if converged_at:
                max_iterations = 3
                metrics['convergence_rate'] = (max_iterations - converged_at + 1) / max_iterations
            else:
                metrics['convergence_rate'] = 0.0
            
            # 3. 迭代稳定性
            if len(scores) >= 2:
                score_variance = statistics.variance(scores)
                avg_score = statistics.mean(scores)
                metrics['iteration_stability'] = max(0, 1 - (score_variance / max(avg_score**2, 1)))
            else:
                metrics['iteration_stability'] = 1.0
                
        except Exception as e:
            logger.error(f"迭代收敛评估失败: {str(e)}")
            metrics = {
                'convergence_rate': 0.0,
                'improvement_trend': 0.0,
                'iteration_stability': 0.0
            }
        
        return metrics 


class ComprehensiveEvaluationFramework:
    """综合评估框架"""
    
    def __init__(self):
        # 定义各类指标的权重
        self.weights = {
            'technical_quality': 0.30,      # 技术质量
            'data_consistency': 0.25,       # 数据一致性  
            'user_experience': 0.25,        # 用户体验
            'llm_evaluation': 0.20          # LLM主观评价
        }
        
        self.technical_evaluator = TechnicalQualityMetrics()
        self.consistency_evaluator = DataConsistencyMetrics()
        self.ux_evaluator = UserExperienceMetrics()
    
    def calculate_comprehensive_score(self, 
                                    workflow_result: Dict[str, Any],
                                    data_summary: Dict[str, Any]) -> Dict[str, Any]:
        """计算综合评价分数"""
        
        try:
            # 1. 技术质量评估
            technical_metrics = {}
            if workflow_result.get('final_content', {}).get('plotly_json_schema'):
                json_metrics = self.technical_evaluator.evaluate_json_quality(
                    workflow_result['final_content']['plotly_json_schema']
                )
                technical_metrics.update(json_metrics)
            
            if workflow_result.get('final_content', {}).get('analysis_markdown'):
                content_metrics = self.technical_evaluator.evaluate_content_quality(
                    workflow_result['final_content']['analysis_markdown']
                )
                technical_metrics.update(content_metrics)
            
            # 2. 数据一致性评估
            consistency_metrics = {}
            agent_consistency = self.consistency_evaluator.evaluate_agent_consistency(workflow_result)
            consistency_metrics.update(agent_consistency)
            
            if workflow_result.get('final_content'):
                data_accuracy = self.consistency_evaluator.evaluate_data_reference_accuracy(
                    workflow_result['final_content'], data_summary
                )
                consistency_metrics.update(data_accuracy)
            
            # 3. 用户体验评估
            ux_metrics = {}
            performance_metrics = self.ux_evaluator.calculate_performance_metrics()
            ux_metrics.update(performance_metrics)
            
            if workflow_result.get('feedback_history'):
                convergence_metrics = self.ux_evaluator.evaluate_iteration_convergence(
                    workflow_result['feedback_history']
                )
                ux_metrics.update(convergence_metrics)
            
            # 4. 计算各维度平均分
            dimension_scores = {}
            dimension_scores['technical_quality'] = (
                sum(technical_metrics.values()) / max(len(technical_metrics), 1)
            )
            dimension_scores['data_consistency'] = (
                sum(consistency_metrics.values()) / max(len(consistency_metrics), 1)
            )
            dimension_scores['user_experience'] = (
                sum(ux_metrics.values()) / max(len(ux_metrics), 1)
            )
            
            # LLM评价（归一化到0-1）
            llm_score = workflow_result.get('evaluation_result', {}).get('score', 0)
            dimension_scores['llm_evaluation'] = llm_score / 100.0
            
            # 5. 计算加权综合分数
            comprehensive_score = sum(
                dimension_scores.get(dim, 0) * weight 
                for dim, weight in self.weights.items()
            )
            
            return {
                'comprehensive_score': comprehensive_score * 100,  # 转换为0-100分制
                'dimension_scores': {k: v*100 for k, v in dimension_scores.items()},
                'detailed_metrics': {
                    'technical': technical_metrics,
                    'consistency': consistency_metrics,
                    'user_experience': ux_metrics
                },
                'llm_score': llm_score,
                'weights': self.weights
            }
            
        except Exception as e:
            logger.error(f"综合评估失败: {str(e)}")
            return {
                'comprehensive_score': 0.0,
                'dimension_scores': {},
                'detailed_metrics': {},
                'llm_score': 0.0,
                'error': str(e)
            }


class QuantitativeExperiment:
    """量化实验主控制器"""
    
    def __init__(self, api_key: str, max_retries: int = 2):
        """
        初始化量化实验
        
        Args:
            api_key: Gemini API密钥
            max_retries: 最大重试次数
        """
        self.api_key = api_key
        self.max_retries = max_retries
        self.evaluation_framework = ComprehensiveEvaluationFramework()
        self.experiment_results = []
        
        logger.info("量化实验初始化完成")
    
    def load_experiment_data(self, file_path: str = None) -> Dict[str, Any]:
        """加载实验数据"""
        if file_path is None:
            file_path = os.path.join(project_root, "data", "TMDB_train.csv")
        
        logger.info(f"加载实验数据: {file_path}")
        
        # 加载数据
        df = pd.read_csv(file_path)
        logger.info(f"数据加载成功: {df.shape[0]} 行, {df.shape[1]} 列")
        
        # 构建数据摘要
        data_summary = {
            "file_name": os.path.basename(file_path),
            "total_rows": df.shape[0],
            "total_columns": df.shape[1],
            "columns_info": [],
            "sample_data": df.head(3).to_dict(orient='records')  # 减少样本数据
        }
        
        # 添加列详细信息
        for col in df.columns:
            col_info = {
                "name": col,
                "dtype": str(df[col].dtype),
                "missing_count": int(df[col].isnull().sum()),
                "missing_percentage": float(df[col].isnull().sum() / len(df) * 100),
                "unique_count": int(df[col].nunique()),
                "sample_values": df[col].dropna().head(3).tolist() if df[col].notna().any() else []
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
    
    def run_single_experiment(self, data_summary: Dict[str, Any], 
                            experiment_id: str = None) -> Dict[str, Any]:
        """运行单次实验"""
        
        if experiment_id is None:
            experiment_id = f"exp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"开始实验: {experiment_id}")
        
        # 创建工作流管理器
        workflow_manager = WorkflowManager(
            api_key=self.api_key, 
            max_evaluation_retries=self.max_retries
        )
        
        # 初始化计时器
        self.evaluation_framework.ux_evaluator.start_timing()
        
        # 记录各智能体的执行时间
        agent_times = {}
        
        try:
            # 执行工作流
            start_time = time.time()
            workflow_result = workflow_manager.execute_workflow(
                initial_data_summary=data_summary,
                auto_select_first=True  # 默认选择第一个推荐
            )
            end_time = time.time()
            
            # 结束计时
            self.evaluation_framework.ux_evaluator.end_timing()
            
            # 模拟各智能体的执行时间（在实际实现中应该从工作流中获取）
            total_time = end_time - start_time
            agent_times = {
                'DataQualityInsightAgent': total_time * 0.25,
                'RecommendationAgent': total_time * 0.20,
                'ContentVisualizationGenerationAgent': total_time * 0.40,
                'EvaluationAgent': total_time * 0.15
            }
            
            for agent, exec_time in agent_times.items():
                self.evaluation_framework.ux_evaluator.record_agent_time(agent, exec_time)
            
            # 进行综合评估
            evaluation_result = self.evaluation_framework.calculate_comprehensive_score(
                workflow_result, data_summary
            )
            
            # 构建实验结果
            experiment_result = {
                'experiment_id': experiment_id,
                'timestamp': datetime.now().isoformat(),
                'workflow_result': workflow_result,
                'evaluation_result': evaluation_result,
                'execution_times': agent_times,
                'total_execution_time': total_time,
                'data_summary_stats': {
                    'total_rows': data_summary['total_rows'],
                    'total_columns': data_summary['total_columns'],
                    'file_name': data_summary['file_name']
                }
            }
            
            self.experiment_results.append(experiment_result)
            logger.info(f"实验 {experiment_id} 完成，综合得分: {evaluation_result.get('comprehensive_score', 0):.2f}")
            
            return experiment_result
            
        except Exception as e:
            logger.error(f"实验 {experiment_id} 执行失败: {str(e)}")
            
            error_result = {
                'experiment_id': experiment_id,
                'timestamp': datetime.now().isoformat(),
                'status': 'failed',
                'error': str(e),
                'execution_times': agent_times
            }
            
            self.experiment_results.append(error_result)
            return error_result
    
    def run_multiple_experiments(self, num_experiments: int = 3) -> List[Dict[str, Any]]:
        """运行多次实验以评估稳定性"""
        
        logger.info(f"开始运行 {num_experiments} 次实验")
        
        # 加载数据
        data_summary = self.load_experiment_data()
        
        results = []
        for i in range(num_experiments):
            exp_id = f"multi_exp_{i+1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            result = self.run_single_experiment(data_summary, exp_id)
            results.append(result)
            
            # 短暂休息以避免API限制
            if i < num_experiments - 1:
                time.sleep(2)
        
        return results
    
    def generate_experiment_report(self, results: List[Dict[str, Any]] = None) -> str:
        """生成实验报告"""
        
        if results is None:
            results = self.experiment_results
        
        if not results:
            return "没有实验结果可供分析"
        
        # 统计成功的实验
        successful_results = [r for r in results if r.get('evaluation_result')]
        
        if not successful_results:
            return "所有实验都失败了"
        
        report_lines = [
            "=" * 80,
            "LLM智能体工作流量化实验报告",
            "=" * 80,
            f"实验时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"总实验次数: {len(results)}",
            f"成功实验次数: {len(successful_results)}",
            f"成功率: {len(successful_results)/len(results)*100:.1f}%",
            ""
        ]
        
        if successful_results:
            # 计算各维度得分统计
            comprehensive_scores = [r['evaluation_result']['comprehensive_score'] 
                                  for r in successful_results]
            
            technical_scores = [r['evaluation_result']['dimension_scores'].get('technical_quality', 0) 
                              for r in successful_results]
            
            consistency_scores = [r['evaluation_result']['dimension_scores'].get('data_consistency', 0) 
                                for r in successful_results]
            
            ux_scores = [r['evaluation_result']['dimension_scores'].get('user_experience', 0) 
                       for r in successful_results]
            
            llm_scores = [r['evaluation_result']['dimension_scores'].get('llm_evaluation', 0) 
                        for r in successful_results]
            
            # 执行时间统计
            execution_times = [r['total_execution_time'] for r in successful_results 
                             if 'total_execution_time' in r]
            
            report_lines.extend([
                "## 综合评分统计",
                f"平均综合得分: {statistics.mean(comprehensive_scores):.2f} ± {statistics.stdev(comprehensive_scores) if len(comprehensive_scores) > 1 else 0:.2f}",
                f"最高得分: {max(comprehensive_scores):.2f}",
                f"最低得分: {min(comprehensive_scores):.2f}",
                ""
            ])
            
            report_lines.extend([
                "## 各维度得分统计",
                f"技术质量: {statistics.mean(technical_scores):.2f} ± {statistics.stdev(technical_scores) if len(technical_scores) > 1 else 0:.2f}",
                f"数据一致性: {statistics.mean(consistency_scores):.2f} ± {statistics.stdev(consistency_scores) if len(consistency_scores) > 1 else 0:.2f}",
                f"用户体验: {statistics.mean(ux_scores):.2f} ± {statistics.stdev(ux_scores) if len(ux_scores) > 1 else 0:.2f}",
                f"LLM评价: {statistics.mean(llm_scores):.2f} ± {statistics.stdev(llm_scores) if len(llm_scores) > 1 else 0:.2f}",
                ""
            ])
            
            if execution_times:
                report_lines.extend([
                    "## 性能统计",
                    f"平均执行时间: {statistics.mean(execution_times):.2f}秒",
                    f"最快执行时间: {min(execution_times):.2f}秒",
                    f"最慢执行时间: {max(execution_times):.2f}秒",
                    ""
                ])
            
            # 详细指标分析
            report_lines.extend([
                "## 详细指标分析",
                ""
            ])
            
            # 技术质量指标
            if successful_results[0]['evaluation_result']['detailed_metrics'].get('technical'):
                tech_metrics = successful_results[0]['evaluation_result']['detailed_metrics']['technical']
                report_lines.append("### 技术质量指标:")
                for metric, value in tech_metrics.items():
                    avg_value = statistics.mean([
                        r['evaluation_result']['detailed_metrics']['technical'].get(metric, 0)
                        for r in successful_results
                    ])
                    report_lines.append(f"  - {metric}: {avg_value:.3f}")
                report_lines.append("")
            
            # 数据一致性指标
            if successful_results[0]['evaluation_result']['detailed_metrics'].get('consistency'):
                consistency_metrics = successful_results[0]['evaluation_result']['detailed_metrics']['consistency']
                report_lines.append("### 数据一致性指标:")
                for metric, value in consistency_metrics.items():
                    avg_value = statistics.mean([
                        r['evaluation_result']['detailed_metrics']['consistency'].get(metric, 0)
                        for r in successful_results
                    ])
                    report_lines.append(f"  - {metric}: {avg_value:.3f}")
                report_lines.append("")
            
            # 用户体验指标
            if successful_results[0]['evaluation_result']['detailed_metrics'].get('user_experience'):
                ux_metrics = successful_results[0]['evaluation_result']['detailed_metrics']['user_experience']
                report_lines.append("### 用户体验指标:")
                for metric, value in ux_metrics.items():
                    avg_value = statistics.mean([
                        r['evaluation_result']['detailed_metrics']['user_experience'].get(metric, 0)
                        for r in successful_results
                    ])
                    report_lines.append(f"  - {metric}: {avg_value:.3f}")
                report_lines.append("")
        
        # # 实验建议
        # report_lines.extend([
        #     "## 实验建议",
        #     ""F
        # ])
        
        # if successful_results:
        #     avg_score = statistics.mean(comprehensive_scores)
        #     if avg_score >= 80:
        #         report_lines.append("✅ 系统整体表现优秀，各项指标均达到良好水平")
        #     elif avg_score >= 70:
        #         report_lines.append("✅ 系统表现良好，但仍有优化空间")
        #     elif avg_score >= 60:
        #         report_lines.append("⚠️  系统表现一般，建议重点优化得分较低的维度")
        #     else:
        #         report_lines.append("❌ 系统表现需要显著改善")
            
        #     # 识别需要改进的维度
        #     avg_technical = statistics.mean(technical_scores)
        #     avg_consistency = statistics.mean(consistency_scores)
        #     avg_ux = statistics.mean(ux_scores)
        #     avg_llm = statistics.mean(llm_scores)
            
        #     min_score = min(avg_technical, avg_consistency, avg_ux, avg_llm)
        #     if min_score == avg_technical:
        #         report_lines.append("📈 建议优先改进技术质量，特别是JSON格式和内容结构")
        #     elif min_score == avg_consistency:
        #         report_lines.append("📈 建议优先改进数据一致性，特别是智能体间的协调")
        #     elif min_score == avg_ux:
        #         report_lines.append("📈 建议优先改进用户体验，特别是响应时间和迭代效率")
        #     else:
        #         report_lines.append("📈 建议优化LLM评估标准或提示工程")
        
        # report_lines.extend([
        #     "",
        #     "=" * 80
        # ])
        
        return "\n".join(report_lines)
    
    def save_results(self, filename: str = None):
        """保存实验结果到文件"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"quantitative_experiment_results_{timestamp}.json"
        
        filepath = os.path.join(project_root, "llm_workflow", filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.experiment_results, f, ensure_ascii=False, indent=2)
        
        logger.info(f"实验结果已保存到: {filepath}")
        return filepath 


def main():
    """主函数 - 执行量化实验"""
    
    print("=" * 80)
    print("LLM智能体工作流量化实验系统")
    print("=" * 80)
    
    # 检查API密钥
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ 错误：请设置GEMINI_API_KEY环境变量")
        print("   export GEMINI_API_KEY=your_api_key")
        return
    
    print("✅ API密钥检查通过")
    
    # 检查数据文件
    data_file = os.path.join(project_root, "data", "TMDB_train.csv")
    if not os.path.exists(data_file):
        print(f"❌ 错误：数据文件不存在: {data_file}")
        return
    
    print(f"✅ 数据文件检查通过: {os.path.basename(data_file)}")
    
    # 创建实验实例
    experiment = QuantitativeExperiment(api_key=api_key, max_retries=3) # default is 2
    
    # 显示实验选项
    print("\n请选择实验类型:")
    print("1. 单次实验 (快速测试)")
    print("2. 多次实验 (稳定性评估，推荐)")
    print("3. 自定义实验")
    
    choice = input("\n请输入选择 (1-3): ").strip()
    
    if choice == "1":
        run_single_experiment(experiment)
    elif choice == "2":
        run_multiple_experiments(experiment)
    elif choice == "3":
        run_custom_experiment(experiment)
    else:
        print("无效选择，执行默认单次实验")
        run_single_experiment(experiment)


def run_single_experiment(experiment: QuantitativeExperiment):
    """运行单次实验"""
    
    print("\n" + "="*60)
    print("开始执行单次量化实验")
    print("="*60)
    
    # 加载数据
    print("📊 加载实验数据...")
    data_summary = experiment.load_experiment_data()
    print(f"   数据规模: {data_summary['total_rows']} 行 × {data_summary['total_columns']} 列")
    
    # 执行实验
    print("🚀 开始工作流实验...")
    start_time = time.time()
    
    result = experiment.run_single_experiment(data_summary)
    
    end_time = time.time()
    print(f"⏱️  实验执行完成，总耗时: {end_time - start_time:.2f} 秒")
    
    # 显示结果
    display_experiment_result(result)
    
    # 生成并显示报告
    print("\n" + "="*60)
    print("实验报告")
    print("="*60)
    
    report = experiment.generate_experiment_report([result])
    print(report)
    
    # 保存结果
    save_choice = input("\n是否保存实验结果到文件? (y/n): ").strip().lower()
    if save_choice == 'y':
        filepath = experiment.save_results()
        print(f"✅ 结果已保存到: {filepath}")


def run_multiple_experiments(experiment: QuantitativeExperiment):
    """运行多次实验"""
    
    print("\n" + "="*60)
    print("开始执行多次量化实验（稳定性评估）")
    print("="*60)
    
    # 获取实验次数
    while True:
        try:
            num_exp = input("请输入实验次数 (建议3-5次): ").strip()
            num_experiments = int(num_exp) if num_exp else 3
            if 1 <= num_experiments <= 10:
                break
            else:
                print("请输入1-10之间的数字")
        except ValueError:
            print("请输入有效的数字")
    
    print(f"📊 将进行 {num_experiments} 次实验")
    
    # 执行多次实验
    print("🚀 开始批量实验...")
    start_time = time.time()
    
    results = experiment.run_multiple_experiments(num_experiments)
    
    end_time = time.time()
    total_time = end_time - start_time
    print(f"⏱️  批量实验完成，总耗时: {total_time:.2f} 秒")
    print(f"   平均每次实验: {total_time/num_experiments:.2f} 秒")
    
    # 显示汇总结果
    successful_results = [r for r in results if r.get('evaluation_result')]
    failed_results = [r for r in results if not r.get('evaluation_result')]
    
    print(f"\n📈 实验汇总:")
    print(f"   成功: {len(successful_results)} 次")
    print(f"   失败: {len(failed_results)} 次")
    print(f"   成功率: {len(successful_results)/len(results)*100:.1f}%")
    
    if successful_results:
        scores = [r['evaluation_result']['comprehensive_score'] for r in successful_results]
        print(f"   平均综合得分: {statistics.mean(scores):.2f}")
        print(f"   得分标准差: {statistics.stdev(scores) if len(scores) > 1 else 0:.2f}")
        print(f"   最高得分: {max(scores):.2f}")
        print(f"   最低得分: {min(scores):.2f}")
    
    # 生成并显示详细报告
    print("\n" + "="*60)
    print("详细实验报告")
    print("="*60)
    
    report = experiment.generate_experiment_report(results)
    print(report)
    
    # 保存结果
    save_choice = input("\n是否保存实验结果到文件? (y/n): ").strip().lower()
    if save_choice == 'y':
        filepath = experiment.save_results()
        print(f"✅ 结果已保存到: {filepath}")


def run_custom_experiment(experiment: QuantitativeExperiment):
    """运行自定义实验"""
    
    print("\n" + "="*60)
    print("自定义实验配置")
    print("="*60)
    
    # 自定义参数
    print("📋 配置实验参数:")
    
    # 重试次数
    while True:
        try:
            retries_input = input("最大重试次数 (默认2): ").strip()
            max_retries = int(retries_input) if retries_input else 2
            if 1 <= max_retries <= 5:
                break
            else:
                print("请输入1-5之间的数字")
        except ValueError:
            print("请输入有效的数字")
    
    # 实验次数
    while True:
        try:
            num_input = input("实验执行次数 (默认1): ").strip()
            num_experiments = int(num_input) if num_input else 1
            if 1 <= num_experiments <= 10:
                break
            else:
                print("请输入1-10之间的数字")
        except ValueError:
            print("请输入有效的数字")
    
    # 数据文件选择
    data_files = []
    data_dir = os.path.join(project_root, "data")
    for f in os.listdir(data_dir):
        if f.endswith('.csv'):
            data_files.append(f)
    
    if len(data_files) > 1:
        print(f"\n可用的数据文件:")
        for i, f in enumerate(data_files):
            print(f"  {i+1}. {f}")
        
        while True:
            try:
                file_choice = input("选择数据文件 (默认TMDB_train.csv): ").strip()
                if not file_choice:
                    selected_file = "TMDB_train.csv"
                    break
                else:
                    file_idx = int(file_choice) - 1
                    if 0 <= file_idx < len(data_files):
                        selected_file = data_files[file_idx]
                        break
                    else:
                        print("请输入有效的文件编号")
            except ValueError:
                print("请输入有效的数字")
    else:
        selected_file = "TMDB_train.csv"
    
    # 更新实验配置
    experiment.max_retries = max_retries
    
    print(f"\n📊 实验配置:")
    print(f"   数据文件: {selected_file}")
    print(f"   最大重试次数: {max_retries}")
    print(f"   实验次数: {num_experiments}")
    
    confirm = input("\n确认开始实验? (y/n): ").strip().lower()
    if confirm != 'y':
        print("实验已取消")
        return
    
    # 执行实验
    print("\n🚀 开始自定义实验...")
    start_time = time.time()
    
    data_file_path = os.path.join(project_root, "data", selected_file)
    data_summary = experiment.load_experiment_data(data_file_path)
    
    if num_experiments == 1:
        results = [experiment.run_single_experiment(data_summary)]
    else:
        # 加载数据一次，运行多次实验
        results = []
        for i in range(num_experiments):
            exp_id = f"custom_exp_{i+1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            result = experiment.run_single_experiment(data_summary, exp_id)
            results.append(result)
            if i < num_experiments - 1:
                time.sleep(1)
    
    end_time = time.time()
    print(f"⏱️  自定义实验完成，总耗时: {end_time - start_time:.2f} 秒")
    
    # 显示结果和报告
    report = experiment.generate_experiment_report(results)
    print("\n" + "="*60)
    print("实验报告")
    print("="*60)
    print(report)
    
    # 保存结果
    save_choice = input("\n是否保存实验结果到文件? (y/n): ").strip().lower()
    if save_choice == 'y':
        filepath = experiment.save_results()
        print(f"✅ 结果已保存到: {filepath}")


def display_experiment_result(result: Dict[str, Any]):
    """显示单次实验结果的摘要"""
    
    if result.get('status') == 'failed':
        print(f"❌ 实验失败: {result.get('error', '未知错误')}")
        return
    
    print(f"\n📋 实验结果摘要:")
    print(f"   实验ID: {result.get('experiment_id', 'N/A')}")
    
    # 工作流状态
    workflow_status = result.get('workflow_result', {}).get('status', 'unknown')
    status_emoji = "✅" if workflow_status == "completed" else "⚠️"
    print(f"   工作流状态: {status_emoji} {workflow_status}")
    
    # 综合得分
    if result.get('evaluation_result'):
        eval_result = result['evaluation_result']
        comprehensive_score = eval_result.get('comprehensive_score', 0)
        
        if comprehensive_score >= 80:
            score_emoji = "🌟"
        elif comprehensive_score >= 70:
            score_emoji = "✅"
        elif comprehensive_score >= 60:
            score_emoji = "⚠️"
        else:
            score_emoji = "❌"
        
        print(f"   综合得分: {score_emoji} {comprehensive_score:.2f}/100")
        
        # 各维度得分
        dim_scores = eval_result.get('dimension_scores', {})
        print(f"   技术质量: {dim_scores.get('technical_quality', 0):.1f}")
        print(f"   数据一致性: {dim_scores.get('data_consistency', 0):.1f}")
        print(f"   用户体验: {dim_scores.get('user_experience', 0):.1f}")
        print(f"   LLM评价: {dim_scores.get('llm_evaluation', 0):.1f}")
    
    # 执行时间
    exec_time = result.get('total_execution_time', 0)
    print(f"   执行时间: {exec_time:.2f} 秒")
    
    # 工作流详情
    workflow_result = result.get('workflow_result', {})
    if workflow_result:
        insights_count = len(workflow_result.get('quality_insights', {}).get('insights', []))
        recs_count = len(workflow_result.get('recommendations', {}).get('recommendations', []))
        attempts = workflow_result.get('total_attempts', 0)
        
        print(f"   数据洞察: {insights_count} 个")
        print(f"   生成建议: {recs_count} 个")
        print(f"   评估尝试: {attempts} 次")


def test_specific_metrics():
    """测试特定的量化指标（开发测试用）"""
    
    print("\n" + "="*60)
    print("量化指标测试")
    print("="*60)
    
    # 创建测试数据
    test_plotly_json = {
        "data": [
            {
                "type": "scatter",
                "x": [1, 2, 3, 4],
                "y": [10, 11, 12, 13],
                "mode": "lines+markers"
            }
        ],
        "layout": {
            "title": "测试图表",
            "xaxis": {"title": "X轴"},
            "yaxis": {"title": "Y轴"}
        }
    }
    
    test_markdown = """
    # 数据分析报告
    
    ## 数据概览
    本次分析的数据包含1000行记录，发现了以下关键趋势。
    
    ## 主要发现
    通过可视化分析，我们发现数据分布呈现正态特征。
    
    ## 建议
    基于以上分析结果，建议进一步清洗数据。
    """
    
    # 测试技术质量指标
    print("🔧 测试技术质量指标...")
    tech_evaluator = TechnicalQualityMetrics()
    
    json_metrics = tech_evaluator.evaluate_json_quality(test_plotly_json)
    print("   JSON质量指标:")
    for metric, value in json_metrics.items():
        print(f"     {metric}: {value:.3f}")
    
    content_metrics = tech_evaluator.evaluate_content_quality(test_markdown)
    print("   内容质量指标:")
    for metric, value in content_metrics.items():
        print(f"     {metric}: {value:.3f}")
    
    print("\n✅ 指标测试完成")


if __name__ == "__main__":
    # 检查是否为测试模式
    if len(sys.argv) > 1 and sys.argv[1] == "--test-metrics":
        test_specific_metrics()
    else:
        main() 