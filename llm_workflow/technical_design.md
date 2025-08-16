# 多LLM智能体数据分析工作流：技术框架与细节
# agent工作流程看这个文档！！！
## 1. 引言

本文档旨在详细说明在`data_ai_analysis`项目中新增的多LLM智能体数据分析工作流的技术框架和实现细节。该工作流的目标是自动化数据质量洞察、生成分析建议、并根据用户选择创建相应的分析内容和可视化结果，最终通过反馈机制优化输出，以实现更深层次的数据分析。

## 2. 系统架构

### 2.1 整体工作流

数据分析工作流将按以下顺序执行：

1.  **数据输入**: 用户上传数据，经过项目现有的`backend/data_processor.py`进行初步处理。
2.  **数据质量洞察**: `DataQualityInsightAgent` 分析处理后的数据，生成数据质量报告。
3.  **建议推荐**: `RecommendationAgent` 基于洞察报告，向用户推荐一系列分析或可视化建议。
4.  **用户选择**: 用户从推荐列表中选择一个或多个感兴趣的建议。
5.  **内容与可视化生成**: `ContentVisualizationGenerationAgent` 根据用户的选择和相关数据，生成详细的分析文本（Markdown）和可视化图表（Plotly JSON）。
6.  **评估与反馈**: `EvaluationAgent` 评估生成的内容和可视化结果的准确性与适宜性。
    *   若结果合格，则呈现给用户。
    *   若结果不合格，`EvaluationAgent` 提供反馈，工作流将指示`ContentVisualizationGenerationAgent`根据反馈重新生成，此过程可重复直至满足质量要求或达到最大尝试次数。

### 2.2 智能体角色与职责

工作流包含以下四类核心智能体：

*   **`DataQualityInsightAgent`**: 负责自动检测数据中的潜在质量问题。
*   **`RecommendationAgent`**: 负责根据数据质量洞察，为用户提供有价值的下一步分析建议。
*   **`ContentVisualizationGenerationAgent`**: 负责将用户选定的分析建议转化为具体的文本报告和可视化图表。
*   **`EvaluationAgent`**: 负责对生成的内容和图表进行质量评估，并提供优化反馈。

### 2.3 主要模块/文件 (在 `./llm_workflow/` 目录下)

*   `agents.py`: 包含所有智能体类的定义和核心逻辑。
*   `workflow_manager.py`: 负责编排和管理整个工作流中各个智能体的执行顺序、数据传递和反馈循环。
*   `prompts_library.py`: (或整合入 `agents.py` 的类定义中) 存储各个智能体专用的系统提示和用户提示模板。
*   `utils.py` (可选): 提供数据格式转换、LLM输入预处理等辅助函数。

## 3. 智能体详解

所有智能体均通过调用 `llm_agents/gemini.py` 中的 `gemini-2.0-flash` 模型进行初始化。主要配置参数为系统提示 (`system_prompt`) 和用户提示 (`user_prompt`)。输出格式尽量约束为JSON，以便于程序解析和后续处理。

### 3.1 `DataQualityInsightAgent`

*   **输入**: 经过预处理的数据的摘要信息。这可以包括：
    *   Pandas DataFrame的 `.info()` 和 `.describe()` 方法的文本输出。
    *   列名、数据类型、唯一值数量、缺失值比例等统计信息的JSON对象。
    *   少量数据样本（确保脱敏和大小可控）。
*   **任务**: 识别数据中的常见质量问题，如缺失值、异常值、数据类型不一致、数据分布异常、潜在重复数据等。
*   **输出格式**: JSON对象，包含一个洞察列表。每个洞察对象应包含：
    *   `id`: 唯一标识符。
    *   `type`: 问题类型 (e.g., "missing_values", "outliers", "data_type_inconsistency")。
    *   `description`: 对问题的详细文字描述。
    *   `affected_columns`: 受影响的列名列表。
    *   `severity`: 问题严重程度 (e.g., "high", "medium", "low")。
    *   `example_values` (可选，当前代码没有实现): 一些问题数据的示例。
*   **LLM配置要点**: 系统提示应强调其作为数据质量分析专家的角色，专注于发现问题。用户提示包含数据摘要。

### 3.2 `RecommendationAgent`

*   **输入**: `DataQualityInsightAgent` 输出的JSON格式洞察报告，以及原始数据摘要。
*   **任务**: 基于数据质量洞察，结合数据特征，生成一系列有针对性的、可操作的分析建议或可视化建议。例如，针对高缺失率的列建议插补或删除，针对可能的异常值建议进行探索性可视化。
*   **输出格式**: JSON对象，包含一个建议列表。每个建议对象应包含：
    *   `id`: 唯一标识符。
    *   `title`: 建议的简短标题 (e.g., "Explore Outliers in 'Sales' Column")。
    *   `description`: 建议的详细描述，说明为什么要做以及期望获得什么。
    *   `action_type`: 建议的类型 (e.g., "data_cleaning", "visualization", "statistical_analysis")。
    *   `target_columns`: 该建议主要针对的列名。
    *   `suggested_visualization`: 如果是可视化建议，推荐的图表类型 (e.g., "histogram", "boxplot", "scatterplot")。
*   **LLM配置要点**: 系统提示强调其作为数据策略师的角色，基于问题提供解决方案。用户提示包含洞察报告和数据摘要。

### 3.3 `ContentVisualizationGenerationAgent`

*   **输入**:
    *   用户从 `RecommendationAgent` 输出中选择的建议ID或建议对象。
    *   相关的数据子集或更详细的数据摘要，具体取决于建议内容。
*   **任务**: 根据用户选择的建议，生成两部分核心输出：
    1.  **分析内容**: Markdown格式的文本，详细解释分析过程、发现和结论。
    2.  **可视化图表**: Plotly图表的JSON schema。这使得前端可以直接使用Plotly.js渲染图表。
*   **输出格式**: JSON对象，包含：
    *   `selected_recommendation_id`: 用户选择的建议ID。
    *   `analysis_markdown`: Markdown格式的分析文本。
    *   `plotly_json_schema`: Plotly图表的完整JSON配置。
    *   `raw_data_summary_used` (可选，当前代码没有实现): 生成此结果所依据的数据摘要或描述。
*   **LLM配置要点**: 系统提示强调其作为数据分析师和可视化设计师的角色，能够将指令转化为具体的分析内容和图表。用户提示包含选定的建议和相关数据信息。需要明确指示模型生成Plotly JSON。

### 3.4 `EvaluationAgent`

*   **输入**:
    *   `ContentVisualizationGenerationAgent` 输出的JSON对象（包含Markdown内容和Plotly JSON）。
    *   原始用户选择的建议。
    *   原始数据摘要或相关数据作为参照。
*   **任务**: 评估生成的内容和图表是否：
    *   准确回应了用户的原始建议。
    *   分析逻辑是否合理，结论是否基于数据。
    *   可视化图表是否正确生成（例如，Plotly JSON格式是否有效，图表类型是否适合数据和分析目的）。
    *   内容和图表是否存在明显错误或误导性信息。
*   **输出格式**: JSON对象，包含：
    *   `evaluation_passed`: 布尔值，表示评估是否通过。
    *   `feedback`: 必须提供，evaluation_passed为true则作出良好评价，如果 `evaluation_passed` 为 `false`，则提供具体的、可操作的改进建议和原因。
    *   `score`: 对结果的量化评分。
*   **LLM配置要点**: 系统提示强调其作为资深数据审查员的角色，注重准确性、相关性和清晰度。用户提示包含待评估的内容、原始请求和参考数据。

## 4. 工作流执行流程

由 `workflow_manager.py` 控制：

1.  接收预处理后的数据摘要。
2.  调用 `DataQualityInsightAgent` 获取洞察。
3.  调用 `RecommendationAgent` 获取建议。
4.  将建议呈现给用户，并接收用户的选择。
5.  **生成与评估循环 (可配置最大尝试次数)**:
    a.  调用 `ContentVisualizationGenerationAgent` 生成内容和可视化。
    b.  调用 `EvaluationAgent` 评估结果。
    c.  如果 `EvaluationAgent` 输出 `evaluation_passed: true` 或达到最大尝试次数，则结束循环，将最终结果返回。
    d.  如果 `evaluation_passed: false`，则将 `EvaluationAgent` 的 `feedback` 传递给 `ContentVisualizationGenerationAgent`，令其在下一次迭代中据此改进，然后返回步骤 5a。

## 5. 数据格式与通信

*   **Agent间数据传递**: 主要使用Python字典或JSON序列化字符串。这确保了结构化数据的清晰传递。
*   **LLM输入数据准备**:
    *   对于大型数据集，应避免直接将原始数据传递给LLM。优先使用统计摘要、列信息、数据模式描述。
    *   根据具体Agent的任务，动态选择和构造输入给LLM的数据片段和上下文。
    *   `utils.py` 可以包含将Pandas DataFrame对象转换为LLM友好格式的函数。
*   **LLM输出处理**:
    *   强制LLM输出JSON格式，便于后续的编程处理。如果LLM API支持响应模式 (response schema)，应优先使用。
    *   对于Plotly JSON，需要确保LLM生成的schema符合Plotly规范。可能需要后处理验证或修复。

## 6. LLM调用规范

*   所有Agent都将通过 `llm_agents/gemini.py` 中的统一接口调用 `gemini-2.0-flash`。
*   每个Agent类将管理自己的系统提示和构造用户提示的逻辑。
*   `system_prompt` 用于定义Agent的角色、能力和总体指令。
*   `user_prompt` 用于传递具体的任务请求、相关数据和上下文。
*   在Prompt Engineering阶段，应仔细设计提示词，以引导LLM生成期望格式（特别是JSON）和内容的输出。可以参考Google Gemini API关于结构化输出的最佳实践文档。 