/* COGNITARA frontend controller.
   All adaptive decisions are made by the server; this file only renders data
   and sends answers. No answer keys are shipped to the browser. Topic-specific
   data is requested from the same endpoints with an explicit topic key. */

const SCREEN_META = {
    welcome: ["Welcome", "YOUR PERSONAL LEARNING SPACE"],
    dashboard: ["Student Dashboard", "CHOOSE A TOPIC · BEGIN YOUR PATH"],
    assessment: ["Diagnostic Assessment", "STEP 02 · DISCOVER"],
    analysis: ["Learning Analysis", "STEP 03 · UNDERSTAND"],
    approach: ["Choose Your Learning Approach", "STEP 04 · CHOOSE"],
    learn: ["Learning Plan", "STEP 05 · INTERVENE"],
    practice: ["Adaptive Practice", "STEP 05 · PRACTICE"],
    progress: ["Progress Analytics", "STEP 06 · EVALUATE"],
    history: ["Learning History", "STEP 07 · REMEMBER"]
};

const state = {
    student: localStorage.getItem("cognitara_student") || "",
    topic: localStorage.getItem("cognitara_topic") || "recursion",
    screen: "welcome",
    topics: [],
    topicsLoaded: false,
    topicMeta: {},
    quizzes: {},
    lastDiagnostic: null,
    weakConcepts: [],
    concepts: [],
    conceptNames: {},
    progress: null,
    questionResults: [],
    historyFilter: "all",
    analysisRequest: 0,
    progressRequest: 0
};

const $ = (selector) => document.querySelector(selector);
const entryName = $("#entryName");
const toastBox = $("#toast");

entryName.value = state.student;

function escapeHTML(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    })[char]);
}

function conceptName(key) {
    return state.conceptNames[key] || String(key || "").replace(/_/g, " ");
}

function currentTopicName() {
    const meta = state.topicMeta[state.topic];
    return meta ? meta.name : state.topic.replace(/_/g, " ");
}

function topicUrl(path) {
    const separator = path.includes("?") ? "&" : "?";
    return path + separator + "topic=" + encodeURIComponent(state.topic);
}

function studentParam() {
    return "student=" + encodeURIComponent(state.student);
}

function showToast(message, type = "success") {
    toastBox.textContent = message;
    toastBox.className = "toast show " + type;
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => { toastBox.className = "toast"; }, 3500);
}

/* ---------- CSRF (proportionate, vanilla-JS compatible) ---------- */
let csrfToken = null;

async function ensureCsrfToken() {
    try {
        const response = await fetch("/api/csrf-token", { credentials: "include", headers: { "Accept": "application/json" } });
        const data = await response.json();
        if (data && data.csrf_token) csrfToken = data.csrf_token;
    } catch (error) { /* CSRF token will be retried on next state-changing call */ }
    return csrfToken;
}

async function api(url, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
    // Attach CSRF token to all state-changing requests.
    if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
        if (!csrfToken) await ensureCsrfToken();
        if (csrfToken) headers["X-CSRF-Token"] = csrfToken;
    }
    let response;
    try {
        response = await fetch(url, Object.assign({}, options, { headers, credentials: "include" }));
    } catch (error) {
        throw new Error("Cannot reach the server. Make sure Flask is running.");
    }
    let data = {};
    try { data = await response.json(); } catch (error) { data = {}; }
    // Server rotates CSRF token on identity change; keep it fresh.
    if (data && data.csrf_token) csrfToken = data.csrf_token;
    if (!response.ok) throw new Error(data.error || "Request failed (" + response.status + ").");
    return data;
}

function updateTopicBadge() {
    const ctn0=document.querySelector("#currentTopicName"); if(ctn0) ctn0.textContent=currentTopicName();
}

function syncHeroVisibility() {
    const welcomeHero = $("#cognitara-3d-hero");
    const dashHero = $("#cognitara-3d-hero-dash");
    if (welcomeHero) welcomeHero.style.display = state.screen === "welcome" ? "block" : "none";
    if (dashHero) dashHero.style.display = state.screen === "dashboard" ? "block" : "none";
}

function showScreen(name) {
    updateTopbar();
    if (!SCREEN_META[name]) name = "dashboard";
    state.screen = name;
    document.querySelectorAll(".screen").forEach(el => {
        el.classList.toggle("active", el.id === "screen-" + name);
    });
    document.querySelectorAll(".nav-item").forEach(el => {
        el.classList.toggle("active", el.dataset.screen === name);
    });
    $("#screenTitle").textContent = SCREEN_META[name][0];
    $("#topSubtitle").textContent = SCREEN_META[name][1];
    const hasStudent = !!state.student;
    document.body.classList.toggle("guest-mode", !hasStudent);
    const sn = $("#sideNav");
    if (sn) sn.classList.toggle("locked", !hasStudent);
    updateTopbar();
    syncHeroVisibility();
    if (name === "approach") renderApproach();
    if (name === "learn") renderLearn();
    if (name === "analysis") showAnalysis();
    if (name === "progress") loadProgress();
    if (name === "history") loadHistory();
    window.scrollTo(0, 0);
}

function showAnalysis() {
    const saved = state.lastDiagnostic && state.lastDiagnostic.topic === state.topic
        ? state.lastDiagnostic
        : null;
    if (saved) {
        renderAnalysis(saved);
        return;
    }
    state.lastDiagnostic = null;
    if (!state.student) {
        renderEmptyAnalysis();
        return;
    }
    renderAnalysisLoading();
    loadSavedAnalysis();
}

function renderAnalysisLoading() {
    $("#analysisArea").innerHTML = '<p class="loading">Loading your latest saved analysis...</p>';
}

function updateTopbar() {
    const has = !!state.student;
    const topStudent = $("#topStudent");
    if (topStudent) topStudent.classList.toggle("hidden", !has);
    const topStudentName = $("#topStudentName");
    if (topStudentName) topStudentName.textContent = state.student || "";
    const changeBtn = $("#changeStudentButton");
    if (changeBtn) changeBtn.classList.toggle("hidden", !has);
    const sideStudent = $("#sideStudent");
    if (sideStudent) sideStudent.classList.toggle("hidden", !has);
    const initials = (state.student || "S").trim().charAt(0).toUpperCase() || "S";
    const chip = $("#topStudentChip");
    if (chip) chip.textContent = initials;
    const avatar = $("#sideAvatar");
    if (avatar) avatar.textContent = initials;
    const topic = state.topicMeta[state.topic] || { name: currentTopicName() };
    const ctn = $("#currentTopicName");
    if (ctn) ctn.textContent = topic.name || currentTopicName();
    const ha = document.querySelector("#headerAvatar"); if (ha) ha.textContent = initials;
    const hv = document.querySelector("#streakValue"); if (hv && state.progress && state.progress.topic === state.topic) hv.textContent = String((state.progress.attempts||[]).length);
}

/* ---------- Topic selection ---------- */

async function loadTopics() {
    try {
        const data = await api("/api/topics?" + (state.student ? studentParam() : ""));
        state.topics = data.topics || [];
        state.topicMeta = {};
        state.topics.forEach(item => { state.topicMeta[item.key] = item; });
        if (!state.topicMeta[state.topic]) state.topic = data.default_topic || "recursion";
        state.topicsLoaded = true;
        updateTopicBadge();
        renderTopicSelector();
    } catch (error) {
        $("#topicSelector").innerHTML = '<p class="error">' + escapeHTML(error.message) + "</p>";
    }
}

function renderTopicSelector() {
    if (!state.topics.length) return;
    $("#topicSelector").innerHTML = state.topics.map((item, idx) => {
        const active = item.key === state.topic;
        const pct = item.latest_percentage == null ? 0 : item.latest_percentage;
        const latest = item.latest_percentage == null ? "0%" : item.latest_percentage + "%";
        const action = item.latest_percentage == null ? "Start" : (active ? "Selected" : "Practice");
        const foot = item.latest_percentage == null ? `${item.concept_count} concepts` : `${item.latest_percentage}% latest score`;
        return `
            <button class="topic-card ${active ? "active" : ""}" data-topic="${escapeHTML(item.key)}" aria-pressed="${active}">
                <div class="topic-top">
                    <div class="topic-left">
                        <span class="topic-icon-wrap">${escapeHTML(item.icon || "▦")}</span>
                        <div class="topic-title-wrap">
                            <strong>${idx + 1}. ${escapeHTML(item.name)}</strong>
                            <small>${escapeHTML(item.description)}</small>
                        </div>
                    </div>
                    <span class="topic-pct">${escapeHTML(latest)}</span>
                </div>
                <div class="topic-bar"><span style="width:${Math.max(pct, 0)}%"></span></div>
                <div class="topic-foot"><span>${escapeHTML(foot)}</span><span class="topic-action">${action}</span></div>
            </button>`;
    }).join("");
    renderTopicChips();
}

function renderTopicChips() {
    const box = $("#topicChips");
    if (!box) return;
    if (!state.topics.length) { box.innerHTML = ""; return; }
    box.innerHTML = state.topics.map(item => {
        const pct = item.latest_percentage;
        const dot = pct == null ? "mid" : (pct >= 70 ? "good" : "warn");
        const label = pct == null ? "New" : pct + "%";
        const active = item.key === state.topic ? "active" : "";
        return `<button class="topic-chip ${active}" data-topic="${escapeHTML(item.key)}" type="button"><span class="chip-dot ${dot}"></span><span>${escapeHTML(item.name)}</span><span class="chip-pct">${label}</span></button>`;
    }).join("");
}

async function selectTopic(key) {
    if (!state.topicMeta[key] || key === state.topic) return;
    state.topic = key;
    localStorage.setItem("cognitara_topic", key);
    resetTopicState();
    updateTopicBadge();
    renderTopicSelector();
    showScreen("dashboard");
    if (state.student) await loadProgress();
    showToast("Now studying " + currentTopicName() + ".");
}

function resetTopicState() {
    state.quizzes = {};
    state.analysisRequest += 1;
    state.progressRequest += 1;
    state.lastDiagnostic = null;
    state.weakConcepts = [];
    state.concepts = [];
    state.conceptNames = {};
    state.progress = null;
    state.questionResults = [];
    $("#diagnosticArea").innerHTML = '<div class="empty-state"><div class="empty-icon">✎</div><h3>Ready when you are</h3><p>Start the diagnostic for ' + escapeHTML(currentTopicName()) + '.</p><button class="primary-button" data-action="start-diagnostic">Start diagnostic →</button></div>';
    $("#practiceArea").innerHTML = '<div class="empty-state"><div class="empty-icon">✧</div><h3>Your practice set is not ready yet</h3><p>Complete a diagnostic or start a mixed review for ' + escapeHTML(currentTopicName()) + '.</p><button class="primary-button" data-action="start-practice">Start mixed review →</button></div>';
    $("#analysisArea").innerHTML = '<div class="empty-state"><div class="empty-icon">◔</div><h3>Switching topic</h3><p>Loading the latest saved analysis for ' + escapeHTML(currentTopicName()) + '.</p></div>';
    $("#practiceBadge").textContent = "Personalized set";
    $("#learnBadge").textContent = "Concepts";
    $("#diagnosticBadge").textContent = "8 Questions";
}

/* ---------- Student entry ---------- */

async function beginLearning() {
    const name = entryName.value.trim();
    if (!name) {
        $("#entryHint").textContent = "Please enter your name or student ID first.";
        $("#entryHint").classList.add("form-error");
        entryName.focus();
        return;
    }
    $("#entryHint").textContent = "Saving your profile...";
    try {
        await api("/api/student", { method: "POST", body: JSON.stringify({ student: name }) });
        state.student = name;
        localStorage.setItem("cognitara_student", name);
        $("#entryHint").textContent = "No password required for this prototype.";
        $("#entryHint").classList.remove("form-error");
        showScreen("dashboard");
        await loadTopics();
        await loadProgress();
        showToast("Welcome, " + name + "!");
    } catch (error) {
        $("#entryHint").textContent = error.message;
        $("#entryHint").classList.add("form-error");
    }
}

function changeStudent() {
    state.student = "";
    resetTopicState();
    state.progress = null;
    state.topics = [];
    state.topicsLoaded = false;
    localStorage.removeItem("cognitara_student");
    entryName.value = "";
    showScreen("welcome");
    api("/api/student", { method: "DELETE" }).catch(() => {});
}

/* ---------- Quiz flow (one question at a time with a navigation palette) ---------- */

async function ensureConcepts() {
    if (state.concepts.length) return;
    const topic = state.topic;
    try {
        const data = await api(topicUrl("/api/concepts"));
        if (topic !== state.topic) return;
        state.concepts = data.concepts || [];
        state.conceptNames = {};
        state.concepts.forEach(item => { state.conceptNames[item.key] = item.name; });
    } catch (error) {
        // Quiz rendering still works with server-provided category names.
    }
}

async function startQuiz(stage) {
    if (!state.student) {
        showScreen("welcome");
        showToast("Enter your name first.", "error");
        entryName.focus();
        return;
    }
    const container = stage === "diagnostic" ? $("#diagnosticArea") : $("#practiceArea");
    container.innerHTML = '<p class="loading">Preparing ' + escapeHTML(currentTopicName()) + ' questions...</p>';
    showScreen(stage === "diagnostic" ? "assessment" : "practice");
    try {
        await ensureConcepts();
        const data = await api(topicUrl("/api/quiz?stage=" + stage));
        state.quizzes[stage] = {
            stage: stage,
            topic: data.topic || state.topic,
            questions: data.questions,
            answers: data.questions.map(() => ""),
            feedback: data.questions.map(() => null),
            index: 0,
            busy: false,
            weakAreas: data.weak_areas || [],
            basis: data.adaptive_basis || {}
        };
        renderQuiz(stage);
        if (stage === "practice") {
            $("#practiceBadge").textContent = data.questions.length + " selected · " + currentTopicName();
        }
        if (stage === "diagnostic") {
            $("#diagnosticBadge").textContent = data.questions.length + " Questions · " + currentTopicName();
        }
    } catch (error) {
        container.innerHTML = '<p class="error">' + escapeHTML(error.message) + "</p>";
    }
}

function quizContainer(stage) {
    return stage === "diagnostic" ? $("#diagnosticArea") : $("#practiceArea");
}

function renderQuiz(stage) {
    const quiz = state.quizzes[stage];
    if (!quiz) return;
    const index = quiz.index;
    const question = quiz.questions[index];
    const total = quiz.questions.length;
    const answered = quiz.answers.filter(Boolean).length;
    const feedback = quiz.feedback[index];
    const isPractice = stage === "practice";

    if (!question) {
        quizContainer(stage).innerHTML = '<div class="empty-state"><p>No questions were assigned for this topic.</p></div>';
        return;
    }

    const options = question.options.map(option => `
        <label class="option ${quiz.answers[index] === option.key ? "selected" : ""}">
            <input type="radio" name="answer-${stage}" value="${escapeHTML(option.key)}"
                   ${quiz.answers[index] === option.key ? "checked" : ""}>
            <span class="option-key">${escapeHTML(option.key)}</span>
            <span>${escapeHTML(option.text)}</span>
        </label>`).join("");

    const palette = quiz.questions.map((item, i) => {
        const classes = ["palette-button"];
        if (i === index) classes.push("current");
        if (quiz.answers[i]) classes.push("answered");
        if (quiz.feedback[i]) classes.push(quiz.feedback[i].is_correct ? "right" : "wrong");
        return `<button class="${classes.join(" ")}" data-question-index="${i}" title="${escapeHTML(item.category_name || conceptName(item.category))}">${i + 1}</button>`;
    }).join("");

    let feedbackHTML = "";
    if (isPractice && feedback) {
        feedbackHTML = `
            <div class="answer-feedback ${feedback.is_correct ? "correct" : "incorrect"}">
                <strong>${feedback.is_correct ? "✓ Correct" : "✕ Not quite"}</strong>
                <p>Correct answer: <b>${escapeHTML(feedback.correct_answer)}</b>. ${escapeHTML(feedback.explanation)}</p>
            </div>`;
    }

    let controls = "";
    if (isPractice) {
        controls = `
            <button class="secondary-button" data-quiz-prev ${index === 0 ? "disabled" : ""}>← Previous</button>
            <div class="control-right">
                ${!feedback && quiz.answers[index] ? `<button class="secondary-button" data-quiz-check>Check answer</button>` : ""}
                ${index < total - 1
                    ? `<button class="primary-button" data-quiz-next ${feedback ? "" : "disabled"}>Next →</button>`
                    : `<button class="primary-button" data-quiz-submit ${answered === total ? "" : "disabled"}>Finish practice →</button>`}
            </div>`;
    } else {
        controls = `
            <button class="secondary-button" data-quiz-prev ${index === 0 ? "disabled" : ""}>← Previous</button>
            <div class="control-right">
                ${index < total - 1
                    ? `<button class="primary-button" data-quiz-next>Next →</button>`
                    : `<button class="primary-button" data-quiz-submit ${answered === total ? "" : "disabled"}>Submit assessment →</button>`}
            </div>`;
    }

    const basis = isPractice && quiz.basis.rule
        ? `<p class="basis-note"><b>Why these questions?</b> ${escapeHTML(quiz.basis.rule)}</p>` : "";

    quizContainer(stage).innerHTML = `
        <div class="quiz-topline">
            <div><span class="eyebrow">${escapeHTML(currentTopicName().toUpperCase())} · ${isPractice ? "PERSONALIZED PRACTICE" : "INITIAL EVALUATION"}</span>
                 <h3>${isPractice ? "Adaptive practice" : "Diagnostic assessment"}</h3></div>
            <span class="soft-badge">${answered} of ${total} answered</span>
        </div>
        ${basis}
        <div class="quiz-progress"><div class="quiz-progress-fill" style="width:${Math.round(answered / total * 100)}%"></div></div>
        <div class="quiz-layout">
            <div class="question-panel">
                <div class="question-meta"><span>QUESTION ${index + 1} OF ${total}</span>
                     <span>${escapeHTML(question.category_name || conceptName(question.category))} · Level ${question.difficulty}</span></div>
                <h4 class="question-text">${escapeHTML(question.question)}</h4>
                <div class="options-grid">${options}</div>
                <div id="feedbackSlot">${feedbackHTML}</div>
                <div class="quiz-nav">${controls}</div>
            </div>
            <aside class="question-palette">
                <h4>Question navigator</h4>
                <div class="palette-grid">${palette}</div>
                <p class="muted small">Green = answered correctly, red = review in practice, purple = answered.</p>
                <div class="quiz-actions-bottom">
                    <button class="ghost-button" data-action="${isPractice ? "start-practice" : "start-diagnostic"}">Restart set ↻</button>
                </div>
            </aside>
        </div>`;

    bindQuizEvents(stage);
}

function bindQuizEvents(stage) {
    const container = quizContainer(stage);
    container.querySelectorAll('input[name="answer-' + stage + '"]').forEach(input => {
        input.addEventListener("change", () => {
            const quiz = state.quizzes[stage];
            quiz.answers[quiz.index] = input.value;
            renderQuiz(stage);
        });
    });
    container.querySelectorAll("[data-question-index]").forEach(button => {
        button.addEventListener("click", () => {
            state.quizzes[stage].index = Number(button.dataset.questionIndex);
            renderQuiz(stage);
        });
    });
    const prev = container.querySelector("[data-quiz-prev]");
    if (prev) prev.addEventListener("click", () => {
        state.quizzes[stage].index -= 1;
        renderQuiz(stage);
    });
    const next = container.querySelector("[data-quiz-next]");
    if (next) next.addEventListener("click", () => {
        state.quizzes[stage].index += 1;
        renderQuiz(stage);
    });
    const check = container.querySelector("[data-quiz-check]");
    if (check) check.addEventListener("click", () => checkPracticeAnswer(stage, check));
    const submit = container.querySelector("[data-quiz-submit]");
    if (submit) submit.addEventListener("click", () => submitStage(stage, submit));
}

async function checkPracticeAnswer(stage, button) {
    const quiz = state.quizzes[stage];
    button.disabled = true;
    button.textContent = "Checking...";
    try {
        const result = await api("/api/check", {
            method: "POST",
            body: JSON.stringify({
                stage: stage,
                topic: quiz.topic || state.topic,
                id: quiz.questions[quiz.index].id,
                answer: quiz.answers[quiz.index]
            })
        });
        quiz.feedback[quiz.index] = result;
        renderQuiz(stage);
    } catch (error) {
        showToast(error.message, "error");
        button.disabled = false;
        button.textContent = "Check answer";
    }
}

async function submitStage(stage, button) {
    const quiz = state.quizzes[stage];
    const missing = quiz.answers.findIndex(answer => !answer);
    if (missing !== -1) {
        quiz.index = missing;
        renderQuiz(stage);
        showToast("Please answer every question before submitting.", "error");
        return;
    }
    if (quiz.busy) return;
    quiz.busy = true;
    button.disabled = true;
    button.textContent = "Evaluating...";
    try {
        const result = await api("/api/submit", {
            method: "POST",
            body: JSON.stringify({
                student: state.student,
                topic: quiz.topic || state.topic,
                stage: stage,
                answers: quiz.questions.map((q, i) => ({ id: q.id, answer: quiz.answers[i] }))
            })
        });
        if (stage === "diagnostic") {
            state.lastDiagnostic = result;
            state.weakConcepts = result.weak_areas;
            renderAnalysis(result);
            showScreen("analysis");
            showToast(currentTopicName() + " analysis ready. Your learning plan is personalized.");
        } else {
            renderPracticeResult(result);
            showToast("Practice result saved to your " + currentTopicName() + " history.");
        }
        await loadProgress();
    } catch (error) {
        showToast(error.message, "error");
        quiz.busy = false;
        button.disabled = false;
        button.textContent = stage === "diagnostic" ? "Submit assessment →" : "Finish practice →";
    }
}

/* ---------- Result rendering ---------- */

function conceptBars(categoryScores) {
    return Object.entries(categoryScores).filter(([, value]) => value.total > 0).map(([key, value]) => {
        const pct = Math.round(value.correct / value.total * 100);
        return `
            <div class="category-row">
                <div class="category-heading"><span>${escapeHTML(conceptName(key))}</span><strong>${pct}%</strong></div>
                <div class="progress-track"><div class="progress-fill ${pct < 70 ? "low" : ""}" style="width:${pct}%"></div></div>
                <small class="muted">${value.correct} of ${value.total} correct</small>
            </div>`;
    }).join("");
}

function reviewList(explanations) {
    return explanations.map((item, i) => `
        <details class="feedback-row">
            <summary><span class="${item.is_correct ? "correct-mark" : "wrong-mark"}">${item.is_correct ? "✓" : "✕"}</span>
                <strong>Question ${i + 1}: ${item.is_correct ? "Correct" : "Review needed"}</strong>
                <span class="muted">${escapeHTML(item.category_name || conceptName(item.category))}</span></summary>
            <div class="feedback-detail">
                <p>${escapeHTML(item.question)}</p>
                <p>Your answer: <b>${escapeHTML(item.selected)}</b> · Correct answer: <b>${escapeHTML(item.correct_answer)}</b></p>
                <p>${escapeHTML(item.explanation)}</p>
            </div>
        </details>`).join("");
}

function renderAnalysis(result) {
    if (!result) {
        renderEmptyAnalysis();
        return;
    }
    const recommendations = (result.recommendations || []).map(item => `
        <article class="recommendation-card">
            <span class="recommendation-label">${escapeHTML(item.method)}</span>
            <h4>${escapeHTML(item.title)}</h4>
            <p>${escapeHTML(item.explanation)}</p>
            <div class="example-box"><strong>Example</strong><p>${escapeHTML(item.example)}</p>
                <pre><code>${escapeHTML(item.example_code)}</code></pre></div>
            <div class="recommendation-meta">
                <div><strong>Key terms</strong><div class="chip-row">${item.key_terms.map(t => `<span class="chip">${escapeHTML(t)}</span>`).join("")}</div></div>
                <div><strong>Suggested activity</strong><p>${escapeHTML(item.practice)}</p></div>
            </div>
        </article>`).join("");

    const weakNames = result.weak_area_names || [];
    const weak = weakNames.length
        ? weakNames.map(name => `<div class="weak-item">↗ ${escapeHTML(name)}</div>`).join("")
        : '<div class="weak-item good">✓ No concept fell below the 70% threshold.</div>';
    const topicLabel = result.topic_name || currentTopicName();

    $("#analysisArea").innerHTML = `
        <div class="result-summary">
            <div class="score-circle"><strong>${result.percentage}%</strong><span>YOUR SCORE</span></div>
            <div class="score-copy"><span class="eyebrow">${escapeHTML(topicLabel.toUpperCase())} · DIAGNOSTIC RESULT</span>
                <h3>${escapeHTML(result.student)}, here is your learning profile.</h3>
                <p>You scored <strong>${result.score} of ${result.total}</strong> questions correctly.
                   Concepts below 70% accuracy are marked as weak.</p></div>
        </div>
        <div class="analysis-grid">
            <div><h3 class="subheading">Concept-wise understanding</h3>${conceptBars(result.category_scores)}</div>
            <div class="weak-panel"><span class="eyebrow">AREAS TO IMPROVE</span>${weak}</div>
        </div>
        <div class="recommendation-section">
            <span class="eyebrow">ADAPTIVE ENGINE · PERSONALIZED RESPONSE</span>
            <h3>Recommended learning interventions</h3>
            ${recommendations || '<p class="muted">No weak concepts detected. You can revise everything in the learning plan.</p>'}
        </div>
        ${result.explanations && result.explanations.length
            ? `<details class="review-section"><summary>Review all ${result.explanations.length} answers</summary>${reviewList(result.explanations)}</details>`
            : '<p class="muted small">Per-question feedback was not saved for this attempt; concept scores are still available.</p>'}
        <div class="action-panel">
            <div><strong>Next: study, then practise.</strong><p>Your ${escapeHTML(topicLabel)} practice set (${result.next_step && result.next_step.question_count ? result.next_step.question_count + " questions" : "your selected questions"}) is already prepared.</p></div>
            <div class="action-buttons">
                <button class="primary-button" data-action="choose-approach">Choose Your Learning Approach →</button>
                <button class="secondary-button" data-go="learn">Open learning plan</button>
                <button class="secondary-button" data-action="start-practice">Start adaptive practice →</button>
            </div>
        </div>`;
}

function renderEmptyAnalysis() {
    $("#analysisArea").innerHTML = `
        <div class="empty-state"><div class="empty-icon">◔</div><h3>No analysis yet</h3>
        <p>Complete the ${escapeHTML(currentTopicName())} diagnostic to see your score, weak concepts and learning interventions.</p>
        <button class="primary-button" data-action="start-diagnostic">Start diagnostic →</button></div>`;
}

function renderPracticeResult(result) {
    const progress = result.progress || {};
    const comparison = progress.comparison;
    const comparisonHTML = comparison ? `
        <div class="comparison-card"><span class="eyebrow">DIAGNOSTIC → PRACTICE</span>
            <div class="comparison-values">
                <div><strong>${comparison.initial_percentage}%</strong><small>Initial diagnostic</small></div>
                <span class="comparison-arrow">→</span>
                <div><strong>${comparison.latest_percentage}%</strong><small>Latest practice</small></div>
                <span class="change-pill ${comparison.point_change < 0 ? "negative" : ""}">${comparison.point_change > 0 ? "+" : ""}${comparison.point_change} points</span>
            </div><p class="muted">${escapeHTML(comparison.message)}</p></div>` : "";

    const conceptHTML = (progress.concepts || []).map(item => `
        <div class="concept-status-row"><strong>${escapeHTML(item.name || item.short)}</strong>
            <span>${item.diagnostic_percentage == null ? "—" : item.diagnostic_percentage + "%"} → ${item.practice_percentage == null ? "—" : item.practice_percentage + "%"}</span>
            <span class="status-badge ${escapeHTML(item.status)}">${escapeHTML(item.status.replace(/_/g, " "))}</span></div>`).join("");

    quizContainer("practice").innerHTML = `
        <div class="result-summary">
            <div class="score-circle"><strong>${result.percentage}%</strong><span>PRACTICE SCORE</span></div>
            <div class="score-copy"><span class="eyebrow">${escapeHTML((result.topic_name || currentTopicName()).toUpperCase())} · PRACTICE RESULT</span>
                <h3>Well done, ${escapeHTML(result.student)}.</h3>
                <p>You answered <strong>${result.score} of ${result.total}</strong> practice questions correctly.</p></div>
        </div>
        ${comparisonHTML}
        <div class="analysis-grid">
            <div><h3 class="subheading">Concept-wise practice accuracy</h3>${conceptBars(result.category_scores)}</div>
            <div class="weak-panel"><span class="eyebrow">AFTER PRACTICE</span>
                ${result.weak_area_names.length ? result.weak_area_names.map(n => `<div class="weak-item">↗ ${escapeHTML(n)}</div>`).join("") : '<div class="weak-item good">✓ All practised concepts reached the threshold.</div>'}
            </div>
        </div>
        <div class="concept-status-list"><h3 class="subheading">Diagnostic → practice by concept</h3>${conceptHTML}</div>
        <details class="review-section"><summary>Review all ${result.explanations.length} practice answers</summary>${reviewList(result.explanations)}</details>
        <div class="action-panel">
            <div><strong>Progress saved.</strong><p>View the full analytics and your attempt history.</p></div>
            <div class="action-buttons">
                <button class="secondary-button" data-action="start-diagnostic">Retake diagnostic ↻</button>
                <button class="primary-button" data-go="progress">View progress →</button>
            </div>
        </div>`;
    $("#practiceBadge").textContent = "Practice complete · " + currentTopicName();
}

/* ---------- Learning plan ---------- */

async function loadConcepts() {
    try {
        await ensureConcepts();
        renderLearn();
    } catch (error) {
        $("#learnArea").innerHTML = '<p class="error">' + escapeHTML(error.message) + "</p>";
    }
}

function renderLearn() {
    if (!state.concepts.length) return;
    const weak = state.weakConcepts;
    const ordered = state.concepts.slice().sort((a, b) => {
        const aw = weak.includes(a.key) ? 0 : 1;
        const bw = weak.includes(b.key) ? 0 : 1;
        return aw - bw;
    });
    $("#learnBadge").textContent = weak.length + " priority · " + currentTopicName();
    $("#learnArea").innerHTML = `
        <div class="learn-notice"><strong>Rule-based prioritisation for ${escapeHTML(currentTopicName())}.</strong>
        ${weak.length ? "Your weak concepts are expanded first: " + weak.map(k => escapeHTML(conceptName(k))).join(", ") + "."
                      : "No concepts were below threshold in your last diagnostic. All revision material is shown."}</div>
        ${ordered.map(item => {
            const isWeak = weak.includes(item.key);
            return `
            <details class="concept-card ${isWeak ? "priority" : ""}" ${isWeak ? "open" : ""}>
                <summary><span class="concept-index">${escapeHTML(item.short)}</span>
                    <strong>${escapeHTML(item.name)}</strong>
                    ${isWeak ? '<span class="status-badge weak">Priority</span>' : '<span class="status-badge steady">Revision</span>'}
                    <span class="summary-chevron">⌄</span></summary>
                <div class="concept-body">
                    <p>${escapeHTML(item.summary)}</p>
                    <h5>Explanation</h5><p>${escapeHTML(item.explanation)}</p>
                    <h5>Worked example</h5>
                    <pre><code>${escapeHTML(item.example_code)}</code></pre>
                    <p class="muted">${escapeHTML(item.example)}</p>
                    <h5>Check your understanding</h5>
                    <ul>${item.checklist.map(c => `<li>${escapeHTML(c)}</li>`).join("")}</ul>
                    <div class="recommendation-meta">
                        <div><strong>Key terms</strong><div class="chip-row">${item.key_terms.map(t => `<span class="chip">${escapeHTML(t)}</span>`).join("")}</div></div>
                        <div><strong>Practice activity</strong><p>${escapeHTML(item.practice)}</p></div>
                    </div>
                    <p class="muted small">${item.diagnostic_questions} diagnostic · ${item.practice_questions} practice questions in the bank.</p>
                </div>
            </details>`;
        }).join("")}
        <div class="action-panel"><div><strong>Finished studying?</strong><p>Practise the concepts selected for ${escapeHTML(currentTopicName())}.</p></div>
            <button class="primary-button" data-action="start-practice">Start adaptive practice →</button></div>`;
}

/* ---------- Progress and history ---------- */

async function loadHistory() {
    if (!state.student) { renderHistory(); return; }
    if (state.progress && state.progress.topic === state.topic) { renderHistory(); return; }
    await loadProgress();
}

async function loadProgress() {
    if (!state.student) return;
    const topic = state.topic;
    const student = state.student;
    const request = ++state.progressRequest;
    try {
        const [data, log] = await Promise.all([
            api("/api/progress?topic=" + encodeURIComponent(topic) + "&student=" + encodeURIComponent(student)),
            api("/api/history?topic=" + encodeURIComponent(topic) + "&student=" + encodeURIComponent(student))
        ]);
        if (request !== state.progressRequest || topic !== state.topic || student !== state.student) return;
        state.progress = data;
        state.questionResults = log.question_results || [];
        if (data.topics && data.topics.length) {
            state.topics = data.topics.map(item => ({
                key: item.topic,
                name: item.topic_name,
                attempt_count: item.attempt_count,
                latest_percentage: item.latest_percentage,
                comparison: item.comparison,
                description: state.topicMeta[item.topic] ? state.topicMeta[item.topic].description : "",
                icon: state.topicMeta[item.topic] ? state.topicMeta[item.topic].icon : "▦",
                concept_count: state.topicMeta[item.topic] ? state.topicMeta[item.topic].concept_count : 0,
                diagnostic_questions: state.topicMeta[item.topic] ? state.topicMeta[item.topic].diagnostic_questions : 0
            }));
            state.topicMeta = {};
            state.topics.forEach(item => { state.topicMeta[item.key] = item; });
            state.topicsLoaded = true;
            updateTopicBadge();
        }
        await ensureConcepts();
        if (request !== state.progressRequest || topic !== state.topic || student !== state.student) return;
        renderTopicSelector();
        renderDashboard();
        renderProgress();
        renderHistory();
        if (!state.lastDiagnostic || state.lastDiagnostic.topic !== state.topic) loadSavedAnalysis();
    } catch (error) {
        if (request !== state.progressRequest || topic !== state.topic || student !== state.student) return;
        $("#progressArea").innerHTML = '<p class="error">' + escapeHTML(error.message) + "</p>";
    }
}

async function loadSavedAnalysis() {
    if (!state.student) return;
    if (state.lastDiagnostic && state.lastDiagnostic.topic === state.topic) return;
    const topic = state.topic;
    const student = state.student;
    const request = ++state.analysisRequest;
    try {
        const data = await api(
            "/api/analysis?topic=" + encodeURIComponent(topic) +
            "&student=" + encodeURIComponent(student)
        );
        if (request !== state.analysisRequest || topic !== state.topic || student !== state.student) return;
        // A fresh diagnostic may have been submitted while this request was in flight.
        if (state.lastDiagnostic && state.lastDiagnostic.topic === state.topic) return;
        if (data.analysis) {
            state.lastDiagnostic = data.analysis;
            state.weakConcepts = data.analysis.weak_areas || [];
            renderAnalysis(data.analysis);
        } else {
            renderEmptyAnalysis();
        }
    } catch (error) {
        if (request !== state.analysisRequest || topic !== state.topic || student !== state.student) return;
        if (!state.lastDiagnostic) renderEmptyAnalysis();
    }
}

function renderDashboard() {
    const data = state.progress && state.progress.topic === state.topic ? state.progress : null;
    const attempts = data ? data.attempts : [];
    const diagnostics = attempts.filter(a => a.stage === "diagnostic");
    const practices = attempts.filter(a => a.stage === "practice");
    const latestDiag = diagnostics.length ? diagnostics[diagnostics.length - 1] : null;
    const latestPractice = practices.length ? practices[practices.length - 1] : null;
    const weak = latestDiag ? (latestDiag.weak_areas || []).length : 0;
    const comparison = data && data.comparison;
    const setText = (id, val) => { const el = document.querySelector(id); if (el) el.textContent = val; };
    setText("#dashScore", latestDiag ? latestDiag.percentage + "%" : "—");
    setText("#dashPractice", latestPractice ? latestPractice.percentage + "%" : "0");
    setText("#dashWeak", latestDiag ? String(weak) : "—");
    setText("#dashAttempts", String(attempts.length));
    setText("#streakValue", String(attempts.length));
    setText("#dashGreeting", "Welcome back, " + (state.student || "Student"));
    setText("#dashMessage", attempts.length ? "Ready to continue your " + currentTopicName() + " learning path?" : "Start a " + currentTopicName() + " diagnostic to build your personal learning plan.");
    const startBtn = $("#dashStart"); if (startBtn) startBtn.textContent = latestDiag ? "Retake diagnostic" : "Start diagnostic";
    const cont = $("#dashContinue");
    if (cont) { cont.innerHTML = 'Resume Drill <span aria-hidden="true">→</span>'; cont.onclick = () => { if (!latestDiag) startQuiz("diagnostic"); else if (state.weakConcepts.length || weak) startQuiz("practice"); else showScreen("learn"); }; }
    setText("#heroTopicLabel", currentTopicName());
    setText("#heroNextTarget", !latestDiag ? "Complete diagnostic assessment" : (weak ? "Strengthen weak concepts" : "Continue adaptive practice"));
    setText("#heroGainPill", comparison ? ((comparison.point_change > 0 ? "+" : "") + comparison.point_change + " pts") : (latestDiag ? latestDiag.percentage + "% score" : "Start diagnostic"));
    setText("#heroMeta", attempts.length ? attempts.length + " saved attempt" + (attempts.length === 1 ? "" : "s") : "No attempts yet");
    setText("#progressChipText", latestPractice ? "Latest practice: " + latestPractice.percentage + "%" : (latestDiag ? "Diagnostic completed" : "Current learning progress"));
    setText("#telemetryNote", latestDiag ? "Updated from last diagnostic" : "Awaiting data");
    setText("#masteryRing", latestDiag ? latestDiag.percentage + "%" : "—");
    setText("#masterySub", comparison ? ((comparison.point_change > 0 ? "+" : "") + comparison.point_change + " pts vs diagnostic") : "Most recent diagnostic");
    setText("#diagnosticScore", latestDiag ? (latestDiag.score + "/" + latestDiag.total) : "—");
    setText("#diagnosticTag", latestDiag ? (latestDiag.percentage >= 70 ? "On track" : "Needs focus") : "No data");
    setText("#diagnosticSub", latestDiag ? "Latest diagnostic score" : "Complete a diagnostic");
    setText("#attentionSub", latestDiag ? (weak ? weak + " concept(s) below 70%" : "No weak concepts detected") : "Weak concepts below 70%");
    setText("#accuracySub", attempts.length ? (practices.length + " practice set(s)") : "Total saved attempts");
    const attDot = document.querySelector("#attentionDot"); if (attDot) attDot.style.background = weak ? "var(--err)" : "var(--ok)";
    const headerAvatar = document.querySelector("#headerAvatar"); if (headerAvatar) headerAvatar.textContent = (state.student||"S").trim().charAt(0).toUpperCase() || "S";
    renderRecommendationCard(latestDiag);
    renderRecentActivity(attempts);
    renderTopicChips();
}

function renderRecommendationCard(latestDiag) {
    const box = $("#recommendationArea"); if (!box) return;
    if (!latestDiag) { box.innerHTML = `<div class="stitch-card rec-card empty-rec"><p class="muted">Complete a diagnostic to generate rule-based recommendations.</p><button class="primary-button small-btn" data-action="start-diagnostic">Start diagnostic</button></div>`; return; }
    const weak = state.weakConcepts.length ? state.weakConcepts : (latestDiag.weak_areas || []);
    if (!weak.length) { box.innerHTML = `<div class="stitch-card rec-card"><span class="rec-priority">ON TRACK</span><h4>${escapeHTML(currentTopicName())} mastery is stable</h4><p>No concepts fell below the 70% threshold in your latest diagnostic. Continue with adaptive practice to reinforce learning.</p><div class="rec-actions"><div class="rec-prompts"><span>1</span><span>2</span><span>3</span></div><button class="primary-button small-btn" data-action="start-practice">Start Practice</button></div></div>`; return; }
    const topKey = weak[0];
    const rec = (latestDiag.recommendations || []).find(r => r.key === topKey) || (latestDiag.recommendations || [])[0] || {name: conceptName(topKey), explanation: "Focus on this concept to improve your score.", activity: "Practice targeted questions."};
    box.innerHTML = `<div class="stitch-card rec-card"><span class="rec-priority">HIGHEST PRIORITY</span><h4>${escapeHTML(rec.name || conceptName(topKey))}</h4><p>${escapeHTML(rec.explanation || "This concept was identified as weak in your latest diagnostic.")}</p><div class="rec-meta"><span>Rule-based recommendation</span><span>${weak.length} weak concept${weak.length===1?"":"s"}</span><span>${escapeHTML(currentTopicName())}</span></div><div class="rec-actions"><div class="rec-prompts"><span>1</span><span>2</span><span>3</span></div><button class="primary-button small-btn" data-action="start-practice">Start Drill</button></div></div>`;
}

function renderRecentActivity(attempts) {
    const box = $("#recentActivity"); if (!box) return;
    if (!attempts.length) { box.innerHTML = `<div class="stitch-card empty-rec"><p class="muted">No saved attempts yet.</p></div>`; return; }
    const recent = attempts.slice().reverse().slice(0, 3);
    box.innerHTML = recent.map(item => `<div class="stitch-card recent-item"><div class="recent-left"><div class="recent-icon">${item.stage === "diagnostic" ? "◎" : "✧"}</div><div style="min-width:0"><div class="recent-name">${escapeHTML(item.stage === "diagnostic" ? "Diagnostic Assessment" : "Adaptive Practice")}</div><div class="recent-sub"><b>${item.score}/${item.total}</b> · ${item.percentage}% · ${escapeHTML((item.created_at||"").slice(0,16))}</div></div></div><button class="recent-btn" data-go="${item.stage === "diagnostic" ? "analysis" : "progress"}" type="button">${item.stage === "diagnostic" ? "Review" : "Insights"}</button></div>`).join("");
}

function attemptChart(attempts) {
    if (!attempts.length) return "";
    const width = 640, height = 190, pad = 30;
    const step = attempts.length === 1 ? 0 : (width - pad * 2) / (attempts.length - 1);
    const points = attempts.map((a, i) => {
        const x = pad + i * step;
        const y = height - pad - (a.percentage / 100) * (height - pad * 2);
        return { x, y, attempt: a };
    });
    const line = points.map(p => p.x.toFixed(1) + "," + p.y.toFixed(1)).join(" ");
    const dots = points.map(p => `
        <circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="5"
                class="chart-dot ${p.attempt.stage}" />
        <text x="${p.x.toFixed(1)}" y="${(p.y - 12).toFixed(1)}" class="chart-label">${p.attempt.percentage}%</text>`).join("");
    return `
        <div class="chart-wrap"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Attempt score trend">
            ${[0, 25, 50, 75, 100].map(v => {
                const y = height - pad - (v / 100) * (height - pad * 2);
                return `<line x1="${pad}" y1="${y}" x2="${width - pad}" y2="${y}" class="chart-grid" />
                        <text x="2" y="${y + 4}" class="chart-axis">${v}</text>`;
            }).join("")}
            <polyline points="${line}" class="chart-line" />
            ${dots}
        </svg></div>
        <div class="chart-legend"><span><i class="legend-dot diagnostic"></i> Diagnostic</span><span><i class="legend-dot practice"></i> Practice</span></div>`;
}

function renderProgress() {
    const data = state.progress && state.progress.topic === state.topic ? state.progress : null;
    if (!data || !data.attempts.length) {
        $("#progressArea").innerHTML = `
            <div class="empty-state"><div class="empty-icon">↗</div><h3>No ${escapeHTML(currentTopicName())} progress recorded yet</h3>
                <p>Finish a diagnostic and an adaptive practice set for this topic to see your improvement.</p>
                <button class="primary-button" data-action="start-diagnostic">Start diagnostic →</button></div>`;
        return;
    }
    const comparison = data.comparison;
    const conceptRows = data.concepts.map(item => `
        <tr><td><strong>${escapeHTML(item.name || item.short)}</strong>${item.was_weak ? '<span class="was-weak">was weak</span>' : ""}</td>
            <td>${item.diagnostic_percentage == null ? "—" : item.diagnostic_percentage + "%"}</td>
            <td>${item.practice_percentage == null ? "—" : item.practice_percentage + "%"}</td>
            <td>${item.point_change == null ? "—" : (item.point_change > 0 ? "+" : "") + item.point_change}</td>
            <td><span class="status-badge ${escapeHTML(item.status)}">${escapeHTML(item.status.replace(/_/g, " "))}</span></td></tr>`).join("");

    $("#progressArea").innerHTML = `
        <div class="metrics-grid compact-metrics">
            <div class="metric-card"><span class="metric-label">${escapeHTML(currentTopicName().toUpperCase())} ATTEMPTS</span><strong>${data.counts.attempt_count}</strong><small>Saved attempts</small></div>
            <div class="metric-card"><span class="metric-label">DIAGNOSTICS</span><strong>${data.counts.diagnostic_count}</strong><small>Initial evaluations</small></div>
            <div class="metric-card"><span class="metric-label">PRACTICE SETS</span><strong>${data.counts.practice_count}</strong><small>Adaptive sessions</small></div>
            <div class="metric-card"><span class="metric-label">POINT CHANGE</span><strong>${comparison ? (comparison.point_change > 0 ? "+" : "") + comparison.point_change : "—"}</strong><small>Diagnostic → practice</small></div>
        </div>
        ${comparison ? `<div class="comparison-card"><span class="eyebrow">${escapeHTML(currentTopicName().toUpperCase())} LEARNING IMPROVEMENT</span>
            <div class="comparison-values">
                <div><strong>${comparison.initial_percentage}%</strong><small>First diagnostic</small></div>
                <span class="comparison-arrow">→</span>
                <div><strong>${comparison.latest_percentage}%</strong><small>Latest practice</small></div>
                <span class="change-pill ${comparison.point_change < 0 ? "negative" : ""}">${comparison.point_change > 0 ? "+" : ""}${comparison.point_change} percentage points</span>
            </div><p class="muted">${escapeHTML(comparison.message)}</p></div>` : ""}
        <h3 class="subheading">Score trend</h3>${attemptChart(data.attempts)}
        <h3 class="subheading">Concept-level improvement</h3>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Concept</th><th>Diagnostic</th><th>Practice</th><th>Change</th><th>Status</th></tr></thead>
            <tbody>${conceptRows}</tbody></table></div>
        <div class="action-panel"><div><strong>Want to improve further?</strong><p>Retake the ${escapeHTML(currentTopicName())} diagnostic to reset your learning plan.</p></div>
            <button class="primary-button" data-action="start-diagnostic">Retake diagnostic ↻</button></div>`;
}

function renderHistory() {
    const data = state.progress && state.progress.topic === state.topic ? state.progress : null;
    const area = $("#historyArea");
    if (!data || !data.attempts.length) {
        area.innerHTML = '<div class="empty-state"><p>No saved ' + escapeHTML(currentTopicName()) + ' attempts yet. Your history will appear here.</p></div>';
        return;
    }
    const attempts = data.attempts.filter(a => state.historyFilter === "all" || a.stage === state.historyFilter).slice().reverse();
    if (!attempts.length) {
        area.innerHTML = '<div class="empty-state"><p>No ' + escapeHTML(currentTopicName()) + ' attempts match this filter.</p></div>';
        return;
    }
    const rows = attempts.map(item => {
        const bars = Object.entries(item.category_scores).filter(([, v]) => v.total > 0).map(([key, v]) => {
            const pct = Math.round(v.correct / v.total * 100);
            return `<div class="history-concept"><span>${escapeHTML(conceptName(key))}</span>
                <div class="progress-track"><div class="progress-fill ${pct < 70 ? "low" : ""}" style="width:${pct}%"></div></div><b>${pct}%</b></div>`;
        }).join("");
        return `
        <details class="history-item">
            <summary><span class="history-icon">${item.stage === "diagnostic" ? "◎" : "✧"}</span>
                <span class="history-name"><strong>${escapeHTML(currentTopicName())} · ${item.stage === "diagnostic" ? "Diagnostic" : "Adaptive Practice"}</strong>
                    <small>${escapeHTML(item.created_at)}</small></span>
                <span class="history-score">${item.score}/${item.total}</span>
                <span class="history-percent">${item.percentage}%</span><span class="summary-chevron">⌄</span></summary>
            <div class="history-detail">
                <p><strong>Weak concepts:</strong> ${item.weak_areas.length ? item.weak_areas.map(k => escapeHTML(conceptName(k))).join(", ") : "None detected"}</p>
                ${bars}
            </div>
        </details>`;
    }).join("");

    const log = state.questionResults.slice(0, 20).map(item => `
        <div class="log-row"><span class="${item.is_correct ? "correct-mark" : "wrong-mark"}">${item.is_correct ? "✓" : "✕"}</span>
            <span>${escapeHTML(conceptName(item.category))}</span>
            <span class="muted">${escapeHTML(item.stage)} · ${escapeHTML(item.created_at)}</span></div>`).join("");

    area.innerHTML = `
        <div class="history-badge">Showing ${escapeHTML(currentTopicName())} only</div>
        <div class="history-list">${rows}</div>
        <details class="review-section"><summary>Recent ${escapeHTML(currentTopicName())} answer log (${Math.min(state.questionResults.length, 20)} of ${state.questionResults.length})</summary>
            ${log || '<p class="muted">No per-question details available for older imported attempts.</p>'}</details>`;
}

/* ---------- Wiring ---------- */

$("#beginButton").addEventListener("click", beginLearning);
$("#dashStart").addEventListener("click", () => startQuiz("diagnostic"));
entryName.addEventListener("keydown", event => { if (event.key === "Enter") beginLearning(); });
$("#changeStudentButton").addEventListener("click", changeStudent);
$("#refreshProgress").addEventListener("click", () => { loadProgress(); showToast("Progress refreshed."); });

document.querySelectorAll("#sideNav, .bottom-nav").forEach(nav => nav.addEventListener("click", event => {
    const button = event.target.closest("[data-screen]");
    if (button) showScreen(button.dataset.screen);
}));
const profileBtn = document.querySelector("#profileButton");
if (profileBtn) profileBtn.addEventListener("click", () => { if (state.student) { changeStudent(); } else { showScreen("welcome"); } });
document.addEventListener("click", event => {
    const chip = event.target.closest(".topic-chip[data-topic]");
    if (chip) { selectTopic(chip.dataset.topic); }
});

$("#topicSelector").addEventListener("click", event => {
    const button = event.target.closest("[data-topic]");
    if (button) selectTopic(button.dataset.topic);
});

$("#historyFilter").addEventListener("click", event => {
    const button = event.target.closest("[data-filter]");
    if (!button) return;
    state.historyFilter = button.dataset.filter;
    document.querySelectorAll("#historyFilter .filter-button").forEach(b => b.classList.toggle("active", b === button));
    renderHistory();
});

document.addEventListener("click", event => {
    const go = event.target.closest("[data-go]");
    if (go) { showScreen(go.dataset.go); return; }
    const action = event.target.closest("[data-action]");
    if (!action) return;
    if (action.dataset.action === "start-diagnostic") startQuiz("diagnostic");
    if (action.dataset.action === "start-practice") startQuiz("practice");
    if (action.dataset.action === "choose-approach") showScreen("approach");
    // two-step: pick approach (mark selected) then Start Learning; also keep one-step start
    if (action.dataset.action === "pick-approach") pickApproach(action.dataset.approach);
    if (action.dataset.action === "retry-learning") { if (action.dataset.approach) selectApproach(action.dataset.approach); }
    if (action.dataset.action === "complete-concept") completeConcept(action);
    if (action.dataset.action === "check-understanding") checkUnderstanding(action);
    if (action.dataset.action === "check-knowledge") checkKnowledge(action);
    if (action.dataset.action === "check-predict") checkPredict(action);
    if (action.dataset.action === "reveal-solution") { const t = document.getElementById(action.dataset.target); if (t) t.hidden = !t.hidden; }
    if (action.dataset.action === "start-learning") { const a = action.dataset.approach || state.selectedApproach; if (a) selectApproach(a); }
    if (action.dataset.action === "select-approach") selectApproach(action.dataset.approach);
});

async function checkServer() {
    try {
        const data = await api("/api/health");
        if (data.topics) {
            const badge = document.querySelector("#currentTopicName");
            if (badge) badge.title = data.topics + " topics available";
        }
    } catch (error) {
        showToast(error.message, "error");
    }
}
checkServer();

async function bootstrap() {
    await checkBackendAvailability();
    await loadTopics();
    if (state.student) {
        showScreen("dashboard");
        await loadProgress();
    } else {
        showScreen("welcome");
    }
}
bootstrap();

// --- Backend availability & online resilience ---

// Track backend status in state
state.isBackendAvailable = false;
state.backendCheckTimestamp = 0;

// Check backend availability via /api/health
async function checkBackendAvailability() {
    try {
        const r = await fetch("/api/health", { credentials: "include" });
        state.isBackendAvailable = r.ok;
        state.backendCheckTimestamp = Date.now();
    } catch (e) {
        state.isBackendAvailable = false;
        state.backendCheckTimestamp = Date.now();
    }
}

// Show offline banner when backend is unreachable (Render Free plan sleeping)
function showBackendUnavailable() {
    const existing = document.querySelector('.backend-status');
    if (existing) existing.remove();

    const statusDiv = document.createElement('div');
    statusDiv.className = 'backend-status';
    statusDiv.innerHTML = `
        <div style="padding: 20px; background: #ffebee; border: 1px solid #ef9a9a; border-radius: 8; margin: 20px 0;">
            <h4 style="margin-top: 0; color: #c62828;">Backend Service Unavailable</h4>
            <p>The COGNITARA backend service is currently unreachable. This may be due to:</p>
            <ul style="margin-bottom: 0;">
                <li>The backend dyno is sleeping (Free plan)</li>
                <li>Network connectivity issues</li>
                <li>The backend is restarting</li>
            </ul>
            <p>Some features may not work until the backend is available.</p>
            <button id="retryBackendBtn" style="margin-top: 10px; padding: 8px 16px;">Retry</button>
        </div>
    `;

    const header = document.querySelector('header');
    if (header && header.parentNode) {
        header.parentNode.insertBefore(statusDiv, header.nextSibling);
    } else if (document.body) {
        document.body.insertBefore(statusDiv, document.body.firstChild);
    }

    const retryBtn = document.getElementById('retryBackendBtn');
    if (retryBtn) {
        retryBtn.addEventListener('click', async () => {
            await checkBackendAvailability();
            loadTopics();
        });
    }
}

// Hide offline banner
function hideBackendUnavailable() {
    const existing = document.querySelector('.backend-status');
    if (existing) existing.remove();
    state.isBackendAvailable = true;
}

// Initial backend check and periodic health check (every 30 min to detect Render sleep)
state.backendCheckTimestamp = Date.now();
setInterval(async () => {
    const now = Date.now();
    if (now - state.backendCheckTimestamp > 60000) {
        await checkBackendAvailability();
    }
}, 60000);


/* ---------- Three selectable personalized learning approaches ---------- */

function _approachEsc(s) { return escapeHTML(s == null ? "" : String(s)); }

async function renderApproach() {
    const box = $("#approachArea");
    if (!box) return;
    if (!state.student) {
        box.innerHTML = '<div class="empty-state"><div class="empty-icon">◔</div><h3>Sign in first</h3><p>Enter your name, complete a diagnostic, then choose a learning approach.</p></div>';
        return;
    }
    box.innerHTML = '<p class="loading">Loading learning approaches…</p>';
    try {
        const data = await api("/api/learning-approaches?" + new URLSearchParams({ topic: state.topic }).toString());
        renderApproachCards(box, data);
    } catch (error) {
        box.innerHTML = '<div class="empty-state"><div class="empty-icon">!</div><h3>Could not load approaches</h3><p>' + _approachEsc(error.message) + '</p><button class="secondary-button" data-go="analysis">Back to analysis</button></div>';
    }
}

function renderApproachCards(box, data) {
    const approaches = data.approaches || [];
    const current = data.current_approach || null;
    if (!approaches.length) {
        box.innerHTML = '<div class="empty-state"><div class="empty-icon">◔</div><h3>No approaches available</h3><p>Complete a diagnostic first.</p></div>';
        return;
    }
    const weak = (data.weak_area_names && data.weak_area_names.length)
        ? '<p class="approach-weak"><strong>Personalised to your results.</strong> Weak concepts first: ' + data.weak_area_names.map(_approachEsc).join(", ") + '.</p>'
        : '<p class="approach-weak muted">No weak concepts detected; you will get challenging review.</p>';
    const hint = data.has_diagnostic ? '' : '<p class="muted small">Complete a diagnostic for personalisation; general content shown.</p>';
    const selected = state.selectedApproach || current || null;
    const cards = approaches.map(a => {
        const sel = selected === a.key;
        return ''
            + '<div class="approach-card ' + (sel ? 'selected' : '') + '" role="radio" aria-checked="' + sel + '" data-approach="' + _approachEsc(a.key) + '">'
            +   '<span class="approach-badge">' + _approachEsc(a.short) + '</span>'
            +   '<h4 class="approach-name">' + _approachEsc(a.name) + '</h4>'
            +   '<p class="approach-explanation">' + _approachEsc(a.explanation) + '</p>'
            +   '<p class="approach-experience"><strong>What you will experience:</strong> ' + _approachEsc(a.experience) + '</p>'
            +   '<button type="button" class="approach-cta primary-button" data-action="pick-approach" data-approach="' + _approachEsc(a.key) + '">'
            +     (sel ? 'Selected ✓' : 'Select') + '</button>'
            + '</div>';
    }).join("");
    const anySelected = !!selected;
    box.innerHTML = ''
        + '<div class="approach-intro"><h3 class="approach-title">Choose Your Learning Approach</h3>'
        +   '<p class="muted">Select ONE approach, then press <strong>Start Learning</strong>. Rule-based; personalised to ' + _approachEsc(data.topic_name || currentTopicName()) + '; no trained ML.</p>'
        +   weak + hint
        + '</div>'
        + '<div class="approach-grid" role="radiogroup" aria-label="Learning approach">' + cards + '</div>'
        + '<div class="approach-start-bar">'
        +   '<span class="approach-selected-label">' + (anySelected ? 'Selected: ' + _approachEsc(selected) : 'No approach selected yet') + '</span>'
        +   '<button type="button" class="primary-button approach-start-all" data-action="start-learning" ' + (anySelected ? '' : 'disabled') + '>Start Learning →</button>'
        + '</div>'
        + '<p class="approach-note muted small">One approach at a time. Back navigation will not duplicate your choice.</p>';
}

function pickApproach(approach) {
    if (!approach) return;
    state.selectedApproach = approach;
    // mark selection WITHOUT re-fetching/re-rendering (avoids async race + blank)
    const box = $("#approachArea"); if (!box) return;
    box.querySelectorAll(".approach-card").forEach(card => {
        const on = card.dataset.approach === approach;
        card.classList.toggle("selected", on);
        card.setAttribute("aria-checked", on ? "true" : "false");
        const cta = card.querySelector("[data-action='pick-approach']");
        if (cta) cta.textContent = on ? "Selected ✓" : "Select";
    });
    const start = box.querySelector("[data-action='start-learning']");
    if (start) start.disabled = false;
    const label = box.querySelector(".approach-selected-label");
    if (label) label.textContent = "Selected: " + approach;
}

let approachRenderSeq = 0;

async function selectApproach(approach) {
    if (!approach) return;
    const box = $("#approachArea");
    const mySeq = ++approachRenderSeq;          // async race guard
    if (box) box.innerHTML = '<p class="loading">Starting ' + _approachEsc(approach) + '…</p>';
    try {
        const res = await api("/api/learning-approach", {
            method: "POST",
            body: JSON.stringify({ approach: approach, topic: state.topic }),
        });
        if (mySeq !== approachRenderSeq) return; // a newer render won; don't overwrite/blank
        state.learningApproach = res.approach;
        state.learningPath = res.learning_path || {};
        // All three approaches render the complete learning workspace (never blank).
        // Practice-Based / Dry-Run includes practice_questions to continue to targeted
        // practice after the lesson; the practice quiz screen remains available separately.
        renderLearningPath(box, res);
    } catch (error) {
        if (mySeq !== approachRenderSeq) return;
        // never leave a blank screen: visible error + recovery action
        if (box) box.innerHTML =
            '<div class="empty-state approach-error"><div class="empty-icon">!</div>'
            + '<h3>Could not start this learning approach</h3>'
            + '<p>' + _approachEsc(error.message || "Unknown error") + '</p>'
            + '<button class="secondary-button" data-action="retry-learning" data-approach="' + _approachEsc(approach) + '" type="button">Retry</button>'
            + ' <button class="secondary-button" data-action="choose-approach" type="button">Back to approaches</button></div>';
        showToast(error.message, "error");
    }
}

function renderLearningPath(box, res) {
    if (!box) return;
    const lp = res.learning_path || {};
    const topicName = _approachEsc(lp.topic_name || currentTopicName());
    const weakNames = (lp.weak_area_names || []).filter(Boolean);
    const weakNote = weakNames.length
        ? '<p class="approach-weak"><strong>Personalised from your assessment.</strong> Weak concepts first: ' + weakNames.map(_approachEsc).join(", ") + '.</p>'
        : '<p class="approach-weak muted">No weak concepts detected; reviewing all concepts; challenging review where proficient.</p>';
    let body = '', kind = _approachEsc(lp.approach_name || "LEARNING APPROACH");
    try {
        if (lp.kind === "concept") body = renderConceptPath(lp);
        else if (lp.kind === "example") body = renderExamplePath(lp);
        else if (lp.kind === "practice") body = renderDryRunPath(lp);
    } catch (e) {
        // never blank: fall back to a minimal but real render
        body = '<p class="muted">Content could not be fully rendered. Core concepts are still available above; you can retry or choose another approach.</p>';
    }
    if (!body) body = '<p class="muted">No module content available for this topic. Complete a diagnostic or choose another approach.</p>';

    // personalized learning objectives (real; derived from assessment + topic)
    const objectives = weakNames.length
        ? '<li>Strengthen your weak concepts first: ' + weakNames.map(_approachEsc).join(", ") + '.</li>'
        : '<li>Review every ' + topicName + ' concept and check your understanding.</li>';
    const objBlock = '<div class="learning-objectives"><h4>Your learning objectives</h4><ul>'
        + objectives
        + '<li>Understand each concept and complete the knowledge checks.</li>'
        + '<li>Track your progress and revisit anything incomplete.</li></ul></div>';

    box.innerHTML = ''
        + '<div class="approach-started learning-workspace">'
        +   '<div class="section-head workspace-head"><div>'
        +     '<span class="eyebrow">' + kind + ' · ' + topicName + '</span>'
        +     '<h3>' + _approachEsc(lp.title || "Learning module") + '</h3>'
        +     '<p class="muted small">' + topicName + ' · rule-based; no trained ML. ' + _approachEsc(lp.instruction || "") + '</p></div>'
        +     '<div class="workspace-actions-top">'
        +       '<button class="secondary-button small-btn" data-action="choose-approach" type="button">← Back to approaches</button>'
        +     '</div></div>'
        +   '<div class="module-progress"><div class="module-progress-label" id="moduleProgressLabel">0 completed · 0%</div>'
        +     '<div class="module-progress-track"><div class="module-progress-bar" id="moduleProgressBar" style="width:0%"></div></div></div>'
        +   weakNote
        +   objBlock
        +   '<div class="learning-body">' + body + '</div>'
        +   '<div class="action-panel"><div><strong>Next: practise &amp; track.</strong><p>Progress and history update; nothing is double-counted on refresh.</p></div>'
        +     '<div class="action-buttons">'
        +       '<button class="primary-button" data-action="start-practice">Start adaptive practice →</button>'
        +       '<button class="secondary-button" data-go="progress">Progress</button>'
        +       '<button class="secondary-button" data-go="history">History</button>'
        +       '<button class="secondary-button" data-action="choose-approach">Choose another approach</button>'
        +     '</div></div>'
        + '</div>';
    // nav within module
    restoreModuleProgress();
    updateModuleProgress();
}

function renderConceptPath(lp) {
    const items = (lp.concepts || []).filter(Boolean);
    if (!items.length) return '<p class="muted">No concepts available for this topic yet.</p>';
    return '<ol class="concept-steps">' + items.map((c, idx) => {
        const step = (c.step || idx + 1), total = (c.total_steps || items.length);
        const itemKey = 'concept:' + (c.category || idx);
        const weak = !!c.weak;
        const check = (c.understanding_check || {});
        const checkHtml = check.question
            ? '<div class="understanding-check"><strong>Understanding check:</strong><p>'
            + _approachEsc(check.question) + '</p>'
            + '<div class="check-options">' + (check.options || []).map((opt, oi) => '<label class="check-option"><input type="radio" name="check-' + idx + '" value="' + oi + '"><span>' + _approachEsc(opt) + '</span></label>').join("")
            + '</div>'
            + '<button type="button" class="secondary-button small-btn" data-action="check-understanding" data-concept-idx="' + idx + '" data-check-answer="' + (check.answer != null ? check.answer : "") + '">Check answer</button>'
            + '<div class="check-feedback" id="check-feedback-' + idx + '"></div></div>'
            : '';
        return ''
            + '<li class="concept-step' + (weak ? ' weak' : '') + '" id="concept-' + (idx + 1) + '" data-concept-item="' + _approachEsc(itemKey) + '">'
            +   '<div class="concept-step-head"><span class="concept-num">' + step + '/' + total + '</span>'
            +     '<strong>' + _approachEsc(c.name || ("Concept " + step)) + '</strong>'
            +     (weak ? '<span class="tag weak-tag">Weak — extra focus</span>' : '<span class="tag ok-tag">Proficient</span>') + '</div>'
            +   (c.objective ? '<p class="concept-objective"><strong>Objective:</strong> ' + _approachEsc(c.objective) + '</p>' : '')
            +   (c.diagram_type ? '<div class="diagram-wrap" data-diagram="' + _approachEsc(c.diagram_type) + '" data-topic="' + _approachEsc(lp.topic || "") + '" data-concept="' + _approachEsc(c.category || "") + '">'
            +     '<div class="diagram-placeholder" role="img" aria-label="Diagram: ' + _approachEsc(c.diagram_type) + '"></div>'
            +     '<p class="diagram-desc">' + _approachEsc(c.visual_description || "") + '</p>'
            +   '</div>' : '')
            +   (c.summary || c.simple_explanation ? '<p class="concept-summary">' + _approachEsc(c.simple_explanation || c.summary) + '</p>' : '')
            +   (c.explanation ? '<p class="concept-explanation">' + _approachEsc(c.explanation) + '</p>' : '')
            +   (c.analogy ? '<div class="analogy-box"><strong>Real-world analogy:</strong> <em>' + _approachEsc(c.analogy) + '</em></div>' : '')
            +   (c.worked_example ? '<div class="worked-example"><strong>Worked example:</strong><p>' + _approachEsc(c.worked_example) + '</p></div>' : '')
            +   (c.key_takeaways && c.key_takeaways.length ? '<div class="key-takeaways"><strong>Key takeaways:</strong><ul>' + c.key_takeaways.map(t => '<li>' + _approachEsc(t) + '</li>').join("") + '</ul></div>' : '')
            +   (c.key_terms && c.key_terms.length ? '<div class="definitions"><strong>Definitions / key terms:</strong><ul>' + c.key_terms.map(t => '<li>' + _approachEsc(t) + '</li>').join("") + '</ul></div>' : '')
            +   checkHtml
            +   (c.practice ? '<p class="muted small"><strong>Try:</strong> ' + _approachEsc(c.practice) + '</p>' : '')
            +   (weak ? '<p class="muted small"><strong>Extra support:</strong> this concept was weak in your assessment; re-read the explanation + example, then check yourself.</p>' : '<p class="muted small"><strong>You did well here.</strong> Quick review or continue; challenging practice is available.</p>')
            +   '<div class="concept-controls">'
            +     '<button type="button" class="primary-button small-btn complete-concept" data-action="complete-concept" data-concept="' + _approachEsc(c.category || "") + '" data-item="' + _approachEsc(itemKey) + '">Mark understood / complete concept</button>'
            +     '<span class="completed-tag">✓ Completed</span>'
            +   '</div>'
            +   '<div class="concept-nav">'
            +     (idx > 0 ? '<a class="secondary-button small-btn" href="#concept-' + (idx) + '">← Previous concept</a>' : '<span></span>')
            +     (idx < items.length - 1 ? '<a class="primary-button small-btn" href="#concept-' + (idx + 2) + '">Continue to next concept →</a>' : '<button type="button" class="primary-button small-btn" data-action="start-practice">Continue to practice →</button>')
            +   '</div>'
            + '</li>';
    }).join("") + '</ol>';
}

function renderExamplePath(lp) {
    const items = (lp.concepts || []).filter(Boolean);
    if (!items.length) return '<p class="muted">No examples available for this topic yet.</p>';
    return '<div class="example-concepts">' + items.map((c, idx) => {
        const weak = !!c.weak, itemKey = 'example:' + (c.category || idx);
        const kcHtml = (c.knowledge_check || []).map((q, qi) =>
            '<div class="knowledge-check-item"><strong>Q' + (qi + 1) + ':</strong> ' + _approachEsc(q.question) + '<br>'
            + (q.options || []).map((opt, oi) => '<label class="check-option"><input type="radio" name="kc-' + idx + '-' + qi + '" value="' + oi + '"><span>' + _approachEsc(opt) + '</span></label>').join("")
            + '<button type="button" class="secondary-button small-btn" data-action="check-knowledge" data-concept-idx="' + idx + '" data-kc-idx="' + qi + '" data-kc-answer="' + (q.answer != null ? q.answer : "") + '">Check</button>'
            + '<div class="kc-feedback" id="kc-feedback-' + idx + '-' + qi + '"></div></div>').join("");
        return '<section class="example-concept' + (weak ? ' weak' : '') + '" data-concept-item="' + _approachEsc(itemKey) + '">'
            +   '<h4>' + _approachEsc(c.name || ("Concept " + (idx + 1))) + (weak ? ' <span class="tag weak-tag">Weak — extra focus</span>' : ' <span class="tag ok-tag">Proficient — harder variant</span>') + '</h4>'
            +   (c.what_is ? '<p class="we-what"><strong>What is it?</strong> ' + _approachEsc(c.what_is) + '</p>' : '')
            +   (c.why_needed ? '<p class="we-why"><strong>Why is it needed?</strong> ' + _approachEsc(c.why_needed) + '</p>' : '')
            +   (c.how_it_works ? '<p class="we-how"><strong>How does it work?</strong> ' + _approachEsc(c.how_it_works) + '</p>' : '')
            +   (c.terminology && c.terminology.length ? '<div class="definitions"><strong>Terminology:</strong><ul>' + c.terminology.map(t => '<li>' + _approachEsc(t) + '</li>').join("") + '</ul></div>' : '')
            +   (c.steps && c.steps.length ? '<div class="step-by-step"><strong>Step by step:</strong><ol>' + c.steps.map(s => '<li>' + _approachEsc(s) + '</li>').join("") + '</ol></div>' : '')
            +   (c.syntax_or_algorithm ? '<pre class="we-solution"><strong>Syntax / algorithm:</strong>\n' + _approachEsc(c.syntax_or_algorithm) + '</pre>' : '')
            +   (c.worked_example ? '<div class="worked-example"><strong>Worked example:</strong><p>' + _approachEsc(c.worked_example) + '</p></div>' : '')
            +   (c.complexity ? '<p class="muted small"><strong>Complexity:</strong> ' + _approachEsc(c.complexity) + '</p>' : '')
            +   (c.common_mistakes && c.common_mistakes.length ? '<div class="common-mistakes"><strong>Common mistakes:</strong><ul>' + c.common_mistakes.map(t => '<li>' + _approachEsc(t) + '</li>').join("") + '</ul></div>' : '')
            +   kcHtml
            +   '<div class="concept-controls"><button type="button" class="primary-button small-btn" data-action="complete-concept" data-concept="' + _approachEsc(c.category || "") + '" data-item="' + _approachEsc(itemKey) + '">Mark understood / complete concept</button><span class="completed-tag">✓ Completed</span></div>'
            + '</section>';
    }).join("") + '</div>';
}

function renderDryRunPath(lp) {
    const items = (lp.concepts || []).filter(Boolean);
    if (!items.length) return '<p class="muted">No concepts available for this topic yet.</p>';
    return '<div class="dryrun-concepts">' + items.map((c, idx) => {
        const weak = !!c.weak, itemKey = 'dryrun:' + (c.category || idx);
        const pn = (c.predict_next || {});
        const pc = (c.practice_challenge || {});
        const traceRows = (c.trace_table || []).map((row, ri) =>
            '<tr><td>' + (row.step != null ? row.step : ri + 1) + '</td>'
            + '<td>' + _approachEsc(row.line || "") + '</td>'
            + '<td>' + _approachEsc(row.variables || "") + '</td>'
            + '<td>' + _approachEsc(row.output || "") + '</td></tr>').join("");
        const pnHtml = pn.question
            ? '<div class="predict-next"><strong>Predict the next step:</strong><p>' + _approachEsc(pn.question) + '</p>'
            + '<div class="check-options">' + (pn.options || []).map((opt, oi) => '<label class="check-option"><input type="radio" name="pn-' + idx + '" value="' + oi + '"><span>' + _approachEsc(opt) + '</span></label>').join("")
            + '</div><button type="button" class="secondary-button small-btn" data-action="check-predict" data-concept-idx="' + idx + '" data-pn-answer="' + (pn.answer != null ? pn.answer : "") + '">Check prediction</button>'
            + '<div class="pn-feedback" id="pn-feedback-' + idx + '"></div></div>'
            : '';
        const pcHtml = pc.code
            ? '<div class="practice-challenge"><strong>Practice challenge:</strong><pre class="we-solution">' + _approachEsc(pc.code) + '</pre>'
            + '<p class="muted small">' + _approachEsc(pc.explanation || "") + '</p>'
            + '<button type="button" class="secondary-button small-btn" data-action="reveal-solution" data-target="pc-sol-' + idx + '">Show solution</button>'
            + '<div class="reveal-target" id="pc-sol-' + idx + '" hidden><strong>Solution:</strong> ' + _approachEsc(pc.solution || "") + '</div></div>'
            : '';
        return '<section class="dryrun-concept' + (weak ? ' weak' : '') + '" data-concept-item="' + _approachEsc(itemKey) + '">'
            +   '<h4>' + _approachEsc(c.name || ("Concept " + (idx + 1))) + (weak ? ' <span class="tag weak-tag">Weak — extra focus</span>' : ' <span class="tag ok-tag">Proficient — harder variant</span>') + '</h4>'
            +   (c.objective ? '<p class="muted small"><strong>Objective:</strong> ' + _approachEsc(c.objective) + '</p>' : '')
            +   (c.initial_state ? '<p class="muted small"><strong>Initial state:</strong> ' + _approachEsc(c.initial_state) + '</p>' : '')
            +   (c.code_example ? '<pre class="we-solution"><strong>Code example:</strong>\n' + _approachEsc(c.code_example) + '</pre>' : '')
            +   (c.execution_steps && c.execution_steps.length ? '<div class="execution-steps"><strong>Execution steps:</strong><ol>' + c.execution_steps.map(s => '<li>' + _approachEsc(s) + '</li>').join("") + '</ol></div>' : '')
            +   (c.trace_table && c.trace_table.length ? '<div class="trace-wrap"><strong>Execution trace:</strong><table class="data-table"><thead><tr><th>Step</th><th>Line</th><th>Variables</th><th>Output</th></tr></thead><tbody>' + traceRows + '</tbody></table></div>' : '')
            +   (c.intermediate_outputs && c.intermediate_outputs.length ? '<div class="muted small"><strong>Intermediate outputs:</strong> ' + c.intermediate_outputs.map(o => _approachEsc(o)).join(" · ") + '</div>' : '')
            +   (c.final_output ? '<p class="muted small"><strong>Final output:</strong> ' + _approachEsc(c.final_output) + '</p>' : '')
            +   (c.variable_changes && c.variable_changes.length ? '<div class="variable-changes"><strong>Variable / memory changes:</strong><ul>' + c.variable_changes.map(v => '<li>' + _approachEsc(v.step || "") + ': ' + _approachEsc(v.variable || "") + ' ' + _approachEsc(v.before || "") + ' → ' + _approachEsc(v.after || "") + '</li>').join("") + '</ul></div>' : '')
            +   pnHtml
            +   pcHtml
            +   '<div class="concept-controls"><button type="button" class="primary-button small-btn" data-action="complete-concept" data-concept="' + _approachEsc(c.category || "") + '" data-item="' + _approachEsc(itemKey) + '">Mark understood / complete concept</button><span class="completed-tag">✓ Completed</span></div>'
            + '</section>';
    }).join("") + '</div>';
}


/* concept completion -> idempotent persistent progress */
async function completeConcept(btn) {
    const concept = btn.dataset.concept || "";
    const item = btn.dataset.item || "";
    const label = btn.dataset.label || concept;
    btn.disabled = true; const orig = btn.textContent; btn.textContent = "Saving…";
    try {
        await api("/api/learning-progress", { method: "POST", body: JSON.stringify({
            approach: state.learningApproach || "concept", topic: state.topic,
            concept: concept, item_key: item, status: "completed",
            assessment_id: (state.learningPath && state.learningPath.assessment_id) || null,
        })});
        markConceptDone(item, label, true);
    } catch (e) { showToast(e.message, "error"); btn.disabled = false; btn.textContent = orig; }
}

function markConceptDone(item, label, persisted) {
    const el = document.querySelector('[data-concept-item="' + (window.CSS ? CSS.escape(item) : item) + '"]');
    if (el) { el.classList.add("completed"); el.classList.add("done"); }
    updateModuleProgress();
}

function updateModuleProgress() {
    const items = document.querySelectorAll('.concept-step, .example-concept, .worked-example');
    const done = document.querySelectorAll('.concept-step.completed, .example-concept.completed, .worked-example.completed');
    const total = items.length || 1;
    const pct = Math.round(done.length / total * 100);
    const bar = document.querySelector('#moduleProgressBar'); if (bar) bar.style.width = pct + '%';
    const lab = document.querySelector('#moduleProgressLabel'); if (lab) lab.textContent = done.length + ' / ' + items.length + ' completed · ' + pct + '%';
}

/* ---------- Self-check answer handlers (never blank, always visible feedback) ---------- */

function checkUnderstanding(btn) {
    const idx = Number(btn.dataset.conceptIdx);
    const correct = btn.dataset.checkAnswer;
    const feedback = document.getElementById("check-feedback-" + idx);
    const radios = document.querySelectorAll('input[name="check-' + idx + '"]');
    let selected = null;
    for (let i = 0; i < radios.length; i++) { if (radios[i].checked) { selected = String(i); break; } }
    if (!feedback || selected === null) { showToast("Please select an option first.", "error"); return; }
    if (selected === correct) {
        feedback.innerHTML = '<span class="correct-mark">✓</span> Correct!';
        feedback.className = "check-feedback correct";
    } else {
        feedback.innerHTML = '<span class="wrong-mark">✕</span> Not quite. Review the explanation and example above.';
        feedback.className = "check-feedback incorrect";
    }
    feedback.hidden = false;
}

function checkKnowledge(btn) {
    const cIdx = Number(btn.dataset.conceptIdx);
    const kIdx = Number(btn.dataset.kcIdx);
    const correct = btn.dataset.kcAnswer;
    const feedback = document.getElementById("kc-feedback-" + cIdx + "-" + kIdx);
    const radios = document.querySelectorAll('input[name="kc-' + cIdx + '-' + kIdx + '"]');
    let selected = null;
    for (let i = 0; i < radios.length; i++) { if (radios[i].checked) { selected = String(i); break; } }
    if (!feedback || selected === null) { showToast("Please select an option first.", "error"); return; }
    if (selected === correct) {
        feedback.innerHTML = '<span class="correct-mark">✓</span> Correct!';
        feedback.className = "check-feedback correct";
    } else {
        feedback.innerHTML = '<span class="wrong-mark">✕</span> Not quite. Re-read the concept and try again.';
        feedback.className = "check-feedback incorrect";
    }
    feedback.hidden = false;
}

function checkPredict(btn) {
    const idx = Number(btn.dataset.conceptIdx);
    const correct = btn.dataset.pnAnswer;
    const feedback = document.getElementById("pn-feedback-" + idx);
    const radios = document.querySelectorAll('input[name="pn-' + idx + '"]');
    let selected = null;
    for (let i = 0; i < radios.length; i++) { if (radios[i].checked) { selected = String(i); break; } }
    if (!feedback || selected === null) { showToast("Please select an option first.", "error"); return; }
    if (selected === correct) {
        feedback.innerHTML = '<span class="correct-mark">✓</span> Correct prediction!';
        feedback.className = "check-feedback correct";
    } else {
        feedback.innerHTML = '<span class="wrong-mark">✕</span> Not quite. Trace the execution again to see what comes next.';
        feedback.className = "check-feedback incorrect";
    }
    feedback.hidden = false;
}

async function restoreModuleProgress() {
    try {
        const data = await api("/api/learning-progress?topic=" + encodeURIComponent(state.topic) + "&approach=" + encodeURIComponent(state.learningApproach || "concept"));
        const keys = new Set((data.progress || []).filter(p => p.status === "completed").map(p => p.item_key));
        document.querySelectorAll('[data-concept-item]').forEach(el => { if (keys.has(el.dataset.conceptItem)) el.classList.add("completed"); });
        updateModuleProgress();
    } catch (e) { /* progress restore is best-effort; module still usable */ }
}
