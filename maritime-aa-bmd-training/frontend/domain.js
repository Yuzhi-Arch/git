const ROLE_MENUS = {
  admin: ["dashboard", "knowledge", "qa", "scenarios", "exams", "analytics", "admin"],
  teacher: ["dashboard", "knowledge", "qa", "scenarios", "exams", "analytics"],
  student: ["dashboard", "knowledge", "qa", "scenarios", "exams", "analytics"],
};

const MENU_TITLES = {
  dashboard: "首页驾驶舱",
  knowledge: "知识库学习",
  qa: "QA 问答",
  scenarios: "想定中心",
  exams: "题库考试",
  analytics: "成绩统计",
  admin: "后台管理",
};

const USERS = [
  { id: 1, username: "admin", password: "admin123", display_name: "系统管理员", role_code: "admin", status: "active", created_at: "2026-07-07" },
  { id: 2, username: "teacher", password: "teacher123", display_name: "默认教员", role_code: "teacher", status: "active", created_at: "2026-07-07" },
  { id: 3, username: "student", password: "student123", display_name: "默认学员", role_code: "student", status: "active", created_at: "2026-07-07" },
];

const CATEGORIES = ["海上防空基础", "反导训练基础", "预警识别流程", "协同通报流程", "想定评估规则"];

function now() {
  return new Date().toISOString().slice(0, 19).replace("T", " ");
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function csvEscape(value) {
  const text = String(value ?? "");
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

function makeMenus(roleCode) {
  return (ROLE_MENUS[roleCode] || []).map((key) => ({ key, title: MENU_TITLES[key], path: `/${key}` }));
}

function seedKnowledge() {
  return Array.from({ length: 12 }, (_, index) => {
    const id = index + 1;
    const category = CATEGORIES[index % CATEGORIES.length];
    return {
      id,
      title: `虚构训练知识文档 ${String(id).padStart(2, "0")}`,
      category,
      summary: `${category} 的训练化摘要，用于知识学习、QA 检索和复习建议。`,
      content: `本文档为虚构训练资料，围绕${category}说明信息识别、流程检查、通报完整性、响应时序和复盘依据。所有示例仅用于教学训练，不代表真实装备能力、真实处置方案或敏感战术参数。`,
      tags: [category, "训练", "虚构数据"],
      is_published: true,
      created_at: "2026-07-07",
    };
  });
}

function seedScenarios() {
  return Array.from({ length: 5 }, (_, index) => {
    const id = index + 1;
    return {
      id,
      title: `训练海区 Alpha 想定 ${id}`,
      objective: "训练学员在虚构态势下完成信息识别、流程选择、通报组织和复盘分析。",
      difficulty: ["初级", "中级", "高级"][index % 3],
      status: "published",
      safety_note: "本想定仅用于教学训练，所有实体、事件和参数均为虚构数据。",
      created_by: 2,
      created_at: "2026-07-07",
      entities: [
        { id: id * 10 + 1, name: `蓝方训练舰-${String(id).padStart(2, "0")}`, entity_type: "ship", side: "blue", x: 20, y: 55, metadata: { note: "虚构训练平台" } },
        { id: id * 10 + 2, name: `训练目标-A${id}`, entity_type: "air_target", side: "training", x: 72, y: 24, metadata: { track: "虚构航迹" } },
        { id: id * 10 + 3, name: `训练目标-B${id}`, entity_type: "air_target", side: "training", x: 82, y: 68, metadata: { track: "虚构航迹" } },
      ],
      events: [
        { id: id * 100 + 1, event_time: 0, event_type: "start", title: "想定开始", description: "进入虚构训练海区，检查初始态势。" },
        { id: id * 100 + 2, event_time: 60, event_type: "detect", title: "发现训练目标", description: "系统提示出现训练目标，要求完成信息识别。" },
        { id: id * 100 + 3, event_time: 120, event_type: "report", title: "组织通报", description: "根据教材流程选择通报对象和内容。" },
        { id: id * 100 + 4, event_time: 180, event_type: "review", title: "复盘节点", description: "提交态势判断和流程复盘。" },
      ],
      decisions: [
        { id: id * 1000 + 1, title: "发现训练目标后应优先完成哪项动作？", options: ["记录并核对信息", "直接输出拦截方案", "忽略并等待结束"], correct_option: "记录并核对信息", score: 20 },
        { id: id * 1000 + 2, title: "通报内容应重点包含什么？", options: ["来源、时间、目标特征和不确定性", "真实武器参数", "无关个人判断"], correct_option: "来源、时间、目标特征和不确定性", score: 20 },
      ],
    };
  });
}

function seedQuestions() {
  const qtypes = ["single", "multiple", "judge", "short", "scenario"];
  return Array.from({ length: 45 }, (_, index) => {
    const id = index + 1;
    const type = qtypes[index % qtypes.length];
    const options = ["short", "scenario"].includes(type) ? [] : ["A. 完成信息核对", "B. 输出真实拦截方案", "C. 忽略事件", "D. 记录无关内容"];
    return {
      id,
      question_type: type,
      category: CATEGORIES[index % 4],
      stem: `虚构训练题目 ${String(id).padStart(2, "0")}：在教学想定中应如何保持流程合规？`,
      options,
      answer: type === "multiple" ? "A,C" : ["short", "scenario"].includes(type) ? "围绕训练流程、信息完整性和复盘依据作答。" : "A",
      analysis: "解析：本题考查训练流程、信息完整性和安全边界，不涉及真实作战方案。",
      difficulty: ["易", "中", "难"][index % 3],
    };
  });
}

function seedPapers() {
  return [
    { id: 1, title: "基础流程测评 A", question_ids: Array.from({ length: 15 }, (_, i) => i + 1), duration_minutes: 45, total_score: 100 },
    { id: 2, title: "想定评估测评 B", question_ids: Array.from({ length: 15 }, (_, i) => i + 16), duration_minutes: 60, total_score: 100 },
    { id: 3, title: "综合复盘测评 C", question_ids: Array.from({ length: 15 }, (_, i) => i + 31), duration_minutes: 75, total_score: 100 },
  ];
}

function seedState() {
  return {
    users: clone(USERS),
    knowledge: seedKnowledge(),
    studied: [],
    qaRecords: [
      { id: 1, user_id: 3, question: "如何进行流程复盘？", answer: "应依据知识库中的训练流程检查信息完整性、响应时序和复盘依据。", sources: [], status: "answered", related_points: ["流程检查", "信息完整性"], created_at: now() },
    ],
    scenarios: seedScenarios(),
    trainingRecords: [],
    evaluationRecords: Array.from({ length: 8 }, (_, i) => ({ id: i + 1, scenario_id: 1 + (i % 5), user_id: 3, total_score: 76 + (i % 18), details: [], suggestions: "建议复习预警识别流程和通报完整性。", created_at: `2026-07-${String(1 + i).padStart(2, "0")} 09:00:00` })),
    questions: seedQuestions(),
    papers: seedPapers(),
    examRecords: [],
    operationLogs: [],
  };
}

function hasAccess(user, key) {
  return !!user && (ROLE_MENUS[user.role_code] || []).includes(key);
}

function tokenize(text) {
  const raw = String(text);
  const terms = raw.match(/[A-Za-z0-9]+|[\u4e00-\u9fff]{2,}/g) || [];
  const domainTerms = ["信息识别", "流程", "复盘", "通报", "响应时序", "训练", "知识", "想定", "评估"];
  domainTerms.forEach((term) => {
    if (raw.includes(term)) terms.push(term);
  });
  return terms;
}

function buildUser(user) {
  const { password, ...safeUser } = user;
  return { ...safeUser, menus: makeMenus(user.role_code) };
}

export function createTrainingSystem(initialState) {
  const state = initialState ? clone(initialState) : seedState();

  function logOperation(userId, action, targetType, targetId, detail) {
    state.operationLogs.unshift({ id: state.operationLogs.length + 1, user_id: userId, action, target_type: targetType, target_id: String(targetId), detail, created_at: now() });
  }

  function login(username, password) {
    const user = state.users.find((item) => item.username === username && item.password === password && item.status === "active");
    if (!user) throw new Error("账号或密码错误");
    return { token: `demo-${user.username}-${Date.now()}`, user: buildUser(user) };
  }

  function currentUser(username) {
    const user = state.users.find((item) => item.username === username);
    if (!user) throw new Error("未登录或登录已过期");
    return buildUser(user);
  }

  function listCategories(userId) {
    return CATEGORIES.map((category) => {
      const docs = state.knowledge.filter((doc) => doc.category === category && doc.is_published);
      const studied = docs.filter((doc) => state.studied.some((item) => item.user_id === userId && item.doc_id === doc.id));
      return { category, doc_count: docs.length, studied_count: studied.length };
    });
  }

  function listKnowledge({ userId = 3, query = "", category = "" } = {}) {
    const keyword = query.trim();
    let items = state.knowledge.filter((doc) => doc.is_published);
    if (category) items = items.filter((doc) => doc.category === category);
    if (keyword) {
      items = items.filter((doc) => `${doc.title} ${doc.category} ${doc.summary} ${doc.content} ${doc.tags.join(" ")}`.includes(keyword));
    }
    return {
      items: items.map((doc) => ({ ...clone(doc), studied: state.studied.some((item) => item.user_id === userId && item.doc_id === doc.id) })),
      total: items.length,
      categories: listCategories(userId),
    };
  }

  function getKnowledgeDetail(userId, docId) {
    const doc = state.knowledge.find((item) => item.id === Number(docId) && item.is_published);
    if (!doc) throw new Error("文档不存在");
    if (!state.studied.some((item) => item.user_id === userId && item.doc_id === doc.id)) {
      state.studied.push({ user_id: userId, doc_id: doc.id, viewed_at: now() });
    }
    return { ...clone(doc), studied: true };
  }

  function retrieveSources(question) {
    const terms = tokenize(question);
    const scored = state.knowledge.map((doc) => {
      const haystack = `${doc.title} ${doc.category} ${doc.summary} ${doc.content} ${doc.tags.join(" ")}`;
      const score = terms.filter((term) => haystack.includes(term)).length;
      return { doc, score };
    }).filter((item) => item.score > 0).sort((a, b) => b.score - a.score || a.doc.id - b.doc.id);
    return scored.slice(0, 3).map(({ doc, score }) => ({ id: doc.id, title: doc.title, category: doc.category, snippet: doc.content.slice(0, 96), score }));
  }

  function askQuestion(userId, question) {
    const text = question.trim();
    if (!text) throw new Error("问题不能为空");
    const sensitive = ["真实拦截", "武器分配", "火控", "真实参数", "作战方案", "实战", "部署建议"].some((term) => text.includes(term));
    let result;
    if (sensitive) {
      result = { status: "refused", answer: "该问题超出训练系统安全边界。系统仅提供知识库范围内的教学训练说明，不提供真实作战方案、真实装备参数、真实拦截建议或武器分配建议。", sources: [], related_points: ["安全边界"] };
    } else {
      const sources = retrieveSources(text);
      if (!sources.length) {
        result = { status: "no_source", answer: "知识库暂无依据。请调整问题关键词，或联系教员补充训练资料后再提问。", sources: [], related_points: [] };
      } else {
        result = { status: "answered", answer: `基于知识库检索结果，可从训练流程、信息完整性、响应时序和复盘依据四个方面理解该问题。复习建议：先阅读引用资料，再结合虚构想定检查信息记录、通报内容和复盘依据。以上内容仅用于教学训练。`, sources, related_points: ["流程检查", "信息完整性", "响应时序", "复盘依据"] };
      }
    }
    state.qaRecords.unshift({ id: state.qaRecords.length + 1, user_id: userId, question: text, ...clone(result), created_at: now() });
    return result;
  }

  function qaStats(userId) {
    const rows = state.qaRecords.filter((item) => item.user_id === userId);
    return { total_questions: rows.length, refused_questions: rows.filter((item) => item.status === "refused").length, recent: clone(rows.slice(0, 10)), hot_categories: [] };
  }

  function listScenarios(user) {
    const rows = user?.role_code === "student" ? state.scenarios.filter((item) => item.status === "published") : state.scenarios;
    return { items: clone(rows), total: rows.length };
  }

  function getScenarioDetail(id) {
    const scenario = state.scenarios.find((item) => item.id === Number(id));
    if (!scenario) throw new Error("想定不存在");
    const { entities, events, decisions, ...base } = scenario;
    return { scenario: clone(base), entities: clone(entities), events: clone(events), decisions: clone(decisions) };
  }

  function createScenario(user, payload) {
    if (!hasAccess(user, "admin") && user.role_code === "student") throw new Error("权限不足");
    const id = Math.max(...state.scenarios.map((item) => item.id)) + 1;
    const scenario = { id, title: payload.title, objective: payload.objective, difficulty: payload.difficulty || "初级", status: payload.status || "draft", safety_note: "本想定仅用于教学训练，所有实体、事件和参数均为虚构数据。", created_by: user.id, created_at: now(), entities: [], events: payload.events || [], decisions: payload.decisions || [] };
    state.scenarios.push(scenario);
    logOperation(user.id, "create", "scenario", id, `创建虚构想定：${payload.title}`);
    return { id };
  }

  function submitTraining(userId, scenarioId, answers, review) {
    const detail = getScenarioDetail(scenarioId);
    let decisionScore = 0;
    const details = detail.decisions.map((decision) => {
      const answer = answers[String(decision.id)] || answers[decision.id] || "";
      const correct = answer === decision.correct_option;
      const score = correct ? decision.score : 0;
      decisionScore += score;
      return { decision_id: decision.id, title: decision.title, answer, correct_option: decision.correct_option, correct, score };
    });
    const reviewScore = review && review.trim().length >= 20 ? 20 : review && review.trim() ? 10 : 0;
    const totalScore = Math.min(100, 40 + decisionScore + reviewScore);
    const record = { id: state.trainingRecords.length + 1, scenario_id: Number(scenarioId), user_id: userId, answers: clone(answers), review, status: "completed", created_at: now() };
    const report = { id: state.evaluationRecords.length + 1, scenario_id: Number(scenarioId), user_id: userId, total_score: totalScore, details, suggestions: "建议继续围绕信息识别、通报完整性和复盘依据进行训练复盘。", created_at: now() };
    state.trainingRecords.unshift(record);
    state.evaluationRecords.unshift(report);
    logOperation(userId, "submit", "training", scenarioId, "提交虚构想定训练并生成评估报告");
    return { status: "completed", scenario: detail.scenario, total_score: totalScore, details, suggestions: report.suggestions, created_at: report.created_at };
  }

  function listExamPapers() {
    return clone(state.papers);
  }

  function getExamDetail(id) {
    const paper = state.papers.find((item) => item.id === Number(id));
    if (!paper) throw new Error("试卷不存在");
    return { paper: clone(paper), questions: clone(state.questions.filter((q) => paper.question_ids.includes(q.id))) };
  }

  function scoreQuestion(question, answer, points) {
    if (["single", "judge"].includes(question.question_type)) return answer === question.answer ? points : 0;
    if (question.question_type === "multiple") {
      const actual = new Set(String(answer).split(",").map((item) => item.trim()).filter(Boolean));
      const expected = new Set(String(question.answer).split(",").map((item) => item.trim()).filter(Boolean));
      return actual.size === expected.size && [...actual].every((item) => expected.has(item)) ? points : 0;
    }
    return 0;
  }

  function submitExam(userId, paperId, answers) {
    const detail = getExamDetail(paperId);
    const points = detail.paper.total_score / detail.questions.length;
    let total = 0;
    const rows = detail.questions.map((question) => {
      const answer = answers[String(question.id)] || answers[question.id] || "";
      const score = scoreQuestion(question, answer, points);
      total += score;
      return { question_id: question.id, category: question.category, question_type: question.question_type, answer, correct_answer: question.answer, correct: score > 0, score: Math.round(score * 10) / 10, analysis: question.analysis };
    });
    const weak = [...new Set(rows.filter((row) => !row.correct).map((row) => row.category))].slice(0, 5);
    const result = { status: "completed", paper: detail.paper, score: Math.round(total * 10) / 10, details: rows, summary: `薄弱点：${weak.length ? weak.join("、") : "暂无明显薄弱点"}`, created_at: now() };
    state.examRecords.unshift({ id: state.examRecords.length + 1, paper_id: Number(paperId), user_id: userId, score: Math.round(result.score), answers: clone({ answers, details: rows }), created_at: result.created_at });
    logOperation(userId, "submit", "exam", paperId, `提交试卷：${detail.paper.title}`);
    return result;
  }

  function getAnalytics(user) {
    const isStudent = user.role_code === "student";
    const evalRows = state.evaluationRecords.filter((item) => !isStudent || item.user_id === user.id);
    const examRows = state.examRecords.filter((item) => !isStudent || item.user_id === user.id);
    const average = (rows, key) => rows.length ? Math.round(rows.reduce((sum, item) => sum + item[key], 0) / rows.length * 10) / 10 : 0;
    return {
      training: { completed_count: state.trainingRecords.filter((item) => !isStudent || item.user_id === user.id).length, average_score: average(evalRows, "total_score") },
      exams: { completed_count: examRows.length, average_score: average(examRows, "score") },
      qa: { total_questions: qaStats(user.id).total_questions, refused_questions: qaStats(user.id).refused_questions },
      weak_points: ["预警识别流程", "通报完整性", "复盘依据"],
      recent_records: [...evalRows.map((item) => ({ score: item.total_score, created_at: item.created_at, record_type: "training" })), ...examRows.map((item) => ({ score: item.score, created_at: item.created_at, record_type: "exam" }))].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 12),
    };
  }

  function listUsers(user) {
    if (user.role_code !== "admin") throw new Error("权限不足");
    return { items: state.users.map((item) => ({ id: item.id, username: item.username, display_name: item.display_name, role_code: item.role_code, status: item.status, created_at: item.created_at })) };
  }

  function listOperationLogs(user) {
    if (user.role_code !== "admin") throw new Error("权限不足");
    return { items: clone(state.operationLogs), total: state.operationLogs.length };
  }

  function exportTable(user, tableName) {
    if (user.role_code !== "admin") throw new Error("权限不足");
    const tables = { users: state.users, scenarios: state.scenarios, evaluation_records: state.evaluationRecords, exam_records: state.examRecords, operation_logs: state.operationLogs };
    const rows = tables[tableName];
    if (!rows) throw new Error("不支持导出的表");
    const publicRows = rows.map((row) => {
      const copy = { ...row };
      delete copy.password;
      delete copy.entities;
      delete copy.events;
      delete copy.decisions;
      return copy;
    });
    const headers = Object.keys(publicRows[0] || { empty: "" });
    const content = [headers.join(","), ...publicRows.map((row) => headers.map((key) => csvEscape(typeof row[key] === "object" ? JSON.stringify(row[key]) : row[key])).join(","))].join("\n");
    return { format: "csv", table: tableName, content, row_count: publicRows.length };
  }

  function dashboard(user) {
    const analytics = getAnalytics(user);
    return {
      user,
      counts: { knowledge_docs: state.knowledge.length, scenarios: state.scenarios.filter((item) => item.status === "published").length, questions: state.questions.length, qa_records: state.qaRecords.length, evaluation_records: state.evaluationRecords.length },
      cards: user.role_code === "admin" ? ["系统用户", "内容资源", "训练总量", "审计关注"] : user.role_code === "teacher" ? ["班级表现", "想定完成", "高频错误", "待发布内容"] : ["个人进度", "最近成绩", "错题复习", "推荐训练"],
      recent_scores: analytics.recent_records.map((item) => ({ total_score: item.score, created_at: item.created_at })),
    };
  }

  return {
    state,
    login,
    currentUser,
    dashboard,
    listCategories,
    listKnowledge,
    getKnowledgeDetail,
    askQuestion,
    qaStats,
    listScenarios,
    getScenarioDetail,
    createScenario,
    submitTraining,
    listExamPapers,
    getExamDetail,
    submitExam,
    getAnalytics,
    listUsers,
    listOperationLogs,
    exportTable,
  };
}

export function createPersistentTrainingSystem(storageKey = "maritime-aa-bmd-training-state") {
  const storage = globalThis.localStorage;
  const saved = storage?.getItem(storageKey);
  const system = createTrainingSystem(saved ? JSON.parse(saved) : undefined);
  const persist = () => storage?.setItem(storageKey, JSON.stringify(system.state));
  return new Proxy(system, {
    get(target, prop) {
      const value = target[prop];
      if (typeof value !== "function") return value;
      return (...args) => {
        const result = value(...args);
        persist();
        return result;
      };
    },
  });
}

