/* COGNITARA frontend controller.
   All adaptive decisions are made by the server; this file only renders data
   and sends answers. No answer keys are shipped to the browser. Topic-specific
   data is requested from the same endpoints with an explicit topic key. */

const SCREEN_META = {
    welcome: ["Welcome", "YOUR PERSONAL LEARNING SPACE"],
    dashboard: ["Student Dashboard", "CHOOSE A TOPIC · BEGIN YOUR PATH"],
    assessment: ["Diagnostic Assessment", "STEP 02 · DISCOVER"],
    analysis: ["Learning Analysis", "STEP 03 · UNDERSTAND"],
    learn: ["Learning Plan", "STEP 04 · INTERVENE"],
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
    historyFilter: "all"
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
        const response = await fetch("/api/csrf-token", { headers: { "Accept": "application/json" } });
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
        response = await fetch(url, Object.assign({}, options, { headers }));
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
    if (name === "learn") renderLearn();
    if (name === "analysis") renderAnalysis(state.lastDiagnostic);
    if (name === "progress") loadProgress();
    if (name === "history") loadHistory();
    if (name === "analysis" && !state.lastDiagnostic) loadSavedAnalysis();
    window.scrollTo(0, 0);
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
    const hv = document.querySelector("#streakValue"); if (hv && state.progress) hv.textContent = String((state.progress.attempts||[]).length);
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
                        <span class="topic-icon-wrap">${escapeHTML(item.icon || "?")}</span>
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
    state.lastDiagnostic = null;
    state.weakConcepts = [];
    state.concepts = [];
    state.conceptNames = {};
    state.progress = null;
    state.questionResults = [];
    $("#diagnosticArea").innerHTML = '<div class="empty-state"><div class="empty-icon">✎</div><h3>Ready when you are</h3><p>Start the diagnostic for ' + escapeHTML(currentTopicName()) + '.</p><button class="primary-button" data-action="start-diagnostic">Start diagnostic ?</button></div>';
    $("#practiceArea").innerHTML = '<div class="empty-state"><div class="empty-icon">✧</div><h3>Your practice set is not ready yet</h3><p>Complete a diagnostic or start a mixed review for ' + escapeHTML(currentTopicName()) + '.</p><button class="primary-button" data-action="start-practice">Start mixed review ?</button></div>';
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
    try {
        const data = await api(topicUrl("/api/concepts"));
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
                    ? `<button class="primary-button" data-quiz-next ${feedback ? "" : "disabled"}>Next ?</button>`
                    : `<button class="primary-button" data-quiz-submit ${answered === total ? "" : "disabled"}>Finish practice ?</button>`}
            </div>`;
    } else {
        controls = `
            <button class="secondary-button" data-quiz-prev ${index === 0 ? "disabled" : ""}>← Previous</button>
            <div class="control-right">
                ${index < total - 1
                    ? `<button class="primary-button" data-quiz-next>Next ?</button>`
                    : `<button class="primary-button" data-quiz-submit ${answered === total ? "" : "disabled"}>Submit assessment ?</button>`}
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
        button.textContent = stage === "diagnostic" ? "Submit assessment ?" : "Finish practice ?";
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
                <button class="secondary-button" data-go="learn">Open learning plan</button>
                <button class="primary-button" data-action="start-practice">Start adaptive practice ?</button>
            </div>
        </div>`;
}

function renderEmptyAnalysis() {
    $("#analysisArea").innerHTML = `
        <div class="empty-state"><div class="empty-icon">◔</div><h3>No analysis yet</h3>
        <p>Complete the ${escapeHTML(currentTopicName())} diagnostic to see your score, weak concepts and learning interventions.</p>
        <button class="primary-button" data-action="start-diagnostic">Start diagnostic ?</button></div>`;
}

function renderPracticeResult(result) {
    const progress = result.progress || {};
    const comparison = progress.comparison;
    const comparisonHTML = comparison ? `
        <div class="comparison-card"><span class="eyebrow">DIAGNOSTIC ? PRACTICE</span>
            <div class="comparison-values">
                <div><strong>${comparison.initial_percentage}%</strong><small>Initial diagnostic</small></div>
                <span class="comparison-arrow">?</span>
                <div><strong>${comparison.latest_percentage}%</strong><small>Latest practice</small></div>
                <span class="change-pill ${comparison.point_change < 0 ? "negative" : ""}">${comparison.point_change > 0 ? "+" : ""}${comparison.point_change} points</span>
            </div><p class="muted">${escapeHTML(comparison.message)}</p></div>` : "";

    const conceptHTML = (progress.concepts || []).map(item => `
        <div class="concept-status-row"><strong>${escapeHTML(item.name || item.short)}</strong>
            <span>${item.diagnostic_percentage == null ? "—" : item.diagnostic_percentage + "%"} ? ${item.practice_percentage == null ? "—" : item.practice_percentage + "%"}</span>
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
        <div class="concept-status-list"><h3 class="subheading">Diagnostic ? practice by concept</h3>${conceptHTML}</div>
        <details class="review-section"><summary>Review all ${result.explanations.length} practice answers</summary>${reviewList(result.explanations)}</details>
        <div class="action-panel">
            <div><strong>Progress saved.</strong><p>View the full analytics and your attempt history.</p></div>
            <div class="action-buttons">
                <button class="secondary-button" data-action="start-diagnostic">Retake diagnostic ↻</button>
                <button class="primary-button" data-go="progress">View progress ?</button>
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
            <button class="primary-button" data-action="start-practice">Start adaptive practice ?</button></div>`;
}

/* ---------- Progress and history ---------- */

async function loadHistory() {
    if (!state.student) { renderHistory(); return; }
    if (state.progress && state.progress.topic === state.topic) { renderHistory(); return; }
    await loadProgress();
}

async function loadProgress() {
    if (!state.student) return;
    try {
        const [data, log] = await Promise.all([
            api(topicUrl("/api/progress?" + studentParam())),
            api(topicUrl("/api/history?" + studentParam()))
        ]);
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
        renderTopicSelector();
        renderDashboard();
        renderProgress();
        renderHistory();
        if (!state.lastDiagnostic || state.lastDiagnostic.topic !== state.topic) loadSavedAnalysis();
    } catch (error) {
        $("#progressArea").innerHTML = '<p class="error">' + escapeHTML(error.message) + "</p>";
    }
}

async function loadSavedAnalysis() {
    if (!state.student || state.lastDiagnostic) return;
    try {
        const data = await api(topicUrl("/api/analysis?" + studentParam()));
        if (data.analysis) {
            state.lastDiagnostic = data.analysis;
            state.weakConcepts = data.analysis.weak_areas || [];
            renderAnalysis(data.analysis);
        } else {
            renderEmptyAnalysis();
        }
    } catch (error) {
        // Keep the empty analysis state; progress and history remain available.
    }
}

function renderDashboard() {
    const data = state.progress;
    const attempts = data ? data.attempts : [];
    const diagnostics = attempts.filter(a => a.stage === "diagnostic");
    const practices = attempts.filter(a => a.stage === "practice");
    const latestDiag = diagnostics.length ? diagnostics[diagnostics.length - 1] : null;
    const latestPractice = practices.length ? practices[practices.length - 1] : null;
    const weak = latestDiag ? (latestDiag.weak_areas || []).length : 0;
    const comparison = data && data.comparison;
    const setText = (id, val) => { const el = document.querySelector(id); if (el) el.textContent = val; };
    setText("#dashScore", latestDiag ? latestDiag.percentage + "%" : "?");
    setText("#dashPractice", latestPractice ? latestPractice.percentage + "%" : "0");
    setText("#dashWeak", latestDiag ? String(weak) : "?");
    setText("#dashAttempts", String(attempts.length));
    setText("#streakValue", String(attempts.length));
    setText("#dashGreeting", "Welcome back, " + (state.student || "Student"));
    setText("#dashMessage", attempts.length ? "Ready to continue your " + currentTopicName() + " learning path?" : "Start a " + currentTopicName() + " diagnostic to build your personal learning plan.");
    const startBtn = $("#dashStart"); if (startBtn) startBtn.textContent = latestDiag ? "Retake diagnostic" : "Start diagnostic";
    const cont = $("#dashContinue");
    if (cont) { cont.innerHTML = 'Resume Drill <span aria-hidden="true">?</span>'; cont.onclick = () => { if (!latestDiag) startQuiz("diagnostic"); else if (state.weakConcepts.length || weak) startQuiz("practice"); else showScreen("learn"); }; }
    setText("#heroTopicLabel", currentTopicName());
    setText("#heroNextTarget", !latestDiag ? "Complete diagnostic assessment" : (weak ? "Strengthen weak concepts" : "Continue adaptive practice"));
    setText("#heroGainPill", comparison ? ((comparison.point_change > 0 ? "+" : "") + comparison.point_change + " pts") : (latestDiag ? latestDiag.percentage + "% score" : "Start diagnostic"));
    setText("#heroMeta", attempts.length ? attempts.length + " saved attempt" + (attempts.length === 1 ? "" : "s") : "No attempts yet");
    setText("#progressChipText", latestPractice ? "Latest practice: " + latestPractice.percentage + "%" : (latestDiag ? "Diagnostic completed" : "Current learning progress"));
    setText("#telemetryNote", latestDiag ? "Updated from last diagnostic" : "Awaiting data");
    setText("#masteryRing", latestDiag ? latestDiag.percentage + "%" : "?");
    setText("#masterySub", comparison ? ((comparison.point_change > 0 ? "+" : "") + comparison.point_change + " pts vs diagnostic") : "Most recent diagnostic");
    setText("#diagnosticScore", latestDiag ? (latestDiag.score + "/" + latestDiag.total) : "?");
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
    box.innerHTML = recent.map(item => `<div class="stitch-card recent-item"><div class="recent-left"><div class="recent-icon">${item.stage === "diagnostic" ? "?" : "?"}</div><div style="min-width:0"><div class="recent-name">${escapeHTML(item.stage === "diagnostic" ? "Diagnostic Assessment" : "Adaptive Practice")}</div><div class="recent-sub"><b>${item.score}/${item.total}</b> ? ${item.percentage}% ? ${escapeHTML((item.created_at||"").slice(0,16))}</div></div></div><button class="recent-btn" data-go="${item.stage === "diagnostic" ? "analysis" : "progress"}" type="button">${item.stage === "diagnostic" ? "Review" : "Insights"}</button></div>`).join("");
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
    const data = state.progress;
    if (!data || !data.attempts.length) {
        $("#progressArea").innerHTML = `
            <div class="empty-state"><div class="empty-icon">↗</div><h3>No ${escapeHTML(currentTopicName())} progress recorded yet</h3>
                <p>Finish a diagnostic and an adaptive practice set for this topic to see your improvement.</p>
                <button class="primary-button" data-action="start-diagnostic">Start diagnostic ?</button></div>`;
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
            <div class="metric-card"><span class="metric-label">POINT CHANGE</span><strong>${comparison ? (comparison.point_change > 0 ? "+" : "") + comparison.point_change : "—"}</strong><small>Diagnostic ? practice</small></div>
        </div>
        ${comparison ? `<div class="comparison-card"><span class="eyebrow">${escapeHTML(currentTopicName().toUpperCase())} LEARNING IMPROVEMENT</span>
            <div class="comparison-values">
                <div><strong>${comparison.initial_percentage}%</strong><small>First diagnostic</small></div>
                <span class="comparison-arrow">?</span>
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
    const data = state.progress;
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
    await loadTopics();
    if (state.student) {
        showScreen("dashboard");
        await loadProgress();
    } else {
        showScreen("welcome");
    }
}
bootstrap();
