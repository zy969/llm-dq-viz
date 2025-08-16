import io
import os
from datetime import datetime

import duckdb
import openai
import psutil
from fastapi import FastAPI, File, UploadFile, Form, Path
from fastapi.middleware.cors import CORSMiddleware
from sklearn.ensemble import IsolationForest
import numpy as np
from pydantic import BaseModel
from starlette.responses import StreamingResponse, JSONResponse
import json
import re
from openai import OpenAI
from typing import Optional, List


UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

conn = duckdb.connect(database='identifier.db')

app = FastAPI()

OPENAI_API_KEY = None


import io
import os
import re
import json
import base64
from datetime import datetime
from typing import Optional, Dict, Any, List

from pydantic import BaseModel
from openai import OpenAI
import duckdb
import openai
import psutil
from fastapi import FastAPI, File, UploadFile, Form, Path
from fastapi.middleware.cors import CORSMiddleware
from sklearn.ensemble import IsolationForest
import numpy as np
from starlette.responses import StreamingResponse, JSONResponse

# Initialize OpenAI client with the correct model name
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "your_api_key_here")  # Replace with your API key if not using env var

openai_client = OpenAI(
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)

# Correct model name based on terminal output
MODEL_NAME = "qwen-plus-2025-04-28"  # Use the model name that's working in your environment

# Add these models for the AI feedback endpoints
class ChartImageData(BaseModel):
    chart_type: str
    chart_data: dict
    optimization_round: int = 0
    chart_image: Optional[str] = None  # Base64 encoded image
    instance_id: Optional[str] = None  # For tracking instances in logs

class ChartData(BaseModel):
    chart_type: str
    chart_data: dict
    optimization_round: int = 0

# AI-powered visual feedback endpoint
@app.post("/visual_feedback_ai")
async def visual_feedback_ai(data: ChartImageData):
    """Enhanced chart feedback using multimodal AI model"""
    instance_id = data.instance_id or "unknown"
    print(f"[{instance_id}] Received feedback request for {data.chart_type} chart")
    
    # Extract chart information
    chart_type = data.chart_type
    chart_data = data.chart_data
    
    try:
        # Prepare default response in case of issues
        default_response = {
            "feedback": f"Analysis of {chart_type} chart",
            "score": 70,
            "suggestions": [f"Improve {chart_type} chart configuration"],
            "issues": [f"Basic {chart_type} chart configuration needs improvement"],
            "grade": "Average",
            "optimization_round": data.optimization_round
        }
        
        # Prepare messages for LLM
        messages = []
        
        # Handle visual feedback if image is provided
        if data.chart_image:
            print(f"[{instance_id}] Image provided for analysis")
            system_prompt = f"""
You are a data visualization expert specializing in ECharts. Analyze this {chart_type} chart both visually and technically.

Consider:
1. Data representation accuracy - Does the chart effectively show the intended data?
2. Visual clarity - Is it easy to read and interpret?
3. Design aesthetics - Is the styling appropriate and consistent?
4. Technical optimizations - What configuration improvements would help?

Format your response with these sections:
- Score: (0-100)
- Issues: (list at least 3-5 key problems)
- Suggestions: (provide at least 3-5 specific ECharts config improvements)
- Analysis: (detailed feedback)

Be specific about exactly what changes to make in the configuration.
"""
            # Add system and user messages with image
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{data.chart_image}"}
                    },
                    {"type": "text", "text": f"Analyze this {chart_type} chart and provide feedback with a score out of 100."}
                ]}
            ]
        else:
            print(f"[{instance_id}] No image provided, analyzing configuration only")
            # Config-only analysis (no image)
            system_prompt = f"""
You are a data visualization expert specializing in ECharts. Analyze this {chart_type} chart configuration.

Chart Config: {json.dumps(chart_data, indent=2)}

Consider:
1. Data representation - Is the configuration properly set up?
2. Configuration completeness - Are all necessary elements included?
3. Best practices - Does it follow visualization best practices?

Format your response with these sections:
- Score: (0-100)
- Issues: (list at least 3-5 key problems)
- Suggestions: (provide at least 3-5 specific ECharts config improvements)
- Analysis: (detailed feedback)

Be specific about exactly what changes to make in the configuration.
"""
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Analyze this {chart_type} chart configuration and provide feedback."}
            ]
        
        print(f"[{instance_id}] Sending request to {MODEL_NAME} model")
        # Stream the request to the LLM
        completion = openai_client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            stream=True,
            temperature=0.2,  # Lower temperature for more consistent responses
            max_tokens=2000   # Ensure we get a complete response
        )
        
        full_response = ""
        
        # Process the streaming response
        for chunk in completion:
            if not chunk.choices:
                continue
                
            delta = chunk.choices[0].delta
            if hasattr(delta, 'content') and delta.content is not None:
                full_response += delta.content
        
        print(f"[{instance_id}] Received response from {MODEL_NAME} model, processing...")
        
        # If we got an empty response or very short response, use fallback
        if len(full_response) < 50:
            print(f"[{instance_id}] Response too short, using fallback")
            return default_response
        
        # Copy default response and update with parsed content
        response = default_response.copy()
        response["feedback"] = full_response
        
        # Extract score using regex
        score_match = re.search(r'score:?\s*(\d{1,3})(?:/100)?', full_response, re.IGNORECASE)
        if score_match:
            score = int(score_match.group(1))
            response["score"] = min(100, max(0, score))  # Ensure score is between 0-100
        
        # Set grade based on score
        if response["score"] >= 90:
            response["grade"] = "Excellent"
        elif response["score"] >= 75:
            response["grade"] = "Good"
        elif response["score"] >= 60:
            response["grade"] = "Average"
        else:
            response["grade"] = "Needs Improvement"
        
        # Extract issues - use multiple patterns to improve extraction reliability
        issues = []
        issues_section = re.search(r'issues:?\s*(.*?)(?=suggestions:|analysis:|$)', full_response, re.IGNORECASE | re.DOTALL)
        if issues_section:
            issues_text = issues_section.group(1).strip()
            
            # Try different pattern matching approaches
            patterns = [
                r'[-*\d+][.)]\s*(.*?)(?=\n[-*\d+][.)]|\n\n|$)',  # Numbered or bulleted lists
                r'\n\s*[•-]\s*(.*?)(?=\n\s*[•-]|\n\n|$)',         # Bullet points with different markers
                r'"([^"]+)"\s*[-–—]\s*(.*?)(?=\n|$)',             # Quoted issues with descriptions
                r'\*\*([^*]+)\*\*\s*[-–—]?\s*(.*?)(?=\n|$)',      # Bold formatted issues
                r'\n([^:\n]+):\s+(.*?)(?=\n[^:\n]+:|\n\n|$)'      # Name: description format
            ]
            
            for pattern in patterns:
                found_issues = re.findall(pattern, issues_text, re.DOTALL)
                if found_issues:
                    if isinstance(found_issues[0], tuple):
                        # If we matched groups, join them with a dash
                        issues.extend([f"{a} - {b}" if b.strip() else a for a, b in found_issues])
                    else:
                        # Otherwise use the matches directly
                        issues.extend(found_issues)
                    break
            
            # If we still didn't find issues, fall back to simple line splitting
            if not issues:
                issues = [line.strip() for line in issues_text.split('\n') if line.strip()]
        
        # Only use clean, non-empty issues
        response["issues"] = [issue.strip() for issue in issues if issue.strip()]
        
        # If we didn't find any issues, add some default ones based on chart type
        if not response["issues"]:
            if chart_type == "bar":
                response["issues"] = [
                    "Missing proper title and labels",
                    "Axis configuration needs improvement",
                    "Legend is missing or incomplete",
                    "Color scheme could be more effective"
                ]
            elif chart_type == "heatmap":
                response["issues"] = [
                    "Improper data format for heatmap",
                    "Missing visualMap configuration",
                    "Color mapping needs improvement",
                    "Axis labels need better formatting"
                ]
        
        # Extract suggestions
        suggestions = []
        suggestions_section = re.search(r'suggestions:?\s*(.*?)(?=analysis:|$)', full_response, re.IGNORECASE | re.DOTALL)
        if suggestions_section:
            suggestions_text = suggestions_section.group(1).strip()
            
            # Use the same patterns as for issues
            for pattern in patterns:
                found_suggestions = re.findall(pattern, suggestions_text, re.DOTALL)
                if found_suggestions:
                    if isinstance(found_suggestions[0], tuple):
                        suggestions.extend([f"{a} - {b}" if b.strip() else a for a, b in found_suggestions])
                    else:
                        suggestions.extend(found_suggestions)
                    break
            
            # Fallback to line splitting
            if not suggestions:
                suggestions = [line.strip() for line in suggestions_text.split('\n') if line.strip()]
        
        # Clean suggestions
        response["suggestions"] = [suggestion.strip() for suggestion in suggestions if suggestion.strip()]
        
        # Add default suggestions if none were found
        if not response["suggestions"]:
            if chart_type == "bar":
                response["suggestions"] = [
                    "Add a descriptive title using title: { text: 'Chart Title' }",
                    "Use better axis labels with axisLabel: { interval: 0, rotate: 45 }",
                    "Add a legend for clarity using legend: { type: 'scroll', data: [...] }",
                    "Use a custom color scheme with itemStyle: { color: function(params) { ... } }"
                ]
            elif chart_type == "heatmap":
                response["suggestions"] = [
                    "Fix data format to [x, y, value] structure",
                    "Add visualMap for proper color mapping",
                    "Improve axis labels with better formatting",
                    "Add tooltip for better data exploration"
                ]
        
        print(f"[{instance_id}] Analysis complete. Score: {response['score']}, Issues: {len(response['issues'])}")
        return response
    
    except Exception as e:
        print(f"[{instance_id}] Error with AI feedback: {str(e)}")
        # Return a reliable default response
        return {
            "feedback": f"Analysis of {chart_type} chart",
            "score": 65,
            "suggestions": [
                f"Add a descriptive title to the {chart_type} chart",
                "Improve color scheme for better visibility",
                "Add proper labels and legends",
                "Consider adding interactive elements like tooltips"
            ],
            "issues": [
                "Missing title and descriptive elements",
                "Basic configuration needs improvement",
                "Limited interactivity features",
                "Default styling could be enhanced"
            ],
            "grade": "Average",
            "optimization_round": data.optimization_round
        }

@app.post("/optimize_chart_ai")
async def optimize_chart_ai(chart_config: dict):
    """Optimizes chart configuration using AI suggestions"""
    instance_id = chart_config.get("instance_id", "unknown")
    chart_type = chart_config.get("chart_type", "")
    optimization_round = chart_config.get("optimization_round", 0)
    
    print(f"[{instance_id}] Received optimization request for {chart_type} chart (round {optimization_round})")
    
    try:
        # Store original chart_type and optimization_round for later
        original_type = chart_type
        original_round = optimization_round
        
        # Remove instance_id and other non-chart properties
        clean_config = {k: v for k, v in chart_config.items() 
                    if k not in ['instance_id']}
        
        # Create prompt for AI with specific instructions based on chart type
        if chart_type == "bar":
            system_prompt = f"""
You are an ECharts bar chart optimization expert. Improve this chart configuration.

Optimization round: {optimization_round + 1}

For bar charts, focus on:
1. Round 1 improvements:
   - Add a clear title and subtitle
   - Improve axis labels and formatting
   - Add tooltips with better formatting
   - Add a legend if multiple series exist

2. Round 2 improvements:
   - Add visual enhancements (shadows, rounded corners)
   - Add animations and transitions
   - Improve color scheme with custom gradients
   - Add reference lines or markPoints for important values

Return ONLY valid ECharts JSON configuration, no explanations.
"""
        elif chart_type == "heatmap":
            system_prompt = f"""
You are an ECharts heatmap optimization expert. Improve this chart configuration.

Optimization round: {optimization_round + 1}

For heatmaps, focus on:
1. Round 1 improvements:
   - Ensure data is in proper [x, y, value] format
   - Fix visualMap configuration for proper color mapping
   - Improve axis labels and formatting
   - Add tooltips with better formatting

2. Round 2 improvements:
   - Add gradient colors to visualMap
   - Add labels to show values directly on cells
   - Improve tooltip with more detailed information
   - Add title and grid adjustments for better layout

IMPORTANT: Always keep data in proper [x, y, value] format for heatmap series.

Return ONLY valid ECharts JSON configuration, no explanations.
"""
        else:
            system_prompt = f"""
You are an ECharts optimization expert. Improve this {chart_type} chart configuration.

Optimization round: {optimization_round + 1}

Guidelines:
1. Focus on appropriate improvements for round {optimization_round + 1}:
   - Round 1: Fix basic issues (add missing elements, fix colors, labels)
   - Round 2: Advanced improvements (animations, interactions, styling)
2. Maintain the chart's core data structure and purpose
3. Return ONLY the JSON object, no explanations or comments

Your task is to return an improved version of this configuration.
"""
        
        # Create messages with very explicit instructions
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"""
Optimize this ECharts {chart_type} configuration:

```json
{json.dumps(clean_config, indent=2)}
```

IMPORTANT: Return ONLY valid JSON with no explanation text before or after. The response must be 100% valid JSON that can be parsed by JSON.parse().
"""}
        ]
        
        print(f"[{instance_id}] Sending optimization request to {MODEL_NAME} model")
        # Request optimization from the LLM (streaming)
        completion = openai_client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            stream=True,
            temperature=0.1  # Low temperature for more consistent and safe responses
        )
        
        # Collect the full response
        response_content = ""
        for chunk in completion:
            if not chunk.choices:
                continue
            
            delta = chunk.choices[0].delta
            if hasattr(delta, 'content') and delta.content is not None:
                response_content += delta.content
        
        print(f"[{instance_id}] Received optimization response, extracting JSON...")
        
        # Process different types of responses
        improved_config = None
        
        # Try to extract JSON from the response using various patterns
        json_patterns = [
            r'```json\s*(\{.*?\})\s*```',  # JSON code blocks
            r'```\s*(\{.*?\})\s*```',       # Generic code blocks
            r'^\s*(\{.*\})\s*$'             # Raw JSON
        ]
        
        for pattern in json_patterns:
            json_match = re.search(pattern, response_content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1).strip()
                try:
                    improved_config = json.loads(json_str)
                    print(f"[{instance_id}] Successfully parsed JSON using pattern: {pattern}")
                    break
                except json.JSONDecodeError:
                    # Try to fix common JSON issues and retry
                    json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas
                    json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas in arrays
                    try:
                        improved_config = json.loads(json_str)
                        print(f"[{instance_id}] Successfully parsed JSON after fixing common issues")
                        break
                    except json.JSONDecodeError:
                        continue
        
        # If no JSON was successfully extracted, try to parse the whole response
        if improved_config is None:
            try:
                # First attempt to clean the response
                cleaned_response = response_content.strip()
                # Remove any non-JSON content at the beginning and end
                start_idx = cleaned_response.find('{')
                end_idx = cleaned_response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = cleaned_response[start_idx:end_idx]
                    improved_config = json.loads(json_str)
                    print(f"[{instance_id}] Successfully parsed JSON after extracting content manually")
                else:
                    # Last resort: return a safe default optimization
                    print(f"[{instance_id}] Could not extract valid JSON, using default optimization")
                    improved_config = create_default_optimization(chart_config, chart_type, optimization_round)
            except Exception as e:
                print(f"[{instance_id}] Error parsing JSON: {str(e)}")
                improved_config = create_default_optimization(chart_config, chart_type, optimization_round)
        
        # Ensure critical properties are preserved
        improved_config["chart_type"] = original_type
        improved_config["optimization_round"] = original_round + 1
        
        # Special handling for heatmap
        if chart_type == "heatmap":
            improved_config = fix_heatmap_config(improved_config, chart_config)
        
        print(f"[{instance_id}] Optimization successful")
        return improved_config
    
    except Exception as e:
        print(f"[{instance_id}] Error with AI chart optimization: {str(e)}")
        # Create a safe default optimization
        return create_default_optimization(chart_config, chart_type, optimization_round)

# Helper function to create default optimizations
def create_default_optimization(config: dict, chart_type: str, optimization_round: int):
    """Creates a default optimization when AI fails"""
    result = config.copy()
    result["optimization_round"] = optimization_round + 1
    
    # Basic improvements based on chart type
    if chart_type == "bar":
        # Add a title if missing
        if "title" not in result:
            result["title"] = {"text": "Missing Value Analysis", "left": "center"}
        
        # Add or improve tooltip
        result["tooltip"] = {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "formatter": "{b}: {c}"
        }
        
        # Improve axis labels
        if "xAxis" in result:
            if "axisLabel" not in result["xAxis"]:
                result["xAxis"]["axisLabel"] = {"interval": 0, "rotate": 45}
        
        # Add series label if in round 2
        if optimization_round == 1 and "series" in result and len(result["series"]) > 0:
            for i in range(len(result["series"])):
                result["series"][i]["label"] = {"show": True, "position": "top"}
                result["series"][i]["itemStyle"] = {"borderRadius": 4}
    
    elif chart_type == "heatmap":
        result = fix_heatmap_config(result, config)
        
        # Add visualMap improvements
        if "visualMap" in result:
            result["visualMap"]["calculable"] = True
            result["visualMap"]["inRange"] = {"color": ["#ebedf0", "#c6e48b", "#7bc96f", "#239a3b", "#196127"]}
        
        # Improve tooltip
        result["tooltip"] = {
            "position": "top",
            "formatter": "Field: {b}<br/>Missing Values: {c}"
        }
    
    return result

# Helper function to fix heatmap configuration
def fix_heatmap_config(new_config: dict, old_config: dict):
    """Ensures heatmap configuration is valid"""
    if "series" not in new_config or not isinstance(new_config["series"], list) or len(new_config["series"]) == 0:
        # Copy series from old config or create default
        if "series" in old_config and isinstance(old_config["series"], list) and len(old_config["series"]) > 0:
            new_config["series"] = old_config["series"]
        else:
            new_config["series"] = [{
                "name": "Missing Value Statistics",
                "type": "heatmap",
                "data": [],
                "label": {"show": True}
            }]
    
    # Ensure first series has type 'heatmap'
    if "type" not in new_config["series"][0] or new_config["series"][0]["type"] != "heatmap":
        new_config["series"][0]["type"] = "heatmap"
    
    # Check and fix data format if needed
    if "data" in new_config["series"][0]:
        # Get data from old config if present
        old_data = []
        if ("series" in old_config and isinstance(old_config["series"], list) and 
            len(old_config["series"]) > 0 and "data" in old_config["series"][0]):
            old_data = old_config["series"][0]["data"]
        
        # Check if current data is valid
        current_data = new_config["series"][0]["data"]
        needs_fixing = False
        
        if not isinstance(current_data, list):
            needs_fixing = True
        elif len(current_data) > 0:
            # Check format of first few items
            for i in range(min(3, len(current_data))):
                item = current_data[i]
                if not isinstance(item, list) or len(item) != 3:
                    needs_fixing = True
                    break
        
        # Fix data if needed
        if needs_fixing and old_data:
            new_config["series"][0]["data"] = old_data
    
    # Ensure xAxis and yAxis are properly configured
    if "xAxis" in old_config:
        if "xAxis" not in new_config:
            new_config["xAxis"] = old_config["xAxis"]
        elif "data" not in new_config["xAxis"] and "data" in old_config["xAxis"]:
            new_config["xAxis"]["data"] = old_config["xAxis"]["data"]
    
    # Ensure visualMap exists
    if "visualMap" not in new_config and "visualMap" in old_config:
        new_config["visualMap"] = old_config["visualMap"]
    
    return new_config

def get_column_info():
    try:
        result = conn.execute("PRAGMA table_info(db01)").fetchall()
    except Exception as e:
        raise Exception(status_code=500, detail=f"Database query failed: {str(e)}")

    columns = []
    for row in result:
        column_name = row[1]
        column_type = row[2]

        try:
            sample_query = f"SELECT {column_name} FROM db01 WHERE {column_name} IS NOT NULL LIMIT 2"
            sample_values = conn.execute(sample_query).fetchall()
            sample_values = [str(v[0]) for v in sample_values if v[0] is not None]
        except Exception:
            sample_values = []

        sample_values = [v[:15] + "..." if len(v) > 15 else v for v in sample_values]

        columns.append({
            "name": column_name,
            "type": column_type,
            "samples": sample_values
        })

    return columns


import json
import openai


def analyze_column_with_llm(columns):
    import json

    prompt = """
You are a strict JSON generator. Given a list of columns from a database table, output their likely meanings.

Each column should be represented as a JSON object with:
- "column": the column name (unchanged)
- "meaning": a short English explanation (no more than 20 words)

Return ONLY valid JSON in the following format:
[
  {"column": "column_name_1", "meaning": "inferred meaning 1"},
  {"column": "column_name_2", "meaning": "inferred meaning 2"}
]

Do NOT include explanations, markdown, or any extra text.
Now analyze the following columns:
"""

    for col in columns:
        prompt += f"Column: {col['name']}, Type: {col['type']}, Examples: {col['samples']}\n"

    try:
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        llm_output = response.choices[0].message.content
        print(llm_output)
        try:
            llm_result = json.loads(llm_output)
            return {
                "analysis": llm_result,
                "error": None,
                "raw_output": llm_output
            }
        except json.JSONDecodeError:
            return {
                "analysis": [],
                "error": "JSON parsing failed",
                "raw_output": llm_output
            }
    except Exception as e:
        return {
            "analysis": [],
            "error": f"OpenAI API call failed: {str(e)}",
            "raw_output": None
        }


@app.get("/analyze_columns")
async def analyze_columns():
    try:
        columns = get_column_info()
    except Exception as e:
        return {"columns": [], "analysis": [], "error": str(e), "raw_output": None}

    llm_result = analyze_column_with_llm(columns)

    return {
        "columns": columns,
        "analysis": llm_result["analysis"],
        "error": llm_result["error"],
        "raw_output": llm_result["raw_output"]
    }


origins = [
    "http://localhost:9527",
    "http://127.0.0.1:9527",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return 'Welcome to Data Analysis System'


@app.get("/table_info")
def get_table_info():
    result = conn.execute(f"PRAGMA table_info(db01)")

    columns = []
    for row in result.fetchall():
        column_name = row[1]
        column_type = row[2]
        columns.append({
            "column_name": column_name,
            "column_type": column_type
        })

    return {"columns": columns}


@app.get('/feild_list')
async def feild_list():
    table_columns = [col[1] for col in conn.execute('PRAGMA table_info(db01)').fetchall()]
    return table_columns


@app.get('/feild_time')
async def feild_time():
    table_name = 'db01'
    query = f"""
    SELECT column_name
    FROM information_schema.columns
    WHERE table_name = '{table_name}'
      AND data_type IN ('DATE', 'TIME', 'TIMESTAMP');
    """
    result = conn.execute(query).fetchall()
    time_columns = [row[0] for row in result]
    return time_columns


@app.get('/feild_num')
async def feild_list():
    result = conn.execute("PRAGMA table_info('db01')").fetchall()

    numeric_types = [
        'INT', 'INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'UBIGINT', 'UINTEGER',
        'DECIMAL', 'NUMERIC', 'FLOAT', 'REAL', 'DOUBLE'
    ]

    numeric_columns = []
    for row in result:
        column_name = row[1]
        column_type = row[2].upper()
        for num_type in numeric_types:
            if num_type in column_type:
                numeric_columns.append(column_name)
                break
    return numeric_columns


@app.get("/employees")
async def get_employees():
    result = conn.execute('SELECT * FROM db01 limit 100').fetchall()
    columns = [desc[0] for desc in conn.execute('SELECT * FROM db01').description]
    res = [dict(zip(columns, row)) for row in result]
    return res


@app.get("/missing-value-analysis")
async def missing_value_analysis():
    columns = [col[1] for col in conn.execute('PRAGMA table_info(db01)').fetchall()]

    query_parts = []
    for col in columns:
        query_parts.append(f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END) AS {col}_null_count")
    query = f"SELECT {', '.join(query_parts)} FROM db01"

    result = conn.execute(query).fetchall()

    return {
        'columns': columns,
        'values': result[0]
    }


@app.get("/outlier-value-analysis")
async def outlier_value_analysis():
    columns = [col[1] for col in conn.execute('PRAGMA table_info(db01)').fetchall()]
    numeric_columns = [
        col[1]
        for col in conn.execute("PRAGMA table_info(db01)").fetchall()
        if any(num_type in col[2].upper() for num_type in [
            'INT', 'INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'UBIGINT', 'UINTEGER',
            'DECIMAL', 'NUMERIC', 'FLOAT', 'REAL', 'DOUBLE'
        ])
    ]

    res = []
    for column in numeric_columns:
        query = f'''
        WITH quartiles AS (
            SELECT 
                percentile_cont(0.25) WITHIN GROUP (ORDER BY {column}) AS q1,
                percentile_cont(0.75) WITHIN GROUP (ORDER BY {column}) AS q3
            FROM 
                db01
        ),
        bounds AS (
            SELECT 
                q1,
                q3,
                q3 - q1 AS iqr,
                q1 - 1.5 * (q3 - q1) AS lower_bound,
                q3 + 1.5 * (q3 - q1) AS upper_bound
            FROM 
                quartiles
        )
        SELECT 
            COUNT(*)
        FROM 
            db01, bounds
        WHERE 
            {column} < lower_bound OR {column} > upper_bound;
        '''
        result = conn.execute(query).fetchone()[0]
        print(f"Field {column} outlier count: {result}")
    return {
        'columns': numeric_columns,
        'values': [1, 2, 3, 4, 5]
    }


@app.get("/outlier-value-distribution/{field}")
async def outlier_value_distribution(field: str, fun: str):
    print(fun)
    query = f"SELECT {field} FROM db01 limit 1000"
    result = conn.execute(query).fetchall()
    name_values = [row[0] for row in result]

    if fun == 'iqr':
        ycz = get_ycz(name_values)
    elif fun == 'if':
        ycz = get_ycz2(name_values)
    elif fun == 'score':
        ycz = get_ycz3(name_values)
    elif fun == 'ml':
        ycz = get_ycz4(name_values)
    elif fun == 'lof':
        ycz = get_ycz5(name_values)
    else:
        return {
            'code': 500,
            'msg': 'Please select the correct outlier detection method'
        }

    sum_clauses = []
    for item in ycz:
        sql = f'select count(*) from db01 where {field} = {int(item)} limit 100000'
        res = conn.execute(sql).fetchall()
        sum_clauses.append([int(item), res[0][0]])

    return sum_clauses


from sklearn.neighbors import LocalOutlierFactor


def get_ycz5(arr):
    data = np.array(arr).reshape(-1, 1)

    clf = LocalOutlierFactor(n_neighbors=2)

    predictions = clf.fit_predict(data)

    outliers = data[predictions == -1]
    return outliers


import tensorflow as tf


def get_ycz4(arr):
    data = np.array(arr).reshape(-1, 1).astype(np.float32)

    input_layer = tf.keras.layers.Input(shape=(1,))
    encoded = tf.keras.layers.Dense(1, activation='relu')(input_layer)
    decoded = tf.keras.layers.Dense(1, activation='linear')(encoded)
    autoencoder = tf.keras.models.Model(input_layer, decoded)

    autoencoder.compile(optimizer='adam', loss='mse')

    autoencoder.fit(data, data, epochs=100, verbose=0)

    reconstructions = autoencoder.predict(data)
    mse = np.mean(np.power(data - reconstructions, 2), axis=1)
    threshold = np.mean(mse) + np.std(mse)
    outliers = data[mse > threshold]

    return outliers


def z_score_outliers(data, threshold=3):
    data = np.array(data)
    mean = np.mean(data)
    std = np.std(data)
    z_scores = np.abs((data - mean) / std)
    return data[z_scores > threshold]


def get_ycz3(arr):
    outliers = z_score_outliers(arr)
    print("Z-score detected outliers:", outliers)
    return outliers


def get_ycz2(arr):
    one_dimensional_data = np.array([arr])

    two_dimensional_data = one_dimensional_data.reshape(-1, 1)

    model = IsolationForest(contamination=0.1)

    model.fit(two_dimensional_data)

    predictions = model.predict(two_dimensional_data)

    outliers = two_dimensional_data[predictions == -1]
    return outliers


def get_ycz(arr):
    data = np.array(arr)

    Q1 = np.percentile(data, 25)
    Q3 = np.percentile(data, 75)

    IQR = Q3 - Q1

    lower_bound = Q1 - 1.5 * IQR
    upper_bound = Q3 + 1.5 * IQR

    outliers = [int(x) for x in data if x < lower_bound or x > upper_bound]
    unique_list = set(outliers)
    return unique_list


@app.get("/boxDiagram")
async def boxDiagram():
    result = conn.execute("PRAGMA table_info('db01')").fetchall()

    numeric_types = [
        'INT', 'INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'UBIGINT', 'UINTEGER',
        'DECIMAL', 'NUMERIC', 'FLOAT', 'REAL', 'DOUBLE'
    ]

    numeric_columns = []
    for row in result:
        column_name = row[1]
        column_type = row[2].upper()
        for num_type in numeric_types:
            if num_type in column_type:
                numeric_columns.append(column_name)
                break

    print("Numeric fields:", numeric_columns)

    query = f"SELECT {', '.join(numeric_columns)} FROM db01 LIMIT 1000"

    result = conn.execute(query).fetchall()

    two_dimensional_array = [[] for _ in range(len(numeric_columns))]

    for row in result:
        for i, value in enumerate(row):
            two_dimensional_array[i].append(value)

    return {
        "numeric_columns": numeric_columns,
        "two_dimensional_array": two_dimensional_array
    }


@app.get("/heatmap")
async def heatmap():
    columns = [col[1] for col in conn.execute('PRAGMA table_info(db01)').fetchall()]

    query_parts = []
    for col in columns:
        query_parts.append(f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END) AS {col}_null_count")
    query = f"SELECT {', '.join(query_parts)} FROM db01"

    result = conn.execute(query).fetchall()

    null_counts = dict(zip(columns, result[0]))
    return null_counts


@app.get("/duplicate-value-analysis/{field}")
async def duplicate_value_analysis(field: str):
    sql1 = f'''
        SELECT COUNT(*) AS duplicate_count
        FROM (
            SELECT {field}
            FROM db01
            GROUP BY {field}
            HAVING COUNT(*) > 1
        ) AS duplicates;    
    '''
    result1 = conn.execute(sql1).fetchone()[0]

    sql2 = f'''
        SELECT COUNT(*) AS non_duplicate_count
        FROM (
            SELECT {field}
            FROM db01
            GROUP BY {field}
            HAVING COUNT(*) = 1
        ) AS non_duplicates;
    '''
    result2 = conn.execute(sql2).fetchone()[0]
    return [
        {'value': result1, 'name': 'Duplicate values'},
        {'value': result2, 'name': 'Non-repeated values'},
    ]


@app.get("/dashboardCount")
async def dashboardCount():
    res = {}
    columns = [col[1] for col in conn.execute('PRAGMA table_info(db01)').fetchall()]
    variables = len(columns)
    res["variables"] = variables
    sql1 = "select count(*) from db01"
    observations = conn.execute(sql1).fetchone()[0]
    res["observations"] = observations * variables
    total_null_count = 0
    for column_name in columns:
        query = f'SELECT COUNT(*) FROM db01 WHERE "{column_name}" IS NULL'
        null_count = conn.execute(query).fetchone()[0]
        total_null_count += null_count
    res["cells"] = total_null_count

    process = psutil.Process(os.getpid())
    initial_memory = process.memory_info().rss

    memory_usage_kb = initial_memory / (1024)
    res["memory"] = memory_usage_kb

    result = conn.execute("PRAGMA table_info('db01')").fetchall()

    numeric_types = [
        'INT', 'INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'UBIGINT', 'UINTEGER',
        'DECIMAL', 'NUMERIC', 'FLOAT', 'REAL', 'DOUBLE'
    ]

    numeric_count = 0
    non_numeric_count = 0

    for row in result:
        column_type = row[2].upper()
        if any(num_type in column_type for num_type in numeric_types):
            numeric_count += 1
        else:
            non_numeric_count += 1
    res["numeric_count"] = numeric_count
    res["non_numeric_count"] = non_numeric_count
    return res


@app.post("/uploadfile/{table_name}")
async def upload_file(file: UploadFile = File(...), table_name: str = Path(..., description="Table name")):
    try:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as f:
            contents = await file.read()
            f.write(contents)

            table_exists = conn.execute(
                f"SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = '{table_name}')").fetchone()[
                0]

            if table_exists:
                conn.execute(f"DROP TABLE {table_name}")
                print(f"Table {table_name} has been dropped.")

            try:
                conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM read_csv_auto('{file_path}')")
                print("Data import successful!")

                result = conn.execute(f"SELECT * FROM {table_name} LIMIT 5").fetchall()
                for row in result:
                    print(row)

            except Exception as e:
                print(f"Data import failed: {e}")
                return {"message": "data import error"}

        return {"filename": file.filename, "message": "file upload success"}
    except Exception as e:
        print(e)
        return {"message": f"file upload error"}
    finally:
        await file.close()


@app.get('/list')
def data_list():
    sql = 'select * from db01 limit 100'
    result = conn.execute(sql).fetchall()
    return result


@app.get('/density_data')
def get_density_data(field1: str, field2: str):
    try:
        sql1 = f"SELECT {field1} FROM db01 group by {field1}"
        xAxis = conn.execute(sql1).fetchall()
        res = {}
        xArr = [item[0] for item in xAxis]
        res['xArr'] = xArr
        res['yArr'] = []
        num_bins = 20
        for item in xArr:
            item_formatted = f"'{item}'" if isinstance(item, str) else item
            query = f"""
                WITH min_max AS (
                    SELECT MIN({field2}) AS min_val, MAX({field2}) AS max_val
                    FROM db01 where {field1} = {item_formatted}
                ),
                binned_data AS (
                    SELECT 
                        {field2},
                        FLOOR(({field2} - min_val) / ((max_val - min_val) / {num_bins})) AS bin
                    FROM db01, min_max 
                    where db01.{field1} = {item_formatted}
                )
                SELECT 
                    MIN({field2}) AS bin_start,
                    MAX({field2}) AS bin_end,
                    COUNT(*) / CAST(SUM(COUNT(*)) OVER () AS FLOAT) AS density
                FROM binned_data
                GROUP BY bin
                ORDER BY bin_start;
            """

            result = conn.execute(query).fetchall()

            bin_starts = [row[0] for row in result]
            bin_ends = [row[1] for row in result]
            densities = [row[2] for row in result]
            res['yArr'].append(densities)
            res['bin_starts'] = bin_starts
            res['bin_ends'] = bin_ends
        return res
    except:
        return {
            'code': 0
        }


@app.get("/fairness_ai_analysis")
async def fairness_ai_analysis(field1: str, field2: str):
    import statistics
    import json

    try:
        density_data = get_density_data_simple(field1, field2)
        if density_data.get('code') == 0:
            return {"result": "Analysis not available. Please check the fields."}

        xArr = density_data["xArr"]
        yArr = density_data["yArr"]
        bin_ranges = list(zip(density_data["bin_starts"], density_data["bin_ends"]))

        boxplot_stats = {}
        for group in xArr:
            group_val = f"'{group}'" if isinstance(group, str) else group
            query = f"SELECT {field2} FROM db01 WHERE {field1} = {group_val} AND {field2} IS NOT NULL"
            values = [row[0] for row in conn.execute(query).fetchall()]
            if len(values) >= 5:
                values.sort()
                q1 = np.percentile(values, 25)
                q3 = np.percentile(values, 75)
                median = np.median(values)
                min_val = min(values)
                max_val = max(values)
                boxplot_stats[group] = [round(min_val, 2), round(q1, 2), round(median, 2), round(q3, 2),
                                        round(max_val, 2)]
            else:
                boxplot_stats[group] = "Insufficient data"

        prompt = f"""
You are a fairness analyst. Analyze the fairness of data based on both density distribution and boxplot statistics.

- Protected Attribute (group): {field1}
- Target Variable (value): {field2}

== Density Distribution ==
Groups: {json.dumps(xArr)}
Bins: {json.dumps(bin_ranges)}
Densities: {json.dumps(yArr)}

== Boxplot Summary ==
Group Statistics (min, Q1, median, Q3, max):
{json.dumps(boxplot_stats, indent=2)}

Write a concise professional fairness analysis in English (maximum 150 words).
Focus on whether distributions differ, whether any group is disadvantaged, and whether bias or unfairness is suggested.
"""

        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        ai_result = response.choices[0].message.content.strip()
        print(ai_result)

        return {"result": ai_result}

    except Exception as e:
        return {"result": f"AI analysis failed: {str(e)}"}


@app.get("/ai_drift_analysis")
async def ai_drift_analysis(field1: str, field2: str, time: str = "month"):
    import json

    try:
        stats = await data_drift(field1, field2, time)
        time_stats = stats["time_period_stats"]
        kl = stats["kl_divergences"]
        wasserstein = stats["wasserstein_distances"]

        prompt = f"""
You are a data scientist. Analyze distribution shifts across time using the following data.

== Time Period Stats ==
{json.dumps(time_stats, indent=2)}

== KL Divergences ==
{json.dumps(kl)}

== Wasserstein Distances ==
{json.dumps(wasserstein)}

Please:
- Limit the response to 120 words, use clear and direct language.
- Identify time periods with the most significant changes.
- Focus on notable variations in mean, variance, and shape (KL divergence, Wasserstein distance).
- Keep the explanation concise and avoid redundant phrasing.
"""

        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        ai_result = response.choices[0].message.content.strip()
        return {"result": ai_result}

    except Exception as e:
        return {"result": f"AI analysis failed: {str(e)}"}


@app.get("/correlation-data")
async def get_correlation_data():
    query = f"SELECT * FROM db01"
    df = conn.execute(query).fetchdf()

    numeric_df = df.select_dtypes(include=['number'])
    correlation_matrix = numeric_df.corr()

    correlation_matrix = correlation_matrix.round(2)

    columns = correlation_matrix.columns.tolist()
    data = []
    for i in range(len(correlation_matrix.index)):
        for j in range(len(correlation_matrix.columns)):
            data.append([i, j, correlation_matrix.iloc[i, j]])

    return {"columns": columns, "data": data}


@app.get("/distribution-data")
async def get_distribution_data(field1: str, field2: str, time: str):
    time_granularities = {
        'month': f'EXTRACT(MONTH FROM {field1})',
        'week': f'EXTRACT(WEEK FROM {field1})',
        'day': f'EXTRACT(DAY FROM {field1})'
    }
    extract_expr = time_granularities[time]

    sql1 = f"SELECT {field1} FROM db01 group by {field1}"
    xAxis = conn.execute(sql1).fetchall()
    res = {}
    xArr = [item[0] for item in xAxis]
    res['xArr'] = xArr
    res['yArr'] = []
    current_year = datetime.now().year
    query = f"""
                SELECT 
                    {extract_expr} AS time_unit,
                    MIN({field2}) AS min_amount,
                    QUANTILE_CONT({field2}, 0.25) AS q1_amount,
                    QUANTILE_CONT({field2}, 0.5) AS median_amount,
                    QUANTILE_CONT({field2}, 0.75) AS q3_amount,
                    MAX({field2}) AS max_amount
                FROM 
                    db01
                 WHERE 
                    CAST(strftime({field1}, '%Y') AS INTEGER) = {current_year}
                GROUP BY 
                    {extract_expr}
                ORDER BY 
                    {extract_expr}; 
            """

    result = conn.execute(query).fetchall()

    columns = ['month', 'min_amount', 'q1_amount', 'median_amount', 'q3_amount', 'max_amount']
    data = [dict(zip(columns, row)) for row in result]

    echarts_data = []
    for item in data:
        echarts_data.append(
            [item['min_amount'], item['q1_amount'], item['median_amount'], item['q3_amount'], item['max_amount']])
    months = [item['month'] for item in data]

    output = {
        time: months,
        'echarts_data': echarts_data
    }
    return output


def analyze_data(table_name, field1, field2):
    query = f"""
            SELECT 
                MIN({field2}) AS min_amount,
                QUANTILE_CONT({field2}, 0.25) AS q1_amount,
                QUANTILE_CONT({field2}, 0.5) AS median_amount,
                QUANTILE_CONT({field2}, 0.75) AS q3_amount,
                MAX({field2}) AS max_amount
            FROM 
                {table_name}
            """

    result = conn.execute(query).fetchone()

    columns = ['min_amount', 'q1_amount', 'median_amount', 'q3_amount', 'max_amount']
    data = dict(zip(columns, result))
    echarts_data = [data['min_amount'], data['q1_amount'], data['median_amount'], data['q3_amount'], data['max_amount']]

    output = {
        'echarts_data': echarts_data
    }
    return output


@app.get("/distribution-data2")
async def get_distribution_data(field1: str, field2: str, time: str):
    data01 = analyze_data('db01', field1, field2)
    data02 = analyze_data('db02', field1, field2)
    return {
        "data01": data01["echarts_data"],
        "data02": data02["echarts_data"]
    }




import pandas as pd


@app.get("/density-data")
async def get_density_data(field1: str, field2: str, time: str = None):
    if time == 'month':
        time_format = '%Y-%m'
    elif time == 'week':
        time_format = '%Y-%W'
    elif time == 'day':
        time_format = '%Y-%m-%d'
    else:
        time_format = '%Y-%m'
    current_year = datetime.now().year
    query = f"""
         SELECT 
             strftime('{time_format}', {field1}) AS time_period,
             {field2} AS revenue
         FROM 
             db01
         WHERE 
             CAST(strftime('%Y', {field1}) AS INTEGER) = {current_year}
         """
    result = conn.execute(query).fetchdf()

    n = len(result)
    num_bins = int(np.ceil(1 + np.log2(n)))

    min_val = result['revenue'].min()
    max_val = result['revenue'].max()
    magnitude = 10 ** int(np.log10(max_val))

    min_val_rounded = int(np.floor(min_val / magnitude) * magnitude)
    max_val_rounded = int(np.ceil(max_val / magnitude) * magnitude)

    bins = np.linspace(min_val_rounded, max_val_rounded, num_bins + 1).astype(int)

    bins = np.unique(bins)
    num_bins = len(bins) - 1
    labels = [f'{bins[i]}' for i in range(num_bins)]

    monthly_distribution = {}
    for month, group in result.groupby('time_period'):
        revenue_data = group['revenue'].values
        group['bin'] = pd.cut(revenue_data, bins=bins, labels=labels)

        bin_counts = {}
        for bin_label in labels:
            bin_data = group[group['bin'] == bin_label]['revenue']
            bin_counts[bin_label] = len(bin_data)

        max_count = max(bin_counts.values()) if bin_counts else 1
        normalized_bin_counts = {bin_label: count / max_count for bin_label, count in bin_counts.items()}

        monthly_distribution[month] = normalized_bin_counts
    return monthly_distribution


def density_data_simple(table_name: str, field1: str, field2: str, bins=None):
    train_data = conn.execute(f"SELECT {field2} FROM db01").fetchall()
    full_data = conn.execute(f"SELECT {field2} FROM db02").fetchall()

    train_values = np.array([row[0] for row in train_data])
    full_values = np.array([row[0] for row in full_data])

    x = np.linspace(min(min(train_values), min(full_values)), max(max(train_values), max(full_values)), 100)
    train_kde = gaussian_kde(train_values)
    full_kde = gaussian_kde(full_values)
    train_density = train_kde(x)
    full_density = full_kde(x)

    train_data_echarts = [{"name": 'TMDB_train', "type": 'line', "data": list(zip(x, train_density))}]
    full_data_echarts = [{"name": 'TMDB', "type": 'line', "data": list(zip(x, full_density))}]

    data = {
        "x": list(x),
        "train_density": train_density.tolist(),
        "full_density": full_density.tolist(),
        "series": train_data_echarts + full_data_echarts
    }

    return JSONResponse(content=data)


@app.get("/density-data2")
async def get_density_data(field1: str, field2: str, time: str = None):
    # 先分别获取两个数据源的数据，用于确定统一的区间
    return density_data_simple('db01', field1, field2, bins=None)



def get_density_data_simple(field1: str, field2: str):
    try:
        sql1 = f"SELECT {field1} FROM db01 GROUP BY {field1}"
        xAxis = conn.execute(sql1).fetchall()
        xArr = [item[0] for item in xAxis]
        yArr = []
        bin_starts = []
        bin_ends = []

        num_bins = 20

        for val in xArr:
            val_str = f"'{val}'" if isinstance(val, str) else val
            query = f"""
                WITH min_max AS (
                    SELECT MIN({field2}) AS min_val, MAX({field2}) AS max_val
                    FROM db01 WHERE {field1} = {val_str}
                ),
                binned_data AS (
                    SELECT 
                        {field2},
                        FLOOR(({field2} - min_val) / ((max_val - min_val) / {num_bins})) AS bin
                    FROM db01, min_max 
                    WHERE db01.{field1} = {val_str}
                )
                SELECT 
                    MIN({field2}) AS bin_start,
                    MAX({field2}) AS bin_end,
                    COUNT(*) * 1.0 / SUM(COUNT(*)) OVER () AS density
                FROM binned_data
                GROUP BY bin
                ORDER BY bin_start
            """
            result = conn.execute(query).fetchall()
            yArr.append([row[2] for row in result])
            if not bin_starts:
                bin_starts = [row[0] for row in result]
                bin_ends = [row[1] for row in result]

        return {
            'xArr': xArr,
            'yArr': yArr,
            'bin_starts': bin_starts,
            'bin_ends': bin_ends
        }
    except Exception as e:
        return {'code': 0, 'error': str(e)}


@app.get("/density_distribution")
async def density_distribution(field1: str, field2: str, time: str):
    if time == 'month':
        time_format = '%Y-%m'
    elif time == 'week':
        time_format = '%Y-%W'
    elif time == 'day':
        time_format = '%Y-%m-%d'
    else:
        time_format = '%Y-%m'
    current_year = datetime.now().year
    query = f"""
                SELECT 
                    strftime({field1}, '{time_format}') AS time_period,
                    {field2} AS revenue
                FROM 
                    db01
                WHERE 
                CAST(strftime({field1}, '%Y') AS INTEGER) = {current_year}
                """
    result = conn.execute(query).fetchdf()

    n = len(result)
    num_bins = int(np.ceil(1 + np.log2(n)))

    min_val = result['revenue'].min()
    max_val = result['revenue'].max()
    magnitude = 10 ** int(np.log10(max_val))

    min_val_rounded = int(np.floor(min_val / magnitude) * magnitude)
    max_val_rounded = int(np.ceil(max_val / magnitude) * magnitude)

    bins = np.linspace(min_val_rounded, max_val_rounded, num_bins + 1).astype(int)

    bins = np.unique(bins)
    num_bins = len(bins) - 1
    labels = [f'{bins[i]}' for i in range(num_bins)]

    monthly_cumulative = {}
    for month, group in result.groupby('time_period'):
        revenue_data = group['revenue'].values
        group['bin'] = pd.cut(revenue_data, bins=bins, labels=labels)

        sorted_bins = sorted(labels, key=lambda x: int(x.split('-')[0]))
        bin_counts = {bin_label: len(group[group['bin'] == bin_label]['revenue']) for bin_label in sorted_bins}

        cumulative = []
        total = 0
        for bin_label in sorted_bins:
            total += bin_counts[bin_label]
            cumulative.append(total)

        total_cumulative = sum(cumulative)

        normalized_cumulative = [c / total_cumulative for c in cumulative]

        monthly_cumulative[month] = {
            'bins': sorted_bins,
            'cumulative': normalized_cumulative
        }
    return monthly_cumulative


def density_distribution_simple(table_name: str, field1: str, field2: str):
    current_year = datetime.now().year

    query = f"""
        SELECT 
            {field2} AS revenue
        FROM 
            {table_name}
        WHERE 
            CAST(strftime('%Y', {field1}) AS INTEGER) = {current_year}
    """

    result = pd.read_sql(query, conn)

    n = len(result)
    num_bins = int(np.ceil(1 + np.log2(n)))

    min_val = result['revenue'].min()
    max_val = result['revenue'].max()
    magnitude = 10 ** int(np.log10(max_val))

    min_val_rounded = int(np.floor(min_val / magnitude) * magnitude)
    max_val_rounded = int(np.ceil(max_val / magnitude) * magnitude)

    bins = np.linspace(min_val_rounded, max_val_rounded, num_bins + 1).astype(int)

    bins = np.unique(bins)
    num_bins = len(bins) - 1
    labels = [f'{bins[i]}' for i in range(num_bins)]

    revenue_data = result['revenue'].values
    result['bin'] = pd.cut(revenue_data, bins=bins, labels=labels)

    sorted_bins = sorted(labels, key=lambda x: int(x.split('-')[0]))
    bin_counts = {bin_label: len(result[result['bin'] == bin_label]['revenue']) for bin_label in sorted_bins}

    cumulative = []
    total = 0
    for bin_label in sorted_bins:
        total += bin_counts[bin_label]
        cumulative.append(total)

    if cumulative:
        max_cumulative = max(cumulative)
        normalized_cumulative = [val / max_cumulative for val in cumulative]
    else:
        normalized_cumulative = []

    return {
        'bins': sorted_bins,
        'cumulative': normalized_cumulative
    }


@app.get("/density_distribution2")
async def density_distribution2(field1: str, field2: str, time: str):
    data01 = density_distribution_simple('db01', field1, field2)
    data02 = density_distribution_simple('db02', field1, field2)
    return {
        "data01": data01,
        "data02": data02
    }


from scipy.stats import entropy, wasserstein_distance, gaussian_kde


def data_drift_simple(table_name: str, field1: str, field2: str, time: str):
    if time == 'month':
        time_format = '%Y-%m'
    elif time == 'week':
        time_format = '%Y-%W'
    elif time == 'day':
        time_format = '%Y-%m-%d'
    else:
        time_format = '%Y-%m'
    current_year = datetime.now().year
    query = f"""
            SELECT 
                strftime({field1}, '{time_format}') AS time_period,
                {field2} AS revenue
            FROM 
                {table_name}
            WHERE
                CAST(strftime({field1}, '%Y') AS INTEGER) = {current_year}
            """
    result = conn.execute(query).fetchdf()

    time_period_stats = {}
    all_distributions = []

    min_val = result['revenue'].min()
    max_val = result['revenue'].max()
    magnitude = 10 ** int(np.log10(max_val))
    min_val_rounded = int(np.floor(min_val / magnitude) * magnitude)
    max_val_rounded = int(np.ceil(max_val / magnitude) * magnitude)
    num_bins = 10
    bins = np.linspace(min_val_rounded, max_val_rounded, num_bins + 1).astype(int)
    bin_labels = [f'{bins[i]}-{bins[i + 1]}' for i in range(num_bins)]

    for time_period, group in result.groupby('time_period'):
        revenue_data = group['revenue'].values
        if len(revenue_data) == 0:
            mean = np.nan
            variance = np.nan
        else:
            mean = np.mean(revenue_data)
            variance = np.var(revenue_data)

        mean = mean if np.isfinite(mean) else None
        variance = variance if np.isfinite(variance) else None

        if len(revenue_data) > 0:
            unique_bins = np.unique(bins)
            bin_labels = [f'{unique_bins[i]}-{unique_bins[i + 1]}' for i in range(len(unique_bins) - 1)]
            group['bin'] = pd.cut(revenue_data, bins=unique_bins, labels=bin_labels)
            bin_counts = {bin_label: len(group[group['bin'] == bin_label]['revenue']) for bin_label in bin_labels}
            distribution = np.array([bin_counts[bin_label] for bin_label in bin_labels], dtype=float)
            if distribution.sum() == 0:
                distribution = np.zeros(num_bins)
            else:
                distribution /= distribution.sum()
        else:
            distribution = np.zeros(num_bins)

        all_distributions.append(distribution)

        time_period_stats[time_period] = {
            'mean': mean,
            'variance': variance,
            'bins': bin_labels,
            'distribution': distribution.tolist()
        }

    num_periods = len(all_distributions)
    kl_divergences = []
    wasserstein_distances = []
    keys = [key for key in time_period_stats]
    alpha = 0.001
    for i in range(num_periods):
        for j in range(i + 1, num_periods):
            p = all_distributions[i]
            q = all_distributions[j]
            p_smoothed = (p + alpha) / (1 + alpha * len(p))
            q_smoothed = (q + alpha) / (1 + alpha * len(q))
            kl = entropy(p_smoothed, q_smoothed)
            wasserstein = wasserstein_distance(p, q)
            kl = kl if np.isfinite(kl) else None
            wasserstein = wasserstein if np.isfinite(wasserstein) else None
            key = f'{keys[i]}-{keys[j]}'
            kl_divergences.append(kl)
            wasserstein_distances.append(wasserstein)

    final_result = {
        'time_period_stats': time_period_stats,
        'kl_divergences': kl_divergences,
        'wasserstein_distances': wasserstein_distances
    }
    return final_result


@app.get("/data_drift")
async def data_drift(field1: str, field2: str, time: str):
    return data_drift_simple('db01', field1, field2, time)


@app.get("/data_drift2")
async def data_drift2(field1: str, field2: str, time: str):
    return data_drift_simple('db02', field1, field2, time)


class QueryData(BaseModel):
    data: list


def generate_where_clause(data):
    conditions = []
    for item in data:
        field_name = item["feildNme"]
        judgment = item["judgment"]
        logic = item["logic"]

        if judgment == "<":
            condition = f"{field_name} < {logic}"
        elif judgment == ">":
            condition = f"{field_name} > {logic}"
        elif judgment == "=":
            condition = f"{field_name} = {logic}"
        elif judgment == "!=":
            condition = f"{field_name} != {logic}"
        elif judgment == "between":
            start, end = logic.split(',')
            if item["feildType"] == "日期":
                condition = f"{field_name} BETWEEN '{start}' AND '{end}'"
            else:
                condition = f"{field_name} BETWEEN {start} AND {end}"
        elif judgment == "contains":
            condition = f"{field_name} LIKE '%{logic}%'"
        elif judgment == "not contains":
            condition = f"{field_name} NOT LIKE '%{logic}%'"
        elif judgment == "regex match":
            condition = f"{field_name} ~ '{logic}'"
        elif judgment == "length >":
            condition = f"LENGTH({field_name}) > {logic}"
        elif judgment == "befo":
            condition = f"{field_name} < '{logic}'"
        elif judgment == "after":
            condition = f"{field_name} > '{logic}'"

        conditions.append(condition)

    where_clause = " AND ".join(conditions)
    return where_clause


@app.post("/query_where")
async def run_query(query_data: QueryData):
    data = query_data.data
    where_clause = generate_where_clause(data)

    data_query = f"SELECT * FROM db01 WHERE {where_clause}"
    count_query = f"SELECT COUNT(*) FROM db01 WHERE {where_clause}"

    data_result = conn.execute(data_query).fetchall()
    column_names = [desc[0] for desc in conn.description]
    data_result_dict = [dict(zip(column_names, row)) for row in data_result]

    count_result = conn.execute(count_query).fetchone()
    total_count = count_result[0]

    return {
        "total_count": total_count,
        "result": data_result_dict
    }

class ChartData(BaseModel):
    chart_type: str
    chart_data: dict
    optimization_round: int = 0

@app.post("/visual_feedback")
async def visual_feedback(data: ChartData):
    chart_type = data.chart_type
    chart_data = data.chart_data
    
    feedback = {
        "issues": [],
        "suggestions": [],
        "improved_config": {},
        "score": 100,
        "grade": "Excellent",
        "optimization_round": data.optimization_round
    }
    
    # Bar Chart Evaluation
    if chart_type == "bar":
        if "xAxis" in chart_data and "data" in chart_data["xAxis"] and len(chart_data["xAxis"]["data"]) > 10:
            feedback["issues"].append("Too many x-axis labels may cause visual clutter")
            feedback["suggestions"].append("Consider using horizontal bar chart or select fewer categories")
            feedback["improved_config"]["rotate_labels"] = 45
        
        if "series" in chart_data and len(chart_data["series"]) > 0 and not any("itemStyle" in series for series in chart_data["series"]):
            feedback["issues"].append("Default colors lack contrast")
            feedback["suggestions"].append("Use contrasting colors to improve readability")
            feedback["improved_config"]["colors"] = ["#5470c6", "#91cc75", "#fac858", "#ee6666"]
            
        if "title" in chart_data and "left" in chart_data["title"] and chart_data["title"]["left"] != "center":
            feedback["issues"].append("Title position is not centered")
            feedback["suggestions"].append("Center title for better visual symmetry")
        
        if data.optimization_round >= 1:
            if "series" in chart_data and len(chart_data["series"]) > 0 and not any("label" in series and series["label"].get("show", False) for series in chart_data["series"]):
                feedback["issues"].append("Missing data labels makes precise value reading difficult")
                feedback["suggestions"].append("Add data labels to display exact values")
            
            if "legend" not in chart_data:
                feedback["issues"].append("Missing legend makes distinguishing multiple data series difficult")
                feedback["suggestions"].append("Add legend to improve identifiability")
    
    # Line Chart Evaluation            
    elif chart_type == "line":
        if "series" in chart_data and len(chart_data["series"]) > 5:
            feedback["issues"].append("Too many lines may cause visual clutter")
            feedback["suggestions"].append("Consider grouping or selecting key data series")
            feedback["improved_config"]["series_limit"] = 5
        
        if "series" in chart_data and len(chart_data["series"]) > 0 and all("smooth" not in series for series in chart_data["series"]):
            feedback["issues"].append("Angular lines reduce visual appeal")
            feedback["suggestions"].append("Use smooth curves to enhance visual aesthetics")
            feedback["improved_config"]["smooth"] = True
            
        if "grid" not in chart_data:
            feedback["issues"].append("Missing grid lines make value comparison difficult")
            feedback["suggestions"].append("Add grid lines to enhance readability")
            
        if data.optimization_round >= 1:
            if "markPoint" not in chart_data and "markLine" not in chart_data:
                feedback["issues"].append("Missing value markers for important data points")
                feedback["suggestions"].append("Add mark points or lines to highlight key values")
            
            if "tooltip" not in chart_data or "trigger" not in chart_data.get("tooltip", {}):
                feedback["issues"].append("Basic tooltip configuration limits interactive data exploration")
                feedback["suggestions"].append("Enhance tooltip with custom formatting and cross-series comparison")
    
    # Pie Chart Evaluation
    elif chart_type == "pie":
        if "series" in chart_data and "data" in chart_data["series"][0] and len(chart_data["series"][0]["data"]) > 8:
            feedback["issues"].append("Too many pie segments reduces clarity")
            feedback["suggestions"].append("Consider using bar chart or combine smaller categories into 'Other'")
            feedback["improved_config"]["chart_type"] = "bar"
            
        if "series" in chart_data and "label" not in chart_data["series"][0]:
            feedback["issues"].append("Missing percentage labels reduces utility")
            feedback["suggestions"].append("Add percentage labels to improve readability")
        
        if "series" in chart_data and "radius" not in chart_data["series"][0]:
            feedback["issues"].append("Default pie size may not be optimal")
            feedback["suggestions"].append("Adjust radius for better proportions")
            
        if data.optimization_round >= 1:
            if "series" in chart_data and "roseType" not in chart_data["series"][0]:
                feedback["issues"].append("Basic pie chart makes size comparison difficult")
                feedback["suggestions"].append("Consider using rose chart type for better visualization")
            
            if "series" in chart_data and not any("emphasis" in series for series in chart_data["series"]):
                feedback["issues"].append("Lack of hover effects reduces interactivity")
                feedback["suggestions"].append("Add emphasis effects for better user interaction")
    
    # Scatter Chart Evaluation
    elif chart_type == "scatter":
        if "visualMap" not in chart_data:
            feedback["issues"].append("Missing color mapping reduces information density")
            feedback["suggestions"].append("Add visual mapping to represent additional data dimension")
        
        if "series" in chart_data and len(chart_data["series"]) > 0 and all("symbolSize" not in series for series in chart_data["series"]):
            feedback["issues"].append("Uniform point size limits information dimensions")
            feedback["suggestions"].append("Vary symbol size to represent additional data dimension")
            
        if "grid" not in chart_data:
            feedback["issues"].append("Missing grid lines make value estimation difficult")
            feedback["suggestions"].append("Add grid lines for better reference")
            
        if data.optimization_round >= 1:
            if "series" in chart_data and all("markLine" not in series for series in chart_data["series"]):
                feedback["issues"].append("Missing trend lines or reference markers")
                feedback["suggestions"].append("Add mark lines for trend analysis or reference values")
            
            if "tooltip" not in chart_data or "formatter" not in chart_data.get("tooltip", {}):
                feedback["issues"].append("Basic tooltip limits data point information")
                feedback["suggestions"].append("Customize tooltip to show all relevant data point attributes")
    
    # Heatmap Evaluation
    elif chart_type == "heatmap":
        if "visualMap" not in chart_data:
            feedback["issues"].append("Missing visual mapping component")
            feedback["suggestions"].append("Add visualMap component to better express data intensity")
        
        if "series" in chart_data and "label" not in chart_data["series"][0]:
            feedback["issues"].append("Missing cell value labels")
            feedback["suggestions"].append("Add label configuration to display specific values")
            
        if data.optimization_round >= 1:
            if "tooltip" not in chart_data or "formatter" not in chart_data.get("tooltip", {}):
                feedback["issues"].append("Tooltip format not optimized for heatmap")
                feedback["suggestions"].append("Customize tooltip format for clearer data display")
    
    # Radar Chart Evaluation
    elif chart_type == "radar":
        if "radar" not in chart_data:
            feedback["issues"].append("Missing radar indicator configuration")
            feedback["suggestions"].append("Configure radar indicators with appropriate max values")
        
        if "series" in chart_data and all("areaStyle" not in series for series in chart_data["series"]):
            feedback["issues"].append("Line-only radar chart reduces visibility")
            feedback["suggestions"].append("Add area style to enhance visibility")
            
        if data.optimization_round >= 1:
            if "legend" not in chart_data and len(chart_data.get("series", [])) > 1:
                feedback["issues"].append("Missing legend with multiple data series")
                feedback["suggestions"].append("Add legend to distinguish data series")
                
            if "series" in chart_data and all("emphasis" not in series for series in chart_data["series"]):
                feedback["issues"].append("Lack of emphasis effects reduces interactivity")
                feedback["suggestions"].append("Add emphasis for better interaction")
    
    # Gauge Chart Evaluation
    elif chart_type == "gauge":
        if "series" in chart_data and "detail" not in chart_data["series"][0]:
            feedback["issues"].append("Missing value display in gauge")
            feedback["suggestions"].append("Add detail configuration to show precise value")
        
        if "series" in chart_data and "axisLine" not in chart_data["series"][0]:
            feedback["issues"].append("Default axis line lacks color ranges")
            feedback["suggestions"].append("Configure axis line with color ranges for better context")
            
        if data.optimization_round >= 1:
            if "series" in chart_data and "title" not in chart_data["series"][0]:
                feedback["issues"].append("Missing gauge title")
                feedback["suggestions"].append("Add title to indicate what's being measured")
                
            if "series" in chart_data and "pointer" not in chart_data["series"][0]:
                feedback["issues"].append("Default pointer style lacks customization")
                feedback["suggestions"].append("Customize pointer style for better visual effect")
    
    # Calculate score based on issues
    if len(feedback["issues"]) > 0:
        points_per_issue = 20 if feedback["optimization_round"] == 0 else 10
        deduction = min(len(feedback["issues"]) * points_per_issue, 80)
        feedback["score"] -= deduction
        
    # Set grade based on score
    if feedback["score"] >= 90:
        feedback["grade"] = "Excellent"
    elif feedback["score"] >= 75:
        feedback["grade"] = "Good"
    elif feedback["score"] >= 60:
        feedback["grade"] = "Average"
    else:
        feedback["grade"] = "Needs Improvement"
    
    # If no issues found, add positive feedback
    if not feedback["issues"]:
        feedback["issues"].append("Chart design is appropriate, no obvious issues found")
        feedback["suggestions"].append("Consider adding more interactive features like hover tooltips or click events")
        
    return feedback

@app.post("/optimize_chart")
async def optimize_chart(chart_config: dict):
    chart_type = chart_config.get("chart_type", "")
    optimization_round = chart_config.get("optimization_round", 0)
    improved_config = chart_config.copy()
    
    # First round optimization: Basic improvements
    if optimization_round == 0:
        # Bar Chart optimization
        if chart_type == "bar":
            improved_config["grid"] = {"left": "3%", "right": "4%", "bottom": "10%"}
            
            if "xAxis" in improved_config and "data" in improved_config["xAxis"] and len(improved_config["xAxis"]["data"]) > 6:
                if "xAxis" not in improved_config:
                    improved_config["xAxis"] = {}
                improved_config["xAxis"]["axisLabel"] = {"rotate": 45}
                
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["label"] = {"show": True, "position": "top"}
        
        # Line Chart optimization
        elif chart_type == "line":
            improved_config["grid"] = {"left": "3%", "right": "4%", "bottom": "10%"}
            
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["smooth"] = True
                    improved_config["series"][i]["symbolSize"] = 8
            
            improved_config["tooltip"] = {
                "trigger": "axis",
                "axisPointer": {
                    "type": "cross"
                }
            }
        
        # Pie Chart optimization
        elif chart_type == "pie":
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["radius"] = ["50%", "70%"]
                    improved_config["series"][i]["label"] = {
                        "show": True,
                        "formatter": "{b}: {c} ({d}%)"
                    }
            improved_config["tooltip"] = {
                "trigger": "item",
                "formatter": "{a} <br/>{b}: {c} ({d}%)"
            }
        
        
        # Heatmap optimization
        elif chart_type == "heatmap":
            improved_config["grid"] = {"top": "60", "right": "10%", "bottom": "60"}
            
            if "visualMap" not in improved_config:
                improved_config["visualMap"] = {
                    "min": 0,
                    "max": 100,
                    "calculable": True,
                    "orient": "horizontal",
                    "left": "center",
                    "bottom": "5%"
                }
                
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["label"] = {"show": True}
                    improved_config["series"][i]["emphasis"] = {
                        "itemStyle": {
                            "shadowBlur": 10,
                            "shadowColor": "rgba(0, 0, 0, 0.5)"
                        }
                    }
        
        # Radar Chart optimization
        elif chart_type == "radar":
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["areaStyle"] = {"opacity": 0.5}
                    improved_config["series"][i]["emphasis"] = {
                        "areaStyle": {
                            "opacity": 0.8
                        }
                    }
            improved_config["tooltip"] = {
                "trigger": "item"
            }
        
        # Gauge Chart optimization
        elif chart_type == "gauge":
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["detail"] = {"formatter": "{value}%"}
                    improved_config["series"][i]["axisLine"] = {
                        "lineStyle": {
                            "width": 30,
                            "color": [
                                [0.3, "#67e0e3"],
                                [0.7, "#37a2da"],
                                [1, "#fd666d"]
                            ]
                        }
                    }
    
    # Second round optimization: Advanced improvements
    elif optimization_round == 1:
        # Bar Chart advanced optimization
        if chart_type == "bar":
            improved_config["animationDuration"] = 1500
            improved_config["animationEasing"] = "elasticOut"
            
            improved_config["color"] = ["#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de", "#3ba272"]
            
            improved_config["tooltip"] = {
                "trigger": "axis",
                "axisPointer": {
                    "type": "shadow"
                },
                "formatter": "{b}: {c}"
            }
            
            if "legend" not in improved_config:
                improved_config["legend"] = {
                    "show": True,
                    "top": "top"
                }
                
            if "title" in improved_config:
                improved_config["title"]["textStyle"] = {
                    "fontWeight": "bold",
                    "fontSize": 16
                }
        
        # Line Chart advanced optimization
        elif chart_type == "line":
            improved_config["color"] = ["#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de"]
            
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["areaStyle"] = {"opacity": 0.1}
                    improved_config["series"][i]["markPoint"] = {
                        "data": [
                            {"type": "max", "name": "Max"},
                            {"type": "min", "name": "Min"}
                        ]
                    }
            
            improved_config["tooltip"] = {
                "trigger": "axis",
                "axisPointer": {
                    "type": "cross",
                    "label": {
                        "backgroundColor": "#6a7985"
                    }
                }
            }
        
        # Pie Chart advanced optimization
        elif chart_type == "pie":
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["roseType"] = "radius"
                    improved_config["series"][i]["itemStyle"] = {
                        "borderRadius": 8,
                        "borderColor": "#fff",
                        "borderWidth": 2
                    }
                    improved_config["series"][i]["emphasis"] = {
                        "itemStyle": {
                            "shadowBlur": 10,
                            "shadowOffsetX": 0,
                            "shadowColor": "rgba(0, 0, 0, 0.5)"
                        }
                    }
        
        # Scatter Chart advanced optimization
        elif chart_type == "scatter":
            improved_config["visualMap"] = {
                "show": False,
                "dimension": 2,
                "min": 0,
                "max": 100,
                "inRange": {
                    "symbolSize": [10, 30]
                }
            }
            
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["markLine"] = {
                        "lineStyle": {
                            "type": "dashed"
                        },
                        "data": [
                            {"type": "average", "name": "Average"}
                        ]
                    }
        
        # Heatmap advanced optimization
        elif chart_type == "heatmap":
            if "visualMap" in improved_config:
                improved_config["visualMap"]["inRange"] = {
                    "color": ["#313695", "#4575b4", "#74add1", "#abd9e9", "#e0f3f8", "#ffffbf", "#fee090", "#fdae61", "#f46d43", "#d73027", "#a50026"]
                }
            
            improved_config["tooltip"] = {
                "position": "top"
            }
            
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["itemStyle"] = {
                        "borderWidth": 1,
                        "borderColor": "rgba(255, 255, 255, 0.5)"
                    }
        
        # Radar Chart advanced optimization
        elif chart_type == "radar":
            improved_config["color"] = ["#5470c6", "#91cc75", "#fac858", "#ee6666"]
            
            if "radar" in improved_config:
                improved_config["radar"]["splitArea"] = {
                    "areaStyle": {
                        "color": ["rgba(250,250,250,0.3)", "rgba(200,200,200,0.3)"]
                    }
                }
                improved_config["radar"]["axisLine"] = {
                    "lineStyle": {
                        "color": "rgba(211, 253, 250, 0.8)"
                    }
                }
            
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["emphasis"] = {
                        "lineStyle": {
                            "width": 4
                        }
                    }
        
        # Gauge Chart advanced optimization
        elif chart_type == "gauge":
            if "series" in improved_config:
                for i in range(len(improved_config["series"])):
                    improved_config["series"][i]["progress"] = {"show": True}
                    improved_config["series"][i]["pointer"] = {
                        "itemStyle": {
                            "color": "auto"
                        }
                    }
                    improved_config["series"][i]["anchor"] = {
                        "show": True,
                        "showAbove": true,
                        "size": 18,
                        "itemStyle": {
                            "borderWidth": 10
                        }
                    }
                    improved_config["series"][i]["title"] = {
                        "fontWeight": "bold",
                        "fontSize": 14
                    }
    
    # Add optimization round marker
    improved_config["optimization_round"] = optimization_round + 1
    
    return improved_config

if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app, host='0.0.0.0', port=8000)