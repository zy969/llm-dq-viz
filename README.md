# Multi-Agent LLM for Data Quality Analysis & Visualization

A web-based system for analyzing and visualizing the quality of CSV datasets.  
It combines classic data profiling with an LLM-driven multi-agent workflow that provides automated insights and visualization recommendations.

## Features

1. **Data Upload & Processing**
   - Upload CSV files directly
   - Automatic summary statistics and metadata extraction
   - Preprocessing utilities: missing value profiling, type inference, categorical encoding

2. **Visualization**
   - Distribution plots, correlation heatmaps, missing value maps, outlier detection
   - Interactive charts (zoom, pan, export)

3. **Multi-Agent LLM Workflow**
   - Insight Agent: detects missing values, outliers, inconsistencies
   - Recommendation Agent: suggests cleaning or analysis steps
   - Analysis & Visualization Agent: generates narrative reports + Plotly charts
   - Evaluation Agent: validates and refines outputs

## Architecture

- **Frontend:** HTML/CSS/JavaScript, Bootstrap, Plotly.js  
- **Backend:** Python Flask  
- **Data Handling:** pandas, scikit-learn, DuckDB  
- **LLM:** Gemini Pro API  

## Quick Start

### Install dependencies
```
pip install -r requirements.txt
```

### Configure environment
```
export GEMINI_API_KEY=your_api_key_here
```

### Run the app
```
python app.py
```

Open `http://localhost:8080` in your browser.

## Experiments

Evaluation and experiment scripts are placed in the `experiments/` folder.
