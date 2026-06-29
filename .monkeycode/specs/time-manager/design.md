# 时效管家 — 技术设计说明书

Feature Name: time-manager
Updated: 2026-06-18

## 描述

时效管家是一款个人效率工具，提供备忘管理、日历展示、定时提醒和多渠道通知功能。系统采用前后端分离架构，前端为 Vue 3 SPA，后端为 Python FastAPI RESTful API 服务，通过 Redis 缓存和 Celery 任务队列实现高性能的定时提醒调度。

## 架构

```mermaid
graph TD
    A["Browser / 浏览器"]
    B["Vue 3 SPA 前端 (Vite)"]
    C["Nginx 反向代理"]
    D["FastAPI 服务"]
    E["PostgreSQL 数据库"]
    F["Redis 缓存"]
    G["Celery Worker"]
    H["企业微信 API"]
    I["SMTP 邮件服务"]

    A --> C
    C --> B
    C --> D
    B --> D
    D --> E
    D --> F
    G --> F
    G --> H
    G --> I
    D --> H
    D --> I
```

## 技术选型

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端框架 | Vue 3.5 + TypeScript | Composition API，类型安全 |
| 前端UI | Element Plus | 成熟的企业级组件库，含日历、表格、表单 |
| 前端路由 | Vue Router 4 | SPA 路由管理 |
| 状态管理 | Pinia | Vue 3 官方推荐，TypeScript 友好 |
| 构建工具 | Vite 6 | 快速冷启动和 HMR |
| HTTP客户端 | Axios | 请求拦截、Token 自动注入 |
| 后端框架 | FastAPI (Python 3.12) | 高性能异步框架，自动 OpenAPI 文档 |
| ORM | SQLAlchemy 2.0 + Alembic | 异步支持，迁移管理 |
| 数据校验 | Pydantic v2 | 请求/响应模型校验 |
| 数据库 | PostgreSQL 15 | 关系型存储用户与备忘数据 |
| 缓存 | Redis 7 | Token 缓存、会话管理 |
| 任务队列 | Celery + Redis Broker | 定时提醒任务调度 |
| 认证 | JWT (python-jose) + bcrypt | Token 签发与密码加密 |
| 反向代理 | Nginx | 前端静态资源 + API 代理 |

## 模块划分

### 前端模块结构

```
frontend/
  src/
    ├── assets/            # 静态资源
    ├── components/        # 通用组件
    │   ├── layout/
    │   │   ├── AppLayout.vue      # 主布局
    │   │   ├── Sidebar.vue        # 侧边栏导航
    │   │   └── TopBar.vue         # 顶栏（通知红点）
    │   ├── memo/
    │   │   ├── MemoCard.vue       # 备忘卡片
    │   │   ├── MemoForm.vue       # 新建/编辑备忘表单
    │   │   ├── MemoList.vue       # 备忘列表
    │   │   └── MemoFilters.vue    # 状态筛选/搜索
    │   ├── calendar/
    │   │   ├── MonthView.vue      # 月视图
    │   │   ├── WeekView.vue       # 周视图
    │   │   ├── DayView.vue        # 日视图
    │   │   └── CalendarHeader.vue # 日历头部（月份切换/今天按钮）
    │   └── common/
    │       ├── StatusTag.vue      # 状态标签
    │       ├── ConfirmDialog.vue  # 确认弹窗
    │       └── EmptyState.vue     # 空状态提示
    ├── pages/              # 页面组件
    │   ├── LoginPage.vue
    │   ├── RegisterPage.vue
    │   ├── ForgotPasswordPage.vue
    │   ├── DashboardPage.vue      # 首页仪表盘
    │   ├── CalendarPage.vue       # 日历视图页
    │   ├── MemoDetailPage.vue     # 备忘详情
    │   ├── TrashPage.vue          # 回收站
    │   └── settings/
    │       ├── ProfilePage.vue       # 个人信息
    │       ├── ChannelConfigPage.vue # 通知通道配置
    │       ├── StatusManagePage.vue  # 自定义状态管理
    │       ├── LabelManagePage.vue   # 标签分类管理
    │       └── DndSettingsPage.vue   # 免打扰设置
    ├── stores/             # Pinia 状态管理
    │   ├── auth.ts         # 认证状态
    │   ├── memo.ts         # 备忘状态
    │   ├── calendar.ts     # 日历状态
    │   └── config.ts       # 配置状态
    ├── api/                # API 调用层
    │   ├── client.ts       # Axios 实例封装（Token 注入/刷新）
    │   ├── auth.ts         # 认证 API
    │   ├── memo.ts         # 备忘 API
    │   ├── calendar.ts     # 日历 API
    │   ├── reminder.ts     # 提醒 API
    │   ├── channel.ts      # 通知通道 API
    │   ├── status.ts       # 状态 API
    │   └── label.ts        # 标签 API
    ├── composables/        # 组合式函数
    │   ├── useAuth.ts
    │   ├── useNotification.ts
    │   └── useAutoSave.ts
    ├── router/
    │   └── index.ts        # 路由配置 + 导航守卫
    └── utils/
        ├── date.ts         # 日期工具
        └── format.ts       # 格式化工具
```

### 后端模块结构

```
backend/
  src/
    ├── main.py                  # FastAPI 应用入口
    ├── config.py                # 配置管理（环境变量）
    ├── database.py              # 数据库连接与会话管理
    ├── models/                  # SQLAlchemy 模型
    │   ├── base.py
    │   ├── user.py
    │   ├── memo.py
    │   ├── reminder.py
    │   ├── status.py
    │   ├── channel.py
    │   ├── label.py
    │   └── attachment.py
    ├── schemas/                 # Pydantic 请求/响应模型
    │   ├── auth.py
    │   ├── user.py
    │   ├── memo.py
    │   ├── calendar.py
    │   ├── reminder.py
    │   ├── channel.py
    │   ├── status.py
    │   └── label.py
    ├── api/                     # API 路由
    │   ├── deps.py              # 依赖注入（获取当前用户等）
    │   ├── auth.py
    │   ├── users.py
    │   ├── memos.py
    │   ├── calendar.py
    │   ├── reminders.py
    │   ├── channels.py
    │   ├── statuses.py
    │   └── labels.py
    ├── services/                # 业务逻辑层
    │   ├── auth_service.py
    │   ├── memo_service.py
    │   ├── calendar_service.py
    │   ├── reminder_service.py
    │   ├── channel_service.py
    │   ├── status_service.py
    │   └── label_service.py
    ├── notifications/           # 通知通道实现
    │   ├── base.py              # 通道基类接口
    │   ├── site_channel.py      # 站内消息
    │   ├── wecom_channel.py     # 企业微信
    │   └── email_channel.py     # 邮件
    ├── tasks/                   # Celery 任务
    │   ├── celery_app.py        # Celery 配置
    │   ├── reminder_tasks.py    # 提醒触发任务
    │   └── cleanup_tasks.py     # 清理任务（回收站30天清空）
    ├── core/                    # 核心模块
    │   ├── security.py          # JWT、密码加密
    │   └── exceptions.py        # 自定义异常
    └── migrations/              # Alembic 数据库迁移
        └── versions/
```

## 数据模型

### 核心实体关系

```mermaid
erDiagram
    User ||--o{ Memo : "拥有"
    User ||--o{ StatusTemplate : "定义"
    User ||--o{ NotificationChannel : "配置"
    User ||--o{ LabelCategory : "管理"
    User ||--o{ DndSetting : "设置"
    Memo }o--|| StatusTemplate : "状态"
    Memo }o--o{ LabelCategory : "标签"
    Memo ||--o{ ReminderRule : "提醒"
    Memo ||--o{ Attachment : "附件"
    Memo ||--o{ MemoComment : "备注"
    NotificationChannel ||--o{ MemoChannel : "关联"
    Memo ||--o{ MemoChannel : "通知配置"
```

### SQLAlchemy 核心模型

```python
# models/user.py
class User(Base):
    __tablename__ = "users"

    id            = Column(BigInteger, primary_key=True, autoincrement=True)
    email         = Column(String(255), unique=True, nullable=True)
    phone         = Column(String(20), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    nickname      = Column(String(100), nullable=True)
    avatar_url    = Column(String(500), nullable=True)
    created_at    = Column(DateTime, default=func.now())
    updated_at    = Column(DateTime, default=func.now(), onupdate=func.now())

    memos             = relationship("Memo", back_populates="user")
    status_templates  = relationship("StatusTemplate", back_populates="user")
    channels          = relationship("NotificationChannel", back_populates="user")
    labels            = relationship("LabelCategory", back_populates="user")
    dnd_setting       = relationship("DndSetting", back_populates="user", uselist=False)

# models/memo.py
class Memo(Base):
    __tablename__ = "memos"

    id           = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id      = Column(BigInteger, ForeignKey("users.id"), nullable=False, index=True)
    title        = Column(String(255), nullable=False)
    content      = Column(Text, nullable=True)
    due_date     = Column(DateTime, nullable=False)
    status_id    = Column(BigInteger, ForeignKey("status_templates.id"), nullable=False)
    is_recurring = Column(Boolean, default=False)
    recur_rule   = Column(String(500), nullable=True)  # JSON: {"type":"daily","interval":1,...}
    is_deleted   = Column(Boolean, default=False, index=True)
    deleted_at   = Column(DateTime, nullable=True)
    created_at   = Column(DateTime, default=func.now())
    updated_at   = Column(DateTime, default=func.now(), onupdate=func.now())

    user       = relationship("User", back_populates="memos")
    status     = relationship("StatusTemplate", back_populates="memos")
    reminders  = relationship("ReminderRule", back_populates="memo", cascade="all, delete-orphan")
    attachments = relationship("Attachment", back_populates="memo", cascade="all, delete-orphan")
    comments   = relationship("MemoComment", back_populates="memo", cascade="all, delete-orphan")
    channels   = relationship("MemoChannel", back_populates="memo", cascade="all, delete-orphan")
    labels     = relationship("MemoLabel", back_populates="memo", cascade="all, delete-orphan")

# models/reminder.py
class ReminderRule(Base):
    __tablename__ = "reminder_rules"

    id             = Column(BigInteger, primary_key=True, autoincrement=True)
    memo_id        = Column(BigInteger, ForeignKey("memos.id"), nullable=False, index=True)
    remind_at      = Column(DateTime, nullable=False, index=True)
    is_enabled     = Column(Boolean, default=True)
    snoozed_until  = Column(DateTime, nullable=True)
    celery_task_id = Column(String(100), nullable=True)  # 关联的 Celery 任务ID
    created_at     = Column(DateTime, default=func.now())

    memo = relationship("Memo", back_populates="reminders")

# models/status.py
class StatusTemplate(Base):
    __tablename__ = "status_templates"

    id        = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id   = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    name      = Column(String(50), nullable=False)
    color     = Column(String(7), default="#1677ff")
    is_preset = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_user_status_name"),
    )

    user  = relationship("User", back_populates="status_templates")
    memos = relationship("Memo", back_populates="status")

# models/channel.py
class NotificationChannel(Base):
    __tablename__ = "notification_channels"

    id         = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id    = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    type       = Column(String(20), nullable=False)  # 'wecom' | 'email'
    config     = Column(Text, nullable=False)         # AES 加密的 JSON
    is_enabled = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())

    user     = relationship("User", back_populates="channels")
    memo_channels = relationship("MemoChannel", back_populates="channel", cascade="all, delete-orphan")

class MemoChannel(Base):
    __tablename__ = "memo_channels"

    id         = Column(BigInteger, primary_key=True, autoincrement=True)
    memo_id    = Column(BigInteger, ForeignKey("memos.id"), nullable=False)
    channel_id = Column(BigInteger, ForeignKey("notification_channels.id"), nullable=False)

    __table_args__ = (
        UniqueConstraint("memo_id", "channel_id", name="uq_memo_channel"),
    )

    memo    = relationship("Memo", back_populates="channels")
    channel = relationship("NotificationChannel", back_populates="memo_channels")

# models/label.py
class LabelCategory(Base):
    __tablename__ = "label_categories"

    id      = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    name    = Column(String(50), nullable=False)
    color   = Column(String(7), default="#1677ff")

    user  = relationship("User", back_populates="labels")
    memos = relationship("MemoLabel", back_populates="label", cascade="all, delete-orphan")

class MemoLabel(Base):
    __tablename__ = "memo_labels"

    memo_id  = Column(BigInteger, ForeignKey("memos.id"), primary_key=True)
    label_id = Column(BigInteger, ForeignKey("label_categories.id"), primary_key=True)

    memo  = relationship("Memo", back_populates="labels")
    label = relationship("LabelCategory", back_populates="memos")

# models/attachment.py
class Attachment(Base):
    __tablename__ = "attachments"

    id        = Column(BigInteger, primary_key=True, autoincrement=True)
    memo_id   = Column(BigInteger, ForeignKey("memos.id"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_url  = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, default=func.now())

    memo = relationship("Memo", back_populates="attachments")

class MemoComment(Base):
    __tablename__ = "memo_comments"

    id        = Column(BigInteger, primary_key=True, autoincrement=True)
    memo_id   = Column(BigInteger, ForeignKey("memos.id"), nullable=False)
    content   = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now())

    memo = relationship("Memo", back_populates="comments")

class DndSetting(Base):
    __tablename__ = "dnd_settings"

    id        = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id   = Column(BigInteger, ForeignKey("users.id"), nullable=False, unique=True)
    is_enabled = Column(Boolean, default=False)
    start_time = Column(Time, nullable=True)  # e.g. 22:00
    end_time   = Column(Time, nullable=True)  # e.g. 08:00

    user = relationship("User", back_populates="dnd_setting")

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id         = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id    = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())
```

## 组件与接口

### API 路由设计

所有 API 均以 `/api/v1` 为前缀，除登录/注册外均需携带 `Authorization: Bearer <token>` 请求头。

#### 认证模块 `/api/v1/auth`

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/auth/register` | 用户注册（手机号/邮箱 + 密码） |
| POST | `/auth/login` | 用户登录，返回 access_token + refresh_token |
| POST | `/auth/logout` | 用户登出，撤销 refresh_token |
| POST | `/auth/refresh` | 刷新 access_token |
| POST | `/auth/forgot-password` | 发送密码重置验证码 |
| POST | `/auth/reset-password` | 通过验证码重置密码 |

#### 备忘模块 `/api/v1/memos`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/memos` | 获取备忘列表（?status=待办&keyword=xxx&page=1&size=20） |
| POST | `/memos` | 创建备忘 |
| GET | `/memos/:id` | 获取备忘详情 |
| PUT | `/memos/:id` | 更新备忘（触发草稿自动保存） |
| DELETE | `/memos/:id` | 软删除备忘 |
| POST | `/memos/:id/restore` | 从回收站恢复备忘 |
| GET | `/memos/trash` | 获取回收站列表 |
| GET | `/memos/statistics` | 获取备忘统计（今日待办、今日截止、逾期数） |
| POST | `/memos/:id/attachments` | 上传附件（多文件） |
| DELETE | `/memos/attachments/:attId` | 删除附件 |
| POST | `/memos/:id/comments` | 添加备注 |
| DELETE | `/memos/comments/:commentId` | 删除备注 |

#### 日历模块 `/api/v1/calendar`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/calendar/month` | 月视图（?year=2026&month=6），返回每日备忘计数 |
| GET | `/calendar/week` | 周视图（?date=2026-06-18），返回每日备忘列表 |
| GET | `/calendar/day` | 日视图（?date=2026-06-18），返回时间线 |
| GET | `/calendar/date` | 指定日期备忘详情（?date=2026-06-18） |

#### 提醒模块 `/api/v1/reminders`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/reminders` | 获取提醒列表（?memoId=1） |
| POST | `/reminders` | 创建提醒（支持多个时间点） |
| PUT | `/reminders/:id` | 更新提醒时间 |
| DELETE | `/reminders/:id` | 删除提醒 |
| PATCH | `/reminders/:id/toggle` | 启用/禁用提醒 |
| POST | `/reminders/:id/snooze` | 稍后提醒（body: {"minutes": 15}） |

#### 通知通道模块 `/api/v1/channels`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/channels` | 获取已配置的通知通道列表 |
| POST | `/channels` | 新增通知通道（type=wecom \| email + config） |
| PUT | `/channels/:id` | 更新通知通道配置 |
| DELETE | `/channels/:id` | 删除通知通道 |
| POST | `/channels/:id/verify` | 验证通道配置（发送测试消息） |

#### 状态模块 `/api/v1/statuses`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/statuses` | 获取状态列表（含预设+自定义） |
| POST | `/statuses` | 创建自定义状态 |
| PUT | `/statuses/:id` | 编辑状态 |
| DELETE | `/statuses/:id` | 删除自定义状态（已有备忘转为"待办"） |

#### 标签分类模块 `/api/v1/labels`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/labels` | 获取标签分类列表 |
| POST | `/labels` | 创建标签分类 |
| PUT | `/labels/:id` | 编辑标签分类 |
| DELETE | `/labels/:id` | 删除标签分类（解除关联） |

#### 用户模块 `/api/v1/users`

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/users/me` | 获取当前用户信息 |
| PUT | `/users/me` | 更新个人信息（昵称、头像） |
| PUT | `/users/me/password` | 修改密码 |
| GET | `/users/me/notifications` | 获取站内通知列表（分页） |
| PATCH | `/users/me/notifications/:id/read` | 标记通知已读 |
| PATCH | `/users/me/dnd` | 设置免打扰时段 |
| GET | `/users/me/dnd` | 获取免打扰设置 |

### 通知通道插件接口

各通知通道实现统一基类，支持插件化扩展：

```python
# notifications/base.py
from abc import ABC, abstractmethod
from pydantic import BaseModel

class NotificationMessage(BaseModel):
    user_id: int
    memo_id: int
    title: str
    summary: str
    due_date: datetime
    channel_config: dict

class SendResult(BaseModel):
    success: bool
    message: str
    channel_type: str

class ChannelBase(ABC):
    type: str

    @abstractmethod
    async def send(self, message: NotificationMessage) -> SendResult:
        """发送通知消息"""
        ...

    @abstractmethod
    async def validate(self, config: dict) -> bool:
        """验证通道配置是否可用"""
        ...
```

## 定时提醒流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Redis as Redis
    participant Celery as Celery Worker
    participant WeCom as 企业微信

    User->>API: 创建备忘并设置提醒时间
    API->>DB: 保存备忘 + ReminderRule
    API->>Redis: 推送 Celery ETA 任务
    Note over Redis: 任务在提醒时间触发
    Redis-->>Celery: 触发提醒任务
    Celery->>DB: 查询备忘+通道配置
    Celery->>DB: 写入站内通知记录
    Celery->>WeCom: 发送企业微信消息
    Celery->>DB: 检查重复规则，创建下次提醒
```

### Celery 任务设计

```python
# tasks/reminder_tasks.py
@celery_app.task
def trigger_reminder(reminder_id: int):
    """触发单个提醒：站内通知 + 通道推送"""
    ...

@celery_app.task
def schedule_recurring_reminder(memo_id: int):
    """根据重复规则生成下一个提醒"""
    ...

@celery_app.task
def cleanup_deleted_memos():
    """定时清理超过30天的软删除备忘（每天凌晨3点执行）"""
    ...
```

## 正确性约束

| 编号 | 描述 |
|------|------|
| INV-01 | 用户的备忘数据只允许该用户本人访问，所有 API 返回前须校验 user_id |
| INV-02 | 自定义状态名称在同一用户下全局唯一 |
| INV-03 | 软删除的备忘满30天后必须由 Celery 定时任务永久清理 |
| INV-04 | 企业微信配置（CorpID、Secret、AgentID）使用 AES 加密存储，API 返回时脱敏 |
| INV-05 | 同一用户、同一备忘不可存在重复的提醒时间点 |
| INV-06 | Token 过期后须拒绝请求并返回 401 |
| INV-07 | 企业微信单成员推送不超过 30次/分钟，Celery 任务须进行速率控制 |
| INV-08 | 企业微信 API 调用避开每小时第0分和第30分前后1分钟 |

## 错误处理

| 场景 | HTTP 状态码 | 错误码 | 用户提示 |
|------|-----------|--------|----------|
| 未认证访问 | 401 | UNAUTHORIZED | 请先登录 |
| Token 过期 | 401 | TOKEN_EXPIRED | 登录已过期，请重新登录 |
| 账号或密码错误 | 401 | INVALID_CREDENTIALS | 账号或密码错误，请重试 |
| 密码连续错误5次 | 429 | ACCOUNT_LOCKED | 账号已被锁定，请15分钟后重试 |
| 邮箱/手机已注册 | 409 | DUPLICATE_ACCOUNT | 该手机号/邮箱已被注册 |
| 验证码错误或失效 | 400 | INVALID_CODE | 验证码错误或已失效 |
| 请求参数校验失败 | 422 | VALIDATION_ERROR | Pydantic 自动生成的字段错误信息 |
| 备忘不存在 | 404 | MEMO_NOT_FOUND | 备忘不存在或已被删除 |
| 无权限访问 | 403 | FORBIDDEN | 无权限访问该资源 |
| 企业微信配置验证失败 | 400 | CHANNEL_VERIFY_FAILED | 配置验证失败，请检查 CorpID、Secret 和 AgentID |
| 企业微信发送频率超限 | 429 | WECOM_RATE_LIMIT | 推送频率过高，请稍后再试 |
| 服务器内部错误 | 500 | INTERNAL_ERROR | 服务器繁忙，请稍后再试 |

## 测试策略

| 测试层级 | 覆盖范围 | 工具 |
|----------|----------|------|
| 单元测试 | 各 Service 层业务逻辑、工具函数 | pytest + pytest-asyncio |
| 集成测试 | API 端点请求-响应完整性 | httpx + pytest |
| E2E 测试 | 核心用户流程（注册→登录→创建备忘→日历展示→提醒触发） | Playwright |
| 性能测试 | 并发用户登录、备忘列表查询 | Locust |

### 核心测试用例

- 用户注册：合法数据注册成功，重复信息拒绝
- 用户登录：正确凭证返回 Token，错误凭证拒绝，连续错误锁定
- 备忘 CRUD：创建/编辑/删除/恢复全链路
- 日历视图：月/周/日视图数据正确性
- 定时提醒：Celery ETA 任务精确触发（误差 < 1 分钟）
- 企业微信推送：配置验证、消息发送、频率限制
- 数据隔离：用户 A 无法访问用户 B 的备忘
- 软删除：30 天后 Celery 定时清理任务执行
- 免打扰时段：设置后不发送通知，时段结束后补发

## 项目结构

```
time-manager/
├── frontend/                # Vue 3 前端
│   ├── src/
│   ├── public/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── env.d.ts
├── backend/                 # FastAPI 后端
│   ├── src/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── api/
│   │   ├── services/
│   │   ├── notifications/
│   │   ├── tasks/
│   │   └── core/
│   ├── alembic/
│   ├── alembic.ini
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml       # 开发环境（PostgreSQL + Redis）
├── start.sh                 # 一键启动脚本
└── .monkeycode/
    └── specs/
        └── time-manager/
            ├── requirements.md
            └── design.md
```

## 部署架构

```mermaid
graph TD
    A["Nginx :80/:443"]
    B["Vue 3 静态资源 /"]
    C["FastAPI API /api :8000"]
    D["PostgreSQL :5432"]
    E["Redis :6379"]
    F["Celery Worker"]

    A --> B
    A --> C
    C --> D
    C --> E
    F --> E
    F --> D
```

### Nginx 核心配置

```nginx
server {
    listen 443 ssl http2;
    server_name _;

    # 前端静态资源
    location / {
        root /app/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Docker Compose 开发环境

```yaml
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: time_manager
      POSTGRES_USER: tm_user
      POSTGRES_PASSWORD: tm_pass
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  backend:
    build: ./backend
    command: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
    ports: ["8000:8000"]
    depends_on: [postgres, redis]
    environment:
      DATABASE_URL: postgresql+asyncpg://tm_user:tm_pass@postgres:5432/time_manager
      REDIS_URL: redis://redis:6379/0
      JWT_SECRET: change-me-in-production

  celery:
    build: ./backend
    command: celery -A src.tasks.celery_app worker -l info
    depends_on: [redis, postgres]
    environment:
      DATABASE_URL: postgresql+asyncpg://tm_user:tm_pass@postgres:5432/time_manager
      REDIS_URL: redis://redis:6379/0
```

## 参考

[^1]: (企业微信文档) - 应用消息推送接口: https://developer.work.weixin.qq.com/document/path/90236
[^2]: (FastAPI) - FastAPI 官方文档: https://fastapi.tiangolo.com/
[^3]: (SQLAlchemy 2.0) - 异步 ORM 文档: https://docs.sqlalchemy.org/en/20/
[^4]: (Celery) - Celery ETA 任务文档: https://docs.celeryq.dev/en/stable/userguide/calling.html#eta-and-countdown
[^5]: (Element Plus) - Vue 3 组件库: https://element-plus.org/
[^6]: (Vite) - 前端构建工具: https://vitejs.dev/
