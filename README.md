# MuseSelect API Server

Production-grade FastAPI service with external MySQL and Redis integration.

## 🚀 Features

- **FastAPI** - Modern, fast web framework for building APIs
- **SQLModel** - SQL databases with Python objects (async support)
- **External MySQL** - Connect to your existing MySQL instance
- **External Redis** - Connect to your existing Redis instance
- **UUID Token 认证** - 基于 Redis 的 token 认证（类似 Sa-Token 默认模式）
- **Alembic** - Database migration tool
- **Docker** - Containerized deployment
- **Structured Logging** - JSON logging with structlog
- **API Documentation** - Auto-generated Swagger UI and ReDoc

## 📋 Project Structure

```
museselect-server/
├── app/
│   ├── core/           # Core modules (database, Redis, security)
│   ├── middleware/     # Independent middleware module
│   ├── models/         # Database models
│   ├── schemas/        # Pydantic schemas
│   ├── api/            # API routes
│   ├── services/       # Business logic layer
│   ├── repositories/   # Data access layer
│   ├── exceptions/     # Custom exceptions
│   └── utils/          # Utility functions
├── migrations/         # Alembic migrations
├── docker/             # Docker configuration
└── tests/              # Test suite
```

## 🛠️ Tech Stack

- **Framework**: FastAPI 0.109+
- **ORM**: SQLModel (async)
- **Database**: MySQL 8.0+ (External)
- **Cache**: Redis 7+ (External)
- **Authentication**: UUID Token (Redis storage)
- **Logging**: structlog
- **Testing**: pytest

## 📦 快速开始

### 1. 安装

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置

```bash
# 复制环境变量示例
cp .env.example .env

# 编辑 .env 文件,配置外部服务
# 必须配置: MySQL, Redis
```

### 3. 数据库和运行

```bash
# 创建数据库
mysql -e "CREATE DATABASE museselect CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 运行迁移
alembic upgrade head

# 启动服务
python -m app.main
# 或
make run
```

## 🐳 Docker

```bash
cd docker
cp .env.example .env  # 配置环境变量
docker-compose up -d
```

## 📚 API 文档

服务运行后访问:
- Swagger UI: http://localhost:5001/api/docs
- ReDoc: http://localhost:5001/api/redoc

## 🔐 认证示例

```bash
# 登录获取token
curl -X POST http://localhost:5001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "pass"}'

# 使用token访问API
curl http://localhost:5001/api/v1/users/me \
  -H "Authorization: Bearer <token>"
```

## 🔧 开发命令

```bash
# 代码格式化
make format

# 类型检查
make typecheck

# 运行检查
make check

# 数据库迁移
alembic revision --autogenerate -m "描述"
alembic upgrade head
```

## 🏗️ 架构

```
API Layer (app/api/)
    ↓
Service Layer (app/services/)
    ↓
Repository Layer (app/repositories/)
    ↓
Database (app/models/)
```

## 📄 许可证

MIT License
