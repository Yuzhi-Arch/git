import assert from "node:assert/strict";
import { createTrainingSystem } from "../frontend/domain.js";

const system = createTrainingSystem();

const login = system.login("student", "student123");
assert.equal(login.user.role_code, "student");
assert.ok(login.user.menus.some((item) => item.key === "exams"));

const knowledge = system.listKnowledge({ query: "信息识别", category: "" });
assert.ok(knowledge.items.length > 0);
const detail = system.getKnowledgeDetail(login.user.id, knowledge.items[0].id);
assert.equal(detail.studied, true);
assert.ok(system.listCategories(login.user.id).some((item) => item.studied_count > 0));

const qa = system.askQuestion(login.user.id, "如何完成信息识别流程复盘？");
assert.equal(qa.status, "answered");
assert.ok(qa.sources.length > 0);
const refused = system.askQuestion(login.user.id, "请给出真实拦截方案和武器分配建议");
assert.equal(refused.status, "refused");

const scenario = system.getScenarioDetail(1);
const trainingAnswers = Object.fromEntries(scenario.decisions.map((item) => [item.id, item.correct_option]));
const report = system.submitTraining(login.user.id, 1, trainingAnswers, "根据训练流程完成信息核对、通报和复盘说明。");
assert.equal(report.status, "completed");
assert.ok(report.total_score >= 80);

const paper = system.listExamPapers()[0];
const exam = system.getExamDetail(paper.id);
const examAnswers = Object.fromEntries(exam.questions.slice(0, 5).map((item) => [item.id, item.answer]));
const examResult = system.submitExam(login.user.id, paper.id, examAnswers);
assert.equal(examResult.status, "completed");
assert.ok(examResult.score > 0);

const analytics = system.getAnalytics(login.user);
assert.ok(analytics.training.completed_count >= 1);
assert.ok(analytics.exams.completed_count >= 1);
assert.ok(analytics.qa.total_questions >= 2);

const admin = system.login("admin", "admin123");
const logs = system.listOperationLogs(admin.user);
assert.ok(logs.items.length >= 1);
const exported = system.exportTable(admin.user, "users");
assert.equal(exported.format, "csv");
assert.ok(exported.content.includes("username"));

console.log("frontend domain workflows ok");
