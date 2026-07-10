import { createPersistentTrainingSystem } from "./domain.js";

const system = createPersistentTrainingSystem();
const state = { token: localStorage.getItem("token") || "", username: localStorage.getItem("username") || "", user: null };

const $ = (id) => document.getElementById(id);

function setStatus(message) {
  $("status").textContent = message;
}

function requestBody(options) {
  return options?.body ? JSON.parse(options.body) : {};
}

async function api(path, options = {}) {
  if (!state.user && !path.startsWith("/api/auth/login")) {
    throw new Error("请登录后使用系统");
  }
  const method = options.method || "GET";
  const body = requestBody(options);
  if (path === "/api/auth/login") return system.login(body.username, body.password);
  if (path === "/api/auth/logout") return { revoked: true };
  if (path === "/api/auth/me") return system.currentUser(state.username);
  if (path === "/api/dashboard") return system.dashboard(state.user);
  if (path.startsWith("/api/knowledge?")) {
    const query = new URLSearchParams(path.split("?")[1]);
    return system.listKnowledge({ userId: state.user.id, query: query.get("q") || "", category: query.get("category") || "" });
  }
  if (path.startsWith("/api/knowledge/") && method === "GET") return system.getKnowledgeDetail(state.user.id, Number(path.split("/").at(-1)));
  if (path === "/api/qa/ask") return system.askQuestion(state.user.id, body.question);
  if (path === "/api/qa/stats") return system.qaStats(state.user.id);
  if (path === "/api/scenarios") return system.listScenarios(state.user);
  if (path.startsWith("/api/scenarios/") && method === "GET") return system.getScenarioDetail(Number(path.split("/").at(-1)));
  if (path === "/api/evaluations/submit") return system.submitTraining(state.user.id, body.scenario_id, body.answers, body.review);
  if (path === "/api/exams") return { items: system.listExamPapers() };
  if (path.startsWith("/api/exams/") && method === "GET") return system.getExamDetail(Number(path.split("/").at(-1)));
  if (path === "/api/exams/submit") return system.submitExam(state.user.id, body.paper_id, body.answers);
  if (path === "/api/analytics") return system.getAnalytics(state.user);
  if (path === "/api/admin/users") return system.listUsers(state.user);
  if (path === "/api/admin/logs") return system.listOperationLogs(state.user);
  if (path.startsWith("/api/admin/export/")) return system.exportTable(state.user, path.split("/").at(-1));
  throw new Error(`未实现的本地接口：${path}`);
}

function switchPage(page) {
  document.querySelectorAll(".page").forEach((el) => el.classList.remove("active"));
  document.querySelectorAll(".nav").forEach((el) => el.classList.remove("active"));
  $(page).classList.add("active");
  const nav = document.querySelector(`[data-page="${page}"]`);
  if (nav) nav.classList.add("active");
  const titles = { dashboard: "首页驾驶舱", knowledge: "知识库学习", qa: "QA 问答", scenarios: "想定中心", exams: "题库考试", analytics: "成绩统计", admin: "后台管理" };
  $("page-title").textContent = titles[page] || "训练系统";
}

function updateRoleView() {
  const menuKeys = new Set((state.user?.menus || []).map((item) => item.key));
  document.querySelectorAll(".nav").forEach((button) => {
    const visible = !state.user || menuKeys.has(button.dataset.page);
    button.style.display = visible ? "block" : "none";
  });
  const activePage = document.querySelector(".page.active")?.id;
  if (state.user && activePage && !menuKeys.has(activePage)) {
    switchPage("dashboard");
  }
}

async function login() {
  const selected = $("quick-user").value;
  const passwordMap = { admin: "admin123", teacher: "teacher123", student: "student123" };
  const data = await api("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username: selected, password: passwordMap[selected] })
  });
  state.token = data.token;
  state.user = data.user;
  state.username = selected;
  localStorage.setItem("token", state.token);
  localStorage.setItem("username", state.username);
  setStatus(`已登录：${state.user.display_name}（${state.user.role_code}）`);
  updateRoleView();
  await loadDashboard();
}

async function logout() {
  await api("/api/auth/logout", { method: "POST" }).catch(() => {});
  state.token = "";
  state.user = null;
  state.username = "";
  localStorage.removeItem("token");
  localStorage.removeItem("username");
  setStatus("已退出登录");
  updateRoleView();
}

async function restoreSession() {
  if (!state.token || !state.username) return;
  try {
    state.user = await api("/api/auth/me");
    setStatus(`已登录：${state.user.display_name}（${state.user.role_code}）`);
    updateRoleView();
    await loadDashboard();
  } catch (err) {
    localStorage.removeItem("token");
    state.token = "";
    setStatus("请登录后使用系统");
  }
}

async function loadDashboard() {
  const data = await api("/api/dashboard");
  const labels = {
    knowledge_docs: "知识文档",
    scenarios: "发布想定",
    questions: "题库数量",
    qa_records: "QA 记录",
    evaluation_records: "评估记录"
  };
  $("metrics").innerHTML = Object.entries(data.counts).map(([key, value]) => `
    <div class="card"><span>${labels[key]}</span><strong>${value}</strong></div>
  `).join("");
  $("score-list").innerHTML = data.recent_scores.map((item) => `
    <div class="score"><strong>${item.total_score}</strong><div class="muted">${item.created_at}</div></div>
  `).join("");
}

async function loadKnowledge() {
  const q = encodeURIComponent($("knowledge-q").value.trim());
  const category = encodeURIComponent($("knowledge-category").value);
  const data = await api(`/api/knowledge?q=${q}&category=${category}`);
  renderKnowledgeCategories(data.categories || []);
  $("knowledge-list").innerHTML = data.items.map((doc) => `
    <div class="item" data-doc="${doc.id}">
      <strong>${doc.title}</strong>
      <div class="muted">${doc.category} / ${doc.studied ? "已学习" : "未学习"}</div>
      <p>${doc.summary}</p>
      <div class="tag-line">${(doc.tags || []).map((tag) => `<span>${tag}</span>`).join("")}</div>
    </div>
  `).join("");
  document.querySelectorAll("[data-doc]").forEach((el) => {
    el.addEventListener("click", () => loadKnowledgeDetail(el.dataset.doc));
  });
}

function renderKnowledgeCategories(categories) {
  const select = $("knowledge-category");
  const selected = select.value;
  select.innerHTML = `<option value="">全部分类</option>${categories.map((item) => `<option value="${item.category}">${item.category}</option>`).join("")}`;
  select.value = categories.some((item) => item.category === selected) ? selected : "";
  $("knowledge-categories").innerHTML = categories.map((item) => `
    <button class="category-btn" data-category="${item.category}">
      <strong>${item.category}</strong>
      <span>${item.studied_count}/${item.doc_count}</span>
    </button>
  `).join("");
  document.querySelectorAll("[data-category]").forEach((button) => {
    button.addEventListener("click", () => {
      $("knowledge-category").value = button.dataset.category;
      loadKnowledge().catch((err) => setStatus(err.message));
    });
  });
}

async function loadKnowledgeDetail(id) {
  const doc = await api(`/api/knowledge/${id}`);
  $("knowledge-detail").classList.remove("empty");
  $("knowledge-detail").innerHTML = `
    <strong>${doc.title}</strong>
    <div class="muted">${doc.category} / ${doc.studied ? "已记录学习" : "未学习"}</div>
    <p>${doc.summary}</p>
    <p>${doc.content}</p>
    <div class="tag-line">${(doc.tags || []).map((tag) => `<span>${tag}</span>`).join("")}</div>
  `;
  await loadKnowledge();
}

async function askQuestion() {
  const question = $("qa-question").value.trim();
  if (!question) return;
  const data = await api("/api/qa/ask", { method: "POST", body: JSON.stringify({ question }) });
  $("qa-answer").classList.remove("empty");
  $("qa-answer").innerHTML = `
    <p><strong>状态：</strong>${qaStatusLabel(data.status)}</p>
    <p>${data.answer}</p>
    <p><strong>引用来源：</strong>${data.sources.length ? "" : "无"}</p>
    ${data.sources.map((source) => `
      <div class="source-item">
        <strong>${source.title}</strong>
        <div class="muted">${source.category}</div>
        <p>${source.snippet}</p>
      </div>
    `).join("")}
    <p><strong>相关知识点：</strong>${data.related_points.length ? data.related_points.join("、") : "无"}</p>
  `;
  await loadQaStats();
}

function qaStatusLabel(status) {
  const labels = { answered: "已基于知识库回答", refused: "已触发安全边界", no_source: "知识库暂无依据" };
  return labels[status] || status;
}

async function loadQaStats() {
  const data = await api("/api/qa/stats");
  $("qa-stats").innerHTML = `
    <div class="stat-row"><span>提问总数</span><strong>${data.total_questions}</strong></div>
    <div class="stat-row"><span>边界拒答</span><strong>${data.refused_questions}</strong></div>
    <h4>最近问答</h4>
    ${data.recent.slice(0, 5).map((item) => `<div class="history-item"><strong>${qaStatusLabel(item.status)}</strong><p>${item.question}</p></div>`).join("")}
  `;
}

async function loadScenarios() {
  const data = await api("/api/scenarios");
  $("scenario-list").innerHTML = data.items.map((item) => `
    <div class="item" data-scenario="${item.id}">
      <strong>${item.title}</strong>
      <div class="muted">${item.difficulty} / ${item.status}</div>
      <p>${item.objective}</p>
    </div>
  `).join("");
  document.querySelectorAll("[data-scenario]").forEach((el) => {
    el.addEventListener("click", () => loadScenarioDetail(el.dataset.scenario));
  });
}

async function loadScenarioDetail(id) {
  const data = await api(`/api/scenarios/${id}`);
  const map = $("situation-map");
  map.innerHTML = data.entities.map((entity) => `
    <div class="entity ${entity.entity_type}" style="left:${entity.x}%;top:${entity.y}%"></div>
    <div class="entity-label" style="left:${entity.x}%;top:${entity.y}%">${entity.name}</div>
  `).join("");
  $("scenario-detail").classList.remove("empty");
  $("scenario-detail").innerHTML = `
    <strong>${data.scenario.title}</strong>
    <p>${data.scenario.objective}</p>
    <p class="muted">${data.scenario.safety_note}</p>
    <h4>事件时间线</h4>
    ${data.events.map((event) => `<p>${event.event_time}s - ${event.title}：${event.description}</p>`).join("")}
    <h4>训练决策</h4>
    ${data.decisions.map((decision) => `
      <label class="decision-item">
        <span>${decision.title}</span>
        <select data-decision-answer="${decision.id}">
          ${decision.options.map((option) => `<option value="${option}">${option}</option>`).join("")}
        </select>
      </label>
    `).join("")}
    <textarea id="scenario-review" placeholder="填写训练复盘"></textarea>
    <button id="submit-training">提交训练</button>
    <div id="training-report" class="detail empty"></div>
  `;
  $("submit-training").addEventListener("click", () => submitTraining(data.scenario.id).catch((err) => setStatus(err.message)));
}

async function submitTraining(scenarioId) {
  const answers = {};
  document.querySelectorAll("[data-decision-answer]").forEach((select) => {
    answers[select.dataset.decisionAnswer] = select.value;
  });
  const review = $("scenario-review").value;
  const report = await api("/api/evaluations/submit", {
    method: "POST",
    body: JSON.stringify({ scenario_id: Number(scenarioId), answers, review })
  });
  $("training-report").classList.remove("empty");
  $("training-report").innerHTML = `<strong>评估得分：${report.total_score}</strong><p>${report.suggestions}</p>`;
  await loadAnalytics();
}

async function loadExams() {
  const data = await api("/api/exams");
  $("exam-list").innerHTML = data.items.map((paper) => `
    <div class="item" data-paper="${paper.id}">
      <strong>${paper.title}</strong>
      <div class="muted">${paper.duration_minutes} 分钟 / ${paper.total_score} 分</div>
    </div>
  `).join("");
  document.querySelectorAll("[data-paper]").forEach((el) => {
    el.addEventListener("click", () => loadExamDetail(el.dataset.paper));
  });
}

async function loadExamDetail(id) {
  const data = await api(`/api/exams/${id}`);
  $("exam-detail").classList.remove("empty");
  $("exam-detail").innerHTML = `
    <strong>${data.paper.title}</strong>
    ${data.questions.slice(0, 10).map((question) => `
      <label class="decision-item">
        <span>${question.stem}</span>
        ${question.options.length ? `<select data-exam-answer="${question.id}"><option value="">未作答</option>${question.options.map((option) => `<option value="${option.slice(0, 1)}">${option}</option>`).join("")}</select>` : `<textarea data-exam-answer="${question.id}" placeholder="输入简答"></textarea>`}
      </label>
    `).join("")}
    <button id="submit-exam">交卷</button>
    <div id="exam-result" class="detail empty"></div>
  `;
  $("submit-exam").addEventListener("click", () => submitExam(data.paper.id).catch((err) => setStatus(err.message)));
}

async function submitExam(paperId) {
  const answers = {};
  document.querySelectorAll("[data-exam-answer]").forEach((select) => {
    answers[select.dataset.examAnswer] = select.value;
  });
  const result = await api("/api/exams/submit", { method: "POST", body: JSON.stringify({ paper_id: Number(paperId), answers }) });
  $("exam-result").classList.remove("empty");
  $("exam-result").innerHTML = `<strong>考试得分：${result.score}</strong><p>${result.summary}</p>`;
  await loadAnalytics();
}

async function loadAnalytics() {
  const data = await api("/api/analytics");
  $("analytics-content").innerHTML = `
    <div class="score-list">
      <div class="card"><span>训练次数</span><strong>${data.training.completed_count}</strong></div>
      <div class="card"><span>训练均分</span><strong>${data.training.average_score}</strong></div>
      <div class="card"><span>考试次数</span><strong>${data.exams.completed_count}</strong></div>
      <div class="card"><span>考试均分</span><strong>${data.exams.average_score}</strong></div>
      <div class="card"><span>QA 提问</span><strong>${data.qa.total_questions}</strong></div>
    </div>
    <h4>薄弱知识点</h4>
    <p>${data.weak_points.join("、")}</p>
    <h4>最近记录</h4>
    ${data.recent_records.map((r) => `<div class="score"><strong>${r.score}</strong><span class="muted"> ${r.record_type} / ${r.created_at}</span></div>`).join("")}
  `;
}

async function loadAdminUsers() {
  const data = await api("/api/admin/users");
  $("admin-users").innerHTML = data.items.map((user) => `
    <div class="item"><strong>${user.display_name}</strong><div class="muted">${user.username} / ${user.role_code} / ${user.status}</div></div>
  `).join("");
  const logs = await api("/api/admin/logs");
  $("admin-logs").innerHTML = logs.items.map((log) => `
    <div class="item"><strong>${log.action} / ${log.target_type}</strong><div class="muted">${log.display_name || "系统"} / ${log.created_at}</div><p>${log.detail}</p></div>
  `).join("");
}

async function exportData() {
  const table = $("export-table").value;
  const data = await api(`/api/admin/export/${table}`);
  $("export-preview").textContent = data.content.slice(0, 2000);
}

document.querySelectorAll(".nav").forEach((button) => {
  button.addEventListener("click", async () => {
    const page = button.dataset.page;
    switchPage(page);
    try {
      if (page === "dashboard") await loadDashboard();
      if (page === "knowledge") await loadKnowledge();
      if (page === "qa") await loadQaStats();
      if (page === "scenarios") await loadScenarios();
      if (page === "exams") await loadExams();
      if (page === "analytics") await loadAnalytics();
      if (page === "admin") await loadAdminUsers();
    } catch (err) {
      setStatus(err.message);
    }
  });
});

$("login-btn").addEventListener("click", () => login().catch((err) => setStatus(err.message)));
$("logout-btn").addEventListener("click", () => logout().catch((err) => setStatus(err.message)));
$("search-knowledge").addEventListener("click", () => loadKnowledge().catch((err) => setStatus(err.message)));
$("ask-btn").addEventListener("click", () => askQuestion().catch((err) => setStatus(err.message)));
$("export-btn").addEventListener("click", () => exportData().catch((err) => setStatus(err.message)));

updateRoleView();
restoreSession();



