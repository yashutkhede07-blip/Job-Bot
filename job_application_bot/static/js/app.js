/*
   Antigravity Apply UI Controller.
   Uses Fetch API to communicate with FastAPI REST endpoints.
*/

document.addEventListener("DOMContentLoaded", () => {
    // DOM Elements
    const statTotalJobs = document.getElementById("stat-total-jobs");
    const statEmailsSent = document.getElementById("stat-emails-sent");
    const statDuplicates = document.getElementById("stat-duplicates");
    const statFailed = document.getElementById("stat-failed");
    
    const importForm = document.getElementById("import-form");
    const csvFileInput = document.getElementById("csv-file");
    const fileNameLabel = document.getElementById("file-name-label");
    const btnImportDefault = document.getElementById("btn-import-default");
    
    const runnerForm = document.getElementById("runner-form");
    const btnRun = document.getElementById("btn-run");
    
    const searchJobsInput = document.getElementById("search-jobs-table");
    const btnRefreshJobs = document.getElementById("btn-refresh-jobs");
    const tableJobsBody = document.querySelector("#table-jobs tbody");
    
    const searchLogsInput = document.getElementById("search-logs-table");
    const btnRefreshLogs = document.getElementById("btn-refresh-logs");
    const tableLogsBody = document.querySelector("#table-logs tbody");
    
    const toast = document.getElementById("toast");
    const tabButtons = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");

    let chartInstance = null;

    // Toast notification helper
    function showToast(message, type = "success") {
        toast.className = `toast ${type}`;
        toast.textContent = message;
        toast.classList.remove("hidden");
        setTimeout(() => {
            toast.classList.add("hidden");
        }, 4000);
    }

    // Tab Switching
    tabButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetTab = btn.getAttribute("data-tab");
            
            tabButtons.forEach(b => b.classList.remove("active"));
            tabContents.forEach(c => c.classList.remove("active"));
            
            btn.classList.add("active");
            document.getElementById(targetTab).classList.add("active");
        });
    });

    // File input label update
    csvFileInput.addEventListener("change", (e) => {
        const file = e.target.files[0];
        if (file) {
            fileNameLabel.textContent = `Selected: ${file.name}`;
        }
    });

    // Refresh metrics and update Chart.js
    async function loadStats() {
        try {
            const response = await fetch("/api/stats");
            if (!response.ok) throw new Error("Failed to load statistics.");
            const data = await response.json();
            
            // Set cards
            statTotalJobs.textContent = data.total_jobs_found;
            statEmailsSent.textContent = data.emails_sent;
            statDuplicates.textContent = data.duplicate_applications;
            statFailed.textContent = data.failed_applications;
            
            // Render Chart
            renderChart(data.daily_statistics);
        } catch (error) {
            console.error(error);
            showToast("Failed to fetch dashboard metrics.", "error");
        }
    }

    // Chart.js renderer
    function renderChart(dailyStats) {
        const ctx = document.getElementById("dispatch-chart").getContext("2d");
        
        const labels = Object.keys(dailyStats);
        const values = Object.values(dailyStats);
        
        if (labels.length === 0) {
            labels.push(new Date().toISOString().split('T')[0]);
            values.push(0);
        }
        
        if (chartInstance) {
            chartInstance.destroy();
        }
        
        chartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Applications Triggered',
                    data: values,
                    borderColor: '#8b5cf6',
                    backgroundColor: 'rgba(139, 92, 246, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.3,
                    pointBackgroundColor: '#4f46e5',
                    pointBorderColor: '#ffffff',
                    pointRadius: 5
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
                    x: {
                        grid: {
                            color: 'rgba(255, 255, 255, 0.05)'
                        },
                        ticks: {
                            color: '#9ca3af',
                            font: {
                                family: 'Outfit'
                            }
                        }
                    },
                    y: {
                        grid: {
                            color: 'rgba(255, 255, 255, 0.05)'
                        },
                        ticks: {
                            color: '#9ca3af',
                            font: {
                                family: 'Outfit'
                            },
                            stepSize: 1
                        },
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Load Job listing table
    async function loadJobs() {
        try {
            // Fetch default active job list (unfiltered on UI loading)
            const response = await fetch("/api/jobs?hours=168"); // Load within past week by default
            if (!response.ok) throw new Error("Failed to load jobs list.");
            const jobs = await response.json();
            
            tableJobsBody.innerHTML = "";
            
            if (jobs.length === 0) {
                tableJobsBody.innerHTML = `<tr><td colspan="7" class="td-center">No jobs found in database. Please import CSV.</td></tr>`;
                return;
            }
            
            jobs.forEach(job => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td class="font-semibold" title="${job.title}">${job.title}</td>
                    <td title="${job.company}">${job.company}</td>
                    <td title="${job.location || 'N/A'}">${job.location || 'N/A'}</td>
                    <td>${job.remote_type || 'N/A'}</td>
                    <td title="${job.recruiter_name || 'N/A'} (${job.recruiter_email})">
                        ${job.recruiter_name || 'Recruiter'}
                    </td>
                    <td>${new Date(job.posted_time).toLocaleString()}</td>
                    <td>
                        ${job.job_url ? `<a href="${job.job_url}" target="_blank" class="cell-url"><i class="fa-solid fa-up-right-from-square"></i> Open</a>` : 'N/A'}
                    </td>
                `;
                tableJobsBody.appendChild(tr);
            });
        } catch (error) {
            console.error(error);
            showToast("Failed to fetch jobs listing.", "error");
        }
    }

    // Load Application Log table
    async function loadLogs() {
        try {
            const response = await fetch("/api/applications");
            if (!response.ok) throw new Error("Failed to load application history.");
            const logs = await response.json();
            
            tableLogsBody.innerHTML = "";
            
            if (logs.length === 0) {
                tableLogsBody.innerHTML = `<tr><td colspan="6" class="td-center">No logs generated. Run assistant.</td></tr>`;
                return;
            }
            
            logs.forEach(log => {
                const tr = document.createElement("tr");
                let badgeClass = "badge-dryrun";
                if (log.status === "Success") badgeClass = "badge-success";
                if (log.status === "Failed") badgeClass = "badge-failed";
                if (log.status === "Skipped") badgeClass = "badge-skipped";
                
                tr.innerHTML = `
                    <td>${log.applied_at}</td>
                    <td title="${log.recruiter_email}">${log.recruiter_email}</td>
                    <td title="${log.job_title}">${log.job_title}</td>
                    <td title="${log.company}">${log.company}</td>
                    <td><span class="badge ${badgeClass}">${log.status}</span></td>
                    <td title="${log.error_message || 'OK'}">${log.error_message || 'Success'}</td>
                `;
                tableLogsBody.appendChild(tr);
            });
        } catch (error) {
            console.error(error);
            showToast("Failed to fetch dispatch logs.", "error");
        }
    }

    // Import file submit handler
    importForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const file = csvFileInput.files[0];
        if (!file) {
            showToast("Please choose a CSV file to upload.", "error");
            return;
        }
        
        const formData = new FormData();
        formData.append("file", file);
        
        try {
            showToast("Uploading and parsing file...", "info");
            const response = await fetch("/api/jobs/import", {
                method: "POST",
                body: formData
            });
            const res = await response.json();
            if (!response.ok) throw new Error(res.detail || "Parse failed.");
            
            showToast(res.message);
            fileNameLabel.textContent = "";
            importForm.reset();
            
            // Refresh
            loadStats();
            loadJobs();
        } catch (error) {
            console.error(error);
            showToast(error.message, "error");
        }
    });

    // Import default fallback jobs
    btnImportDefault.addEventListener("click", async () => {
        try {
            showToast("Importing default CSV records...", "info");
            const response = await fetch("/api/jobs/import", {
                method: "POST"
            });
            const res = await response.json();
            if (!response.ok) throw new Error(res.detail || "Default loading failed.");
            
            showToast(res.message);
            loadStats();
            loadJobs();
        } catch (error) {
            console.error(error);
            showToast(error.message, "error");
        }
    });

    // Run applications button click
    runnerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const title = document.getElementById("filter-title").value;
        const empType = document.getElementById("filter-type").value;
        const location = document.getElementById("filter-location").value;
        const experience = document.getElementById("filter-experience").value;
        const remote = document.getElementById("filter-remote").value;
        const hours = document.getElementById("filter-hours").value;
        const dryRun = document.getElementById("settings-dryrun").checked;
        const retries = document.getElementById("settings-retries").value;
        
        const url = `/api/apply/run?title=${encodeURIComponent(title)}&emp_type=${encodeURIComponent(empType)}&location=${encodeURIComponent(location)}&experience=${encodeURIComponent(experience)}&remote=${encodeURIComponent(remote)}&hours=${hours}&dry_run=${dryRun}&max_retries=${retries}`;
        
        try {
            btnRun.disabled = true;
            btnRun.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Triggering Runner...`;
            
            const response = await fetch(url, {
                method: "POST"
            });
            const res = await response.json();
            if (!response.ok) throw new Error(res.detail || "Trigger failed.");
            
            showToast(res.message);
            
            // Refresh after a short delay to let background jobs log progress
            setTimeout(() => {
                loadStats();
                loadLogs();
                btnRun.disabled = false;
                btnRun.innerHTML = `<i class="fa-solid fa-play"></i> Trigger Automation Run`;
            }, 1500);
            
        } catch (error) {
            console.error(error);
            showToast(error.message, "error");
            btnRun.disabled = false;
            btnRun.innerHTML = `<i class="fa-solid fa-play"></i> Trigger Automation Run`;
        }
    });

    // Locally filter Jobs Table
    searchJobsInput.addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().strip();
        const rows = tableJobsBody.querySelectorAll("tr");
        
        rows.forEach(row => {
            if (row.cells.length < 2) return; // Skip empty rows
            const text = row.textContent.toLowerCase();
            if (text.includes(query)) {
                row.style.display = "";
            } else {
                row.style.display = "none";
            }
        });
    });

    // Locally filter Logs Table
    searchLogsInput.addEventListener("input", (e) => {
        const query = e.target.value.toLowerCase().strip();
        const rows = tableLogsBody.querySelectorAll("tr");
        
        rows.forEach(row => {
            if (row.cells.length < 2) return; // Skip empty rows
            const text = row.textContent.toLowerCase();
            if (text.includes(query)) {
                row.style.display = "";
            } else {
                row.style.display = "none";
            }
        });
    });

    // Manual refresh buttons
    btnRefreshJobs.addEventListener("click", () => {
        loadJobs();
        showToast("Jobs list reloaded.", "info");
    });
    
    btnRefreshLogs.addEventListener("click", () => {
        loadLogs();
        showToast("Dispatch logs reloaded.", "info");
    });

    // Initial page load
    loadStats();
    loadJobs();
    loadLogs();
});

// Helper polyfill
String.prototype.strip = function() {
    return this.replace(/^\s+|\s+$/g, '');
};
