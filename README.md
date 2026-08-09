# django_quantity

`django_quantity` 是一个基于 Django 与 MySQL 开发的高校综合素质测评管理系统。

系统覆盖学生量化申请、班级查看、审核、统计分析、支撑材料、通知公告、用户与组织机构、角色权限、审计日志和在线会话管理等功能。页面由 Django Templates 服务端渲染，业务逻辑、权限校验和数据访问均由 Django 统一处理。

## 目录

- [一、项目概览](#一项目概览)
- [二、主要功能](#二主要功能)
- [三、技术栈](#三技术栈)
- [四、系统设计](#四系统设计)
- [五、目录结构](#五目录结构)
- [六、运行环境](#六运行环境)
- [七、快速启动](#七快速启动)
- [八、MySQL 配置](#八mysql-配置)
- [九、初始化与演示数据](#九初始化与演示数据)
- [十、账号角色与权限](#十账号角色与权限)
- [十一、量化规则与业务流程](#十一量化规则与业务流程)
- [十二、后台管理](#十二后台管理)
- [十三、支撑材料](#十三支撑材料)
- [十四、Excel 导入导出](#十四excel-导入导出)
- [十五、日志与在线用户](#十五日志与在线用户)
- [十六、常用页面与命令](#十六常用页面与命令)
- [十七、测试](#十七测试)
- [十八、生产部署建议](#十八生产部署建议)
- [十九、备份与恢复](#十九备份与恢复)
- [二十、安全说明](#二十安全说明)
- [二十一、常见问题](#二十一常见问题)
- [二十二、当前范围与后续计划](#二十二当前范围与后续计划)
- [二十三、许可证](#二十三许可证)

## 一、项目概览

系统以“学生提交—教师审核—结果统计—过程留痕”为主线，将综合素质测评业务集中到一个 Django 项目中。

核心设计目标如下：

1. 量化分数由服务器统一计算，避免客户端篡改总分。
2. 申请、修改、审核、作废和导出都受权限控制。
3. 通过组织机构和数据范围限制用户可见数据。
4. 申请版本、审核记录和操作日志能够完整追溯。
5. 支撑材料只能由申请人或有权限的管理人员下载。
6. MySQL 作为统一业务数据库，适合本地开发和服务器部署。

## 二、主要功能

### 2.1 学生端

- 登录、退出和修改密码；
- 查看个人信息和所属机构；
- 填写五项综合素质测评分数及理由；
- 上传、替换或移除支撑材料；
- 查看申请总分、审核状态和审核意见；
- 查看申请版本与审核历史；
- 已通过申请自动锁定，避免继续修改；
- 查看通知公告。

### 2.2 审核端

- 按学号、姓名、机构和状态筛选申请；
- 查看五项分数、理由和支撑材料；
- 单条审核通过或驳回；
- 批量审核多条申请；
- 审核意见必填；
- 每次审核自动生成审核记录；
- 对异常申请执行逻辑作废；
- 导出当前权限范围内的量化数据。

### 2.3 管理端

- 用户管理；
- 组织机构树管理；
- 角色和功能权限管理；
- 数据范围配置；
- 通知公告管理；
- 操作日志查询；
- 登录日志查询；
- 在线用户查看与强制下线；
- Excel 用户导入导出；
- Django 原生管理站点应急入口。

### 2.4 统计分析

- 申请总数；
- 待审核、已通过和已驳回数量；
- 平均分、最高分和最低分；
- 各分项平均值；
- 按组织机构筛选；
- 统计结果 Excel 导出。

## 三、技术栈

| 分类 | 技术 | 用途 |
| --- | --- | --- |
| Web 框架 | Django 5.2 | 路由、视图、模板、表单、ORM、权限和会话 |
| 开发语言 | Python 3.13 | 业务开发与管理命令 |
| 页面渲染 | Django Templates | 服务端 HTML 渲染 |
| 数据库 | MySQL | 保存用户、申请、审核、公告和日志数据 |
| 数据库驱动 | PyMySQL | Django 连接 MySQL |
| 配置管理 | python-dotenv | 读取 `.env` 环境变量 |
| Excel | openpyxl | 用户和量化数据导入导出 |
| 样式与交互 | HTML、CSS、原生 JavaScript | 页面布局和轻量交互 |

依赖版本以 [requirements.txt](requirements.txt) 为准。

## 四、系统设计

### 4.1 Django MVT 结构

项目采用 Django 的 MVT 组织方式：

- **Model**：定义用户、机构、申请、审核记录、公告和日志等数据结构；
- **View**：处理请求、权限、业务规则和响应；
- **Template**：负责页面展示；
- **Form**：负责输入校验和错误提示；
- **Service**：封装数据范围、审核、版本和日志等可复用逻辑。

请求处理过程：

```text
浏览器
  ↓
Django URL 路由
  ↓
View / Form / Permission
  ↓
Service / Django ORM
  ↓
MySQL
  ↓
Django Template 响应页面
```

### 4.2 Django 应用划分

| 应用 | 主要职责 |
| --- | --- |
| `accounts` | 自定义用户、登录、个人中心、角色权限和数据范围 |
| `organizations` | 组织机构树与上下级关系 |
| `assessments` | 量化申请、审核、版本、统计、材料和 Excel |
| `notices` | 通知公告展示 |
| `system_management` | 内嵌后台、用户管理、机构管理、日志和在线用户 |
| `config` | 全局配置、URL、WSGI 和 ASGI 入口 |

### 4.3 权限模型

最终访问结果由三部分共同决定：

```text
功能权限 + 数据范围 + 对象状态 = 是否允许操作
```

- 功能权限决定用户能否进入某个功能；
- 数据范围决定用户能看到哪些机构、用户和申请；
- 对象状态决定申请能否修改、审核或作废。

## 五、目录结构

```text
django_quantity/
├── accounts/                  用户、认证、角色与数据范围
│   ├── management/commands/   演示数据与角色权限命令
│   ├── migrations/            Django 数据库迁移
│   ├── forms.py
│   ├── models.py
│   ├── roles.py
│   ├── services.py
│   └── views.py
├── assessments/               量化申请、审核、统计与材料
│   ├── management/commands/
│   ├── migrations/
│   ├── forms.py
│   ├── models.py
│   ├── services.py
│   └── views.py
├── organizations/             组织机构
├── notices/                   通知公告
├── system_management/         内嵌后台、日志和在线会话
├── config/                    Django 项目配置
├── templates/                 页面模板
├── static/                    CSS、JavaScript 和图标
├── media/                     用户上传文件，运行后生成
├── staticfiles/               生产静态文件，收集后生成
├── .env.example               环境变量示例
├── requirements.txt           Python 依赖
├── manage.py                  Django 管理入口
├── LICENSE
└── README.md
```

`media/`、`staticfiles/` 和 `.env` 不应提交到公开仓库。

## 六、运行环境

推荐配置：

- macOS、Linux 或 Windows；
- Python 3.13；
- MySQL 8.0；
- Git；
- 现代浏览器。

MySQL 账号需要具备以下权限：

- 创建和修改项目数据表；
- 查询、插入、更新和删除业务数据；
- 运行自动化测试时创建测试数据库。

## 七、快速启动

以下命令默认在项目根目录执行。

### 7.1 获取代码

```bash
git clone https://github.com/chren-sudo/django_quantity.git
cd django_quantity
```

### 7.2 创建虚拟环境

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell：

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 7.3 安装依赖

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 7.4 创建配置文件

macOS / Linux：

```bash
cp .env.example .env
```

Windows PowerShell：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`，填写本机 MySQL 密码和 Django 密钥。

### 7.5 初始化数据库

```bash
python manage.py migrate
python manage.py sync_role_permissions
python manage.py createsuperuser
```

### 7.6 启动开发服务器

```bash
python manage.py runserver
```

浏览器打开：

- 系统首页：<http://127.0.0.1:8000/>
- 登录页：<http://127.0.0.1:8000/accounts/login/>
- 内嵌后台：<http://127.0.0.1:8000/management/>
- Django 管理站点：<http://127.0.0.1:8000/admin/>

## 八、MySQL 配置

### 8.1 创建数据库

进入 MySQL：

```bash
mysql -u root -p
```

创建数据库：

```sql
CREATE DATABASE django_quantity
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
```

### 8.2 环境变量

`.env` 示例：

```dotenv
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=django_quantity
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_HOST=127.0.0.1
DB_PORT=3306
```

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | 本地开发值 | 生产环境必须替换 |
| `DJANGO_DEBUG` | `1` | 生产环境设置为 `0` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | 允许访问的域名或主机 |
| `DB_NAME` | `django_quantity` | MySQL 数据库名称 |
| `DB_USER` | `root` | MySQL 用户名 |
| `DB_PASSWORD` | 空 | MySQL 密码 |
| `DB_HOST` | `127.0.0.1` | MySQL 地址 |
| `DB_PORT` | `3306` | MySQL 端口 |

生产环境建议创建专用 MySQL 账号，并只授予项目数据库所需权限。

## 九、初始化与演示数据

### 9.1 同步标准角色

```bash
python manage.py sync_role_permissions
```

该命令会创建或更新系统标准角色、功能权限和数据范围。

### 9.2 创建演示数据

```bash
python manage.py seed_demo
```

演示账号：

| 账号 | 密码 | 身份 |
| --- | --- | --- |
| `demo_admin` | `Admin123!` | 系统管理员 |
| `demo_reviewer` | `Review123!` | 班级审核人员 |
| `demo_student` | `Student123!` | 学生 |

演示账号只用于本地验收。正式部署前应删除或修改密码。

## 十、账号角色与权限

### 10.1 标准角色

| 角色 | 典型职责 | 建议数据范围 |
| --- | --- | --- |
| 学生 | 填写和查看本人申请 | `self` |
| 班级学生干部 | 协助班级材料整理 | `self` 或 `class` |
| 班主任 | 查看和审核本班申请 | `class` |
| 院系管理员 | 管理本机构及下级机构 | `department` |
| 学校管理员 | 全校管理与统计 | `all` |
| 超级管理员 | 系统维护 | `all` |

### 10.2 数据范围

| 值 | 含义 |
| --- | --- |
| `self` | 用户管理只返回本人；量化查看根据权限返回本人或当前机构 |
| `class` | 当前所属机构 |
| `department` | 当前机构及全部下级机构 |
| `all` | 全部机构和全部数据 |

数据范围不等于功能权限。用户同时具备对应功能权限和正确数据范围时，才能访问目标数据。

### 10.3 主要自定义权限

| 权限 | 用途 |
| --- | --- |
| `assessments.view_class_assessments` | 查看班级量化 |
| `assessments.review_assessment` | 审核申请 |
| `assessments.export_assessments` | 导出量化数据 |
| `assessments.view_all_assessments` | 查看全校量化 |
| `assessments.archive_assessment` | 作废申请 |

Django 模型自带的 `add`、`change`、`delete` 和 `view` 权限用于后台管理功能。

## 十一、量化规则与业务流程

### 11.1 分数结构

| 项目 | 最高分 |
| --- | ---: |
| 思想道德素质 | 10 |
| 科学文化 | 70 |
| 身心素质健康 | 10 |
| 实践能力与创新素质 | 10 |
| 其他加分项 | 15 |
| **总分** | **115** |

五项分数只接受整数。分项上下限由模型验证器和表单共同校验，总分由服务器重新计算。

### 11.2 申请状态

| 状态 | 含义 | 是否可修改 |
| --- | --- | --- |
| `pending` | 待审核 | 可以 |
| `approved` | 已通过 | 不可以 |
| `rejected` | 已驳回 | 可以重新修改并提交 |

### 11.3 申请流程

```text
填写分数与理由
  ↓
上传支撑材料（可选）
  ↓
提交申请并生成版本快照
  ↓
审核人员查看与审核
  ├─ 通过：申请锁定
  └─ 驳回：学生修改后重新提交
```

### 11.4 版本与审核记录

- 每次提交都会生成一个 `AssessmentRevision`；
- 快照保存五项分数、理由、总分和材料名称；
- 每次审核都会生成一个 `ReviewRecord`；
- 当前状态与历史记录分开保存；
- 逻辑作废不会直接删除申请。

## 十二、后台管理

系统提供两套管理入口：

1. `/management/`：与业务界面一致的内嵌后台，适合日常管理；
2. `/admin/`：Django 原生管理站点，适合系统维护和应急处理。

内嵌后台包括：

- 用户列表、新增、编辑、停用和密码重置；
- 组织机构树、新增、编辑和删除；
- 角色权限和数据范围配置；
- 通知公告新增、编辑、发布和删除；
- 操作日志、登录日志和在线用户。

管理页面会根据当前用户权限动态显示菜单，并在服务器端再次校验权限。

## 十三、支撑材料

允许的文件扩展名：

- `zip`
- `pdf`
- `doc`
- `docx`
- `jpg`
- `jpeg`
- `png`

单个文件最大 50MB。

材料保存在：

```text
media/assessment_materials/<用户账号>/<文件名>
```

下载请求必须经过 Django 权限视图。生产环境不要把 `media/` 目录直接公开为可自由访问的静态目录。

建议在正式环境继续增加：

- 文件签名校验；
- MIME 类型检测；
- 病毒扫描；
- 随机存储文件名；
- 文件隔离存储；
- 下载审计和保留周期。

## 十四、Excel 导入导出

### 14.1 用户导入

用户导入支持以下字段：

- 账号；
- 姓名；
- 邮箱；
- 手机号码；
- 所属机构；
- 角色；
- 数据范围；
- 状态；
- 初始密码。

每一行在独立事务中处理。某一行失败时，其他正确行仍可继续处理，结果页会显示行号和错误原因。

### 14.2 用户导出

导出内容受当前管理员可管理用户范围限制。

### 14.3 量化导出

量化审核、班级量化和统计页面可以导出当前筛选结果。导出查询与页面查询使用相同数据范围规则。

## 十五、日志与在线用户

### 15.1 操作日志

`OperationLog` 记录：

- 操作用户；
- 操作类型；
- 目标对象；
- 详细说明；
- IP 地址；
- 操作时间。

用户管理、机构管理、公告、审核、作废、导入、导出和强制下线等关键动作都会写入日志。

### 15.2 登录日志

`LoginLog` 记录登录成功、登录失败和退出事件，包括用户名、结果、IP 和 User-Agent。

### 15.3 在线用户

在线用户来自 Django 数据库会话。管理员只能强制下线自己有权管理的用户。

## 十六、常用页面与命令

### 16.1 页面路由

| 页面 | URL | 访问条件 |
| --- | --- | --- |
| 登录 | `/accounts/login/` | 公开 |
| 工作台 | `/` | 已登录 |
| 我的申请 | `/assessments/mine/` | 已登录 |
| 班级量化 | `/assessments/class/` | 班级查看权限 |
| 量化审核 | `/assessments/review/` | 审核权限 |
| 统计分析 | `/assessments/reports/` | 班级查看权限 |
| 通知公告 | `/notices/` | 已登录 |
| 内嵌后台 | `/management/` | 至少一项后台查看权限 |
| Django 管理站点 | `/admin/` | `is_staff` 和模型权限 |

### 16.2 管理命令

| 命令 | 用途 |
| --- | --- |
| `python manage.py check` | 检查项目配置、模型和路由 |
| `python manage.py makemigrations --check --dry-run` | 检查是否存在未生成的模型迁移 |
| `python manage.py migrate` | 创建或升级数据表 |
| `python manage.py showmigrations` | 查看迁移状态 |
| `python manage.py createsuperuser` | 创建超级管理员 |
| `python manage.py sync_role_permissions` | 同步标准角色与权限 |
| `python manage.py seed_demo` | 创建本地演示数据 |
| `python manage.py test` | 运行自动化测试 |
| `python manage.py collectstatic` | 收集生产静态资源 |

## 十七、测试

运行全部测试：

```bash
python manage.py test
```

运行指定应用：

```bash
python manage.py test accounts
python manage.py test assessments
python manage.py test system_management
```

提交代码前建议依次执行：

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

测试覆盖重点：

- 分数整数校验和上限校验；
- 总分服务器计算；
- 申请状态锁定；
- 版本快照和审核记录；
- 单条审核与批量审核；
- 逻辑作废；
- 数据范围与越权访问；
- 材料替换、移除和下载；
- Excel 导入导出；
- 后台管理权限；
- 操作日志和登录日志。

测试会使用独立测试数据库，不会修改正式业务库。

## 十八、生产部署建议

推荐结构：

```text
用户浏览器
  ↓ HTTPS
Nginx
  ↓
Gunicorn / 其他 WSGI 服务
  ↓
Django
  ├─ MySQL
  ├─ staticfiles
  └─ 受控 media
```

### 18.1 上线前检查

1. 设置 `DJANGO_DEBUG=0`；
2. 使用随机长字符串设置 `DJANGO_SECRET_KEY`；
3. 配置正式域名到 `DJANGO_ALLOWED_HOSTS`；
4. 创建最小权限 MySQL 专用账号；
5. 执行 `python manage.py check --deploy`；
6. 执行 `python manage.py migrate`；
7. 执行 `python manage.py collectstatic`；
8. 配置 HTTPS；
9. 限制材料目录访问；
10. 配置日志轮转、数据库备份和监控告警。

### 18.2 静态文件

```bash
python manage.py collectstatic --noinput
```

Nginx 可以直接提供 `staticfiles/`，但用户材料下载应由受控接口或签名地址处理。

### 18.3 Web 服务

Django 自带的 `runserver` 只适合开发。生产环境应安装并配置 Gunicorn 或其他可靠的 WSGI 服务。

## 十九、备份与恢复

业务数据和支撑材料需要在同一时间点备份。

### 19.1 MySQL 备份

```bash
mysqldump --single-transaction \
  -u your_user -p django_quantity \
  > django_quantity.sql
```

### 19.2 材料备份

备份整个 `media/` 目录，并确保访问权限和文件时间信息得到保留。

### 19.3 恢复流程

1. 停止 Django 写入；
2. 创建字符集一致的 MySQL 数据库；
3. 导入 SQL 备份；
4. 恢复 `media/`；
5. 检查 `.env`；
6. 执行 `python manage.py check`；
7. 执行 `python manage.py showmigrations`；
8. 启动服务；
9. 抽查登录、申请、审核历史和材料下载。

只有经过定期恢复演练的备份才是可信备份。

## 二十、安全说明

项目已经使用以下 Django 安全能力：

- Django 密码哈希和密码校验器；
- CSRF 中间件；
- 会话认证；
- 权限装饰器和服务端数据范围过滤；
- 表单校验；
- 安全 Cookie 配置；
- `X-Content-Type-Options`；
- `Referrer-Policy`；
- 操作日志和登录日志；
- 环境变量保存敏感配置。

生产环境仍建议补充：

- 登录失败限流；
- 多因素认证；
- 文件内容检测和病毒扫描；
- 反向代理和应用日志监控；
- 数据库、材料和密钥定期备份；
- 安全更新和依赖漏洞检查；
- 权限变更审批与定期复核。

不要把 `.env`、MySQL 密码、正式密钥和用户材料提交到 Git。

## 二十一、常见问题

### 21.1 MySQL 连接失败

依次检查：

1. MySQL 服务是否启动；
2. `.env` 中账号、密码、地址和端口是否正确；
3. 数据库 `django_quantity` 是否存在；
4. MySQL 用户是否拥有项目数据库权限；
5. 本机防火墙是否阻止连接。

### 21.2 登录后提示无权限

执行：

```bash
python manage.py sync_role_permissions
```

然后检查用户是否加入正确角色、是否启用，以及 `data_scope` 是否符合要求。

### 21.3 上传文件失败

检查：

- 文件扩展名；
- 文件是否超过 50MB；
- `media/` 是否可写；
- 反向代理请求体大小限制；
- Django 上传大小配置。

### 21.4 样式没有更新

开发环境重新启动服务器并强制刷新浏览器。生产环境重新执行：

```bash
python manage.py collectstatic --noinput
```

### 21.5 测试数据库创建失败

为 MySQL 测试账号授予创建和删除测试数据库的权限，或者使用专门的测试数据库账号。

## 二十二、当前范围与后续计划

当前版本已经覆盖综合素质测评的主要闭环，但仍可继续完善：

- 增加学年、学期和测评批次；
- 支持一个学生在不同批次拥有多份申请；
- 增加班级初审、院系复审和学校终审；
- 增加规则配置和分数公式版本；
- 增加文件内容检测与病毒扫描；
- 增加登录限流和多因素认证；
- 增加大数据量性能测试；
- 增加自动化部署、健康检查和监控告警；
- 增加备份恢复演练记录。

## 二十三、许可证

本项目使用 MIT License，详见 [LICENSE](LICENSE)。
