# A Multi-Agent Large Language Model Framework for Automated Data Analysis Workflows

## 1. Introduction

This document delineates the technical architecture and operational specifics of a novel multi-Large Language Model (LLM) agent framework designed for advanced data analysis. The primary objective of this system is to automate the generation of data quality insights, formulate analytical recommendations, and subsequently produce relevant analytical narratives and visualizations based on user directives. A key innovation lies in the iterative feedback mechanism designed to refine outputs, thereby facilitating deeper and more accurate data-driven discoveries.

## 2. System Architecture

### 2.1 Overall Workflow Paradigm

The automated data analysis workflow proceeds through a structured sequence of operations:

1.  **Data Ingestion and Preprocessing**: User-provided data undergoes initial preparation and normalization through a dedicated data processing module.
2.  **Automated Data Quality Assessment**: A specialized intelligent agent analyzes the processed data to generate a comprehensive report on its quality.
3.  **Recommendation Generation**: Based on the data quality assessment, another intelligent agent formulates a set of analytical or visualization suggestions for the user.
4.  **User-Guided Selection**: The user reviews the proffered recommendations and selects those aligned with their analytical objectives.
5.  **Content and Visualization Synthesis**: An intelligent agent, upon receiving the user's selection, generates detailed textual analysis in Markdown format and corresponding interactive visualizations, specified as Plotly JSON schemas.
6.  **Iterative Evaluation and Refinement**: A dedicated evaluation agent assesses the synthesized content and visualizations for accuracy and relevance.
    * If the outputs meet predefined quality standards, they are presented to the user.
    * If deemed unsatisfactory, the evaluation agent provides targeted feedback, prompting the content generation agent to revise its output. This iterative refinement loop continues until the output is satisfactory or a maximum iteration threshold is reached.

### 2.2 Intelligent Agent Roles and Responsibilities

The framework employs four distinct categories of intelligent agents, each with a specialized function:

* **Data Quality Insight Agent**: This agent is tasked with the automated identification of potential anomalies and quality issues within the dataset.
* **Recommendation Agent**: This agent leverages the insights from the data quality assessment to propose actionable analytical steps and visualization strategies to the user.
* **Content and Visualization Generation Agent**: This agent is responsible for translating user-selected analytical recommendations into comprehensive textual reports and corresponding graphical representations.
* **Evaluation Agent**: This agent critically appraises the generated analytical content and visualizations, providing constructive feedback for iterative improvement.

### 2.3 Core System Components

The LLM-driven workflow is orchestrated by several key logical components:

* **Agent Core Logic**: Encapsulates the definitions and operational intelligence of all agent archetypes.
* **Workflow Orchestration Engine**: Manages the sequential execution of agents, facilitates inter-agent data exchange, and governs the feedback and refinement cycles.
* **Prompt Engineering Repository**: Contains the curated system prompts and user prompt templates tailored for each intelligent agent, potentially integrated within the agent definitions.
* **Auxiliary Data Utilities** (Optional): Provides supplementary functionalities such as data structure transformation and preprocessing routines for LLM input optimization.

## 3. Intelligent Agent Specifications

All intelligent agents are instantiated utilizing a common advanced LLM (e.g., `gemini-2.0-flash` or equivalent). Key configuration parameters include tailored system prompts and dynamic user prompts. A primary objective is to constrain LLM outputs to structured formats, preferably JSON, to ensure seamless programmatic parsing and downstream processing.

### 3.1 Data Quality Insight Agent

* **Input**: Abstracted summary information of the preprocessed dataset. This may encompass:
    * Textual summaries derived from descriptive statistics.
    * A structured representation (e.g., JSON object) detailing column names, data types, cardinality of unique values, proportions of missing data, and other statistical measures.
    * A controlled, anonymized subset of data samples.
* **Core Task**: To systematically identify prevalent data quality issues, including but not limited to missing values, outliers, inconsistencies in data types, anomalous data distributions, and potential data redundancies.
* **Output Structure**: A JSON object encapsulating a list of identified quality insights. Each insight object specifies:
    * `id`: A unique identifier for the insight.
    * `type`: The category of the identified issue (e.g., "missing_values", "outliers", "data_type_inconsistency").
    * `description`: A comprehensive textual explanation of the issue.
    * `affected_columns`: A list of column names impacted by the issue.
    * `severity`: An assessment of the issue's criticality (e.g., "high", "medium", "low").
    * `example_values` (Optional): Illustrative examples of the problematic data.
* **Prompt Engineering Strategy**: The system prompt is engineered to define the agent's persona as a data quality diagnostician, focusing on meticulous issue detection. The user prompt delivers the abstracted data summary.

### 3.2 Recommendation Agent

* **Input**: The JSON-formatted data quality insight report generated by the Data Quality Insight Agent, along with the original abstracted data summary.
* **Core Task**: To synthesize actionable analytical or visualization recommendations by correlating data quality insights with the inherent characteristics of the data. For instance, it might suggest imputation or removal strategies for columns with high missingness, or exploratory visualizations for potential outliers.
* **Output Structure**: A JSON object containing a list of recommendations. Each recommendation object includes:
    * `id`: A unique identifier for the recommendation.
    * `title`: A concise heading for the recommendation (e.g., "Investigate Outlier Patterns in 'Sales' Metric").
    * `description`: A detailed explanation of the recommendation, its rationale, and expected outcomes.
    * `action_type`: The nature of the suggested action (e.g., "data_cleaning", "visualization", "statistical_analysis").
    * `target_columns`: The primary columns to which the recommendation applies.
    * `suggested_visualization` (Optional): If applicable, a proposed chart type (e.g., "histogram", "boxplot", "scatterplot").
* **Prompt Engineering Strategy**: The system prompt casts the agent as a data strategist, adept at formulating solutions based on identified problems. The user prompt provides the insight report and data summary.

### 3.3 Content and Visualization Generation Agent

* **Input**:
    * The user-selected recommendation(s) from the Recommendation Agent's output (either by ID or the full object).
    * Relevant data subsets or more granular data summaries, contingent on the specifics of the chosen recommendation.
* **Core Task**: To transform the user-selected recommendation into two principal outputs:
    1.  **Analytical Narrative**: A Markdown-formatted textual composition detailing the analytical process, findings, and conclusions.
    2.  **Interactive Visualization**: A Plotly JSON schema, enabling direct rendering of the chart by client-side JavaScript libraries.
* **Output Structure**: A JSON object comprising:
    * `selected_recommendation_id`: The identifier of the user-selected recommendation.
    * `analysis_markdown`: The analytical text in Markdown format.
    * `plotly_json_schema`: The complete JSON configuration for the Plotly chart.
    * `raw_data_summary_used` (Optional): A description of the data summary or characteristics that informed the generation process.
* **Prompt Engineering Strategy**: The system prompt defines the agent as a combined data analyst and visualization specialist, proficient in converting directives into substantive analytical content and visual representations. The user prompt includes the chosen recommendation and pertinent data information, with explicit instructions for generating Plotly JSON.

### 3.4 Evaluation Agent

* **Input**:
    * The JSON object from the Content and Visualization Generation Agent (containing Markdown text and Plotly JSON).
    * The original user-selected recommendation.
    * The initial data summary or relevant data excerpts for reference.
* **Core Task**: To assess whether the generated content and visualizations:
    * Accurately address the user's selected recommendation.
    * Exhibit sound analytical reasoning, with conclusions well-supported by the data.
    * Ensure the correct generation of visualizations (e.g., validity of Plotly JSON, appropriateness of chart type for the data and analytical goal).
    * Are free from significant errors or misleading information.
* **Output Structure**: A JSON object containing:
    * `evaluation_passed`: A boolean flag indicating if the assessment criteria were met.
    * `feedback`: If `evaluation_passed` is `false`, this field provides specific, actionable recommendations for improvement and the rationale behind them.
    * `score` (Optional): A quantitative rating of the output quality.
* **Prompt Engineering Strategy**: The system prompt establishes the agent as an experienced data quality reviewer, emphasizing accuracy, relevance, and clarity. The user prompt supplies the content under review, the original request, and reference data.

## 4. Workflow Execution Process

The workflow orchestration engine governs the end-to-end process:

1.  Receives the preprocessed data summary.
2.  Invokes the Data Quality Insight Agent to procure initial insights.
3.  Invokes the Recommendation Agent to generate analytical suggestions.
4.  Presents these suggestions to the user and captures their selection(s).
5.  **Iterative Generation and Evaluation Loop (Configurable Iteration Limit)**:
    a.  Invokes the Content and Visualization Generation Agent to produce the analytical narrative and visual representation.
    b.  Invokes the Evaluation Agent to assess the generated outputs.
    c.  If the Evaluation Agent indicates `evaluation_passed: true` or the maximum iteration count is reached, the loop terminates, and the final output is returned.
    d.  If `evaluation_passed: false`, the feedback from the Evaluation Agent is relayed to the Content and Visualization Generation Agent to guide refinement in the subsequent iteration, and the process returns to step 5a.

## 5. Data Exchange Protocols and LLM Interaction

* **Inter-Agent Communication**: Data exchange between agents is primarily managed using Python dictionaries or their JSON serialized string representations, ensuring clear and structured data transit.
* **LLM Input Preparation**:
    * To manage computational resources and context window limitations, direct transmission of large raw datasets to LLMs is avoided. Instead, statistical summaries, column metadata, and schema descriptions are prioritized.
    * Input data segments and contextual information for the LLM are dynamically selected and constructed based on the specific requirements of the active agent's task.
    * Auxiliary utilities may be employed to convert complex data structures (e.g., Pandas DataFrames) into LLM-compatible formats.
* **LLM Output Processing**:
    * A key strategy involves compelling the LLM to produce outputs in JSON format, which simplifies subsequent programmatic manipulation. Where supported by the LLM API, response schemas are employed to enforce output structure.
    * For outputs like Plotly JSON, validation or post-processing steps may be necessary to ensure the LLM-generated schema conforms to Plotly specifications.

## 6. LLM Invocation Protocol

* All agent interactions with the LLM (e.g., `gemini-2.0-flash` or equivalent) are mediated through a standardized interface.
* Each agent class is responsible for managing its unique system prompt and the logic for constructing dynamic user prompts.
* The `system_prompt` serves to define the agent's designated role, inherent capabilities, and overarching operational directives.
* The `user_prompt` conveys the specific task request, relevant data excerpts, and contextual information.
* Significant effort in prompt engineering is dedicated to designing prompts that guide the LLM towards generating outputs in the desired format (particularly JSON) and with the required content fidelity. This includes leveraging best practices for structured data generation as recommended by LLM providers.