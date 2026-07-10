import json
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.config import APP_NAME
from app.core.security import create_token, get_token_payload, revoke_token, verify_password
from app.db.database import get_conn, init_db, row_to_dict, rows_to_dicts
from app.services.knowledge_service import get_knowledge_detail as service_get_knowledge_detail
from app.services.knowledge_service import list_categories as service_list_categories
from app.services.knowledge_service import list_knowledge as service_list_knowledge
from app.services.knowledge_service import record_study as service_record_study
from app.services.qa_service import answer_question as service_answer_question
from app.services.qa_service import get_qa_stats as service_get_qa_stats
from app.services.scenario_service import create_scenario as service_create_scenario
from app.services.scenario_service import get_scenario_detail as service_get_scenario_detail
from app.services.scenario_service import list_reports as service_list_reports
from app.services.scenario_service import list_scenarios as service_list_scenarios
from app.services.scenario_service import submit_training as service_submit_training
from app.services.exam_service import get_exam_detail as service_get_exam_detail
from app.services.exam_service import list_exam_papers as service_list_exam_papers
from app.services.exam_service import list_exam_records as service_list_exam_records
from app.services.exam_service import submit_exam as service_submit_exam
from app.services.analytics_service import get_analytics_summary as service_get_analytics_summary
from app.services.admin_service import export_table as service_export_table
from app.services.admin_service import list_operation_logs as service_list_operation_logs

app = FastAPI(title=APP_NAME, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ROLE_MENUS = {
    "admin": [
        {"key": "dashboard", "title": "首页驾驶舱", "path": "/dashboard"},
        {"key": "knowledge", "title": "知识库学习", "path": "/knowledge"},
        {"key": "qa", "title": "QA 问答", "path": "/qa"},
        {"key": "scenarios", "title": "想定中心", "path": "/scenarios"},
        {"key": "exams", "title": "题库考试", "path": "/exams"},
        {"key": "analytics", "title": "成绩统计", "path": "/analytics"},
        {"key": "admin", "title": "后台管理", "path": "/admin"},
    ],
    "teacher": [
        {"key": "dashboard", "title": "首页驾驶舱", "path": "/dashboard"},
        {"key": "knowledge", "title": "知识库学习", "path": "/knowledge"},
        {"key": "qa", "title": "QA 问答", "path": "/qa"},
        {"key": "scenarios", "title": "想定中心", "path": "/scenarios"},
        {"key": "exams", "title": "题库考试", "path": "/exams"},
        {"key": "analytics", "title": "成绩统计", "path": "/analytics"},
    ],
    "student": [
        {"key": "dashboard", "title": "首页驾驶舱", "path": "/dashboard"},
        {"key": "knowledge", "title": "知识库学习", "path": "/knowledge"},
        {"key": "qa", "title": "QA 问答", "path": "/qa"},
        {"key": "scenarios", "title": "想定中心", "path": "/scenarios"},
        {"key": "exams", "title": "题库考试", "path": "/exams"},
        {"key": "analytics", "title": "成绩统计", "path": "/analytics"},
    ],
}

ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "PERMISSION_DENIED",
    404: "NOT_FOUND",
    422: "VALIDATION_ERROR",
}


class LoginRequest(BaseModel):
    username: str
    password: str


class QARequest(BaseModel):
    question: str


class EvaluationSubmit(BaseModel):
    scenario_id: int
    answers: dict[str, str]
    review: str = ""


class ScenarioCreateRequest(BaseModel):
    title: str
    objective: str
    difficulty: str = "初级"
    status: str = "draft"
    events: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []


class ExamSubmitRequest(BaseModel):
    paper_id: int
    answers: dict[str, str]


def api_success(data: Any = None, message: str = "ok") -> dict[str, Any]:
    return {"success": True, "data": data, "message": message}


def api_error(status_code: int, message: str, code: str | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {
                "code": code or ERROR_CODES.get(status_code, "ERROR"),
                "message": message,
            },
        },
    )


def serialize_user(user: dict) -> dict[str, Any]:
    return {
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "role_code": user["role_code"],
        "status": user["status"],
        "menus": ROLE_MENUS.get(user["role_code"], []),
    }


@app.exception_handler(HTTPException)
def handle_http_exception(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        message = str(exc.detail.get("message", "请求失败"))
        code = exc.detail.get("code")
    else:
        message = str(exc.detail)
        code = None
    return api_error(exc.status_code, message, code)


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError):
    return api_error(422, "请求参数不正确", "VALIDATION_ERROR")


def current_user(authorization: Annotated[str | None, Header()] = None):
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
    payload = get_token_payload(token)
    if not payload:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    with get_conn() as conn:
        user = row_to_dict(conn.execute("SELECT id, username, display_name, role_code, status FROM users WHERE id = ?", (payload["user_id"],)).fetchone())
    if not user or user["status"] != "active":
        raise HTTPException(status_code=401, detail="用户不可用")
    return serialize_user(user)


def require_roles(*roles: str):
    def checker(user: dict = Depends(current_user)):
        if user["role_code"] not in roles:
            raise HTTPException(status_code=403, detail="权限不足")
        return user
    return checker


@app.on_event("startup")
def startup():
    init_db(reset=False)


@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME}


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    with get_conn() as conn:
        user = row_to_dict(conn.execute("SELECT * FROM users WHERE username = ?", (payload.username,)).fetchone())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="账号或密码错误")
    if user["status"] != "active":
        raise HTTPException(status_code=403, detail="账号已停用")
    token = create_token(user)
    return api_success({"token": token, "user": serialize_user(user)})


@app.post("/api/auth/logout")
def logout(authorization: Annotated[str | None, Header()] = None):
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
    revoke_token(token)
    return api_success({"revoked": True})


@app.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return api_success(user)


@app.get("/api/dashboard")
def dashboard(user: dict = Depends(current_user)):
    with get_conn() as conn:
        counts = {
            "knowledge_docs": conn.execute("SELECT COUNT(*) c FROM knowledge_docs WHERE is_published = 1").fetchone()["c"],
            "scenarios": conn.execute("SELECT COUNT(*) c FROM scenarios WHERE status = 'published'").fetchone()["c"],
            "questions": conn.execute("SELECT COUNT(*) c FROM questions").fetchone()["c"],
            "qa_records": conn.execute("SELECT COUNT(*) c FROM qa_records").fetchone()["c"],
            "evaluation_records": conn.execute("SELECT COUNT(*) c FROM evaluation_records").fetchone()["c"],
        }
        recent_scores = rows_to_dicts(conn.execute("SELECT total_score, created_at FROM evaluation_records ORDER BY id DESC LIMIT 8").fetchall())
    role_cards = {
        "admin": ["系统用户", "内容资源", "训练总量", "审计关注"],
        "teacher": ["班级表现", "想定完成", "高频错误", "待发布内容"],
        "student": ["个人进度", "最近成绩", "错题复习", "推荐训练"],
    }
    return api_success({"user": user, "counts": counts, "cards": role_cards.get(user["role_code"], []), "recent_scores": recent_scores})


@app.get("/api/knowledge/categories")
def knowledge_categories(user: dict = Depends(current_user)):
    return api_success({"items": service_list_categories(user["id"])})


@app.get("/api/knowledge")
def list_knowledge(q: str = "", category: str = "", user: dict = Depends(current_user)):
    return api_success(service_list_knowledge(user["id"], query=q.strip(), category=category.strip()))


@app.get("/api/knowledge/{doc_id}")
def get_knowledge(doc_id: int, user: dict = Depends(current_user)):
    doc = service_get_knowledge_detail(user["id"], doc_id, mark_viewed=True)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return api_success(doc)


@app.post("/api/knowledge/{doc_id}/study")
def mark_knowledge_studied(doc_id: int, user: dict = Depends(current_user)):
    doc = service_get_knowledge_detail(user["id"], doc_id, mark_viewed=False)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    service_record_study(user["id"], doc_id)
    return api_success({"doc_id": doc_id, "studied": True})


@app.post("/api/qa/ask")
def ask_qa(payload: QARequest, user: dict = Depends(current_user)):
    result = service_answer_question(user["id"], payload.question)
    if result["status"] == "invalid":
        raise HTTPException(status_code=400, detail=result["answer"])
    return api_success(result)


@app.get("/api/qa/stats")
def qa_stats(user: dict = Depends(current_user)):
    return api_success(service_get_qa_stats(user["id"]))


@app.get("/api/scenarios")
def list_scenarios(user: dict = Depends(current_user)):
    return api_success(service_list_scenarios(user["role_code"]))


@app.post("/api/scenarios")
def create_scenario(payload: ScenarioCreateRequest, user: dict = Depends(require_roles("admin", "teacher"))):
    scenario_id = service_create_scenario(user["id"], payload.model_dump())
    return api_success({"id": scenario_id})


@app.get("/api/scenarios/{scenario_id}")
def get_scenario(scenario_id: int, user: dict = Depends(current_user)):
    detail = service_get_scenario_detail(scenario_id)
    if not detail:
        raise HTTPException(status_code=404, detail="想定不存在")
    return api_success(detail)


@app.post("/api/evaluations/submit")
def submit_evaluation(payload: EvaluationSubmit, user: dict = Depends(current_user)):
    report = service_submit_training(user["id"], payload.scenario_id, payload.answers, payload.review)
    if report["status"] == "not_found":
        raise HTTPException(status_code=404, detail=report["suggestions"])
    return api_success(report)


@app.get("/api/evaluations/reports")
def evaluation_reports(user: dict = Depends(current_user)):
    user_id = user["id"] if user["role_code"] == "student" else None
    return api_success(service_list_reports(user_id))


@app.get("/api/exams")
def list_exams(user: dict = Depends(current_user)):
    return api_success({"items": service_list_exam_papers()})


@app.get("/api/exams/{paper_id}")
def exam_detail(paper_id: int, user: dict = Depends(current_user)):
    detail = service_get_exam_detail(paper_id)
    if not detail:
        raise HTTPException(status_code=404, detail="试卷不存在")
    return api_success(detail)


@app.post("/api/exams/submit")
def exam_submit(payload: ExamSubmitRequest, user: dict = Depends(current_user)):
    result = service_submit_exam(user["id"], payload.paper_id, payload.answers)
    if result["status"] == "not_found":
        raise HTTPException(status_code=404, detail=result["summary"])
    return api_success(result)


@app.get("/api/exams/records/list")
def exam_records(user: dict = Depends(current_user)):
    user_id = user["id"] if user["role_code"] == "student" else None
    return api_success(service_list_exam_records(user_id))


@app.get("/api/analytics")
def analytics(user: dict = Depends(current_user)):
    return api_success(service_get_analytics_summary(user))


@app.get("/api/admin/users")
def admin_users(user: dict = Depends(require_roles("admin"))):
    with get_conn() as conn:
        users = rows_to_dicts(conn.execute("SELECT id, username, display_name, role_code, status, created_at FROM users ORDER BY id").fetchall())
    return api_success({"items": users})


@app.get("/api/admin/logs")
def admin_logs(user: dict = Depends(require_roles("admin"))):
    return api_success(service_list_operation_logs())


@app.get("/api/admin/export/{table_name}")
def admin_export(table_name: str, user: dict = Depends(require_roles("admin"))):
    try:
        return api_success(service_export_table(table_name))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))



