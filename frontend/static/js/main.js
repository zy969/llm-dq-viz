// Data storage
let globalData = {
    dataLoaded: false,
    dataProcessed: false,
    vizGenerated: false,
    llmAnalyzed: false
};

// Execute after page load is complete
document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('file-input');
    const uploadForm = document.getElementById('upload-form');
    const uploadStatus = document.getElementById('upload-status');
    const fileSelectBtn = document.getElementById('file-select-btn');
    const fileNameDisplay = document.getElementById('file-name-display');
    const uploadBtn = document.getElementById('upload-btn');
    
    const dataSummaryDiv = document.getElementById('data-summary');
    const dataTableDiv = document.getElementById('data-table');
    const dashboardCountsDiv = document.getElementById('dashboard-counts-summary');

    // Visualization containers
    const missingValuesCountChartDiv = document.getElementById('missing-values-count-chart');
    const missingValuesPercentageChartDiv = document.getElementById('missing-values-percentage-chart');
    const missingValuesRawDataDiv = document.getElementById('missing-values-raw-data');
    const distributionsContainerDiv = document.getElementById('distributions-container');
    const boxplotsContainerDiv = document.getElementById('boxplots-container');
    const correlationHeatmapChartDiv = document.getElementById('correlation-heatmap-chart');
    const correlationMatrixRawDiv = document.getElementById('correlation-matrix-raw');
    const categoricalChartsContainerDiv = document.getElementById('categorical-charts-container');

    // New analysis containers
    const outlierFieldSelect = document.getElementById('outlier-field-select');
    const outlierMethodsSelect = document.getElementById('outlier-methods-select');
    const analyzeOutliersBtn = document.getElementById('analyze-outliers-btn');
    const outlierSummaryContainer = document.getElementById('outlier-summary-container');
    const outlierAnalysisResults = document.getElementById('outlier-analysis-results');
    
    const duplicateFieldSelect = document.getElementById('duplicate-field-select');
    const analyzeDuplicatesBtn = document.getElementById('analyze-duplicates-btn');
    const duplicateAnalysisResults = document.getElementById('duplicate-analysis-results');
    
    const timeseriesDateField = document.getElementById('timeseries-date-field');
    const timeseriesValueField = document.getElementById('timeseries-value-field');
    const timeseriesInterval = document.getElementById('timeseries-interval');
    const analyzeTimeseriesBtn = document.getElementById('analyze-timeseries-btn');
    const timeseriesAnalysisResults = document.getElementById('timeseries-analysis-results');
    
    // Dataset comparison related elements
    const dataset1Select = document.getElementById('dataset1-select');
    const dataset2Select = document.getElementById('dataset2-select');
    const compareFields = document.getElementById('compare-fields');
    const compareDatasetsBtn = document.getElementById('compare-datasets-btn');
    const loadDatasetsBtn = document.getElementById('load-available-datasets-btn');
    const datasetComparisonResults = document.getElementById('dataset-comparison-results');

    const generateVizBtn = document.getElementById('generate-visualizations-btn');

    // Custom file input handling
    fileSelectBtn.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            const fileName = e.target.files[0].name;
            fileNameDisplay.textContent = `Selected: ${fileName}`;
            fileNameDisplay.style.display = 'block';
            uploadBtn.style.display = 'inline-block';
        } else {
            fileNameDisplay.style.display = 'none';
            uploadBtn.style.display = 'none';
        }
    });

    // Navigation
    const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
    const contentSections = document.querySelectorAll('.content-section');
    
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            navLinks.forEach(l => l.classList.remove('active'));
            contentSections.forEach(s => s.classList.remove('active'));
            link.classList.add('active');
            document.getElementById(`section-${link.id.split('-')[1]}`).classList.add('active');
        });
    });

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!fileInput.files.length) {
            uploadStatus.innerHTML = '<div class="alert alert-danger">Please select a file.</div>';
            return;
        }
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        uploadStatus.innerHTML = '<div class="alert alert-info">Uploading and processing file...</div>';
        clearPreviousResults(); // Clear old results before new upload

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            const result = await response.json();

            if (response.ok) {
                uploadStatus.innerHTML = `<div class="alert alert-success">File uploaded successfully! Table loaded.</div>`;
                await displayBasicInfo(result); // Backend now returns basic_info directly from /upload
                await fetchDashboardCounts(); 
                // Set data loaded status
                globalData.dataLoaded = true;
                globalData.dataUploaded = true;
                
                // Set currentData for search engine use
                window.currentData = result;
                
                // Initialize search engine (preload column information)
                if (searchEngineData) {
                    loadSearchColumnsIfNeeded();
                }
                
                // Show data cards after successful upload
                document.getElementById('data-summary-card').style.display = 'block';
                document.getElementById('data-preview-card').style.display = 'block';
                // Optionally, trigger visualization generation immediately
                // await fetchAllVisualizations(); 
            } else {
                uploadStatus.innerHTML = `<div class="alert alert-danger">Upload failed: ${result.error}</div>`;
            }
        } catch (error) {
            console.error('Upload error:', error);
            uploadStatus.innerHTML = `<div class="alert alert-danger">Upload error: ${error.message}</div>`;
        }
    });

    if (generateVizBtn) {
        generateVizBtn.addEventListener('click', fetchAllVisualizations);
    }

    // Bind events for new features
    if (analyzeOutliersBtn) {
        analyzeOutliersBtn.addEventListener('click', analyzeOutliers);
    }
    
    if (analyzeDuplicatesBtn) {
        analyzeDuplicatesBtn.addEventListener('click', analyzeDuplicates);
    }
    
    if (analyzeTimeseriesBtn) {
        analyzeTimeseriesBtn.addEventListener('click', analyzeTimeSeries);
    }
    
    if (compareDatasetsBtn) {
        compareDatasetsBtn.addEventListener('click', compareDatasets);
    }
    
    if (loadDatasetsBtn) {
        loadDatasetsBtn.addEventListener('click', loadAvailableDatasets);
    }

    // Fairness analysis button
    const analyzeFairnessBtn = document.getElementById('analyze-fairness-btn');
    if (analyzeFairnessBtn) {
        analyzeFairnessBtn.addEventListener('click', analyzeFairness);
    }

    // Bind event for LLM interpretation button
    const interpretDataStatsBtn = document.getElementById('interpret-data-stats-btn');
    if (interpretDataStatsBtn) {
        interpretDataStatsBtn.addEventListener('click', interpretDataStatistics);
    }

    const interpretMissingValuesBtn = document.getElementById('interpret-missing-values-btn');
    if (interpretMissingValuesBtn) {
        interpretMissingValuesBtn.addEventListener('click', interpretMissingValues);
    }

    const interpretBoxPlotsBtn = document.getElementById('interpret-box-plots-btn');
    if (interpretBoxPlotsBtn) {
        interpretBoxPlotsBtn.addEventListener('click', interpretBoxPlots);
    }

    const interpretOutlierDetectionBtn = document.getElementById('interpret-outlier-detection-btn');
    if (interpretOutlierDetectionBtn) {
        interpretOutlierDetectionBtn.addEventListener('click', interpretOutlierDetection);
    }

    const interpretCorrelationHeatmapBtn = document.getElementById('interpret-correlation-heatmap-btn');
    if (interpretCorrelationHeatmapBtn) {
        interpretCorrelationHeatmapBtn.addEventListener('click', interpretCorrelationHeatmap);
    }
    
    // Automatically load available datasets on page load
    loadAvailableDatasets();

    function clearPreviousResults() {
        dataSummaryDiv.innerHTML = '';
        dataTableDiv.innerHTML = '';
        dashboardCountsDiv.innerHTML = '';
        missingValuesCountChartDiv.innerHTML = '';
        missingValuesPercentageChartDiv.innerHTML = '';
        missingValuesRawDataDiv.innerHTML = '';
        distributionsContainerDiv.innerHTML = '';
        boxplotsContainerDiv.innerHTML = '';
        correlationHeatmapChartDiv.innerHTML = '';
        correlationMatrixRawDiv.innerHTML = '';
        categoricalChartsContainerDiv.innerHTML = '';
        uploadStatus.innerHTML = '';
    }

    async function displayBasicInfo(data) {
        if (data.error) {
            dataSummaryDiv.innerHTML = `<p class="text-danger">Failed to get basic information: ${data.error}</p>`;
            return;
        }
        let summaryHtml = '<ul class="list-group list-group-flush">';
        summaryHtml += `<li class="list-group-item"><b>Total Rows:</b> ${data.row_count !== undefined ? data.row_count : 'N/A'}</li>`;
        summaryHtml += `<li class="list-group-item"><b>Total Columns:</b> ${data.column_count !== undefined ? data.column_count : 'N/A'}</li>`;
        summaryHtml += `<li class="list-group-item"><b>Total Missing Cells:</b> ${data.total_missing_cells !== undefined ? data.total_missing_cells : 'N/A'}</li>`;
        summaryHtml += '</ul>';
        
        summaryHtml += '<h6>Column Information:</h6><div class="table-responsive"><table class="table table-sm table-bordered table-hover"><thead><tr><th>Column Name</th><th>Data Type</th><th>Missing Count</th><th>Missing Percentage (%)</th></tr></thead><tbody>';
        if (data.columns && data.dtypes) {
            data.columns.forEach(col => {
                summaryHtml += `<tr>
                                    <td>${col}</td>
                                    <td>${data.dtypes[col] || 'N/A'}</td>
                                    <td>${data.missing_values_per_column ? (data.missing_values_per_column[col] !== undefined ? data.missing_values_per_column[col] : 'N/A') : 'N/A'}</td>
                                    <td>${data.missing_percentage_per_column ? (data.missing_percentage_per_column[col] !== undefined ? data.missing_percentage_per_column[col].toFixed(2) : 'N/A') : 'N/A'}</td>
                                 </tr>`;
            });
        }
        summaryHtml += '</tbody></table></div>';
        dataSummaryDiv.innerHTML = summaryHtml;

        if (data.sample_data && data.sample_data.length > 0) {
            new Tabulator(dataTableDiv, {
                data: data.sample_data,
                layout: "fitColumns",
                pagination: "local",
                paginationSize: 10,
                columns: data.columns.map(col => ({ title: col, field: col, headerFilter: "input" }))
            });
        } else {
            dataTableDiv.innerHTML = '<p>No sample data available.</p>';
        }

        // Populate field selection dropdowns
        await populateFieldSelects(data);
    }

    async function fetchDashboardCounts() {
        try {
            const response = await fetch('/dashboard_counts');
            const data = await response.json();
            if (data.error) {
                dashboardCountsDiv.innerHTML = `<p class="text-danger">Failed to get dashboard statistics: ${data.error}</p>`;
                return;
            }
            let countsHtml = '<ul class="list-group list-group-flush">';
            countsHtml += `<li class="list-group-item"><b>Total Variables (Columns):</b> ${data.variables !== undefined ? data.variables : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Total Observations (Rows):</b> ${data.rows !== undefined ? data.rows : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Total Cells:</b> ${data.observations_total_cells !== undefined ? data.observations_total_cells : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Missing Cells:</b> ${data.missing_cells !== undefined ? data.missing_cells : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Numeric Columns:</b> ${data.numeric_column_count !== undefined ? data.numeric_column_count : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Categorical Columns (Estimated):</b> ${data.categorical_column_count !== undefined ? data.categorical_column_count : 'N/A'}</li>`;
            countsHtml += `<li class="list-group-item"><b>Database File Size:</b> ${data.database_file_size || (data.database_file_size_bytes ? (data.database_file_size_bytes / 1024).toFixed(2) + ' KB' : 'N/A')}</li>`;
            countsHtml += '</ul>';
            dashboardCountsDiv.innerHTML = countsHtml;
        } catch (error) {
            console.error('Error fetching dashboard counts:', error);
            dashboardCountsDiv.innerHTML = `<p class="text-danger">Error fetching dashboard statistics: ${error.message}</p>`;
        }
    }

    async function fetchAllVisualizations() {
        uploadStatus.innerHTML = '<div class="alert alert-info">Generating visualizations...</div>';
        try {
            const response = await fetch('/visualizations');
            const vizData = await response.json();

            if (vizData.error) {
                uploadStatus.innerHTML = `<div class="alert alert-danger">Failed to generate visualizations: ${vizData.error}</div>`;
                return;
            }
            uploadStatus.innerHTML = ''; // Clear status

            // Clear previous visualizations before rendering new ones
            missingValuesCountChartDiv.innerHTML = '';
            missingValuesPercentageChartDiv.innerHTML = '';
            missingValuesRawDataDiv.innerHTML = '';
            distributionsContainerDiv.innerHTML = '';
            boxplotsContainerDiv.innerHTML = '';
            correlationHeatmapChartDiv.innerHTML = '';
            correlationMatrixRawDiv.innerHTML = '';
            categoricalChartsContainerDiv.innerHTML = '';

            if (vizData.missing_values_analysis) {
                displayMissingValuesAnalysis(vizData.missing_values_analysis);
            }
            if (vizData.distributions) {
                displayDistributions(vizData.distributions);
            }
            if (vizData.box_diagram_data) {
                displayBoxPlots(vizData.box_diagram_data);
            }
            if (vizData.correlations) {
                displayCorrelations(vizData.correlations);
            }
            if (vizData.categorical_analysis) {
                displayCategoricalAnalysis(vizData.categorical_analysis);
            }

            // Set visualization generated status
            globalData.vizGenerated = true;

        } catch (error) {
            console.error('Error fetching visualizations:', error);
            uploadStatus.innerHTML = `<div class="alert alert-danger">Error fetching visualization data: ${error.message}</div>`;
        }
    }

    function displayMissingValuesAnalysis(data) {
        if (data.error) {
            missingValuesCountChartDiv.innerHTML = `<p class="text-danger">${data.error}</p>`;
            return;
        }
        if (data.message && !data.count_chart) { // Handle "no missing values" message
            missingValuesCountChartDiv.innerHTML = `<p>${data.message}</p>`;
            missingValuesPercentageChartDiv.innerHTML = '';
        } else {
            if (data.count_chart) Plotly.newPlot(missingValuesCountChartDiv, data.count_chart.data, data.count_chart.layout);
            if (data.percentage_chart) Plotly.newPlot(missingValuesPercentageChartDiv, data.percentage_chart.data, data.percentage_chart.layout);
        }

        let rawHtml = '<h6>Raw Missing Value Counts:</h6><ul class="list-group list-group-horizontal-sm flex-wrap">';
        if (data.raw_counts) {
            for (const [key, value] of Object.entries(data.raw_counts)) {
                rawHtml += `<li class="list-group-item">${key}: ${value} (${data.raw_percentages ? data.raw_percentages[key].toFixed(2) + '%' : 'N/A'})</li>`;
            }
        }
        rawHtml += '</ul>';
        missingValuesRawDataDiv.innerHTML = rawHtml;
    }

    function displayDistributions(data) {
        distributionsContainerDiv.innerHTML = ''; // Clear previous
        if (data.error) {
            distributionsContainerDiv.innerHTML = `<p class="text-danger">${data.error}</p>`;
            return;
        }
        if (data.message) {
             distributionsContainerDiv.innerHTML = `<p>${data.message}</p>`;
             return;
        }
        
        try {
            // Create a flexible grid layout
            distributionsContainerDiv.className = 'viz-grid-container';
            let colCounter = 0;
    
            for (const colName in data) {
                // Check if it's a valid Plotly JSON (has data and layout properties)
                if (data[colName] && typeof data[colName] === 'object' && 
                    data[colName].data && data[colName].layout) {
                    
                    const chartOuterDiv = document.createElement('div');
                    chartOuterDiv.className = 'viz-container mb-4';
                    chartOuterDiv.style.minHeight = '450px';
                    chartOuterDiv.style.padding = '1rem';
                    
                    const chartDiv = document.createElement('div');
                    chartDiv.style.height = '100%';
                    chartDiv.style.width = '100%';
                    chartDiv.id = `dist-chart-${colName.replace(/[^a-zA-Z0-9]/g, '_')}`;
                    
                    chartOuterDiv.appendChild(chartDiv);
                    distributionsContainerDiv.appendChild(chartOuterDiv);
                    
                    // Plot chart after DOM is mounted
                    setTimeout(() => {
                        try {
                            console.log(`Plotting distribution for ${colName}`);
                            Plotly.newPlot(
                                chartDiv, 
                                data[colName].data, 
                                data[colName].layout,
                                {responsive: true}
                            );
                        } catch (e) {
                            console.error(`Error plotting distribution for ${colName}:`, e);
                            chartDiv.innerHTML = `<p class="text-danger">Error plotting distribution: ${e.message}</p>`;
                        }
                    }, 100); // Slight delay for better DOM mounting
                    
                    colCounter++;
                } else if (data[colName] && data[colName].message) {
                     const msgDiv = document.createElement('div');
                     msgDiv.className = 'viz-container mb-4 d-flex align-items-center justify-content-center';
                     msgDiv.style.minHeight = '200px';
                     msgDiv.innerHTML = `<div class="alert alert-info"><strong>${colName}:</strong> ${data[colName].message}</div>`;
                     distributionsContainerDiv.appendChild(msgDiv);
                     colCounter++;
                }
            }
            
            // If there are no charts, display a prompt message
            if (colCounter === 0) {
                distributionsContainerDiv.innerHTML = '<div class="alert alert-info">No distribution data available.</div>';
            }
        } catch (e) {
            console.error('Error in displayDistributions:', e);
            distributionsContainerDiv.innerHTML = `<p class="text-danger">Error displaying distributions: ${e.message}</p>`;
        }
    }

    function displayBoxPlots(data) {
        boxplotsContainerDiv.innerHTML = '';
        if (data.error) {
            boxplotsContainerDiv.innerHTML = `<p class="text-danger">${data.error}</p>`;
            return;
        }
        if (data.message) {
             boxplotsContainerDiv.innerHTML = `<p>${data.message}</p>`;
             return;
        }

        const numericCols = data.numeric_columns;
        const boxPlotData = data.data_for_boxplot;
        let plotlyData = [];

        if (numericCols && boxPlotData) {
            numericCols.forEach(colName => {
                if (boxPlotData[colName] && boxPlotData[colName].length > 0) {
                    plotlyData.push({
                        y: boxPlotData[colName],
                        type: 'box',
                        name: colName,
                        boxpoints: 'outliers' // Show outliers
                    });
                }
            });
        }

        if (plotlyData.length > 0) {
            const layout = {
                title: 'Box Plots for Numeric Columns',
                yaxis: { zeroline: false },
                // height: 500, // Adjust as needed
                // width: Math.max(800, plotlyData.length * 100) // Dynamic width
            };
            Plotly.newPlot(boxplotsContainerDiv, plotlyData, layout);
        } else {
            boxplotsContainerDiv.innerHTML = '<p>Insufficient data to generate box plots.</p>';
        }
    }

    function displayCorrelations(data) {
        if (data.error) {
            correlationHeatmapChartDiv.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
            return;
        }
        if (data.message) {
            correlationHeatmapChartDiv.innerHTML = `<div class="alert alert-info">${data.message}</div>`;
            correlationMatrixRawDiv.innerHTML = '';
            return;
        }

        // Clear container and set basic styles
        correlationHeatmapChartDiv.innerHTML = '';
        correlationHeatmapChartDiv.style.height = '700px';
        correlationHeatmapChartDiv.style.width = '100%';
        correlationHeatmapChartDiv.style.minHeight = '700px';
        
        // Output data to console to assist debugging
        console.log('Attempting to render correlation heatmap');
        
        if (data.heatmap_chart && data.heatmap_chart.data && data.heatmap_chart.layout) {
            try {
                // Modify layout to ensure correct dimensions
                const layout = {
                    ...data.heatmap_chart.layout,
                    height: 650,
                    width: null, // Let it auto-size width
                    autosize: true,
                    margin: {
                        l: 100,
                        r: 50, 
                        t: 80,
                        b: 100
                    }
                };
                
                // Render directly without delay and loading indicator
                Plotly.newPlot(
                    correlationHeatmapChartDiv, 
                    data.heatmap_chart.data, 
                    layout,
                    {
                        responsive: true, 
                        displayModeBar: true,
                        displaylogo: false
                    }
                ).then(() => {
                    console.log('Heatmap rendered successfully');
                }).catch((error) => {
                    console.error('Plotly rendering error:', error);
                    correlationHeatmapChartDiv.innerHTML = `<div class="alert alert-danger">Error rendering heatmap: ${error.message}</div>`;
                });
                
            } catch (e) {
                console.error('Heatmap rendering error:', e);
                correlationHeatmapChartDiv.innerHTML = `<div class="alert alert-danger">Error rendering heatmap: ${e.message}</div>`;
            }
        } else {
            console.log('No heatmap data available');
            correlationHeatmapChartDiv.innerHTML = '<div class="alert alert-info">Not enough data to generate correlation heatmap.</div>';
        }

        // Display correlation matrix data table
        if (data.correlation_matrix && data.correlation_matrix.columns && data.correlation_matrix.data) {
            try {
                let tableHtml = '<div class="table-responsive"><table class="table table-sm table-bordered"><thead><tr><th>&nbsp;</th>';
                
                // Add column headers
                data.correlation_matrix.columns.forEach(col => {
                    tableHtml += `<th>${col}</th>`;
                });
                tableHtml += '</tr></thead><tbody>';
                
                // Add row data
                data.correlation_matrix.data.forEach((row, rowIndex) => {
                    const rowName = data.correlation_matrix.index[rowIndex];
                    tableHtml += `<tr><td><b>${rowName}</b></td>`;
                    
                    row.forEach((val) => {
                        // set different background colors based on correlation values
                        let bgColor = '';
                        let textColor = '';
                        
                        if (val > 0.7) {
                            bgColor = 'background-color: #d4edda;'; // Strong positive correlation: green
                            textColor = 'color: #155724;';
                        } else if (val > 0.4) {
                            bgColor = 'background-color: #e9f5e9;'; // Moderate positive correlation: light green

                        } else if (val < -0.7) {
                            bgColor = 'background-color: #f8d7da;'; // Strong negative correlation: red
                            textColor = 'color: #721c24;';
                        } else if (val < -0.4) {
                            bgColor = 'background-color: #fbebec;'; // Moderate negative correlation: light red
                        }
                        
                        // Format and display correlation value
                        const displayVal = parseFloat(val).toFixed(2);
                        tableHtml += `<td style="${bgColor} ${textColor}">${displayVal}</td>`;
                    });
                    
                    tableHtml += '</tr>';
                });
                
                tableHtml += '</tbody></table></div>';
                correlationMatrixRawDiv.innerHTML = tableHtml;
            } catch (e) {
                console.error('Error creating correlation matrix table:', e);
                correlationMatrixRawDiv.innerHTML = `<div class="alert alert-danger">Error creating correlation matrix table: ${e.message}</div>`;
            }
        } else {
            correlationMatrixRawDiv.innerHTML = '<div class="alert alert-info">Not enough data to generate correlation matrix.</div>';
        }
    }

    function displayCategoricalAnalysis(data) {
        categoricalChartsContainerDiv.innerHTML = '';
        if (data.error) {
            categoricalChartsContainerDiv.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
            return;
        }
        if (data.message) {
            categoricalChartsContainerDiv.innerHTML = `<div class="alert alert-info">${data.message}</div>`;
            return;
        }

        // Create flexible grid layout for categorical analysis
        categoricalChartsContainerDiv.className = 'viz-grid-container';
        let colCounter = 0;

        for (const colName in data) {
            const colData = data[colName];
            const chartDivOuter = document.createElement('div');
            chartDivOuter.className = 'card viz-container mb-4';
            chartDivOuter.style.minHeight = '400px';

            // Create card header
            const cardHeader = document.createElement('div');
            cardHeader.className = 'card-header bg-light';
            cardHeader.innerHTML = `<h6 class="mb-0"><i class="fas fa-chart-bar me-2"></i>${colName}</h6>`;
            chartDivOuter.appendChild(cardHeader);

            // Create card body
            const cardBody = document.createElement('div');
            cardBody.className = 'card-body';

            if (colData.bar_chart && colData.bar_chart.data && colData.bar_chart.layout) {
                const chartDiv = document.createElement('div');
                chartDiv.style.height = '300px';
                chartDiv.style.width = '100%';
                chartDiv.id = `cat-chart-${colName.replace(/[^a-zA-Z0-9]/g, '_')}`;
                cardBody.appendChild(chartDiv);

                // Render chart with delay for proper DOM mounting
                setTimeout(() => {
                    try {
                        Plotly.newPlot(
                            chartDiv, 
                            colData.bar_chart.data, 
                            colData.bar_chart.layout,
                            {responsive: true}
                        );
                    } catch (e) {
                        console.error(`Error rendering categorical chart for ${colName}:`, e);
                        chartDiv.innerHTML = `<div class="alert alert-warning">Error rendering chart: ${e.message}</div>`;
                    }
                }, 100);

                colCounter++;
            } else if (colData.message) {
                cardBody.innerHTML = `<div class="alert alert-info">${colData.message}</div>`;
            }

            // Add top values list if available
            if (colData.top_values && colData.top_values.length > 0) {
                const separator = document.createElement('hr');
                cardBody.appendChild(separator);
                
                const listTitle = document.createElement('h6');
                listTitle.innerHTML = '<i class="fas fa-list me-2"></i>Top Values';
                listTitle.className = 'mt-3 mb-2';
                cardBody.appendChild(listTitle);
                
                const listContainer = document.createElement('div');
                listContainer.style.maxHeight = '200px';
                listContainer.style.overflowY = 'auto';
                
                let listHtml = '<ul class="list-group list-group-flush">';
                colData.top_values.slice(0, 10).forEach((item, index) => { // Limit to top 10
                    const value = item[colName];
                    const displayValue = value && value.length > 30 ? value.substring(0, 30) + '...' : value;
                    listHtml += `
                        <li class="list-group-item d-flex justify-content-between align-items-center py-2">
                            <span class="text-truncate" title="${value}">${displayValue}</span>
                            <span class="badge bg-primary rounded-pill">${item.count}</span>
                        </li>
                    `;
                });
                if (colData.top_values.length > 10) {
                    listHtml += `<li class="list-group-item text-muted text-center">... and ${colData.top_values.length - 10} more values</li>`;
                }
                listHtml += '</ul>';
                listContainer.innerHTML = listHtml;
                cardBody.appendChild(listContainer);
            }

            chartDivOuter.appendChild(cardBody);
            categoricalChartsContainerDiv.appendChild(chartDivOuter);
        }

        if (colCounter === 0) {
            categoricalChartsContainerDiv.innerHTML = '<div class="alert alert-info">No available categorical analysis data</div>';
        }
    }

    // Populate field selection dropdowns after basic info is loaded
    async function populateFieldSelects(data) {
        //  First clear the dropdowns
        outlierFieldSelect.innerHTML = '<option value="" selected>Please select a numeric field...</option>';
        duplicateFieldSelect.innerHTML = '<option value="" selected>Analyze row duplicates</option>';
        timeseriesDateField.innerHTML = '<option value="" selected>Please select a date field...</option>';
        timeseriesValueField.innerHTML = '<option value="" selected>All numeric fields</option>';
        
        // Get field selection dropdowns for fairness analysis
        const fairnessField1Select = document.getElementById('fairness-field1-select');
        const fairnessField2Select = document.getElementById('fairness-field2-select');
        
        if (fairnessField1Select) {
            fairnessField1Select.innerHTML = '<option value="" selected>Please select a categorical field...</option>';
        }
        
        if (fairnessField2Select) {
            fairnessField2Select.innerHTML = '<option value="" selected>Please select a numeric field...</option>';
        }
        
        // Get column type information
        try {
            const response = await fetch('/column_types_summary');
            const typeData = await response.json();
            
            if (typeData.error) {
                console.error("Error getting column types:", typeData.error);
                return;
            }
            
            // Add numeric fields
            if (typeData.numeric_columns) {
                typeData.numeric_columns.forEach(col => {
                    //Add to outlier analysis
                    outlierFieldSelect.innerHTML += `<option value="${col}">${col}</option>`;
                    
                    // Add to duplicate analysis
                    duplicateFieldSelect.innerHTML += `<option value="${col}">${col}</option>`;
                    
                    // Add to numeric fields for time series analysis
                    timeseriesValueField.innerHTML += `<option value="${col}">${col}</option>`;
                    
                    // Add to analysis fields for fairness analysis
                    if (fairnessField2Select) {
                        fairnessField2Select.innerHTML += `<option value="${col}">${col}</option>`;
                    }
                });
            }
            
            //Add date fields
            if (typeData.datetime_columns) {
                typeData.datetime_columns.forEach(col => {
                    timeseriesDateField.innerHTML += `<option value="${col}">${col}</option>`;
                });
            }
            
            // String fields may contain dates, also add to date field selection
            if (typeData.string_columns) {
                typeData.string_columns.forEach(col => {
                    // 添加到重复值分析
                    duplicateFieldSelect.innerHTML += `<option value="${col}">${col}</option>`;
                    
                    // Add to possible date fields (if column name contains keywords like date, time, year, etc.)

                    if (col.toLowerCase().includes('date') || 
                        col.toLowerCase().includes('time') || 
                        col.toLowerCase().includes('year') ||
                        col.toLowerCase().includes('month')) {
                        timeseriesDateField.innerHTML += `<option value="${col}">${col}</option>`;
                    }
                    
                    // Add to grouping fields for fairness analysis
                    if (fairnessField1Select) {
                        fairnessField1Select.innerHTML += `<option value="${col}">${col}</option>`;
                    }
                });
            }
            
        } catch (error) {
            console.error("Error populating field selects:", error);
        }
    }

    // Outlier analysis
    async function analyzeOutliers() {
        const field = outlierFieldSelect.value;
        if (!field) {
            alert('Please select a numeric field for outlier analysis');
            return;
        }
        
        // 获取选择的方法
        let selectedMethods = [];
        for (let option of outlierMethodsSelect.options) {
            if (option.selected) {
                selectedMethods.push(option.value);
            }
        }
        
        const methods = selectedMethods.length > 0 ? selectedMethods.join(',') : null;
        
        // Get selected methods
        outlierSummaryContainer.innerHTML = '<div class="alert alert-info">Analyzing outliers...</div>';
        outlierAnalysisResults.innerHTML = '';
        
        try {
            const response = await fetch(`/outlier-analysis/${field}${methods ? `?methods=${methods}` : ''}`);
            const data = await response.json();
            
            if (data.error) {
                outlierSummaryContainer.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
                return;
            }
            
            // Show loading status
            let summaryHtml = `
                <div class="alert alert-info">
                    <h6>${field} Outlier analysis summary</h6>
                    <div class="row">
                        <div class="col-md-6">
                            <ul class="list-unstyled">
                                <li><strong>Total records:</strong> ${data.stats ? data.stats.count : 'N/A'}</li>
                                <li><strong>Mean:</strong> ${data.stats ? data.stats.mean.toFixed(2) : 'N/A'}</li>
                                <li><strong>Median:</strong> ${data.stats ? data.stats.median.toFixed(2) : 'N/A'}</li>
                                <li><strong>Standard deviation:</strong> ${data.stats ? data.stats.std.toFixed(2) : 'N/A'}</li>
                            </ul>
                        </div>
                        <div class="col-md-6">
                            <ul class="list-unstyled">
                                <li><strong>Minimum:</strong> ${data.stats ? data.stats.min.toFixed(2) : 'N/A'}</li>
                                <li><strong>Maximum:</strong> ${data.stats ? data.stats.max.toFixed(2) : 'N/A'}</li>
                                <li><strong>First quartile:</strong> ${data.stats ? data.stats.q1.toFixed(2) : 'N/A'}</li>
                                <li><strong>Third quartile:</strong> ${data.stats ? data.stats.q3.toFixed(2) : 'N/A'}</li>
                            </ul>
                        </div>
                    </div>
                </div>
            `;
            
            outlierSummaryContainer.innerHTML = summaryHtml;
            
            // Display box plot
            if (data.summary_chart) {
                const boxplotDiv = document.createElement('div');
                boxplotDiv.style.height = '400px';
                boxplotDiv.style.marginBottom = '20px';
                outlierAnalysisResults.appendChild(boxplotDiv);
                
                Plotly.newPlot(boxplotDiv, data.summary_chart.data, data.summary_chart.layout, {responsive: true});
            }
            
            // Display results of various methods
            let resultsHtml = '';
            
            for (const [methodKey, methodData] of Object.entries(data.methods)) {
                if (methodData.count === 0) {
                    resultsHtml += `
                        <div class="card mb-3">
                            <div class="card-header bg-light">
                                <h6 class="mb-0">${methodData.name}</h6>
                            </div>
                            <div class="card-body">
                                <p>${methodData.description}</p>
                                <div class="alert alert-success">No outliers detected</div>
                            </div>
                        </div>
                    `;
                    continue;
                }
                
                resultsHtml += `
                    <div class="card mb-3">
                        <div class="card-header bg-light">
                            <h6 class="mb-0">${methodData.name}</h6>
                        </div>
                        <div class="card-body">
                            <p>${methodData.description}</p>
                            <div class="row">
                                <div class="col-md-4">
                                    <ul class="list-group list-group-flush">
                                        <li class="list-group-item"><strong>Outlier count:</strong> ${methodData.count}</li>
                                        <li class="list-group-item"><strong>Outlier percentage:</strong> ${methodData.percentage.toFixed(2)}%</li>
                                        <li class="list-group-item"><strong>Threshold:</strong> ${methodData.threshold}</li>
                                        <li class="list-group-item"><strong>Minimum outlier:</strong> ${methodData.min_value !== null ? methodData.min_value.toFixed(2) : 'N/A'}</li>
                                        <li class="list-group-item"><strong>Maximum outlier:</strong> ${methodData.max_value !== null ? methodData.max_value.toFixed(2) : 'N/A'}</li>
                                    </ul>
                                </div>
                                <div class="col-md-8">
                                    <div id="outlier-chart-${methodKey}" style="height: 300px;"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            }
            
            // Append results HTML
            outlierAnalysisResults.innerHTML += resultsHtml;
            
            // Render charts for each method
            for (const [methodKey, methodData] of Object.entries(data.methods)) {
                if (methodData.chart && document.getElementById(`outlier-chart-${methodKey}`)) {
                    Plotly.newPlot(
                        `outlier-chart-${methodKey}`, 
                        methodData.chart.data, 
                        methodData.chart.layout,
                        {responsive: true}
                    );
                }
            }
            
            //Save outlier detection results for LLM interpretation
            currentOutlierData = {
                field: field,
                methods_used: selectedMethods || ['z_score', 'iqr', 'percentile', 'modified_z'],
                total_outliers: 0,
                total_data_points: data.stats ? data.stats.count : 0,
                outlier_percentage: 0,
                method_results: {}
            };
            
            // Calculate total number of outliers
            let totalOutliers = 0;
            for (const [methodKey, methodData] of Object.entries(data.methods)) {
                totalOutliers += methodData.count;
                currentOutlierData.method_results[methodKey] = {
                    name: methodData.name,
                    count: methodData.count,
                    percentage: methodData.percentage,
                    threshold: methodData.threshold
                };
            }
            
            currentOutlierData.total_outliers = totalOutliers;
            currentOutlierData.outlier_percentage = currentOutlierData.total_data_points > 0 ? 
                (totalOutliers / currentOutlierData.total_data_points) * 100 : 0;
            
            // Display AI Insights container
            const insightsContainer = document.getElementById('outlier-insights-container');
            if (insightsContainer) {
                insightsContainer.style.display = 'block';
            }
            
        } catch (error) {
            console.error('Error analyzing outliers:', error);
            outlierSummaryContainer.innerHTML = `<div class="alert alert-danger">Error analyzing outliers: ${error.message}</div>`;
        }
    }

    //  Duplicate analysis
    async function analyzeDuplicates() {
        const field = duplicateFieldSelect.value; // Can be empty, meaning analyze entire row
        
        // Show loading status
        duplicateAnalysisResults.innerHTML = '<div class="alert alert-info">Analyzing duplicates...</div>';
        
        try {
            const response = await fetch(`/duplicate-analysis${field ? `?field=${field}` : ''}`);
            const data = await response.json();
            
            if (data.error) {
                duplicateAnalysisResults.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
                return;
            }
            
            if (data.message) {
                duplicateAnalysisResults.innerHTML = `<div class="alert alert-success">${data.message}</div>`;
                return;
            }
            
            // Build results HTML
            let resultsHtml = '';
            
            if (field) {
                // Single-field duplicate value analysis
                resultsHtml = `
                    <div class="alert alert-info">
                        <h6>${field} Duplicate value analysis</h6>
                        <div class="row">
                            <div class="col-md-6">
                                <ul class="list-unstyled">
                                    <li><strong>Different duplicate values:</strong> ${data.unique_count}</li>
                                    <li><strong>Total duplicate rows:</strong> ${data.duplicate_count}</li>
                                    <li><strong>Duplicate percentage:</strong> ${data.duplicate_percentage.toFixed(2)}%</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6">
                            <div id="duplicate-chart" style="height: 400px;"></div>
                        </div>
                        <div class="col-md-6">
                            <div id="duplicate-freq-chart" style="height: 400px;"></div>
                        </div>
                    </div>
                    
                    <h6 class="mt-4">Top ${Math.min(data.duplicate_values.length, 50)} most common duplicate values:</h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-striped table-hover">
                            <thead>
                                <tr>
                                    <th>${field}</th>
                                    <th>Count</th>
                                    <th>Percentage</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                // Add duplicate value table rows
                const maxRows = Math.min(data.duplicate_values.length, 50);
                for (let i = 0; i < maxRows; i++) {
                    const value = data.duplicate_values[i];
                    const percent = (value.count / data.duplicate_count * 100).toFixed(2);
                    resultsHtml += `
                        <tr>
                            <td>${value[field]}</td>
                            <td>${value.count}</td>
                            <td>${percent}%</td>
                        </tr>
                    `;
                }
                
                resultsHtml += `
                            </tbody>
                        </table>
                    </div>
                `;
            } else {
                // Entire row duplicate analysis
                resultsHtml = `
                    <div class="alert alert-info">
                        <h6>Row duplicates analysis</h6>
                        <div class="row">
                            <div class="col-md-6">
                                <ul class="list-unstyled">
                                    <li><strong>Different duplicate patterns:</strong> ${data.duplicate_pattern_count}</li>
                                    <li><strong>Total duplicate rows:</strong> ${data.duplicate_row_count}</li>
                                    <li><strong>Duplicate row percentage:</strong> ${data.duplicate_row_percentage.toFixed(2)}%</li>
                                </ul>
                            </div>
                        </div>
                    </div>
                    
                    <div id="duplicate-freq-chart" style="height: 400px;"></div>
                    
                    <h6 class="mt-4">Duplicate row pattern distribution:</h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-striped table-hover">
                            <thead>
                                <tr>
                                    <th>#</th>
                                    <th>Count</th>
                                    <th>Percentage</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                // Add duplicate row pattern table
                data.duplicate_patterns.forEach((pattern, index) => {
                    resultsHtml += `
                        <tr>
                            <td>${index + 1}</td>
                            <td>${pattern.count}</td>
                            <td>${pattern.percentage.toFixed(2)}%</td>
                        </tr>
                    `;
                });
                
                resultsHtml += `
                            </tbody>
                        </table>
                    </div>
                `;
            }
            
            duplicateAnalysisResults.innerHTML = resultsHtml;
            
            // Render chart
            if (field && data.chart) {
                Plotly.newPlot('duplicate-chart', data.chart.data, data.chart.layout, {responsive: true});
            }
            
            if (data.frequency_distribution_chart) {
                Plotly.newPlot('duplicate-freq-chart', data.frequency_distribution_chart.data, data.frequency_distribution_chart.layout, {responsive: true});
            }
            
        } catch (error) {
            console.error('Error analyzing duplicates:', error);
            duplicateAnalysisResults.innerHTML = `<div class="alert alert-danger">Error analyzing duplicates: ${error.message}</div>`;
        }
    }

    // Time series analysis
    async function analyzeTimeSeries() {
        const dateField = timeseriesDateField.value;
        if (!dateField) {
            alert('Please select a date field for time series analysis');
            return;
        }
        
        const valueField = timeseriesValueField.value; // 可以为空，表示分析所有数值字段
        const interval = timeseriesInterval.value;
        
        // 显示加载状态
        timeseriesAnalysisResults.innerHTML = '<div class="alert alert-info">Analyzing time series data...</div>';
        
        try {
            const queryParams = new URLSearchParams({
                date_field: dateField,
                interval: interval
            });
            
            if (valueField) {
                queryParams.append('value_field', valueField);
            }
            
            const response = await fetch(`/time-series-analysis?${queryParams.toString()}`);
            const data = await response.json();
            
            if (data.error) {
                timeseriesAnalysisResults.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
                return;
            }
            
            // 构建结果HTML
            let resultsHtml = `
                <div class="alert alert-info">
                    <h6>Time series analysis results</h6>
                    <div class="row">
                        <div class="col-md-12">
                            <ul class="list-unstyled">
                                <li><strong>Date field:</strong> ${data.date_field}</li>
                                <li><strong>Time interval:</strong> ${data.interval}</li>
                                <li><strong>Number of analyzed fields:</strong> ${Object.keys(data.series).length}</li>
                            </ul>
                        </div>
                    </div>
                </div>
            `;
            
            // 对每个系列添加图表和分析结果
            for (const [field, seriesData] of Object.entries(data.series)) {
                if (seriesData.message) {
                    resultsHtml += `
                        <div class="card mb-3">
                            <div class="card-header bg-light">
                                <h6 class="mb-0">${field}</h6>
                            </div>
                            <div class="card-body">
                                <div class="alert alert-info">${seriesData.message}</div>
                            </div>
                        </div>
                    `;
                    continue;
                }
                
                if (seriesData.error) {
                    resultsHtml += `
                        <div class="card mb-3">
                            <div class="card-header bg-light">
                                <h6 class="mb-0">${field}</h6>
                            </div>
                            <div class="card-body">
                                <div class="alert alert-danger">${seriesData.error}</div>
                            </div>
                        </div>
                    `;
                    continue;
                }
                
                resultsHtml += `
                    <div class="card mb-3">
                        <div class="card-header bg-light">
                            <h6 class="mb-0">${field}</h6>
                        </div>
                        <div class="card-body">
                            <div class="row">
                                <div class="col-md-8">
                                    <div id="timeseries-chart-${field}" style="height: 400px;"></div>
                                </div>
                                <div class="col-md-4">
                                    <h6>Trend analysis</h6>
                `;
                
                // 添加趋势分析结果
                if (seriesData.trends && !seriesData.trends.error) {
                    resultsHtml += `
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item"><strong>Data points:</strong> ${seriesData.data_points}</li>
                            <li class="list-group-item"><strong>Time range:</strong> ${seriesData.time_range.start} to ${seriesData.time_range.end}</li>
                            <li class="list-group-item"><strong>Total change:</strong> ${seriesData.trends.total_change.toFixed(2)}</li>
                            <li class="list-group-item"><strong>Change percentage:</strong> ${seriesData.trends.total_change_percentage.toFixed(2)}%</li>
                    `;
                    
                    if (seriesData.trends.trend_direction) {
                        resultsHtml += `
                            <li class="list-group-item"><strong>Trend direction:</strong> ${seriesData.trends.trend_direction}</li>
                            <li class="list-group-item"><strong>Trend strength:</strong> ${seriesData.trends.trend_strength}</li>
                            <li class="list-group-item"><strong>Goodness of fit (R²):</strong> ${seriesData.trends.r_squared.toFixed(2)}</li>
                            <li class="list-group-item"><strong>Fit quality:</strong> ${seriesData.trends.fit_quality}</li>
                        `;
                    } else {
                        resultsHtml += `<li class="list-group-item">${seriesData.trends.trend || "Unable to determine trend"}</li>`;
                    }
                    
                    resultsHtml += `</ul>`;
                } else if (seriesData.trends && seriesData.trends.error) {
                    resultsHtml += `<div class="alert alert-warning">${seriesData.trends.error}</div>`;
                }
                
                // 添加季节性分析结果
                if (seriesData.seasonality) {
                    resultsHtml += `
                        <h6 class="mt-3">Seasonality analysis</h6>
                    `;
                    
                    if (seriesData.seasonality.message) {
                        resultsHtml += `<div class="alert alert-info">${seriesData.seasonality.message}</div>`;
                    } else if (seriesData.seasonality.error) {
                        resultsHtml += `<div class="alert alert-warning">${seriesData.seasonality.error}</div>`;
                    } else {
                        resultsHtml += `
                            <ul class="list-group list-group-flush">
                                <li class="list-group-item"><strong>Seasonal period:</strong> ${seriesData.seasonality.period}</li>
                                <li class="list-group-item"><strong>Seasonal strength:</strong> ${seriesData.seasonality.seasonal_strength.toFixed(2)}</li>
                                <li class="list-group-item"><strong>Strength category:</strong> ${seriesData.seasonality.strength_category}</li>
                                <li class="list-group-item"><strong>Seasonal range:</strong> ${seriesData.seasonality.seasonal_range.toFixed(2)}</li>
                            </ul>
                        `;
                    }
                }
                
                resultsHtml += `
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            }
            
            timeseriesAnalysisResults.innerHTML = resultsHtml;
            
            // 渲染各字段的时间序列图表
            for (const [field, seriesData] of Object.entries(data.series)) {
                if (seriesData.chart && document.getElementById(`timeseries-chart-${field}`)) {
                    Plotly.newPlot(
                        `timeseries-chart-${field}`, 
                        seriesData.chart.data, 
                        seriesData.chart.layout,
                        {responsive: true}
                    );
                }
            }
            
        } catch (error) {
            console.error('Error analyzing time series:', error);
            timeseriesAnalysisResults.innerHTML = `<div class="alert alert-danger">Error analyzing time series: ${error.message}</div>`;
        }
    }

    // 加载可用数据集
    async function loadAvailableDatasets() {
        try {
            const response = await fetch('/list-available-datasets');
            const data = await response.json();
            
            if (data.error) {
                console.error('Error loading datasets:', data.error);
                return;
            }
            
            // 清空下拉框
            dataset1Select.innerHTML = '<option value="" selected>Select first dataset...</option>';
            dataset2Select.innerHTML = '<option value="" selected>Select second dataset...</option>';
            
            // 添加数据集选项
            data.datasets.forEach(dataset => {
                const option1 = document.createElement('option');
                option1.value = dataset.filename;
                option1.textContent = `${dataset.filename} (${dataset.size_mb} MB)`;
                dataset1Select.appendChild(option1);
                
                const option2 = document.createElement('option');
                option2.value = dataset.filename;
                option2.textContent = `${dataset.filename} (${dataset.size_mb} MB)`;
                dataset2Select.appendChild(option2);
            });
            
        } catch (error) {
            console.error('Error loading available datasets:', error);
        }
    }

    // 数据集比较
    async function compareDatasets() {
        const dataset1 = dataset1Select.value;
        const dataset2 = dataset2Select.value;
        
        if (!dataset1) {
            alert('Please select the first dataset');
            return;
        }
        
        if (!dataset2) {
            alert('Please select the second dataset');
            return;
        }
        
        if (dataset1 === dataset2) {
            alert('Please select two different datasets');
            return;
        }
        
        // 获取选择的字段
        let selectedFields = [];
        for (let option of compareFields.options) {
            if (option.selected && option.value && option.value !== "") {
                selectedFields.push(option.value);
            }
        }
        
        const fields = selectedFields.length > 0 ? selectedFields.join(',') : null;
        
        // 显示加载状态
        datasetComparisonResults.innerHTML = '<div class="alert alert-info">Comparing datasets...</div>';
        
        try {
            const queryParams = new URLSearchParams({
                dataset1: dataset1,
                dataset2: dataset2
            });
            
            if (fields) {
                queryParams.append('fields', fields);
            }
            
            const response = await fetch(`/compare-datasets?${queryParams.toString()}`);
            const data = await response.json();
            
            if (data.error) {
                datasetComparisonResults.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
                return;
            }
            
            // 构建结果HTML
            let resultsHtml = `
                <div class="alert alert-info">
                    <h6>Dataset Comparison Results</h6>
                    <div class="row">
                        <div class="col-md-6">
                            <h6>Dataset 1: ${data.dataset1_info.name}</h6>
                            <ul class="list-unstyled">
                                <li><strong>Rows:</strong> ${data.dataset1_info.rows}</li>
                                <li><strong>Columns:</strong> ${data.dataset1_info.columns}</li>
                            </ul>
                        </div>
                        <div class="col-md-6">
                            <h6>Dataset 2: ${data.dataset2_info.name}</h6>
                            <ul class="list-unstyled">
                                <li><strong>Rows:</strong> ${data.dataset2_info.rows}</li>
                                <li><strong>Columns:</strong> ${data.dataset2_info.columns}</li>
                            </ul>
                        </div>
                    </div>
                    <div class="row">
                        <div class="col-md-12">
                            <ul class="list-unstyled">
                                <li><strong>Common columns:</strong> ${data.common_columns.length}</li>
                                <li><strong>Analyzed fields:</strong> ${data.analyzed_fields.length}</li>
                            </ul>
                        </div>
                    </div>
                </div>
            `;
            
            // 添加概览图表
            if (data.summary_charts && data.summary_charts.overview) {
                resultsHtml += `
                    <div class="card mb-3">
                        <div class="card-header bg-light">
                            <h6 class="mb-0">Overview Comparison</h6>
                        </div>
                        <div class="card-body">
                            <div id="overview-chart" style="height: 400px;"></div>
                        </div>
                    </div>
                `;
            }
            
            // 添加缺失值比较
            if (data.missing_values_comparison) {
                resultsHtml += `
                    <div class="card mb-3">
                        <div class="card-header bg-light">
                            <h6 class="mb-0">Missing Values Comparison</h6>
                        </div>
                        <div class="card-body">
                            <div id="missing-values-comparison-chart" style="height: 400px;"></div>
                            
                            <h6 class="mt-4">Missing Values Analysis</h6>
                            <div class="table-responsive">
                                <table class="table table-sm table-striped">
                                    <thead>
                                        <tr>
                                            <th>Field</th>
                                            <th>${data.dataset1_info.name} Missing %</th>
                                            <th>${data.dataset2_info.name} Missing %</th>
                                            <th>Difference</th>
                                            <th>Significance</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                `;
                
                for (const [field, comparison] of Object.entries(data.missing_values_comparison.comparison)) {
                    const badgeClass = comparison.significance === 'High' ? 'danger' : 
                                     comparison.significance === 'Medium' ? 'warning' : 'success';
                    
                    resultsHtml += `
                        <tr>
                            <td>${field}</td>
                            <td>${comparison.dataset1_missing.toFixed(2)}%</td>
                            <td>${comparison.dataset2_missing.toFixed(2)}%</td>
                            <td>${comparison.difference_percentage > 0 ? '+' : ''}${comparison.difference_percentage.toFixed(2)}%</td>
                            <td><span class="badge bg-${badgeClass}">${comparison.significance}</span></td>
                        </tr>
                    `;
                }
                
                resultsHtml += `
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                `;
            }
            
            // 添加分布比较结果
            if (data.distribution_comparison) {
                resultsHtml += `
                    <div class="card mb-3">
                        <div class="card-header bg-light">
                            <h6 class="mb-0">Distribution Comparison</h6>
                        </div>
                        <div class="card-body">
                `;
                
                for (const [field, distData] of Object.entries(data.distribution_comparison)) {
                    if (distData.message) {
                        resultsHtml += `
                            <div class="alert alert-info">
                                <strong>${field}:</strong> ${distData.message}
                            </div>
                        `;
                        continue;
                    }
                    
                    resultsHtml += `
                        <h6>${field} Distribution Analysis</h6>
                        <div class="row mb-4">
                            <div class="col-md-4">
                                <h6>Statistical Comparison</h6>
                                <div class="table-responsive">
                                    <table class="table table-sm">
                                        <thead>
                                            <tr>
                                                <th>Metric</th>
                                                <th>${data.dataset1_info.name}</th>
                                                <th>${data.dataset2_info.name}</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr>
                                                <td>Count</td>
                                                <td>${distData.dataset1_stats.count}</td>
                                                <td>${distData.dataset2_stats.count}</td>
                                            </tr>
                                            <tr>
                                                <td>Mean</td>
                                                <td>${distData.dataset1_stats.mean.toFixed(2)}</td>
                                                <td>${distData.dataset2_stats.mean.toFixed(2)}</td>
                                            </tr>
                                            <tr>
                                                <td>Std Dev</td>
                                                <td>${distData.dataset1_stats.std.toFixed(2)}</td>
                                                <td>${distData.dataset2_stats.std.toFixed(2)}</td>
                                            </tr>
                                            <tr>
                                                <td>Median</td>
                                                <td>${distData.dataset1_stats.median.toFixed(2)}</td>
                                                <td>${distData.dataset2_stats.median.toFixed(2)}</td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                                
                                <h6>Difference Metrics</h6>
                                <ul class="list-group list-group-flush">
                                    ${distData.comparison_metrics.mean_difference_percent !== null ? 
                                        `<li class="list-group-item"><strong>Mean difference:</strong> ${distData.comparison_metrics.mean_difference_percent.toFixed(2)}%</li>` : ''}
                                    ${distData.comparison_metrics.std_difference_percent !== null ? 
                                        `<li class="list-group-item"><strong>Std Dev difference:</strong> ${distData.comparison_metrics.std_difference_percent.toFixed(2)}%</li>` : ''}
                                    ${distData.comparison_metrics.wasserstein_distance !== null ? 
                                        `<li class="list-group-item"><strong>Wasserstein distance:</strong> ${distData.comparison_metrics.wasserstein_distance.toFixed(4)}</li>` : ''}
                                </ul>
                            </div>
                            <div class="col-md-4">
                                <div id="density-chart-${field}" style="height: 300px;"></div>
                            </div>
                            <div class="col-md-4">
                                <div id="cumulative-chart-${field}" style="height: 300px;"></div>
                            </div>
                        </div>
                    `;
                }
                
                resultsHtml += `
                        </div>
                    </div>
                `;
            }
            
            datasetComparisonResults.innerHTML = resultsHtml;
            
            // 渲染图表
            if (data.summary_charts && data.summary_charts.overview) {
                Plotly.newPlot('overview-chart', data.summary_charts.overview.data, data.summary_charts.overview.layout, {responsive: true});
            }
            
            if (data.summary_charts && data.summary_charts.missing_values_comparison) {
                Plotly.newPlot('missing-values-comparison-chart', data.summary_charts.missing_values_comparison.data, data.summary_charts.missing_values_comparison.layout, {responsive: true});
            }
            
            // 渲染分布比较图表
            if (data.distribution_comparison) {
                for (const [field, distData] of Object.entries(data.distribution_comparison)) {
                    if (distData.density_chart && document.getElementById(`density-chart-${field}`)) {
                        Plotly.newPlot(`density-chart-${field}`, distData.density_chart.data, distData.density_chart.layout, {responsive: true});
                    }
                    
                    if (distData.cumulative_chart && document.getElementById(`cumulative-chart-${field}`)) {
                        Plotly.newPlot(`cumulative-chart-${field}`, distData.cumulative_chart.data, distData.cumulative_chart.layout, {responsive: true});
                    }
                }
            }
            
        } catch (error) {
            console.error('Error comparing datasets:', error);
            datasetComparisonResults.innerHTML = `<div class="alert alert-danger">Error comparing datasets: ${error.message}</div>`;
        }
    }

    // 公平性分析
    async function analyzeFairness() {
        const groupField = document.getElementById('fairness-field1-select').value;
        const valueField = document.getElementById('fairness-field2-select').value;
        
        if (!groupField) {
            alert('Please select a categorical field for fairness analysis');
            return;
        }
        
        if (!valueField) {
            alert('Please select a numeric field for fairness analysis');
            return;
        }
        
        // 显示加载状态
        const fairnessAnalysisResults = document.getElementById('fairness-analysis-results');
        fairnessAnalysisResults.innerHTML = '<div class="alert alert-info">Analyzing fairness...</div>';
        
        try {
            const response = await fetch(`/fairness-analysis?group_field=${groupField}&value_field=${valueField}`);
            const data = await response.json();
            
            if (data.error) {
                fairnessAnalysisResults.innerHTML = `<div class="alert alert-danger">${data.error}</div>`;
                return;
            }
            
            // 构建结果HTML
            let resultsHtml = `
                <div class="alert alert-info">
                    <h6>${groupField} and ${valueField} fairness analysis</h6>
                </div>
            `;
            
            // 添加公平性指标
            if (data.fairness_metrics) {
                let fairnessClass = "success";
                if (data.fairness_metrics.fairness_level === "low") {
                    fairnessClass = "danger";
                } else if (data.fairness_metrics.fairness_level === "medium") {
                    fairnessClass = "warning";
                }
                
                if (data.fairness_metrics.message) {
                    resultsHtml += `<div class="alert alert-info">${data.fairness_metrics.message}</div>`;
                } else {
                    resultsHtml += `
                        <div class="card mb-3">
                            <div class="card-header bg-${fairnessClass} text-white">
                                <h6 class="mb-0">Fairness Metrics</h6>
                            </div>
                            <div class="card-body">
                                <p>${data.fairness_metrics.analysis}</p>
                                <div class="row">
                                    <div class="col-md-6">
                                        <ul class="list-group list-group-flush">
                                            <li class="list-group-item"><strong>Maximum Mean Difference:</strong> ${data.fairness_metrics.max_mean_difference}</li>
                                            <li class="list-group-item"><strong>Mean Ratio:</strong> ${data.fairness_metrics.mean_ratio}</li>
                                            <li class="list-group-item"><strong>Distribution Similarity:</strong> ${data.fairness_metrics.distribution_similarity}</li>
                                            <li class="list-group-item"><strong>Fairness Level:</strong> <span class="badge bg-${fairnessClass}">${data.fairness_metrics.fairness_level}</span></li>
                                        </ul>
                                    </div>
                                </div>
                            </div>
                        </div>
                    `;
                }
            }
            
            // 添加各组统计数据
            resultsHtml += `
                <div class="card mb-3">
                    <div class="card-header bg-light">
                        <h6 class="mb-0">Group Statistics</h6>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-sm table-bordered">
                                <thead>
                                    <tr>
                                        <th>${groupField}</th>
                                        <th>Count</th>
                                        <th>Mean</th>
                                        <th>Median</th>
                                        <th>Standard Deviation</th>
                                        <th>Minimum</th>
                                        <th>Maximum</th>
                                        <th>IQR</th>
                                    </tr>
                                </thead>
                                <tbody>
            `;
            
            for (const [group, stats] of Object.entries(data.statistic_data)) {
                if (stats.message) {
                    resultsHtml += `
                        <tr>
                            <td>${group}</td>
                            <td colspan="7">${stats.message}</td>
                        </tr>
                    `;
                } else {
                    resultsHtml += `
                        <tr>
                            <td>${group}</td>
                            <td>${stats.count}</td>
                            <td>${stats.mean}</td>
                            <td>${stats.median}</td>
                            <td>${stats.std}</td>
                            <td>${stats.min}</td>
                            <td>${stats.max}</td>
                            <td>${stats.iqr}</td>
                        </tr>
                    `;
                }
            }
            
            resultsHtml += `
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
            
            // 添加图表
            resultsHtml += `
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <div id="fairness-boxplot" style="height: 500px;"></div>
                    </div>
                    <div class="col-md-6 mb-3">
                        <div id="fairness-density" style="height: 500px;"></div>
                    </div>
                </div>
            `;
            
            fairnessAnalysisResults.innerHTML = resultsHtml;
            
            // 渲染图表
            if (data.boxplot_chart) {
                Plotly.newPlot('fairness-boxplot', data.boxplot_chart.data, data.boxplot_chart.layout, {responsive: true});
            }
            
            if (data.density_chart) {
                Plotly.newPlot('fairness-density', data.density_chart.data, data.density_chart.layout, {responsive: true});
            }
            
        } catch (error) {
            console.error('Error analyzing fairness:', error);
            fairnessAnalysisResults.innerHTML = `<div class="alert alert-danger">Error analyzing fairness: ${error.message}</div>`;
        }
    }

    // LLM分析按钮绑定
    const runLlmBtn = document.getElementById('run-llm-analysis');
    if (runLlmBtn) {
        runLlmBtn.addEventListener('click', startLlmWorkflow);
    }
});

// 检查每个区域的依赖
function checkSectionRequirements(sectionId) {
    const processDataBtn = document.getElementById('process-data');
    const generateVizBtn = document.getElementById('generate-viz');
    const runLlmBtn = document.getElementById('run-llm-analysis');
    
    // 根据数据加载状态禁用/启用按钮
    if (sectionId === 'section-data' && processDataBtn) {
        processDataBtn.disabled = !globalData.dataLoaded;
    }
    
    if (sectionId === 'section-viz' && generateVizBtn) {
        generateVizBtn.disabled = !globalData.dataProcessed;
    }
    
    if (sectionId === 'section-llm' && runLlmBtn) {
        runLlmBtn.disabled = !globalData.dataProcessed;
    }
}

// 设置表单处理
function setupFormHandlers() {
    const uploadForm = document.getElementById('upload-form');
    
    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            uploadData();
        });
    }
}

// 设置按钮事件处理
function setupButtonHandlers() {
    // 示例数据加载按钮
    const loadSampleBtn = document.getElementById('load-sample');
    if (loadSampleBtn) {
        loadSampleBtn.addEventListener('click', loadSampleData);
    }
    
    // 数据预处理按钮
    const processDataBtn = document.getElementById('process-data');
    if (processDataBtn) {
        processDataBtn.addEventListener('click', processData);
    }
    
    // 生成可视化按钮
    const generateVizBtn = document.getElementById('generate-viz');
    if (generateVizBtn) {
        generateVizBtn.addEventListener('click', generateVisualizations);
    }
    
    // 运行LLM分析按钮
    const runLlmBtn = document.getElementById('run-llm-analysis');
    if (runLlmBtn) {
        runLlmBtn.addEventListener('click', runLlmAnalysis);
    }
}

// 上传数据文件
function uploadData() {
    const fileInput = document.getElementById('file-input');
    const statusDisplay = document.getElementById('upload-status');
    
    if (!fileInput.files || fileInput.files.length === 0) {
        showMessage(statusDisplay, 'Please select a CSV file', 'danger');
        return;
    }
    
    const file = fileInput.files[0];
    if (!file.name.endsWith('.csv')) {
        showMessage(statusDisplay, 'Only CSV file format is supported', 'danger');
        return;
    }
    
    // 创建FormData对象
    const formData = new FormData();
    formData.append('file', file);
    
    // 显示加载状态
    showMessage(statusDisplay, 'Uploading and processing data...', 'info');
    addLoader(statusDisplay);
    
    // 发送请求
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Upload failed: ' + response.statusText);
        }
        return response.json();
    })
    .then(data => {
        // 上传成功
        removeLoader(statusDisplay);
        showMessage(statusDisplay, 'Data uploaded successfully!', 'success');
        
        // 更新全局状态
        globalData.dataLoaded = true;
        
        // 显示数据信息
        displayBasicInfo(data);
    })
    .catch(error => {
        removeLoader(statusDisplay);
        showMessage(statusDisplay, 'Error: ' + error.message, 'danger');
    });
}

// 加载示例数据
function loadSampleData() {
    const statusDisplay = document.getElementById('upload-status');
    
    // 显示加载状态
    showMessage(statusDisplay, 'Loading sample data...', 'info');
    addLoader(statusDisplay);
    
    // 发送请求加载示例数据
    fetch('/basic_info', {
        method: 'GET'
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Load failed: ' + response.statusText);
        }
        return response.json();
    })
    .then(data => {
        // 加载成功
        removeLoader(statusDisplay);
        showMessage(statusDisplay, 'Sample data loaded successfully!', 'success');
        
        // 更新全局状态
        globalData.dataLoaded = true;
        
        // 显示数据信息
        displayBasicInfo(data);
    })
    .catch(error => {
        removeLoader(statusDisplay);
        showMessage(statusDisplay, 'Error: ' + error.message, 'danger');
    });
}

// 处理数据
function processData() {
    const processedSummary = document.getElementById('processed-summary');
    
    if (!globalData.dataLoaded) {
        showMessage(processedSummary, 'Please load data first', 'danger');
        return;
    }
    
    // 显示加载状态
    processedSummary.innerHTML = '<div class="alert alert-info">Processing data...</div>';
    addLoader(processedSummary);
    
    // 发送请求处理数据
    fetch('/preprocess', {
        method: 'GET'
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Processing failed: ' + response.statusText);
        }
        return response.json();
    })
    .then(data => {
        // 处理成功
        removeLoader(processedSummary);
        
        // 更新全局状态
        globalData.dataProcessed = true;
        
        // 显示处理后的数据信息
        displayProcessedInfo(data);
        
        // 启用可视化按钮
        document.getElementById('generate-viz').disabled = false;
    })
    .catch(error => {
        removeLoader(processedSummary);
        processedSummary.innerHTML = `<div class="alert alert-danger">Error: ${error.message}</div>`;
    });
}

// 生成可视化
function generateVisualizations() {
    const vizContainers = {
        distributions: document.getElementById('distributions-container'),
        correlations: document.getElementById('correlations-container'),
        missingValues: document.getElementById('missing-values-container'),
        categorical: document.getElementById('categorical-container'),
        timeSeries: document.getElementById('time-series-container')
    };
    
    if (!globalData.dataProcessed) {
        Object.values(vizContainers).forEach(container => {
            if (container) {
                showMessage(container, 'Please process data first', 'danger');
            }
        });
        return;
    }
    
    // 显示加载状态
    Object.values(vizContainers).forEach(container => {
        if (container) {
            container.innerHTML = '';
            addLoader(container);
        }
    });
    
    // 发送请求生成可视化
    fetch('/visualizations', {
        method: 'GET'
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Generating visualizations failed: ' + response.statusText);
        }
        return response.json();
    })
    .then(data => {
        // 移除加载动画
        Object.values(vizContainers).forEach(container => {
            if (container) {
                removeLoader(container);
            }
        });
        
        // 更新全局状态
        globalData.vizGenerated = true;
        
        // 渲染各种可视化
        renderVisualizations(data, vizContainers);
    })
    .catch(error => {
        Object.values(vizContainers).forEach(container => {
            if (container) {
                removeLoader(container);
                showMessage(container, 'Error: ' + error.message, 'danger');
            }
        });
    });
}

// 运行LLM分析
function runLlmAnalysis() {
    startLlmWorkflow(); // 使用新的 LLM 工作流
}

// 显示基本数据信息
function displayBasicInfo(data) {
    const summaryElement = document.getElementById('data-summary');
    const tableElement = document.getElementById('data-table');
    
    if (!summaryElement || !tableElement) return;
    
    // 清空之前的内容
    summaryElement.innerHTML = '';
    tableElement.innerHTML = '';
    
    // 创建概览信息
    const summaryHtml = `
        <div class="row">
            <div class="col-md-4">
                <div class="card bg-light">
                    <div class="card-body">
                        <h6 class="card-title">Data row count</h6>
                        <p class="card-text h4">${data.row_count.toLocaleString()}</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-light">
                    <div class="card-body">
                        <h6 class="card-title">Feature count</h6>
                        <p class="card-text h4">${data.column_count}</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-light">
                    <div class="card-body">
                        <h6 class="card-title">Data types</h6>
                        <p class="card-text">
                            Numeric: ${Object.values(data.dtypes).filter(t => t.includes('int') || t.includes('float')).length}<br>
                            Categorical: ${Object.values(data.dtypes).filter(t => t.includes('object') || t.includes('category')).length}
                        </p>
                    </div>
                </div>
            </div>
        </div>
        <div class="row mt-3">
            <div class="col-12">
                <h6>Missing value situation</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-bordered">
                        <thead>
                            <tr>
                                <th>Feature name</th>
                                <th>Missing value count</th>
                                <th>Missing percentage</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${Object.entries(data.missing_values)
                                .filter(([col, count]) => count > 0)
                                .map(([col, count]) => `
                                    <tr>
                                        <td>${col}</td>
                                        <td>${count}</td>
                                        <td>${data.missing_percentage[col].toFixed(2)}%</td>
                                    </tr>
                                `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;
    
    summaryElement.innerHTML = summaryHtml;
    
    // 创建表格
    if (data.sample_data && data.sample_data.length > 0) {
        // 使用Tabulator创建交互式表格
        new Tabulator(dataTableDiv, {
            data: data.sample_data,
            layout: "fitColumns",
            pagination: "local",
            paginationSize: 10,
            columns: Object.keys(data.sample_data[0]).map(col => ({
                title: col,
                field: col,
                headerFilter: true
            }))
        });
    }
}

// 显示处理后的数据信息
function displayProcessedInfo(data) {
    const summaryElement = document.getElementById('processed-summary');
    const tableElement = document.getElementById('processed-table');
    
    if (!summaryElement || !tableElement) return;
    
    // 清空之前的内容
    summaryElement.innerHTML = '';
    tableElement.innerHTML = '';
    
    // 创建概览信息
    const summaryHtml = `
        <div class="alert alert-success">
            <h6>Data preprocessing completed</h6>
            <p>Row count after preprocessing: ${data.row_count.toLocaleString()}, Feature count: ${data.column_count}</p>
            <p>Performed the following processing: missing value filling, feature standardization, categorical variable encoding, etc.</p>
        </div>
        <div class="row">
            <div class="col-12">
                <h6>New features</h6>
                <ul>
                    ${data.columns
                        .filter(col => col.includes('normalized') || col.includes('_'))
                        .slice(0, 10)
                        .map(col => `<li>${col}</li>`)
                        .join('')}
                    ${data.columns.filter(col => col.includes('normalized') || col.includes('_')).length > 10 ? 
                      `<li>...等${data.columns.filter(col => col.includes('normalized') || col.includes('_')).length - 10}个更多特征</li>` : ''}
                </ul>
            </div>
        </div>
    `;
    
    summaryElement.innerHTML = summaryHtml;
    
    // 创建表格
    if (data.sample_data && data.sample_data.length > 0) {
        // 使用Tabulator创建交互式表格
        new Tabulator("#processed-table", {
            data: data.sample_data,
            layout: "fitColumns",
            pagination: "local",
            paginationSize: 10,
            columns: Object.keys(data.sample_data[0]).map(col => ({
                title: col,
                field: col,
                headerFilter: true
            }))
        });
    }
}

// 渲染可视化
function renderVisualizations(data, containers) {
    // 渲染分布图
    if (data.distributions && Object.keys(data.distributions).length > 0) {
        const distributionsHtml = `
            <div class="row">
                ${Object.entries(data.distributions).map(([key, plotData]) => `
                    <div class="col-md-6 mb-4">
                        <div class="viz-plot" id="dist-plot-${key.replace(/[^a-zA-Z0-9]/g, '-')}"></div>
                    </div>
                `).join('')}
            </div>
        `;
        
        containers.distributions.innerHTML = distributionsHtml;
        
        // 使用Plotly渲染图表
        Object.entries(data.distributions).forEach(([key, plotData]) => {
            Plotly.newPlot(
                `dist-plot-${key.replace(/[^a-zA-Z0-9]/g, '-')}`,
                plotData.data,
                plotData.layout
            );
        });
    } else {
        containers.distributions.innerHTML = '<div class="alert alert-info">No available distribution data</div>';
    }
    
    // 渲染相关性图
    if (data.correlations && Object.keys(data.correlations).length > 0) {
        const correlationsHtml = `
            <div class="row">
                ${Object.keys(data.correlations).includes('heatmap_chart') ? `
                    <div class="col-12 mb-4">
                        <div class="viz-plot" id="corr-heatmap"></div>
                    </div>
                ` : ''}
                ${Object.keys(data.correlations).includes('scatter_matrix') ? `
                    <div class="col-12">
                        <div class="viz-plot" id="corr-scatter-matrix"></div>
                    </div>
                ` : ''}
            </div>
        `;
        
        containers.correlations.innerHTML = correlationsHtml;
        
        // 渲染热图 - 修复数据结构匹配
        if (data.correlations.heatmap_chart) {
            try {
                Plotly.newPlot('corr-heatmap', 
                    data.correlations.heatmap_chart.data, 
                    data.correlations.heatmap_chart.layout,
                    {responsive: true, displayModeBar: true}
                );
                console.log('Correlation heatmap rendered successfully');
            } catch (error) {
                console.error('Error rendering correlation heatmap:', error);
                document.getElementById('corr-heatmap').innerHTML = 
                    `<div class="alert alert-danger">Error rendering heatmap: ${error.message}</div>`;
            }
        }
        
        // 渲染散点矩阵
        if (data.correlations.scatter_matrix) {
            Plotly.newPlot('corr-scatter-matrix', data.correlations.scatter_matrix.data, data.correlations.scatter_matrix.layout);
        }
    } else {
        containers.correlations.innerHTML = '<div class="alert alert-info">No available correlation analysis data</div>';
    }
    
    // 渲染缺失值图
    if (data.missing_values && Object.keys(data.missing_values).length > 0) {
        const missingValuesHtml = `
            <div class="row">
                ${Object.entries(data.missing_values).map(([key, plotData]) => `
                    <div class="col-md-6 mb-4">
                        <div class="viz-plot" id="missing-plot-${key}"></div>
                    </div>
                `).join('')}
            </div>
        `;
        
        containers.missingValues.innerHTML = missingValuesHtml;
        
        // 渲染缺失值图表
        Object.entries(data.missing_values).forEach(([key, plotData]) => {
            Plotly.newPlot(`missing-plot-${key}`, plotData.data, plotData.layout);
        });
    } else {
        containers.missingValues.innerHTML = '<div class="alert alert-info">No available missing value data</div>';
    }
    
    // 渲染类别分析图
    if (data.categorical_analysis && Object.keys(data.categorical_analysis).length > 0) {
        const categoricalHtml = `
            <div class="row">
                ${Object.entries(data.categorical_analysis).flatMap(([category, plots]) => 
                    Object.entries(plots).map(([plotType, plotData]) => `
                        <div class="col-md-6 mb-4">
                            <div class="viz-plot" id="cat-${category}-${plotType}"></div>
                        </div>
                    `)
                ).join('')}
            </div>
        `;
        
        containers.categorical.innerHTML = categoricalHtml;
        
        // 渲染类别图表
        Object.entries(data.categorical_analysis).forEach(([category, plots]) => {
            Object.entries(plots).forEach(([plotType, plotData]) => {
                Plotly.newPlot(`cat-${category}-${plotType}`, plotData.data, plotData.layout);
            });
        });
    } else {
        containers.categorical.innerHTML = '<div class="alert alert-info">No available categorical analysis data</div>';
    }
    
    // 渲染时间序列图
    if (data.time_series && Object.keys(data.time_series).length > 0) {
        const timeSeriesHtml = `
            <div class="row">
                ${Object.entries(data.time_series).map(([key, plotData]) => `
                    <div class="col-md-6 mb-4">
                        <div class="viz-plot" id="time-series-${key.replace(/[^a-zA-Z0-9]/g, '-')}"></div>
                    </div>
                `).join('')}
            </div>
        `;
        
        containers.timeSeries.innerHTML = timeSeriesHtml;
        
        // 渲染时间序列图表
        Object.entries(data.time_series).forEach(([key, plotData]) => {
            Plotly.newPlot(
                `time-series-${key.replace(/[^a-zA-Z0-9]/g, '-')}`,
                plotData.data,
                plotData.layout
            );
        });
    } else {
        containers.timeSeries.innerHTML = '<div class="alert alert-info">No available time series data</div>';
    }
}

// 显示LLM分析洞察
function displayLlmInsights(insights, container) {
    if (!insights) {
        container.innerHTML = '<div class="alert alert-info">No available analysis insights</div>';
        return;
    }
    
    // 尝试解析JSON（如果是字符串的话）
    let insightsData = insights;
    if (typeof insights === 'string') {
        try {
            insightsData = JSON.parse(insights);
        } catch (e) {
            // 如果不是有效的JSON，保持原样
        }
    }
    
    if (typeof insightsData === 'string') {
        // 如果是字符串，直接显示
        container.innerHTML = `<pre class="p-3 bg-light">${insightsData}</pre>`;
    } else {
        // 如果是对象，格式化显示
        let html = '';
        
        // 主要特征
        if (insightsData.main_features && insightsData.main_features.length > 0) {
            html += '<div class="mb-4"><h6>Main features</h6><ul>';
            insightsData.main_features.forEach(feature => {
                html += `<li><strong>${feature.feature}</strong>: ${feature.observations}</li>`;
            });
            html += '</ul></div>';
        }
        
        // 异常值
        if (insightsData.anomalies && insightsData.anomalies.length > 0) {
            html += '<div class="mb-4"><h6>Anomalies</h6><ul>';
            insightsData.anomalies.forEach(anomaly => {
                html += `<li><strong>${anomaly.feature}</strong>: ${anomaly.anomaly}</li>`;
            });
            html += '</ul></div>';
        }
        
        // 相关性
        if (insightsData.correlations && insightsData.correlations.length > 0) {
            html += '<div class="mb-4"><h6>Data correlations</h6><ul>';
            insightsData.correlations.forEach(corr => {
                html += `<li><strong>${corr.features.join(' and ')}</strong> (${corr.correlation_strength}): ${corr.description}</li>`;
            });
            html += '</ul></div>';
        }
        
        // 洞察
        if (insightsData.insights && insightsData.insights.length > 0) {
            html += '<div><h6>Main insights</h6><ul>';
            insightsData.insights.forEach(insight => {
                html += `<li><span class="badge bg-${getConfidenceBadgeColor(insight.confidence)}">${insight.confidence}</span> ${insight.insight}</li>`;
            });
            html += '</ul></div>';
        }
        
        container.innerHTML = html || '<div class="alert alert-info">No available analysis insights</div>';
    }
}

// 显示LLM可视化推荐
function displayLlmRecommendations(recommendations, container) {
    if (!recommendations) {
        container.innerHTML = '<div class="alert alert-info">No available visualization recommendations</div>';
        return;
    }
    
    // 尝试解析JSON（如果是字符串的话）
    let recData = recommendations;
    if (typeof recommendations === 'string') {
        try {
            recData = JSON.parse(recommendations);
        } catch (e) {
            // 如果不是有效的JSON，保持原样
        }
    }
    
    if (typeof recData === 'string') {
        // 如果是字符串，直接显示
        container.innerHTML = `<pre class="p-3 bg-light">${recData}</pre>`;
    } else {
        // 如果是对象，格式化显示
        let html = '';
        
        if (recData.recommendations && recData.recommendations.length > 0) {
            html += '<div class="accordion" id="vizRecommendations">';
            
            recData.recommendations.forEach((rec, index) => {
                html += `
                    <div class="accordion-item">
                        <h2 class="accordion-header" id="heading${index}">
                            <button class="accordion-button ${index > 0 ? 'collapsed' : ''}" type="button" data-bs-toggle="collapse" data-bs-target="#collapse${index}">
                                ${rec.viz_type} - ${rec.features.join(', ')}
                            </button>
                        </h2>
                        <div id="collapse${index}" class="accordion-collapse collapse ${index === 0 ? 'show' : ''}" data-bs-parent="#vizRecommendations">
                            <div class="accordion-body">
                                <p><strong>Insights:</strong> ${rec.insights}</p>
                                <div class="card bg-light">
                                    <div class="card-header">Configuration suggestions</div>
                                    <div class="card-body">
                                        <ul>
                                            ${Object.entries(rec.config).map(([key, value]) => `
                                                <li><strong>${key}:</strong> ${value}</li>
                                            `).join('')}
                                        </ul>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            });
            
            html += '</div>';
        }
        
        container.innerHTML = html || '<div class="alert alert-info">No available visualization recommendations</div>';
    }
}

// 辅助函数 - 显示消息
function showMessage(element, message, type) {
    element.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
}

// 辅助函数 - 添加加载动画
function addLoader(element) {
    const loader = document.createElement('div');
    loader.className = 'loader';
    element.appendChild(loader);
}

// 辅助函数 - 移除加载动画
function removeLoader(element) {
    const loader = element.querySelector('.loader');
    if (loader) {
        loader.remove();
    }
}

// 辅助函数 - 获取置信度对应的徽章颜色
function getConfidenceBadgeColor(confidence) {
    switch (confidence.toLowerCase()) {
        case 'high':
        case '高':
            return 'success';
        case 'medium':
        case '中':
            return 'warning';
        case 'low':
        case '低':
            return 'danger';
        default:
            return 'secondary';
    }
}

// LLM工作流相关函数
async function startLlmWorkflow() {
    const insightsContainer = document.getElementById('llm-insights');
    const recommendationsContainer = document.getElementById('llm-viz-recommendations');
    const resultsContainer = document.getElementById('llm-viz-results');
    
    // 检查数据是否已上传
    if (!globalData.dataLoaded) {
        showMessage(insightsContainer, '请先上传数据文件', 'danger');
        return;
    }
    
    // 显示加载状态
    [insightsContainer, recommendationsContainer, resultsContainer].forEach(container => {
        if (container) {
            container.innerHTML = '';
            addLoader(container);
        }
    });
    
    try {
        // 启动LLM工作流
        const response = await fetch('/api/llm_workflow', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        
        // 移除加载动画
        [insightsContainer, recommendationsContainer, resultsContainer].forEach(container => {
            if (container) {
                removeLoader(container);
            }
        });
        
        if (!response.ok) {
            const errorMsg = result.error || 'LLM工作流启动失败';
            showMessage(insightsContainer, errorMsg, 'danger');
            
            // 显示可用性状态
            if (result.available === false) {
                showMessage(recommendationsContainer, '请检查GEMINI_API_KEY环境变量是否正确设置', 'warning');
            }
            return;
        }
        
        // 更新全局状态
        globalData.llmAnalyzed = true;
        
        // 显示数据质量洞察
        displayDataQualityInsights(result.insights, insightsContainer);
        
        // 显示推荐建议并支持选择
        displayRecommendationsWithSelection(result.recommendations, recommendationsContainer, resultsContainer);
        
        // 显示工作流状态信息
        if (result.data_summary) {
            const statusMsg = `Workflow completed! Analyzed ${result.data_summary.total_rows} rows × ${result.data_summary.total_columns} columns of data`;
            showMessage(resultsContainer, statusMsg, 'success');
        }
        
    } catch (error) {
        [insightsContainer, recommendationsContainer, resultsContainer].forEach(container => {
            if (container) {
                removeLoader(container);
                showMessage(container, `网络错误: ${error.message}`, 'danger');
            }
        });
    }
}

function displayDataQualityInsights(insights, container) {
    if (!insights || !insights.insights || insights.insights.length === 0) {
        container.innerHTML = '<div class="alert alert-info">暂无数据质量洞察</div>';
        return;
    }
    
    let html = '<div class="insights-list">';
    
    insights.insights.forEach((insight, index) => {
        const severityClass = getSeverityBadgeClass(insight.severity);
        const typeIcon = getInsightTypeIcon(insight.type);
        
        html += `
            <div class="insight-item mb-3 p-3 border rounded">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <div class="insight-header">
                        <span class="insight-icon me-2">${typeIcon}</span>
                        <span class="badge ${severityClass}">${insight.severity.toUpperCase()}</span>
                    </div>
                    <small class="text-muted">${insight.type.replace(/_/g, ' ')}</small>
                </div>
                <p class="insight-description mb-2">${insight.description}</p>
                <div class="affected-columns">
                    <small class="text-muted">Affected Columns: </small>
                    ${insight.affected_columns.map(col => `<code class="me-1">${col}</code>`).join('')}
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    container.innerHTML = html;
}

function displayRecommendationsWithSelection(recommendations, container, resultsContainer) {
    if (!recommendations || !recommendations.recommendations || recommendations.recommendations.length === 0) {
        container.innerHTML = '<div class="alert alert-info">暂无推荐建议</div>';
        return;
    }
    
    let html = '<div class="recommendations-list">';
    html += '<p class="text-muted mb-3">Select a recommendation to generate detailed analysis and visualization:</p>';
    
    recommendations.recommendations.forEach((rec, index) => {
        const actionTypeIcon = getActionTypeIcon(rec.action_type);
        const vizTypeDisplay = rec.suggested_visualization ? ` • ${rec.suggested_visualization}` : '';
        
        html += `
            <div class="recommendation-item mb-3 p-3 border rounded cursor-pointer" onclick="selectRecommendation('${rec.id}', ${index})">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <div class="recommendation-header">
                        <span class="action-icon me-2">${actionTypeIcon}</span>
                        <strong>${rec.title}</strong>
                    </div>
                    <span class="badge bg-primary">${rec.action_type.replace(/_/g, ' ')}</span>
                </div>
                <p class="recommendation-description mb-2">${rec.description}</p>
                <div class="recommendation-meta">
                    <small class="text-muted">
                        Target Columns: ${rec.target_columns.map(col => `<code>${col}</code>`).join(', ')}
                        ${vizTypeDisplay}
                    </small>
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    
    // 存储推荐数据供后续使用
    container.setAttribute('data-recommendations', JSON.stringify(recommendations.recommendations));
    container.innerHTML = html;
}

async function selectRecommendation(recommendationId, index) {
    const recommendationsContainer = document.getElementById('llm-viz-recommendations');
    const resultsContainer = document.getElementById('llm-viz-results');
    
    // 获取存储的推荐数据
    const storedRecommendations = JSON.parse(recommendationsContainer.getAttribute('data-recommendations') || '[]');
    const selectedRecommendation = storedRecommendations.find(rec => rec.id === recommendationId);
    
    if (!selectedRecommendation) {
        showMessage(resultsContainer, '未找到选定的推荐建议', 'danger');
        return;
    }
    
    // 高亮选中的建议
    const recommendationItems = recommendationsContainer.querySelectorAll('.recommendation-item');
    recommendationItems.forEach(item => item.classList.remove('border-primary', 'bg-light'));
    recommendationItems[index].classList.add('border-primary', 'bg-light');
    
    // 显示加载状态
    resultsContainer.innerHTML = '';
    addLoader(resultsContainer);
    
    try {
        // 执行选定的建议
        const response = await fetch('/api/llm_workflow/execute', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                recommendation: selectedRecommendation
            })
        });
        
        const result = await response.json();
        
        // 移除加载动画
        removeLoader(resultsContainer);
        
        if (!response.ok) {
            showMessage(resultsContainer, result.error || '执行建议失败', 'danger');
            return;
        }
        
        // 显示生成的内容和可视化
        displayGeneratedContent(result, resultsContainer);
        
    } catch (error) {
        removeLoader(resultsContainer);
        showMessage(resultsContainer, `网络错误: ${error.message}`, 'danger');
    }
}

function displayGeneratedContent(result, container) {
    const { generated_content, evaluation_result } = result;
    
    let html = '<div class="generated-content">';
    
    // 显示评估状态
    if (evaluation_result) {
        const statusClass = evaluation_result.evaluation_passed ? 'success' : 'warning';
        const statusIcon = evaluation_result.evaluation_passed ? '✅' : '⚠️';
        html += `
            <div class="alert alert-${statusClass} mb-3">
                ${statusIcon} Content Quality Score: ${evaluation_result.score}/100
                ${evaluation_result.feedback ? `<br><small>${evaluation_result.feedback}</small>` : ''}
            </div>
        `;
    }
    
    // 显示分析内容
    if (generated_content.analysis_markdown) {
        html += `
            <div class="analysis-content mb-4">
                <h6><i class="fas fa-file-alt me-2"></i>Analysis Report</h6>
                <div class="markdown-content p-3 bg-light rounded">
                    ${markdownToHtml(generated_content.analysis_markdown)}
                </div>
            </div>
        `;
    }
    
    // 显示可视化图表
    if (generated_content.plotly_json_schema) {
        html += `
            <div class="visualization-content">
                <h6><i class="fas fa-chart-bar me-2"></i>Visualization Chart</h6>
                <div id="llm-generated-chart" class="chart-container" style="height: 500px;"></div>
            </div>
        `;
    }
    
    html += '</div>';
    container.innerHTML = html;
    
    // 渲染Plotly图表
    if (generated_content.plotly_json_schema) {
        try {
            const chartDiv = document.getElementById('llm-generated-chart');
            if (chartDiv && generated_content.plotly_json_schema.data && generated_content.plotly_json_schema.layout) {
                Plotly.newPlot(
                    chartDiv,
                    generated_content.plotly_json_schema.data,
                    generated_content.plotly_json_schema.layout,
                    { responsive: true }
                );
            }
        } catch (error) {
            console.error('Rendering Plotly chart failed:', error);
            document.getElementById('llm-generated-chart').innerHTML = 
                `<div class="alert alert-warning">Chart rendering failed: ${error.message}</div>`;
        }
    }
}

// 辅助函数
function getSeverityBadgeClass(severity) {
    switch (severity.toLowerCase()) {
        case 'high': return 'bg-danger';
        case 'medium': return 'bg-warning';
        case 'low': return 'bg-info';
        default: return 'bg-secondary';
    }
}

function getInsightTypeIcon(type) {
    const iconMap = {
        'missing_values': '🔍',
        'outliers': '📊',
        'data_type_inconsistency': '⚠️',
        'distribution_anomaly': '📈',
        'potential_duplicates': '👥',
        'value_range_anomaly': '🎯',
        'data_exploration_needed': '🔬'
    };
    return iconMap[type] || '📋';
}

function getActionTypeIcon(actionType) {
    const iconMap = {
        'data_cleaning': '🧹',
        'visualization': '📊',
        'statistical_analysis': '📈',
        'data_exploration': '🔍'
    };
    return iconMap[actionType] || '📋';
}

function markdownToHtml(markdown) {
    // 简单的Markdown转HTML函数
    return markdown
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/#{1,6}\s*(.*)/g, '<h6>$1</h6>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/\n/g, '<br>')
        .replace(/^/, '<p>')
        .replace(/$/, '</p>');
}

// === 自定义规则搜索引擎 ===

// 搜索引擎数据和状态
let searchEngineData = {
    columns: [],
    currentRules: [],
    currentResults: [],
    currentPage: 1,
    pageSize: 100,
    totalCount: 0
};

// 初始化搜索引擎功能
document.addEventListener('DOMContentLoaded', () => {
    initializeSearchEngine();
});

function initializeSearchEngine() {
    // 导航切换到搜索页时加载列信息
    const navSearch = document.getElementById('nav-search');
    if (navSearch) {
        navSearch.addEventListener('click', () => {
            loadSearchColumns();
        });
    }

    // 绑定搜索相关的事件监听器
    bindSearchEventListeners();
}

function bindSearchEventListeners() {
    // 添加规则按钮
    const addRuleBtn = document.getElementById('add-search-rule');
    if (addRuleBtn) {
        addRuleBtn.addEventListener('click', addSearchRule);
    }

    // 执行搜索按钮
    const executeSearchBtn = document.getElementById('execute-search');
    if (executeSearchBtn) {
        executeSearchBtn.addEventListener('click', executeSearch);
    }

    // 导出按钮
    const exportCsvBtn = document.getElementById('export-search-csv');
    const exportJsonBtn = document.getElementById('export-search-json');
    if (exportCsvBtn) {
        exportCsvBtn.addEventListener('click', () => exportSearchResults('csv'));
    }
    if (exportJsonBtn) {
        exportJsonBtn.addEventListener('click', () => exportSearchResults('json'));
    }

    // 分页大小改变
    const pageSizeSelect = document.getElementById('search-page-size');
    if (pageSizeSelect) {
        pageSizeSelect.addEventListener('change', (e) => {
            searchEngineData.pageSize = parseInt(e.target.value);
            searchEngineData.currentPage = 1;
            executeSearch();
        });
    }
}

async function loadSearchColumnsIfNeeded() {
    // 如果搜索引擎的列信息还没有加载，则加载
    if (!searchEngineData.columns || searchEngineData.columns.length === 0) {
        try {
            const response = await fetch('/api/search/columns');
            const result = await response.json();
            
            if (!result.error && result.columns) {
                searchEngineData.columns = result.columns;
                // 填充字段统计选择器
                populateFieldStatsSelect();
                console.log('搜索引擎列信息已预加载');
            }
        } catch (error) {
            console.log('预加载搜索引擎列信息失败:', error.message);
        }
    }
}

async function loadSearchColumns() {
    if (!globalData.dataLoaded) {
        showMessage(document.getElementById('search-rules-container'), '请先上传数据文件', 'warning');
        return;
    }

    try {
        const response = await fetch('/api/search/columns');
        const result = await response.json();
        
        if (result.error) {
            showMessage(document.getElementById('search-rules-container'), result.error, 'danger');
            return;
        }

        searchEngineData.columns = result.columns;
        
        // 填充字段统计选择器
        populateFieldStatsSelect();
        
        // 如果还没有规则，添加一个默认规则
        if (searchEngineData.currentRules.length === 0) {
            addSearchRule();
        }
    } catch (error) {
        showMessage(document.getElementById('search-rules-container'), 'Failed to load field information: ' + error.message, 'danger');
    }
}

function addSearchRule() {
    const ruleId = 'rule-' + Date.now();
    const ruleHtml = createRuleHtml(ruleId);
    
    document.getElementById('search-rules-container').insertAdjacentHTML('beforeend', ruleHtml);
    
    // 绑定事件监听器
    bindRuleEventListeners(ruleId);
    
    // 填充字段选项
    populateFieldOptions(ruleId);
}

function createRuleHtml(ruleId) {
    return `
        <div class="search-rule-row card mb-3" data-rule-id="${ruleId}">
            <div class="card-body">
                <div class="row align-items-center">
                    <div class="col-md-3">
                        <label class="form-label">Field</label>
                        <select class="form-select rule-field" id="${ruleId}-field">
                            <option value="">Select Field...</option>
                        </select>
                    </div>
                    <div class="col-md-2">
                        <label class="form-label">Operator</label>
                        <select class="form-select rule-operator" id="${ruleId}-operator">
                            <option value="">Select Operator...</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label">Value</label>
                        <input type="text" class="form-control rule-value" id="${ruleId}-value" placeholder="Enter Value">
                    </div>
                    <div class="col-md-3" id="${ruleId}-value2-container" style="display: none;">
                        <label class="form-label">Second Value</label>
                        <input type="text" class="form-control rule-value2" id="${ruleId}-value2" placeholder="Range End Value">
                    </div>
                    <div class="col-md-1">
                        <label class="form-label">&nbsp;</label>
                        <div>
                            <button type="button" class="btn btn-outline-danger btn-sm remove-rule" title="Remove Rule">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function bindRuleEventListeners(ruleId) {
    // 字段选择改变时更新操作符选项
    const fieldSelect = document.getElementById(`${ruleId}-field`);
    const operatorSelect = document.getElementById(`${ruleId}-operator`);
    const value2Container = document.getElementById(`${ruleId}-value2-container`);
    
    if (fieldSelect) {
        fieldSelect.addEventListener('change', (e) => {
            const fieldName = e.target.value;
            const fieldType = getFieldType(fieldName);
            updateOperatorOptions(operatorSelect, fieldType);
        });
    }

    // 操作符选择改变时显示/隐藏第二个值输入框
    if (operatorSelect) {
        operatorSelect.addEventListener('change', (e) => {
            const operator = e.target.value;
            if (operator === 'between') {
                value2Container.style.display = 'block';
            } else {
                value2Container.style.display = 'none';
            }
        });
    }

    // 删除规则按钮
    const removeBtn = document.querySelector(`[data-rule-id="${ruleId}"] .remove-rule`);
    if (removeBtn) {
        removeBtn.addEventListener('click', () => {
            document.querySelector(`[data-rule-id="${ruleId}"]`).remove();
        });
    }
}

function populateFieldOptions(ruleId) {
    const fieldSelect = document.getElementById(`${ruleId}-field`);
    if (!fieldSelect) return;

    fieldSelect.innerHTML = '<option value="">Select Field...</option>';
    
    // 安全检查：确保columns数组存在且不为空
    if (searchEngineData.columns && searchEngineData.columns.length > 0) {
        searchEngineData.columns.forEach(column => {
            const option = document.createElement('option');
            option.value = column.name;
            option.textContent = `${column.name} (${column.type})`;
            option.setAttribute('data-type', column.type);
            fieldSelect.appendChild(option);
        });
    }
}

function getFieldType(fieldName) {
    const column = searchEngineData.columns.find(col => col.name === fieldName);
    return column ? column.type : 'string';
}

function updateOperatorOptions(operatorSelect, fieldType) {
    operatorSelect.innerHTML = '<option value="">Select Operator...</option>';
    
    const operators = getOperatorsForType(fieldType);
    operators.forEach(op => {
        const option = document.createElement('option');
        option.value = op.value;
        option.textContent = op.label;
        operatorSelect.appendChild(option);
    });
}

function getOperatorsForType(fieldType) {
    const baseOperators = [
        { value: '=', label: 'Equals (=)' },
        { value: '!=', label: 'Not Equals (!=)' },
        { value: 'is_null', label: 'Is Null' },
        { value: 'is_not_null', label: 'Is Not Null' }
    ];

    if (fieldType === 'numeric') {
        return [
            ...baseOperators,
            { value: '>', label: 'Greater Than (>)' },
            { value: '<', label: 'Less Than (<)' },
            { value: '>=', label: 'Greater Than or Equal (>=)' },
            { value: '<=', label: 'Less Than or Equal (<=)' },
            { value: 'between', label: 'Between' }
        ];
    } else if (fieldType === 'datetime') {
        return [
            ...baseOperators,
            { value: 'before', label: 'Before' },
            { value: 'after', label: 'After' },
            { value: 'on_date', label: 'On Date' }
        ];
    } else {
        return [
            ...baseOperators,
            { value: 'contains', label: 'Contains' },
            { value: 'not_contains', label: 'Not Contains' },
            { value: 'starts_with', label: 'Starts With' },
            { value: 'ends_with', label: 'Ends With' },
            { value: 'regex', label: 'Regex Match' },
            { value: 'length_gt', label: 'Length Greater Than' },
            { value: 'length_lt', label: 'Length Less Than' },
            { value: 'length_eq', label: 'Length Equals' }
        ];
    }
}

function collectSearchRules() {
    const rules = [];
    const ruleRows = document.querySelectorAll('.search-rule-row');
    
    ruleRows.forEach(row => {
        const ruleId = row.getAttribute('data-rule-id');
        const field = document.getElementById(`${ruleId}-field`).value;
        const operator = document.getElementById(`${ruleId}-operator`).value;
        const value = document.getElementById(`${ruleId}-value`).value;
        const value2 = document.getElementById(`${ruleId}-value2`).value;
        
        if (field && operator) {
            const rule = {
                field: field,
                operator: operator,
                value: value
            };
            
            // 对于between操作符，添加第二个值
            if (operator === 'between' && value2) {
                rule.value2 = value2;
            }
            
            rules.push(rule);
        }
    });
    
    return rules;
}

async function executeSearch() {
    const rules = collectSearchRules();
    
    if (rules.length === 0) {
        showMessage(document.getElementById('search-results-container'), 'Please add at least one search rule', 'warning');
        return;
    }
    
    // 显示加载状态
    const resultsContainer = document.getElementById('search-results-container');
    addLoader(resultsContainer);
    
    try {
        const response = await fetch('/api/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                rules: rules,
                page: 1,
                per_page: 50
            })
        });
        
        const result = await response.json();
        removeLoader(resultsContainer);
        
        if (result.error) {
            showMessage(resultsContainer, result.error, 'danger');
            return;
        }
        
        displaySearchResults(result);
        
    } catch (error) {
        removeLoader(resultsContainer);
        showMessage(resultsContainer, '搜索失败: ' + error.message, 'danger');
    }
}

function displaySearchResults(result) {
    const container = document.getElementById('search-results-container');
    
    if (result.total === 0) {
        container.innerHTML = '<div class="alert alert-info">No records found matching the criteria</div>';
        return;
    }
    
    let html = `
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h6 class="mb-0">Search Results (${result.total} records found)</h6>
                <div>
                    <button type="button" class="btn btn-outline-primary btn-sm" onclick="exportSearchResults()">
                        <i class="fas fa-download"></i> 导出结果
                    </button>
                </div>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-striped table-hover">
                        <thead class="table-dark">
                            <tr>
    `;
    
    // 添加表头
    if (result.data.length > 0) {
        Object.keys(result.data[0]).forEach(column => {
            html += `<th>${column}</th>`;
        });
    }
    
    html += `
                            </tr>
                        </thead>
                        <tbody>
    `;
    
    // 添加数据行
    result.data.forEach(row => {
        html += '<tr>';
        Object.values(row).forEach(value => {
            // 处理null值和长文本
            let displayValue = value;
            if (value === null || value === undefined) {
                displayValue = '<span class="text-muted">NULL</span>';
            } else if (typeof value === 'string' && value.length > 50) {
                displayValue = `<span title="${value}">${value.substring(0, 50)}...</span>`;
            }
            html += `<td>${displayValue}</td>`;
        });
        html += '</tr>';
    });
    
    html += `
                        </tbody>
                    </table>
                </div>
    `;
    
    // 添加分页控件
    if (result.total > result.per_page) {
        html += createPaginationControls(result);
    }
    
    html += `
            </div>
        </div>
    `;
    
    container.innerHTML = html;
}

function createPaginationControls(result) {
    const totalPages = Math.ceil(result.total / result.per_page);
    const currentPage = result.page;
    
    let paginationHtml = `
        <nav aria-label="搜索结果分页">
            <ul class="pagination justify-content-center">
    `;
    
    // 上一页按钮
    if (currentPage > 1) {
        paginationHtml += `
            <li class="page-item">
                <a class="page-link" href="#" onclick="searchPage(${currentPage - 1})">上一页</a>
            </li>
        `;
    }
    
    // 页码按钮
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const activeClass = i === currentPage ? 'active' : '';
        paginationHtml += `
            <li class="page-item ${activeClass}">
                <a class="page-link" href="#" onclick="searchPage(${i})">${i}</a>
            </li>
        `;
    }
    
    // 下一页按钮
    if (currentPage < totalPages) {
        paginationHtml += `
            <li class="page-item">
                <a class="page-link" href="#" onclick="searchPage(${currentPage + 1})">下一页</a>
            </li>
        `;
    }
    
    paginationHtml += `
            </ul>
        </nav>
    `;
    
    return paginationHtml;
}

async function searchPage(page) {
    const rules = collectSearchRules();
    
    if (rules.length === 0) {
        return;
    }
    
    const resultsContainer = document.getElementById('search-results-container');
    addLoader(resultsContainer);
    
    try {
        const response = await fetch('/api/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                rules: rules,
                page: page,
                per_page: 50
            })
        });
        
        const result = await response.json();
        removeLoader(resultsContainer);
        
        if (result.error) {
            showMessage(resultsContainer, result.error, 'danger');
            return;
        }
        
        displaySearchResults(result);
        
    } catch (error) {
        removeLoader(resultsContainer);
        showMessage(resultsContainer, '搜索失败: ' + error.message, 'danger');
    }
}

async function exportSearchResults() {
    const rules = collectSearchRules();
    
    if (rules.length === 0) {
        alert('请先执行搜索');
        return;
    }
    
    try {
        const response = await fetch('/api/search/export', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ rules: rules })
        });
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = 'search_results.csv';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            const result = await response.json();
            alert('导出失败: ' + (result.error || '未知错误'));
        }
        
    } catch (error) {
        alert('导出失败: ' + error.message);
    }
}

async function showFieldStatistics(fieldName) {
    try {
        const response = await fetch(`/api/search/statistics/${encodeURIComponent(fieldName)}`);
        const result = await response.json();
        
        if (result.error) {
            alert('获取字段统计失败: ' + result.error);
            return;
        }
        
        // 创建模态框显示统计信息
        const modalHtml = `
            <div class="modal fade" id="fieldStatsModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Field Statistics: ${fieldName}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            ${formatFieldStatistics(result.statistics)}
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // 移除已存在的模态框
        const existingModal = document.getElementById('fieldStatsModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // 添加新模态框
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // 显示模态框
        const modal = new bootstrap.Modal(document.getElementById('fieldStatsModal'));
        modal.show();
        
    } catch (error) {
        alert('获取字段统计失败: ' + error.message);
    }
}

function formatFieldStatistics(stats) {
    let html = '<div class="row">';
    
    // Basic Statistics
    html += `
        <div class="col-md-6">
            <h6>Basic Information</h6>
            <ul class="list-group list-group-flush">
                <li class="list-group-item"><strong>Total Records:</strong> ${stats.total_count || 0}</li>
                <li class="list-group-item"><strong>Non-null Records:</strong> ${stats.non_null_count || 0}</li>
                <li class="list-group-item"><strong>Null Values:</strong> ${stats.null_count || 0}</li>
                <li class="list-group-item"><strong>Unique Values:</strong> ${stats.unique_count || 0}</li>
            </ul>
        </div>
    `;
    
    // Numeric Statistics
    if (stats.min_value !== undefined) {
        html += `
            <div class="col-md-6">
                <h6>Numeric Statistics</h6>
                <ul class="list-group list-group-flush">
                    <li class="list-group-item"><strong>Min Value:</strong> ${stats.min_value}</li>
                    <li class="list-group-item"><strong>Max Value:</strong> ${stats.max_value}</li>
                    <li class="list-group-item"><strong>Average:</strong> ${stats.avg_value ? stats.avg_value.toFixed(2) : 'N/A'}</li>
                    <li class="list-group-item"><strong>Median:</strong> ${stats.median_value ? stats.median_value.toFixed(2) : 'N/A'}</li>
                </ul>
            </div>
        `;
    }
    
    // Text Length Statistics
    if (stats.min_length !== undefined) {
        html += `
            <div class="col-md-6">
                <h6>Text Length Statistics</h6>
                <ul class="list-group list-group-flush">
                    <li class="list-group-item"><strong>Min Length:</strong> ${stats.min_length}</li>
                    <li class="list-group-item"><strong>Max Length:</strong> ${stats.max_length}</li>
                    <li class="list-group-item"><strong>Average Length:</strong> ${stats.avg_length ? stats.avg_length.toFixed(2) : 'N/A'}</li>
                </ul>
            </div>
        `;
    }
    html += '</div>';
    
    // 最常见的值
    if (stats.top_values && stats.top_values.length > 0) {
        html += `
            <div class="mt-3">
                <h6>最常见的值</h6>
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>值</th>
                                <th>出现次数</th>
                            </tr>
                        </thead>
                        <tbody>
        `;
        
        stats.top_values.forEach(item => {
            html += `
                <tr>
                    <td>${item.value}</td>
                    <td>${item.count}</td>
                </tr>
            `;
        });
        
        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    return html;
}

function populateFieldStatsSelect() {
    const fieldStatsSelect = document.getElementById('field-stats-select');
    if (!fieldStatsSelect) return;
    
    fieldStatsSelect.innerHTML = '<option value="">Select field to view statistics...</option>';
    
    // 安全检查：确保columns数组存在且不为空
    if (searchEngineData.columns && searchEngineData.columns.length > 0) {
        searchEngineData.columns.forEach(column => {
            const option = document.createElement('option');
            option.value = column.name;
            option.textContent = `${column.name} (${column.type})`;
            fieldStatsSelect.appendChild(option);
        });
    }
}

function showFieldStatisticsFromSelect() {
    const fieldSelect = document.getElementById('field-stats-select');
    const fieldName = fieldSelect.value;
    
    if (!fieldName) {
        alert('Please select a field first');
        return;
    }
    
    showFieldStatistics(fieldName);
}

// === LLM 可视化解读功能 ===

async function interpretDataStatistics() {
    const button = document.getElementById('interpret-data-stats-btn');
    const interpretationDiv = document.getElementById('data-stats-interpretation');
    const contentDiv = document.getElementById('data-stats-interpretation-content');
    
    if (!globalData.dataLoaded) {
        alert('请先上传数据文件');
        return;
    }
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Analyzing...';
    button.disabled = true;
    
    try {
        const response = await fetch('/api/llm_interpret/data_statistics', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            contentDiv.innerHTML = `<div class="text-muted small mb-2">Results:</div><p class="mb-0">${result.interpretation}</p>`;
            interpretationDiv.style.display = 'block';
        } else {
            alert('LLM Analysis Failed: ' + result.error);
        }
    } catch (error) {
        console.error('LLM Analysis Error:', error);
        alert('LLM Analysis Error: ' + error.message);
    } finally {
        // 恢复按钮状态
        button.innerHTML = '<i class="fas fa-brain me-1"></i>AI Analysis';
        button.disabled = false;
    }
}

async function interpretMissingValues() {
    const button = document.getElementById('interpret-missing-values-btn');
    const interpretationDiv = document.getElementById('missing-values-interpretation');
    const contentDiv = document.getElementById('missing-values-interpretation-content');
    
    if (!globalData.dataLoaded) {
        alert('请先上传数据文件');
        return;
    }
    
    if (!globalData.vizGenerated) {
        alert('Please generate visualization charts first');
        return;
    }
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Analyzing...';
    button.disabled = true;
    
    try {
        const response = await fetch('/api/llm_interpret/missing_values', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            contentDiv.innerHTML = `<div class="text-muted small mb-2">Results:</div><p class="mb-0">${result.interpretation}</p>`;
            interpretationDiv.style.display = 'block';
        } else {
            alert('LLM Analysis Failed: ' + result.error);
        }
    } catch (error) {
        console.error('LLM Analysis Error:', error);
        alert('LLM Analysis Error: ' + error.message);
    } finally {
        // 恢复按钮状态
        button.innerHTML = '<i class="fas fa-brain me-1"></i>AI Analysis';
        button.disabled = false;
    }
}

async function interpretBoxPlots() {
    const button = document.getElementById('interpret-box-plots-btn');
    const interpretationDiv = document.getElementById('box-plots-interpretation');
    const contentDiv = document.getElementById('box-plots-interpretation-content');
    
    if (!globalData.dataLoaded) {
        alert('请先上传数据文件');
        return;
    }
    
    if (!globalData.vizGenerated) {
        alert('Please generate visualization charts first');
        return;
    }
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Analyzing...';
    button.disabled = true;
    
    try {
        const response = await fetch('/api/llm_interpret/box_plots', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            contentDiv.innerHTML = `<div class="text-muted small mb-2">Results:</div><p class="mb-0">${result.interpretation}</p>`;
            interpretationDiv.style.display = 'block';
        } else {
            alert('LLM Analysis Failed: ' + result.error);
        }
    } catch (error) {
        console.error('LLM Analysis Error:', error);
        alert('LLM Analysis Error: ' + error.message);
    } finally {
        // 恢复按钮状态
        button.innerHTML = '<i class="fas fa-brain me-1"></i>AI Analysis';
        button.disabled = false;
    }
}

// 全局变量来存储最新的异常值检测结果
let currentOutlierData = null;

async function interpretOutlierDetection() {
    const button = document.getElementById('interpret-outlier-detection-btn');
    const interpretationDiv = document.getElementById('outlier-detection-interpretation');
    const contentDiv = document.getElementById('outlier-detection-interpretation-content');
    
    if (!currentOutlierData) {
        alert('请先执行异常值检测分析');
        return;
    }
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Analyzing...';
    button.disabled = true;
    
    try {
        const response = await fetch('/api/llm_interpret/outlier_detection', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                outlier_data: currentOutlierData
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            contentDiv.innerHTML = `<div class="text-muted small mb-2">Results:</div><p class="mb-0">${result.interpretation}</p>`;
            interpretationDiv.style.display = 'block';
        } else {
            alert('LLM Analysis Failed: ' + result.error);
        }
    } catch (error) {
        console.error('LLM Analysis Error:', error);
        alert('LLM Analysis Error: ' + error.message);
    } finally {
        // 恢复按钮状态
        button.innerHTML = '<i class="fas fa-brain me-1"></i>AI Analysis';
        button.disabled = false;
    }
}

async function interpretCorrelationHeatmap() {
    const button = document.getElementById('interpret-correlation-heatmap-btn');
    const interpretationDiv = document.getElementById('correlation-heatmap-interpretation');
    const contentDiv = document.getElementById('correlation-heatmap-interpretation-content');
    
    if (!globalData.dataLoaded) {
        alert('请先上传数据文件');
        return;
    }
    
    if (!globalData.vizGenerated) {
        alert('Please generate visualization charts first');
        return;
    }
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Analyzing...';
    button.disabled = true;
    
    try {
        const response = await fetch('/api/llm_interpret/correlation_heatmap', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            contentDiv.innerHTML = `<div class="text-muted small mb-2">Results:</div><p class="mb-0">${result.interpretation}</p>`;
            interpretationDiv.style.display = 'block';
        } else {
            alert('LLM Analysis Failed: ' + result.error);
        }
    } catch (error) {
        console.error('LLM Analysis Error:', error);
        alert('LLM Analysis Error: ' + error.message);
    } finally {
        // 恢复按钮状态
        button.innerHTML = '<i class="fas fa-brain me-1"></i>AI Analysis';
        button.disabled = false;
    }
}