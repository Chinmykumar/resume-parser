/* === Global State === */
let scoreChartInstance = null;
let skillChartInstance = null;
let scoreDistChartInstance = null;
let candidatesData = [];
let lastCandidateId = null;

/* === Toast Notifications === */
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const icons = { success: 'bi-check-circle-fill', error: 'bi-x-circle-fill', info: 'bi-info-circle-fill' };
    const toast = document.createElement('div');
    toast.className = `toast-custom ${type}`;
    toast.innerHTML = `<i class="bi ${icons[type] || icons.info}"></i> ${message}`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}

/* === Loading State === */
function setLoading(show, sectionId) {
    const el = document.getElementById(sectionId);
    if (el) el.style.display = show ? 'flex' : 'none';
}

/* === Theme Toggle === */
function initTheme() {
    const saved = localStorage.getItem('theme');
    if (saved === 'light') {
        document.documentElement.setAttribute('data-bs-theme', 'light');
        document.getElementById('themeIcon').className = 'bi bi-sun-fill';
    }
}

function toggleTheme() {
    const html = document.documentElement;
    const icon = document.getElementById('themeIcon');
    const isDark = html.getAttribute('data-bs-theme') !== 'light';
    html.setAttribute('data-bs-theme', isDark ? 'light' : 'dark');
    icon.className = isDark ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    localStorage.setItem('theme', isDark ? 'light' : 'dark');
}

/* === Sidebar Mobile === */
function initSidebar() {
    document.getElementById('mobileToggle').addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('open');
    });
    document.addEventListener('click', (e) => {
        const sidebar = document.getElementById('sidebar');
        const toggle = document.getElementById('mobileToggle');
        if (window.innerWidth <= 768 &&
            !sidebar.contains(e.target) &&
            !toggle.contains(e.target)) {
            sidebar.classList.remove('open');
        }
    });
}

/* === File Upload === */
function initUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseBtn');

    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        fileInput.click();
    });

    uploadArea.addEventListener('click', () => fileInput.click());

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) handleFile(files[0]);
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) handleFile(e.target.files[0]);
    });
}

async function handleFile(file) {
    if (file.type !== 'application/pdf') {
        showToast('Please upload a PDF file', 'error');
        return;
    }
    if (file.size > 16 * 1024 * 1024) {
        showToast('File size exceeds 16MB limit', 'error');
        return;
    }

    // Show progress
    const progress = document.getElementById('uploadProgress');
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    const uploadContent = document.querySelector('.upload-content');

    uploadContent.style.display = 'none';
    progress.style.display = 'block';

    // Animate progress
    let p = 0;
    const interval = setInterval(() => {
        p = Math.min(p + Math.random() * 15, 90);
        progressBar.style.width = p + '%';
        progressText.textContent = 'Processing resume...';
    }, 300);

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch('/api/upload', { method: 'POST', body: formData });
        const data = await res.json();

        clearInterval(interval);
        progressBar.style.width = '100%';
        progressText.textContent = 'Complete!';

        if (!res.ok || data.error) {
            showToast(data.error || 'Upload failed', 'error');
            resetUpload();
            return;
        }

        showToast('Resume parsed successfully!', 'success');
        setTimeout(() => {
            resetUpload();
            displayResults(data);
        }, 800);
    } catch (err) {
        clearInterval(interval);
        showToast('Upload failed: ' + err.message, 'error');
        resetUpload();
    }
}

function resetUpload() {
    document.getElementById('uploadProgress').style.display = 'none';
    document.querySelector('.upload-content').style.display = 'block';
    document.getElementById('progressBar').style.width = '0%';
    document.getElementById('fileInput').value = '';
}

/* === Display Results === */
function displayResults(data) {
    const c = data.candidate || {};
    lastCandidateId = data.candidate_id || null;
    const section = document.getElementById('resultSection');
    const emptyState = document.getElementById('emptyState');
    section.style.display = 'block';
    if (emptyState) emptyState.style.display = 'none';

    // Profile
    document.getElementById('candidateName').textContent = c.name || 'Unknown';
    document.getElementById('candidateEmail').textContent = c.email || '—';
    document.getElementById('candidatePhone').textContent = c.phone || '—';

    // Skills
    const skillsContainer = document.getElementById('skillsContainer');
    skillsContainer.innerHTML = '';
    (data.skills_detected || []).forEach(s => {
        const tag = document.createElement('span');
        tag.className = 'skill-tag';
        tag.innerHTML = `<i class="bi bi-check-circle-fill"></i> ${s}`;
        skillsContainer.appendChild(tag);
    });

    // Education
    fillInfoList('educationList', c.education);
    // Organizations
    fillInfoList('orgsList', c.organizations);
    // Experience
    fillInfoList('expList', c.experience);
    // Locations
    fillInfoList('locList', c.locations);

    // Text Preview
    document.getElementById('textPreview').textContent = c.resume_text || '';

    // Score Chart
    document.getElementById('scoreValue').textContent = '0%';
    updateScoreChart(0);

    // Scroll to results
    section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function fillInfoList(id, data) {
    const list = document.getElementById(id);
    list.innerHTML = '';
    if (!data) {
        list.innerHTML = '<li class="text-muted">No data found</li>';
        return;
    }
    let items = typeof data === 'string' ? data.split(';').filter(Boolean) : data;
    if (items.length === 0) {
        list.innerHTML = '<li class="text-muted">No data found</li>';
        return;
    }
    items.forEach(item => {
        const li = document.createElement('li');
        li.textContent = item.trim();
        list.appendChild(li);
    });
}

/* === Score Chart === */
function updateScoreChart(score) {
    const ctx = document.getElementById('scoreChart').getContext('2d');
    if (scoreChartInstance) scoreChartInstance.destroy();

    scoreChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [score, 100 - score],
                backgroundColor: ['#38BDF8', '#1E293B'],
                borderWidth: 0,
                cutout: '75%'
            }]
        },
        options: {
            responsive: false,
            maintainAspectRatio: false,
            plugins: {
                tooltip: { enabled: false },
                legend: { display: false }
            }
        }
    });

    document.getElementById('scoreValue').textContent = score + '%';
}

/* === Calculate Score === */
function initScoreCalc() {
    document.getElementById('calcScoreBtn').addEventListener('click', async () => {
        const jd = document.getElementById('jobDesc').value.trim();
        if (!jd) {
            showToast('Please enter a job description', 'info');
            return;
        }

        const btn = document.getElementById('calcScoreBtn');
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Calculating...';

        try {
            const candidateId = lastCandidateId || 1;
        const res = await fetch(`/api/score/${candidateId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ job_description: jd })
            });
            const data = await res.json();
            updateScoreChart(data.score || 0);
        } catch (err) {
            showToast('Score calculation failed', 'error');
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<i class="bi bi-calculator"></i> Calculate Score';
        }
    });
}

/* === Dashboard Functions === */
async function loadAnalytics() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();

        animateCounter('totalResumes', data.total_resumes || 0);
        animateCounter('avgScore', data.avg_score || 0);
        document.getElementById('topCandidate').textContent = data.top_candidate ? data.top_candidate.name || '—' : '—';
        document.getElementById('topSkill').textContent = data.most_common_skill || '—';

        // Skill distribution chart
        if (data.skill_distribution && Object.keys(data.skill_distribution).length > 0) {
            renderSkillChart(data.skill_distribution);
        }
    } catch (err) {
        console.error('Analytics load failed:', err);
    }
}

function animateCounter(id, target) {
    const el = document.getElementById(id);
    const isFloat = target % 1 !== 0;
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 40));
    const interval = setInterval(() => {
        current = Math.min(current + step, target);
        el.textContent = isFloat ? current.toFixed(1) : Math.floor(current);
        if (current >= target) clearInterval(interval);
    }, 30);
}

function renderSkillChart(distribution) {
    const ctx = document.getElementById('skillChart').getContext('2d');
    if (skillChartInstance) skillChartInstance.destroy();

    const labels = Object.keys(distribution).slice(0, 8);
    const values = Object.values(distribution).slice(0, 8);
    const colors = ['#38BDF8', '#818CF8', '#22C55E', '#FBBF24', '#F472B6', '#A78BFA', '#FB923C', '#34D399'];

    skillChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: colors,
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { color: '#94A3B8', font: { size: 11, family: 'Inter' } }
                }
            }
        }
    });
}

async function loadCandidates() {
    setLoading(true, 'loadingSpinner');
    document.getElementById('emptyTableState').style.display = 'none';
    document.getElementById('tableSection').style.display = 'none';

    try {
        const sortBy = document.getElementById('sortSelect')?.value || 'timestamp';
        const res = await fetch(`/api/candidates?sort_by=${sortBy}&sort_order=DESC`);
        const data = await res.json();
        candidatesData = data.candidates || [];
        renderTable(candidatesData);
    } catch (err) {
        showToast('Failed to load candidates', 'error');
    } finally {
        setLoading(false, 'loadingSpinner');
    }
}

function renderTable(candidates) {
    const tbody = document.getElementById('tableBody');
    const tableSection = document.getElementById('tableSection');
    const emptyState = document.getElementById('emptyTableState');

    if (!candidates || candidates.length === 0) {
        tableSection.style.display = 'none';
        emptyState.style.display = 'block';
        return;
    }

    emptyState.style.display = 'none';
    tableSection.style.display = 'block';
    tbody.innerHTML = '';

    candidates.forEach(c => {
        const skills = (c.skills || '').split(',').filter(Boolean).slice(0, 4);
        const score = c.score || 0;
        const scoreClass = score >= 70 ? 'score-high' : score >= 40 ? 'score-mid' : 'score-low';
        const date = c.timestamp ? new Date(c.timestamp + 'Z').toLocaleDateString() : '—';

        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${c.name || 'Unknown'}</strong></td>
            <td class="text-muted">${c.email || '—'}</td>
            <td>
                <div class="skills-container" style="gap:0.25rem;">
                    ${skills.map(s => `<span class="skill-tag" style="font-size:0.7rem;padding:0.2rem 0.5rem;">${s.trim()}</span>`).join('')}
                    ${(c.skills || '').split(',').length > 4 ? `<span class="skill-tag" style="font-size:0.7rem;padding:0.2rem 0.5rem;">+${(c.skills || '').split(',').length - 4}</span>` : ''}
                </div>
            </td>
            <td><span class="score-badge ${scoreClass}">${score}%</span></td>
            <td class="text-muted">${date}</td>
            <td>
                <button class="btn btn-sm btn-outline-accent preview-btn" data-id="${c.id}">
                    <i class="bi bi-eye"></i>
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });

    // Preview buttons
    document.querySelectorAll('.preview-btn').forEach(btn => {
        btn.addEventListener('click', () => openPreview(btn.dataset.id));
    });

    // Score distribution chart
    renderScoreDistChart(candidates);
}

function renderScoreDistChart(candidates) {
    const ctx = document.getElementById('scoreDistChart').getContext('2d');
    if (scoreDistChartInstance) scoreDistChartInstance.destroy();

    const ranges = [0, 0, 0, 0, 0];
    candidates.forEach(c => {
        const s = c.score || 0;
        if (s >= 80) ranges[4]++;
        else if (s >= 60) ranges[3]++;
        else if (s >= 40) ranges[2]++;
        else if (s >= 20) ranges[1]++;
        else ranges[0]++;
    });

    scoreDistChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['0-20', '21-40', '41-60', '61-80', '81-100'],
            datasets: [{
                label: 'Candidates',
                data: ranges,
                backgroundColor: ['#EF4444', '#F97316', '#FBBF24', '#22C55E', '#38BDF8'],
                borderRadius: 6,
                borderSkipped: false
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { stepSize: 1, color: '#94A3B8' },
                    grid: { color: 'rgba(148, 163, 184, 0.1)' }
                },
                x: {
                    ticks: { color: '#94A3B8' },
                    grid: { display: false }
                }
            }
        }
    });
}

async function openPreview(id) {
    try {
        const res = await fetch(`/api/candidates/${id}`);
        const data = await res.json();
        const c = data.candidate || {};

        document.getElementById('modalName').textContent = c.name || 'Unknown';
        document.getElementById('modalEmail').textContent = c.email || '—';
        document.getElementById('modalPhone').textContent = c.phone || '—';
        document.getElementById('modalScore').textContent = (c.score || 0) + '%';

        const skillsContainer = document.getElementById('modalSkills');
        skillsContainer.innerHTML = '';
        (c.skills || '').split(',').filter(Boolean).forEach(s => {
            const tag = document.createElement('span');
            tag.className = 'skill-tag';
            tag.innerHTML = `<i class="bi bi-check-circle-fill"></i> ${s.trim()}`;
            skillsContainer.appendChild(tag);
        });

        document.getElementById('modalText').textContent = c.resume_text || 'No text extracted';

        const modal = new bootstrap.Modal(document.getElementById('resumeModal'));
        modal.show();
    } catch (err) {
        showToast('Failed to load candidate details', 'error');
    }
}

/* === Ranking === */
async function rankCandidates() {
    const jd = document.getElementById('jobDescRank').value.trim();
    if (!jd) {
        showToast('Please enter a job description', 'info');
        return;
    }

    const btn = document.getElementById('rankBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Ranking...';

    try {
        const res = await fetch('/api/score', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_description: jd, sort_by: 'score', sort_order: 'DESC' })
        });
        const data = await res.json();
        candidatesData = data.candidates || [];
        renderTable(candidatesData);
        showToast('Candidates ranked by match score', 'success');
    } catch (err) {
        showToast('Ranking failed', 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-sort-numeric-down"></i> Rank';
    }
}

/* === Search & Filter === */
function initSearch() {
    let timeout;
    document.getElementById('searchInput').addEventListener('input', (e) => {
        clearTimeout(timeout);
        timeout = setTimeout(() => performSearch(), 300);
    });

    document.getElementById('scoreFilter').addEventListener('input', (e) => {
        document.getElementById('scoreFilterLabel').textContent = e.target.value + '%';
        performSearch();
    });

    document.getElementById('sortSelect').addEventListener('change', () => loadCandidates());
}

async function performSearch() {
    const query = document.getElementById('searchInput').value.trim();
    const minScore = document.getElementById('scoreFilter').value;

    if (!query && minScore == 0) {
        loadCandidates();
        return;
    }

    setLoading(true, 'loadingSpinner');
    try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(query)}&min_score=${minScore}`);
        const data = await res.json();
        candidatesData = data.candidates || [];
        renderTable(candidatesData);
    } catch (err) {
        showToast('Search failed', 'error');
    } finally {
        setLoading(false, 'loadingSpinner');
    }
}

/* === Export CSV === */
async function exportCSV() {
    try {
        const res = await fetch('/api/export/csv');
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'candidates_export.csv';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        showToast('CSV exported successfully', 'success');
    } catch (err) {
        showToast('Export failed', 'error');
    }
}

/* === Init Page === */
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();

    document.getElementById('themeToggle').addEventListener('click', toggleTheme);

    const isDashboard = window.location.pathname.includes('dashboard');

    if (isDashboard) {
        loadAnalytics();
        loadCandidates();
        initSearch();
        document.getElementById('rankBtn').addEventListener('click', rankCandidates);
        document.getElementById('clearRankBtn').addEventListener('click', () => {
            document.getElementById('jobDescRank').value = '';
            loadCandidates();
        });
        document.getElementById('exportCsvBtn').addEventListener('click', exportCSV);
    } else {
        initUpload();
        initScoreCalc();
    }
});
