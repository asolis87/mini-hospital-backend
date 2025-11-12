/**
 * Hospital Admin Dashboard Application
 * Handles authentication, API calls, and data visualization
 */

// Global state
let state = {
    apiUrl: null,
    jwtToken: null,
    rawData: {
        overview: null,
        diseases: null,
        medications: null
    },
    filters: {
        minAge: null,
        maxAge: null
    },
    charts: {
        diseases: null,
        sex: null,
        medications: null
    }
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Check if we have stored credentials
    const storedApiUrl = localStorage.getItem('apiUrl');
    const storedToken = localStorage.getItem('jwtToken');
    
    if (storedApiUrl && storedToken) {
        state.apiUrl = storedApiUrl;
        state.jwtToken = storedToken;
        showDashboard();
        loadDashboardData();
    }
    
    // Setup login form handler
    document.getElementById('loginForm').addEventListener('submit', handleLogin);
});

/**
 * Handle login form submission
 */
async function handleLogin(e) {
    e.preventDefault();
    
    const apiUrl = document.getElementById('apiUrl').value.trim();
    const jwtToken = document.getElementById('jwtToken').value.trim();
    
    // Validate inputs
    if (!apiUrl || !jwtToken) {
        showLoginError('Por favor completa todos los campos');
        return;
    }
    
    // Store credentials
    state.apiUrl = apiUrl;
    state.jwtToken = jwtToken;
    
    // Save to localStorage
    localStorage.setItem('apiUrl', apiUrl);
    localStorage.setItem('jwtToken', jwtToken);
    
    // Test the connection by loading data
    try {
        showLoadingState();
        await loadDashboardData();
        showDashboard();
    } catch (error) {
        showLoginError(`Error de autenticación: ${error.message}`);
        hideLoadingState();
        // Clear stored credentials if auth fails
        localStorage.removeItem('apiUrl');
        localStorage.removeItem('jwtToken');
    }
}

/**
 * Logout and clear session
 */
function logout() {
    // Clear state
    state.apiUrl = null;
    state.jwtToken = null;
    state.rawData = { overview: null, diseases: null, medications: null };
    
    // Clear localStorage
    localStorage.removeItem('apiUrl');
    localStorage.removeItem('jwtToken');
    
    // Destroy charts
    if (state.charts.diseases) state.charts.diseases.destroy();
    if (state.charts.sex) state.charts.sex.destroy();
    if (state.charts.medications) state.charts.medications.destroy();
    
    // Reset UI
    document.getElementById('loginSection').style.display = 'block';
    document.getElementById('dashboardSection').classList.remove('active');
    document.getElementById('apiUrl').value = '';
    document.getElementById('jwtToken').value = '';
}

/**
 * Show dashboard section
 */
function showDashboard() {
    document.getElementById('loginSection').style.display = 'none';
    document.getElementById('dashboardSection').classList.add('active');
    hideLoadingState();
}

/**
 * Show/hide loading state
 */
function showLoadingState() {
    document.getElementById('loadingState').style.display = 'block';
}

function hideLoadingState() {
    document.getElementById('loadingState').style.display = 'none';
}

/**
 * Show login error message
 */
function showLoginError(message) {
    const errorDiv = document.getElementById('loginError');
    errorDiv.innerHTML = `<div class="error-message">${message}</div>`;
    setTimeout(() => {
        errorDiv.innerHTML = '';
    }, 5000);
}

/**
 * Show dashboard message (error or success)
 */
function showDashboardMessage(message, type = 'error') {
    const messagesDiv = document.getElementById('dashboardMessages');
    const className = type === 'error' ? 'error-message' : 'success-message';
    messagesDiv.innerHTML = `<div class="${className}">${message}</div>`;
    
    setTimeout(() => {
        messagesDiv.innerHTML = '';
    }, 5000);
}

/**
 * Make authenticated API call
 */
async function apiCall(endpoint) {
    const url = `${state.apiUrl}${endpoint}`;
    
    const response = await fetch(url, {
        method: 'GET',
        headers: {
            'Authorization': `Bearer ${state.jwtToken}`,
            'Content-Type': 'application/json'
        }
    });
    
    if (!response.ok) {
        if (response.status === 401 || response.status === 403) {
            throw new Error('No autorizado. Verifica tu token JWT.');
        }
        throw new Error(`Error ${response.status}: ${response.statusText}`);
    }
    
    return await response.json();
}

/**
 * Load all dashboard data
 */
async function loadDashboardData() {
    try {
        showLoadingState();
        
        // Fetch all metrics in parallel
        const [overview, diseases, medications] = await Promise.all([
            apiCall('/admin/metrics/overview'),
            apiCall('/admin/metrics/diseases'),
            apiCall('/admin/metrics/medications')
        ]);
        
        // Store raw data
        state.rawData.overview = overview;
        state.rawData.diseases = diseases;
        state.rawData.medications = medications;
        
        // Render dashboard
        renderDashboard();
        
        hideLoadingState();
        showDashboardMessage('Datos cargados exitosamente', 'success');
    } catch (error) {
        console.error('Error loading dashboard data:', error);
        showDashboardMessage(`Error al cargar datos: ${error.message}`, 'error');
        throw error;
    }
}

/**
 * Render dashboard with current data
 */
function renderDashboard() {
    const { overview, diseases, medications } = state.rawData;
    
    // Apply filters if set
    const filteredOverview = applyFiltersToOverview(overview);
    
    // Update KPIs
    updateKPIs(filteredOverview);
    
    // Render charts
    renderDiseasesChart(filteredOverview.top_diseases || []);
    renderSexChart(filteredOverview.counts_by_sex || {});
    renderMedicationsChart(medications);
}

/**
 * Apply age filters to overview data
 */
function applyFiltersToOverview(overview) {
    // Note: In a real implementation, you'd need to pass filters to the backend
    // For this demo, we'll just work with the overview data we have
    // The filtering would ideally happen server-side
    return overview;
}

/**
 * Update KPI cards
 */
function updateKPIs(overview) {
    document.getElementById('kpiTotalPatients').textContent = 
        overview.total_patients?.toLocaleString() || '0';
    
    document.getElementById('kpiAvgBmi').textContent = 
        overview.avg_bmi?.toFixed(1) || '0.0';
    
    document.getElementById('kpiAvgAge').textContent = 
        overview.avg_age_years?.toFixed(1) || '0.0';
}

/**
 * Render diseases bar chart
 */
function renderDiseasesChart(topDiseases) {
    const ctx = document.getElementById('diseasesChart');
    
    // Destroy existing chart
    if (state.charts.diseases) {
        state.charts.diseases.destroy();
    }
    
    // Take top 10
    const top10 = topDiseases.slice(0, 10);
    
    state.charts.diseases = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: top10.map(d => d.name),
            datasets: [{
                label: 'Número de Pacientes',
                data: top10.map(d => d.count),
                backgroundColor: 'rgba(102, 126, 234, 0.8)',
                borderColor: 'rgba(102, 126, 234, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}

/**
 * Render sex distribution pie chart
 */
function renderSexChart(countsBySex) {
    const ctx = document.getElementById('sexChart');
    
    // Destroy existing chart
    if (state.charts.sex) {
        state.charts.sex.destroy();
    }
    
    const labels = Object.keys(countsBySex);
    const data = Object.values(countsBySex);
    
    const sexLabels = {
        'M': 'Masculino',
        'F': 'Femenino',
        'X': 'No Binario'
    };
    
    state.charts.sex = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels.map(l => sexLabels[l] || l),
            datasets: [{
                data: data,
                backgroundColor: [
                    'rgba(102, 126, 234, 0.8)',
                    'rgba(237, 100, 166, 0.8)',
                    'rgba(155, 81, 224, 0.8)'
                ],
                borderColor: [
                    'rgba(102, 126, 234, 1)',
                    'rgba(237, 100, 166, 1)',
                    'rgba(155, 81, 224, 1)'
                ],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

/**
 * Render medications bar chart
 */
function renderMedicationsChart(medicationsData) {
    const ctx = document.getElementById('medicationsChart');
    
    // Destroy existing chart
    if (state.charts.medications) {
        state.charts.medications.destroy();
    }
    
    // Convert medications object to array and sort by count
    const medicationsArray = Object.entries(medicationsData.medications || {})
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 10);
    
    state.charts.medications = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: medicationsArray.map(m => m.name),
            datasets: [{
                label: 'Número de Pacientes',
                data: medicationsArray.map(m => m.count),
                backgroundColor: 'rgba(237, 100, 166, 0.8)',
                borderColor: 'rgba(237, 100, 166, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',  // Horizontal bar chart
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}

/**
 * Apply filters and refresh dashboard
 */
async function applyFilters() {
    const minAge = document.getElementById('minAge').value;
    const maxAge = document.getElementById('maxAge').value;
    
    state.filters.minAge = minAge ? parseInt(minAge) : null;
    state.filters.maxAge = maxAge ? parseInt(maxAge) : null;
    
    // Note: In a production app, you'd send these filters to the backend
    // For now, we'll just show a message
    showDashboardMessage(
        `Filtros aplicados: Edad ${minAge || 'cualquier'} - ${maxAge || 'cualquier'}. ` +
        `Nota: El filtrado completo requiere implementación server-side.`,
        'success'
    );
    
    // In a real implementation, you would:
    // await loadDashboardData(); // with filters as query params
}

/**
 * Clear filters and refresh dashboard
 */
async function clearFilters() {
    document.getElementById('minAge').value = '';
    document.getElementById('maxAge').value = '';
    
    state.filters.minAge = null;
    state.filters.maxAge = null;
    
    showDashboardMessage('Filtros eliminados', 'success');
    
    // Refresh with no filters
    await loadDashboardData();
}

