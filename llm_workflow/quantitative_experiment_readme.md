# LLM智能体工作流量化实验系统使用指南

## 概述

这是一个专门为LLM智能体工作流设计的性能量化评估系统，能够从多个维度评估工作流的质量，包括技术质量、数据一致性和用户体验等指标。

## 快速开始

### 1. 环境准备

确保已安装所需依赖并设置环境变量：

```bash
# 设置API密钥
export GEMINI_API_KEY="your_gemini_api_key_here"

# 安装依赖（如果需要）
pip install pandas numpy scikit-learn
```

### 2. 运行实验

```bash
# 进入项目目录
cd /Users/qingchang/Desktop/data_analysis_final

# 运行主要的量化实验
python llm_workflow/quantitative_experiment.py

# 或者运行指标测试（开发用）
python llm_workflow/quantitative_experiment.py --test-metrics
```

## 实验类型

### 1. 单次实验（快速测试）
- 执行一次完整的工作流，快速获得性能评估结果
- 适合：初步测试、快速验证、单次分析

### 2. 多次实验（稳定性评估，推荐）
- 执行多次实验（建议3-5次），评估系统稳定性
- 提供统计分析，包括平均值、标准差、最值等
- 适合：系统性能评估、稳定性测试、科研报告

### 3. 自定义实验
- 可配置重试次数、数据文件、实验次数等参数
- 灵活的实验设计，满足特定需求
- 适合：专门的研究实验、特殊配置测试

## 评估指标体系

### 技术质量指标（权重30%）

#### JSON格式验证
- **structure_completeness**: JSON结构完整性（是否包含data和layout字段）
- **plotly_compliance**: Plotly规范符合度（trace的有效性）
- **layout_completeness**: 布局配置完整性（标题、坐标轴等）
- **data_validity**: 数据字段有效性（数据是否非空且有效）

#### 内容结构质量
- **length_appropriateness**: 内容长度适宜性（100-1000字为最佳）
- **structural_organization**: 结构化程度（标题层级组织）
- **keyword_coverage**: 关键术语覆盖度（数据分析相关术语）
- **paragraph_organization**: 段落组织合理性

### 数据一致性指标（权重25%）

#### 智能体间一致性
- **column_consistency**: 目标列一致性（洞察与建议涉及的列是否一致）
- **type_mapping_consistency**: 问题类型与建议匹配度
- **severity_priority_consistency**: 严重性与优先级一致性

#### 数据引用准确性
- **column_reference_accuracy**: 列名引用准确性
- **numerical_reference_plausibility**: 数值引用合理性
- **scale_reference_accuracy**: 数据量级引用准确性

### 用户体验指标（权重25%）

#### 性能指标
- **overall_efficiency**: 总体执行效率（相对于期望时间60秒）
- **agent_efficiency**: 各智能体执行效率
- **load_balance**: 负载均衡度（各智能体时间分布）

#### 迭代收敛
- **convergence_rate**: 收敛速度（多少次迭代达到满意结果）
- **improvement_trend**: 改善趋势（迭代是否带来提升）
- **iteration_stability**: 迭代稳定性（评分方差）

### LLM主观评价（权重20%）
- 原有的LLM评估智能体评分，归一化到0-100分制

## 实验输出

### 控制台输出
```
================================================================================
LLM智能体工作流量化实验系统
================================================================================
✅ API密钥检查通过
✅ 数据文件检查通过: TMDB_train.csv

请选择实验类型:
1. 单次实验 (快速测试)
2. 多次实验 (稳定性评估，推荐)
3. 自定义实验

🚀 开始工作流实验...
⏱️  实验执行完成，总耗时: 45.67 秒

📋 实验结果摘要:
   实验ID: exp_20231215_143022
   工作流状态: ✅ completed
   综合得分: ✅ 75.34/100
   技术质量: 78.2
   数据一致性: 72.1
   用户体验: 68.9
   LLM评价: 82.0
   执行时间: 45.67 秒
   数据洞察: 5 个
   生成建议: 4 个
   评估尝试: 2 次
```

### 详细报告
```
================================================================================
LLM智能体工作流量化实验报告
================================================================================
实验时间: 2023-12-15 14:30:45
总实验次数: 3
成功实验次数: 3
成功率: 100.0%

## 综合评分统计
平均综合得分: 75.34 ± 2.45
最高得分: 78.12
最低得分: 72.89

## 各维度得分统计
技术质量: 78.23 ± 3.12
数据一致性: 72.15 ± 4.56
用户体验: 68.94 ± 2.78
LLM评价: 82.03 ± 1.23

## 性能统计
平均执行时间: 45.67秒
最快执行时间: 42.34秒
最慢执行时间: 48.92秒

## 详细指标分析

### 技术质量指标:
  - structure_completeness: 0.950
  - plotly_compliance: 0.867
  - layout_completeness: 0.800
  - data_validity: 0.733
  - length_appropriateness: 0.890
  - structural_organization: 0.667
  - keyword_coverage: 0.750
  - paragraph_organization: 0.825

### 数据一致性指标:
  - column_consistency: 0.750
  - type_mapping_consistency: 0.800
  - severity_priority_consistency: 0.600
  - column_reference_accuracy: 0.450
  - numerical_reference_plausibility: 0.800
  - scale_reference_accuracy: 1.000

### 用户体验指标:
  - overall_efficiency: 0.756
  - load_balance: 0.890
  - convergence_rate: 0.667
  - improvement_trend: 0.500
  - iteration_stability: 0.823

## 实验建议
✅ 系统表现良好，但仍有优化空间
📈 建议优先改进数据一致性，特别是智能体间的协调
```

### 结果文件保存
实验结果会保存为JSON格式，包含完整的实验数据：
```
llm_workflow/quantitative_experiment_results_20231215_143022.json
```

## 高级用法

### 指标权重调整
如需调整各维度权重，修改`ComprehensiveEvaluationFramework`类中的权重配置：

```python
self.weights = {
    'technical_quality': 0.30,      # 技术质量
    'data_consistency': 0.25,       # 数据一致性  
    'user_experience': 0.25,        # 用户体验
    'llm_evaluation': 0.20          # LLM主观评价
}
```

### 自定义评估阈值
可以修改各指标的期望值和阈值：

```python
# 技术质量 - 内容长度范围
optimal_range = (100, 1000)  

# 用户体验 - 期望执行时间
expected_total_time = 60.0  

# 迭代收敛 - 及格分数
target_score = 75.0  
```

### 添加新的评估指标
1. 在相应的评估器类中添加新方法
2. 在`ComprehensiveEvaluationFramework`中集成新指标
3. 更新权重配置

## 故障排除

### 常见问题

1. **API密钥错误**
   ```
   ❌ 错误：请设置GEMINI_API_KEY环境变量
   ```
   解决：确保正确设置环境变量

2. **数据文件不存在**
   ```
   ❌ 错误：数据文件不存在: /path/to/TMDB_train.csv
   ```
   解决：确认数据文件路径正确

3. **实验执行失败**
   ```
   ❌ 实验失败: API调用超时
   ```
   解决：检查网络连接，适当增加重试次数

4. **JSON格式错误**
   ```
   JSON质量评估失败: 'data' key not found
   ```
   解决：检查LLM输出格式，可能需要优化提示工程

### 日志查看
系统使用标准Python logging，可以调整日志级别：

```python
import logging
logging.basicConfig(level=logging.DEBUG)  # 显示详细调试信息
```

## 实验建议

### 科研使用建议
1. **多次实验**：至少进行3-5次实验确保结果稳定性
2. **对照实验**：可以修改工作流参数进行对比实验
3. **记录配置**：详细记录每次实验的配置参数
4. **统计分析**：使用标准差、置信区间等统计指标

### 系统优化建议
1. **定期评估**：建立定期的性能评估机制
2. **阈值调优**：根据业务需求调整评估阈值
3. **指标扩展**：根据具体应用场景添加自定义指标
4. **反馈循环**：基于评估结果持续优化工作流

## 技术架构

```
quantitative_experiment.py
├── TechnicalQualityMetrics      # 技术质量评估
├── DataConsistencyMetrics       # 数据一致性评估  
├── UserExperienceMetrics        # 用户体验评估
├── ComprehensiveEvaluationFramework  # 综合评估框架
└── QuantitativeExperiment       # 主实验控制器
```

## 更新日志

- **v1.0.0**: 初始版本，支持基础的量化评估
- 支持三种实验模式
- 完整的评估指标体系
- 详细的实验报告生成 