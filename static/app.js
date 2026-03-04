/**
 * ATS Intelligence & Scoring Agent — Frontend Logic
 * Handles file upload, API communication, and results rendering.
 */

// ── DOM references ──────────────────────────────────────────────────────────
const uploadZone = document.getElementById('uploadZone');
const resumeInput = document.getElementById('resumeInput');
const jobUrl = document.getElementById('jobUrl');
const analyzeBtn = document.getElementById('analyzeBtn');
const loadingOverlay = document.getElementById('loadingOverlay');
const resultsSection = document.getElementById('resultsSection');
const errorToast = document.getElementById('errorToast');
const filenameEl = document.getElementById('filenameText');
const apiStatusEl = document.getElementById('apiStatus');
const jdPasteToggle = document.getElementById('jdPasteToggle');
const jdPasteSection = document.getElementById('jdPasteSection');
const jdTextarea = document.getElementById('jdTextarea');

let selectedFile = null;

// ── JD paste toggle ─────────────────────────────────────────────────────────
jdPasteToggle.addEventListener('click', () => {
    jdPasteSection.classList.toggle('open');
});

// ── API health check ────────────────────────────────────────────────────────
(async function checkHealth() {
    try {
        const res = await fetch('/api/health');
        const data = await res.json();
        apiStatusEl.textContent = data.engine ? '🤗 ' + data.engine : 'Ready';
    } catch {
        apiStatusEl.textContent = 'Server unavailable';
    }
})();

// ── File upload handling ────────────────────────────────────────────────────
uploadZone.addEventListener('click', () => resumeInput.click());
uploadZone.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        resumeInput.click();
    }
});

// Drag and drop
uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.classList.remove('drag-over');
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].name.toLowerCase().endsWith('.pdf')) {
        setFile(files[0]);
    } else {
        showError('Please upload a PDF file.');
    }
});

resumeInput.addEventListener('change', () => {
    if (resumeInput.files.length > 0) {
        setFile(resumeInput.files[0]);
    }
});

function setFile(file) {
    selectedFile = file;
    filenameEl.textContent = file.name;
    uploadZone.classList.add('has-file');
    validateInputs();
}

// ── URL input validation ────────────────────────────────────────────────────
jobUrl.addEventListener('input', validateInputs);

function validateInputs() {
    const hasFile = selectedFile !== null;
    const hasUrl = jobUrl.value.trim().length > 0;
    analyzeBtn.disabled = !(hasFile && hasUrl);
}

// ── Analysis submission ─────────────────────────────────────────────────────
analyzeBtn.addEventListener('click', async () => {
    if (!selectedFile || !jobUrl.value.trim()) return;

    // Show loading
    loadingOverlay.classList.add('active');
    resultsSection.classList.remove('active');
    analyzeBtn.disabled = true;

    // Animate loading steps
    animateLoadingSteps();

    // Build form data
    const formData = new FormData();
    formData.append('resume', selectedFile);
    formData.append('job_url', jobUrl.value.trim());
    formData.append('jd_text', jdTextarea.value.trim());

    try {
        const res = await fetch('/api/analyze', {
            method: 'POST',
            body: formData,
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || `Server error (${res.status})`);
        }

        const report = await res.json();
        renderResults(report);
    } catch (err) {
        showError(err.message || 'Analysis failed. Please try again.');
    } finally {
        loadingOverlay.classList.remove('active');
        resetLoadingSteps();
        validateInputs();
    }
});

// ── Loading step animation ──────────────────────────────────────────────────
function animateLoadingSteps() {
    const steps = ['step1', 'step2', 'step3', 'step4'];
    const delays = [0, 2000, 5000, 9000];

    steps.forEach((id, i) => {
        setTimeout(() => {
            const el = document.getElementById(id);
            if (!el) return;
            el.classList.add('active');
            el.querySelector('.step-icon').textContent = '◉';

            // Mark previous as done
            if (i > 0) {
                const prev = document.getElementById(steps[i - 1]);
                prev.classList.remove('active');
                prev.classList.add('done');
                prev.querySelector('.step-icon').textContent = '✓';
            }
        }, delays[i]);
    });
}

function resetLoadingSteps() {
    ['step1', 'step2', 'step3', 'step4'].forEach((id) => {
        const el = document.getElementById(id);
        el.classList.remove('active', 'done');
        el.querySelector('.step-icon').textContent = '○';
    });
}

// ── Error toast ─────────────────────────────────────────────────────────────
function showError(msg) {
    errorToast.textContent = '⚠️ ' + msg;
    errorToast.classList.add('active');
    setTimeout(() => errorToast.classList.remove('active'), 6000);
}

// ═══════════════════════════════════════════════════════════════════════════
// RESULTS RENDERING
// ═══════════════════════════════════════════════════════════════════════════

function renderResults(report) {
    renderJobInfo(report.job_info);
    renderEnvironment(report.environment);
    renderScoreOverview(report.scores);
    renderGapAnalysis(report.gap_analysis);
    renderOptOut(report.opt_out);
    renderFormattingTips(report.formatting_tips);
    renderKeywordDensity(report.keyword_density);
    renderSkillsBreakdown(report.skills_breakdown);
    renderQuickFixes(report);

    resultsSection.classList.add('active');

    // Smooth scroll to results
    setTimeout(() => {
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 100);
}

// ── Job Info ────────────────────────────────────────────────────────────────
function renderJobInfo(info) {
    const grid = document.getElementById('jobInfoGrid');
    grid.innerHTML = `
    <div class="env-item">
      <span class="env-label">Job Title</span>
      <span class="env-value">${escHtml(info.title)}</span>
    </div>
    <div class="env-item">
      <span class="env-label">Company</span>
      <span class="env-value">${escHtml(info.company)}</span>
    </div>
    <div class="env-item">
      <span class="env-label">Seniority</span>
      <span class="env-value">${escHtml(info.seniority)}</span>
    </div>
    <div class="env-item">
      <span class="env-label">Role Context</span>
      <span class="env-value">${escHtml(info.role_context)}</span>
    </div>
  `;
}

// ── Environment ─────────────────────────────────────────────────────────────
function renderEnvironment(env) {
    const grid = document.getElementById('envGrid');
    const aiTags = env.ai_layer.map((a) => `<span class="env-tag">🤖 ${escHtml(a)}</span>`).join('');

    grid.innerHTML = `
    <div class="env-item">
      <span class="env-label">ATS Platform</span>
      <span class="env-value">🏢 ${escHtml(env.ats_detected)}</span>
    </div>
    <div class="env-item">
      <span class="env-label">AI Layer</span>
      <div>${aiTags}</div>
    </div>
    <div class="env-item" style="grid-column: 1 / -1;">
      <span class="env-label">Scoring Strategy</span>
      <span class="env-value" style="font-size: 13px; font-weight: 400; color: var(--text-secondary); line-height: 1.6;">
        ${escHtml(env.scoring_strategy)}
      </span>
    </div>
  `;
}

// ── Score overview ──────────────────────────────────────────────────────────
function renderScoreOverview(scores) {
    const overall = scores.overall;

    // Animate ring
    const ring = document.getElementById('progressRing');
    const circumference = 2 * Math.PI * 70; // r=70
    const offset = circumference - (overall / 100) * circumference;
    setTimeout(() => {
        ring.style.strokeDashoffset = offset;
    }, 200);

    // Animate number
    animateNumber('overallScore', overall, 1500);

    // Probability text
    const probEl = document.getElementById('probabilityText');
    probEl.textContent = '🎯 Interview Probability: ' + (report_cache ? report_cache.interview_probability : '');

    // Break down cards
    const breakdown = document.getElementById('scoresBreakdown');
    const cards = [
        {
            key: 'keyword',
            icon: '🔑',
            name: 'Keyword Relevancy (ATS)',
            iconClass: 'keyword',
            barClass: 'keyword',
        },
        {
            key: 'semantic',
            icon: '🧠',
            name: 'Semantic Fit',
            iconClass: 'semantic',
            barClass: 'semantic',
        },
        {
            key: 'trajectory',
            icon: '🚀',
            name: 'Career Trajectory',
            iconClass: 'trajectory',
            barClass: 'trajectory',
        },
    ];

    breakdown.innerHTML = cards
        .map((c) => {
            const data = scores[c.key];
            const score = data.score;
            const tier = score >= 70 ? 'high' : score >= 40 ? 'medium' : 'low';

            let details = '';

            if (c.key === 'keyword') {
                const matched = (data.matched || []).map((k) => `<span class="tag matched">${escHtml(k)}</span>`).join('');
                const partial_kw = (data.partial || []).map((k) => `<span class="tag partial">${escHtml(k)}</span>`).join('');
                const missing = (data.missing || []).map((k) => `<span class="tag missing">${escHtml(k)}</span>`).join('');
                details = `
          ${matched ? `<div class="detail-section"><div class="detail-title">✅ Exact Matches</div><div class="tag-list">${matched}</div></div>` : ''}
          ${partial_kw ? `<div class="detail-section"><div class="detail-title">🔄 Fuzzy Matches (close but not exact)</div><div class="tag-list">${partial_kw}</div></div>` : ''}
          ${missing ? `<div class="detail-section"><div class="detail-title">❌ Missing Keywords</div><div class="tag-list">${missing}</div></div>` : ''}
        `;
            } else if (c.key === 'semantic') {
                const strong = (data.strong_alignments || []).map((s) => `<span class="tag matched">${escHtml(s)}</span>`).join('');
                const gaps = (data.gaps || []).map((s) => `<span class="tag missing">${escHtml(s)}</span>`).join('');
                details = `
          ${strong ? `<div class="detail-section"><div class="detail-title">✅ Strong Alignments</div><div class="tag-list">${strong}</div></div>` : ''}
          ${gaps ? `<div class="detail-section"><div class="detail-title">⚠️ Semantic Gaps</div><div class="tag-list">${gaps}</div></div>` : ''}
          ${data.reasoning ? `<div class="detail-section"><div class="detail-title">Analysis</div><div class="detail-text">${escHtml(data.reasoning)}</div></div>` : ''}
        `;
            } else if (c.key === 'trajectory') {
                const velocity = data.career_velocity || 'N/A';
                const highlights = (data.highlights || []).map((h) => `<span class="tag neutral">${escHtml(h)}</span>`).join('');
                details = `
          <div class="detail-section">
            <div class="detail-title">Career Velocity</div>
            <div class="detail-text" style="font-weight: 600; color: var(--accent-cyan);">${escHtml(velocity)}</div>
          </div>
          ${highlights ? `<div class="detail-section"><div class="detail-title">Key Highlights</div><div class="tag-list">${highlights}</div></div>` : ''}
          ${data.reasoning ? `<div class="detail-section"><div class="detail-title">Analysis</div><div class="detail-text">${escHtml(data.reasoning)}</div></div>` : ''}
        `;
            }

            return `
        <div class="score-card">
          <div class="score-card-header">
            <div class="score-card-title">
              <div class="score-card-icon ${c.iconClass}">${c.icon}</div>
              <div>
                <div class="score-card-name">${c.name}</div>
                <div class="score-card-weight">Weight: ${data.weight}</div>
              </div>
            </div>
            <div class="score-card-value ${tier}">${score}</div>
          </div>
          <div class="score-bar">
            <div class="score-bar-fill ${c.barClass}" data-width="${score}%"></div>
          </div>
          ${details}
        </div>
      `;
        })
        .join('');

    // Animate bars
    setTimeout(() => {
        document.querySelectorAll('.score-bar-fill').forEach((bar) => {
            bar.style.width = bar.dataset.width;
        });
    }, 300);
}

// ── Gap Analysis ────────────────────────────────────────────────────────────
function renderGapAnalysis(gaps) {
    const container = document.getElementById('gapCards');
    if (!gaps || gaps.length === 0) {
        container.innerHTML = `<div class="gap-card"><p style="color:var(--text-secondary);">✅ No significant gaps detected.</p></div>`;
        return;
    }

    container.innerHTML = gaps
        .map((gap) => {
            const items = (gap.items || []).map((item) => `<span class="tag missing">${escHtml(item)}</span>`).join('');
            return `
        <div class="gap-card severity-${gap.severity}">
          <div class="gap-header">
            <div class="gap-category">${escHtml(gap.category)}</div>
            <span class="severity-badge ${gap.severity}">${gap.severity}</span>
          </div>
          <div class="gap-items">
            <div class="tag-list">${items}</div>
          </div>
          <div class="gap-action">${escHtml(gap.action)}</div>
        </div>
      `;
        })
        .join('');
}

// ── Opt-Out ─────────────────────────────────────────────────────────────────
function renderOptOut(optout) {
    const card = document.getElementById('optoutCard');
    const rec = optout.recommendation || '';
    let cls = 'neutral';
    if (rec.includes('DO NOT')) cls = 'positive';
    else if (rec.includes('Consider')) cls = 'negative';

    card.innerHTML = `
    <div class="optout-title">🤖 AI Scoring Opt-Out</div>
    <div class="optout-recommendation ${cls}">${escHtml(rec)}</div>
    <div class="optout-reason">${escHtml(optout.reason)}</div>
  `;
}

// ── Formatting Tips ─────────────────────────────────────────────────────────
function renderFormattingTips(tips) {
    const card = document.getElementById('tipsCard');
    if (!tips) { card.innerHTML = ''; return; }

    const doList = (tips.format_do || []).map((t) => `<li class="tip-do">✅ ${escHtml(t)}</li>`).join('');
    const dontList = (tips.format_dont || []).map((t) => `<li class="tip-dont">❌ ${escHtml(t)}</li>`).join('');

    card.innerHTML = `
    <div class="tips-grid">
      <div class="tips-column">
        <div class="tips-column-title do">✅ Do</div>
        <ul class="tips-list">${doList}</ul>
      </div>
      <div class="tips-column">
        <div class="tips-column-title dont">❌ Don't</div>
        <ul class="tips-list">${dontList}</ul>
      </div>
    </div>
    <div class="tips-strategy">
      <strong>📎 Keyword Strategy:</strong> ${escHtml(tips.keyword_strategy || '')}
    </div>
    <div class="tips-format">
      <strong>📄 Recommended Format:</strong> ${escHtml(tips.file_format || 'PDF')}
    </div>
  `;
}

// ── Keyword Density ─────────────────────────────────────────────────────────
function renderKeywordDensity(density) {
    const card = document.getElementById('densityCard');
    if (!density) { card.innerHTML = ''; return; }

    const statusCls = density.status === 'well-optimized' ? 'good'
        : density.status === 'over-optimized' ? 'warning' : 'info';

    const overstuffed = (density.over_stuffed || [])
        .map((k) => `<span class="tag missing">${escHtml(k)}</span>`).join('');

    card.innerHTML = `
    <div class="density-status ${statusCls}">
      <div class="density-message">${escHtml(density.message || '')}</div>
      <div class="density-percent">${density.density_percent || 0}% density</div>
    </div>
    <div class="density-suggestion">${escHtml(density.suggestion || '')}</div>
    ${overstuffed ? `<div class="density-overstuffed"><div class="detail-title">🔁 Over-repeated Keywords</div><div class="tag-list">${overstuffed}</div></div>` : ''}
  `;
}

// ── Skills Breakdown ────────────────────────────────────────────────────────
function renderSkillsBreakdown(skills) {
    const card = document.getElementById('skillsCard');
    if (!skills) { card.innerHTML = ''; return; }

    const techTags = (skills.technical || []).map((s) => `<span class="tag matched">${escHtml(s)}</span>`).join('');
    const softTags = (skills.soft || []).map((s) => `<span class="tag neutral">${escHtml(s)}</span>`).join('');
    const domainTags = (skills.domain_specific || [])
        .map((d) => `<span class="tag partial">${escHtml(d.skill)} (${escHtml(d.domain)})</span>`).join('');

    card.innerHTML = `
    <div class="skills-summary">
      <div class="skills-count">${skills.total || 0} skills detected in JD</div>
    </div>
    ${techTags ? `<div class="detail-section"><div class="detail-title">🔧 Technical Skills</div><div class="tag-list">${techTags}</div></div>` : ''}
    ${softTags ? `<div class="detail-section"><div class="detail-title">🤝 Soft Skills</div><div class="tag-list">${softTags}</div></div>` : ''}
    ${domainTags ? `<div class="detail-section"><div class="detail-title">🏢 Domain-Specific</div><div class="tag-list">${domainTags}</div></div>` : ''}
  `;
}

// ── Quick Fix Suggestions ─────────────────────────────────────────────────
function renderQuickFixes(report) {
    const card = document.getElementById('quickfixCard');
    const fixes = [];
    const scores = report.scores;

    // Fix 1: Missing keywords — most impactful
    const missing = scores?.keyword?.missing || [];
    if (missing.length > 0) {
        const top = missing.slice(0, 5);
        fixes.push({
            priority: 'high',
            icon: '🔑',
            title: 'Add Missing Keywords to Skills Section',
            description: 'Add these exact terms to boost your ATS score:',
            snippet: `Skills: ${top.join(', ')}`,
        });
    }

    // Fix 2: Partial matches — refine wording
    const partial = scores?.keyword?.partial || [];
    if (partial.length > 0) {
        fixes.push({
            priority: 'medium',
            icon: '✏️',
            title: 'Refine Partial Keyword Matches',
            description: 'You have close matches. Use the exact JD wording instead:',
            snippet: partial.slice(0, 4).join(', '),
        });
    }

    // Fix 3: Weak trajectory — add quantified impact
    if ((scores?.trajectory?.score || 0) < 60) {
        fixes.push({
            priority: 'medium',
            icon: '📊',
            title: 'Add Quantified Impact Statements',
            description: 'Recruiters scan for numbers. Add metrics to your bullets:',
            snippet: '• Led migration of 15 microservices, reducing deploy time by 40%\n• Managed cross-functional team of 8 across 3 time zones',
        });
    }

    // Fix 4: Education gap
    const edu = scores?.education || {};
    if (edu.score != null && edu.score < 80) {
        fixes.push({
            priority: 'low',
            icon: '🎓',
            title: 'Strengthen Education Section',
            description: edu.detail || 'Ensure your education clearly matches the JD requirement.',
            snippet: '',
        });
    }

    // Fix 5: Experience gap
    const exp = scores?.experience || {};
    if (exp.score != null && exp.score < 60) {
        fixes.push({
            priority: 'high',
            icon: '📅',
            title: 'Address Experience Gap',
            description: exp.detail || 'Your experience may fall short of the requirement.',
            snippet: 'Add a Professional Summary: "8+ years of experience in..."',
        });
    }

    if (fixes.length === 0) {
        card.innerHTML = '<div style="padding:16px; color:var(--text-secondary);">✨ Great job! No critical fixes needed.</div>';
        return;
    }

    card.innerHTML = fixes.map((fix) => `
    <div class="quickfix-item priority-${fix.priority}">
      <div class="quickfix-header">
        <span class="quickfix-icon">${fix.icon}</span>
        <span class="quickfix-title">${escHtml(fix.title)}</span>
        <span class="quickfix-priority ${fix.priority}">${fix.priority}</span>
      </div>
      <div class="quickfix-desc">${escHtml(fix.description)}</div>
      ${fix.snippet ? `<div class="quickfix-snippet"><code>${escHtml(fix.snippet)}</code></div>` : ''}
    </div>
  `).join('');
}


let report_cache = null;

// Wrap renderResults to cache + save history
const _origRender = renderResults;
renderResults = function (report) {
    report_cache = report;
    _origRender(report);
    _saveToHistory(report);
};

function animateNumber(elementId, target, duration) {
    const el = document.getElementById(elementId);
    const start = 0;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(start + (target - start) * eased);
        el.textContent = current;
        if (progress < 1) requestAnimationFrame(update);
    }

    requestAnimationFrame(update);
}

function escHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}


// ═══════════════════════════════════════════════════════════════════════════
// EXPORT JSON
// ═══════════════════════════════════════════════════════════════════════════

document.getElementById('exportJsonBtn')?.addEventListener('click', () => {
    if (!report_cache) return;
    const blob = new Blob([JSON.stringify(report_cache, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const title = (report_cache.job_info?.title || 'analysis').replace(/[^a-zA-Z0-9]/g, '_');
    a.href = url;
    a.download = `ats_report_${title}_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
});


// ═══════════════════════════════════════════════════════════════════════════
// NEW ANALYSIS
// ═══════════════════════════════════════════════════════════════════════════

document.getElementById('newAnalysisBtn')?.addEventListener('click', () => {
    resultsSection.classList.remove('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
});


// ═══════════════════════════════════════════════════════════════════════════
// ANALYSIS HISTORY (localStorage)
// ═══════════════════════════════════════════════════════════════════════════

const HISTORY_KEY = 'ats_analysis_history';
const MAX_HISTORY = 20;

function _getHistory() {
    try {
        return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
    } catch {
        return [];
    }
}

function _saveToHistory(report) {
    const history = _getHistory();
    history.unshift({
        id: Date.now(),
        title: report.job_info?.title || 'Unknown',
        company: report.job_info?.company || 'Unknown',
        score: report.scores?.overall || 0,
        tier: report.scores?.tier || 'moderate',
        ats: report.environment?.ats_detected || 'Unknown',
        date: new Date().toLocaleDateString(),
        report: report,
    });
    if (history.length > MAX_HISTORY) history.length = MAX_HISTORY;
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
}

function _renderHistory() {
    const list = document.getElementById('historyList');
    const history = _getHistory();

    if (history.length === 0) {
        list.innerHTML = '<div class="history-empty">No previous analyses yet.</div>';
        return;
    }

    list.innerHTML = history.map((item) => `
    <div class="history-item" data-id="${item.id}">
      <div class="history-item-title">${escHtml(item.title)}</div>
      <div class="history-item-meta">
        <span class="history-score ${item.tier}">${item.score}%</span>
        <span>${escHtml(item.company)}</span>
        <span>·</span>
        <span>${escHtml(item.ats)}</span>
        <span>·</span>
        <span>${item.date}</span>
      </div>
    </div>
  `).join('');

    // Click to reload
    list.querySelectorAll('.history-item').forEach((el) => {
        el.addEventListener('click', () => {
            const id = parseInt(el.dataset.id);
            const item = history.find((h) => h.id === id);
            if (item?.report) {
                report_cache = item.report;
                _origRender(item.report);
                _closeHistory();
                setTimeout(() => {
                    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }, 100);
            }
        });
    });
}

function _openHistory() {
    _renderHistory();
    document.getElementById('historySidebar').classList.add('open');
    document.getElementById('historyOverlay').classList.add('open');
}

function _closeHistory() {
    document.getElementById('historySidebar').classList.remove('open');
    document.getElementById('historyOverlay').classList.remove('open');
}

document.getElementById('toggleHistoryBtn')?.addEventListener('click', _openHistory);
document.getElementById('historyClose')?.addEventListener('click', _closeHistory);
document.getElementById('historyOverlay')?.addEventListener('click', _closeHistory);
document.getElementById('historyClear')?.addEventListener('click', () => {
    localStorage.removeItem(HISTORY_KEY);
    _renderHistory();
});

