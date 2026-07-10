# Backend

FastAPI 后端服务，当前已实现第 9-11 步的基础能力：

- `/health` 健康检查。
- `/api/auth/login` 登录。
- `/api/auth/me` 当前用户。
- `/api/auth/logout` 退出登录。
- `/api/dashboard` 首页数据。
- `/api/knowledge` 知识库列表。
- `/api/qa/ask` QA 问答。
- `/api/scenarios` 想定列表。
- `/api/evaluations/submit` 想定评估提交。
- `/api/exams` 试卷列表。
- `/api/analytics` 成绩统计。
- `/api/admin/users` 管理员用户列表。

## 初始化数据库

```powershell
..\scripts\init-db.ps1
```

## 启动后端

```powershell
..\scripts\start-backend.ps1
```

访问地址：`http://127.0.0.1:8000`

接口文档：`http://127.0.0.1:8000/docs`

## 默认账号

- `admin / admin123`
- `teacher / teacher123`
- `student / student123`
