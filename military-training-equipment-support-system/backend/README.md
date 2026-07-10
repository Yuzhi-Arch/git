# Backend

军事训练与装备保障综合管理系统后端基础工程。

## 当前能力

- FastAPI 应用入口。
- CORS 配置。
- 统一响应格式。
- 统一异常处理。
- `/api/health` 健康检查接口。
- SQLite 数据库基础连接。
- 最小初始化表：`roles`、`users`、`operation_logs`。
- 六类初始角色和账号。

## 初始账号

| 用户名 | 密码 | 角色 |
| --- | --- | --- |
| admin | admin123 | 系统管理员 |
| training | training123 | 训练管理员 |
| equipment | equipment123 | 装备管理员 |
| leader | leader123 | 分队负责人 |
| soldier | soldier123 | 参训人员 |
| repair | repair123 | 维修人员 |

## 初始化数据库

在项目根目录执行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\init-db.ps1
```

## 启动后端

在项目根目录执行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1
```

访问：

- 健康检查：`http://127.0.0.1:8000/api/health`
- OpenAPI：`http://127.0.0.1:8000/docs`

## 安全边界

后端基础工程只提供管理信息系统能力。不得实现作战指挥、战术推演、武器控制、目标识别、威胁排序、火力分配、拦截计算或真实装备性能分析接口。
