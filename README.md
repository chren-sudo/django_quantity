# 综合素质测评管理系统

基于 Django 的综合素质测评单体应用，面向学生、班委、班主任、院系管理员和学校管理员，覆盖量化申请、材料上传、分级审核、统计导出、组织权限和系统审计等业务。

本项目已经从原来的 Spring Boot + Vue（RuoYi）架构重构为 Django。当前页面由 Django Templates 服务端渲染，不依赖 Java、Node.js、Vue、Redis 或独立前端服务。

> 当前项目目录：`/Users/chren/Documents/django_quantity`
>
> 本地访问地址：<http://127.0.0.1:8000/>

## 目录

- [一、主要功能](#一主要功能)
- [二、技术架构](#二技术架构)
- [三、项目目录](#三项目目录)
- [四、业务规则](#四业务规则)
- [五、角色、权限与数据范围](#五角色权限与数据范围)
- [六、环境要求](#六环境要求)
- [七、快速启动](#七快速启动)
- [八、演示账号](#八演示账号)
- [九、主要页面地址](#九主要页面地址)
- [十、日常使用流程](#十日常使用流程)
- [十一、环境变量与配置](#十一环境变量与配置)
- [十二、数据库说明](#十二数据库说明)
- [十三、迁移旧版 MySQL 数据](#十三迁移旧版-mysql-数据)
- [十四、用户批量导入与导出](#十四用户批量导入与导出)
- [十五、支撑材料](#十五支撑材料)
- [十六、管理命令](#十六管理命令)
- [十七、检查与测试](#十七检查与测试)
- [十八、生产部署建议](#十八生产部署建议)
- [十九、备份与恢复](#十九备份与恢复)
- [二十、常见问题](#二十常见问题)
- [二十一、已知限制](#二十一已知限制)

## 一、主要功能

| 模块 | 功能 |
|---|---|
| 工作台 | 展示权限范围内的申请总数、待审核数、已通过数、已驳回数、最近申请和通知公告 |
| 我的申请 | 填写五类量化分数和理由，上传或替换支撑材料，查看提交版本和审核历史 |
| 班级量化 | 按权限范围查看学生分项得分、总分和审核状态，展开查看完整申请依据 |
| 量化审核 | 单条审核、批量审核、填写审核意见、保留审核记录、作废异常申请 |
| 统计分析 | 汇总申请数量、审核状态、平均分、最高分、最低分和机构维度统计 |
| Excel 导出 | 按当前筛选条件导出量化数据 |
| 用户管理 | 新增、编辑、启停、重置密码、分配角色、设置数据范围、Excel 导入导出 |
| 组织机构 | 维护学校、学院、专业、班级等上下级机构 |
| 角色权限 | 组合 Django 功能权限，并限制普通管理员只能分配自己拥有的权限 |
| 公告管理 | 发布、编辑、停用和删除通知公告 |
| 操作审计 | 记录用户、机构、公告、审核、导入导出等关键业务操作 |
| 登录审计 | 记录登录成功、登录失败和退出登录 |
| 在线用户 | 查看有效会话，并在权限范围内强制下线其他用户 |
| 应急后台 | 保留 Django 原生 `/admin/` 管理站作为应急入口 |

## 二、技术架构

### 2.1 技术栈

| 类型 | 技术 |
|---|---|
| Web 框架 | Django 5.2 LTS 系列 |
| 开发语言 | Python 3，当前已在 Python 3.13 验证 |
| 页面渲染 | Django Templates + 原生 HTML/CSS/JavaScript |
| 主数据库 | MySQL 8.0+（当前已在 MySQL 9.5 验证） |
| Excel | openpyxl |
| 旧密码兼容 | bcrypt |
| MySQL 驱动 | PyMySQL |
| 环境变量 | python-dotenv |
| 用户认证 | Django Session + Permission + Group |

### 2.2 请求流程

```text
浏览器
  ↓ HTTP 请求
Django URL 路由
  ↓
登录认证、功能权限、数据范围校验
  ↓
业务 View / Form / Service
  ↓
Django ORM → MySQL
  ↓
Django Template 渲染 HTML
```

这是一个 Django 单体应用：页面、业务逻辑、权限和数据访问都在同一个项目中完成，适合当前规模，也便于部署和维护。

## 三、项目目录

```text
django_quantity/
├── accounts/                  # 用户模型、登录、个人中心、角色规则和数据范围
│   └── management/commands/   # 演示数据、角色权限同步命令
├── assessments/               # 量化申请、审核、历史、统计、导出和旧数据迁移
│   └── management/commands/   # import_legacy_mysql
├── config/                    # Django 配置、总路由、WSGI/ASGI 入口
├── media/                     # 用户上传的支撑材料，不应提交到 Git
├── notices/                   # 通知公告
├── organizations/             # 学校、学院、专业、班级等组织机构
├── static/                    # CSS、JavaScript、站点图标
├── system_management/         # 内嵌后台、操作日志、登录日志和在线用户
├── templates/                 # Django HTML 模板
├── .env.example               # 本地环境变量模板，可复制为 .env
├── .gitignore                 # Git 忽略规则
├── .venv/                     # 本机 Python 虚拟环境，不应提交到 Git
├── LICENSE                    # 项目许可证
├── manage.py                  # Django 命令入口
├── README.md                  # 项目说明
└── requirements.txt           # Python 依赖
```

## 四、业务规则

### 4.1 分数组成

| 项目 | 最高分 |
|---|---:|
| 思想道德素质 | 10 |
| 科学文化 | 70 |
| 身心素质健康 | 10 |
| 实践能力与创新素质 | 10 |
| 其他加分项 | 15 |
| 总分 | 115 |

分数规则：

1. 所有分项只能填写整数，不能输入小数。
2. 所有分项都不能小于 0，也不能超过对应上限。
3. 总分由服务器自动计算，前端显示值不能作为最终结果写入数据库。
4. 每个分项必须填写对应理由。
5. 每个用户当前只能拥有一份有效量化申请。

### 4.2 申请状态

| 状态 | 含义 | 学生能否修改 |
|---|---|---|
| 待审核 | 已提交，等待审核人员处理 | 可以继续修改并重新提交 |
| 已通过 | 审核完成且认可申请内容 | 不可以，申请内容被锁定 |
| 已驳回 | 审核未通过 | 可以修改后重新提交 |

学生重新提交时，系统会：

- 将状态恢复为“待审核”；
- 清空当前审核人和当前审核时间；
- 保存新的申请版本快照；
- 保留之前的提交历史和审核历史。

### 4.3 审核与作废

- 审核结果只能是“通过”或“驳回”。
- 无论通过还是驳回，都必须填写审核意见。
- 批量审核会给选中的申请写入统一审核结果和意见。
- 每次审核都会生成独立审核记录，不会覆盖历史记录。
- 作废不是物理删除，申请、作废人、作废时间和作废原因仍保留在数据库中。
- 作废后的申请不会出现在正常班级量化、审核和统计列表中。

## 五、角色、权限与数据范围

本系统同时使用两层控制：

1. **功能权限**：决定用户能进入哪些页面、执行哪些操作。
2. **数据范围**：决定用户在这些页面中可以看到哪些机构和用户的数据。

### 5.1 常用角色

| 角色 | 典型能力 | 默认数据范围 |
|---|---|---|
| 超级管理员 | 拥有全部 Django 权限和全部数据 | 全校 |
| 学校管理员 | 用户、机构、角色、公告、审核、统计、日志和在线用户管理 | 全校 |
| 院系管理员 | 管理本机构及下级机构的用户、组织和量化业务 | 本机构及下级 |
| 班主任 | 查看和审核本班申请、导出本班数据 | 本班 |
| 班委 | 查看或协助审核当前班级的申请，具体以分配权限为准 | 本班 |
| 学生 | 填写自己的申请，查看权限取决于实际角色设置 | 本人/本班 |

角色只是权限集合。管理员也可以在“角色权限”页面创建新的角色并自由组合权限。

### 5.2 数据范围

| 内部值 | 页面显示 | 实际范围 |
|---|---|---|
| `self` | 本人/本班 | 用户管理通常只管理本人；拥有班级查看权限时查看当前所属机构 |
| `class` | 本班 | 当前所属班级或当前所属机构 |
| `department` | 本机构及下级 | 当前机构以及所有下级机构 |
| `all` | 全校 | 全部机构和全部业务数据 |

普通管理员不能：

- 管理自己数据范围之外的用户或机构；
- 给下级用户设置高于自己的数据范围；
- 给下级用户分配自己没有的功能权限；
- 修改权限高于自己的超级管理员；
- 停用当前正在登录的自己。

## 六、环境要求

推荐环境：

- macOS、Linux 或 Windows；
- Python 3.11～3.13，当前项目在 Python 3.13 验证；
- pip；
- MySQL 8.0 或更高版本，且本地 MySQL 服务已启动；
- 需要迁移旧系统数据时，旧 MySQL 服务也必须可访问。

当前 Python 依赖：

```text
Django >= 5.2.16, < 5.3
PyMySQL >= 1.1, < 2
python-dotenv >= 1.0, < 2
openpyxl >= 3.1, < 4
bcrypt >= 4, < 5
```

## 七、快速启动

### 7.1 进入项目目录

```bash
cd /Users/chren/Documents/django_quantity
```

### 7.2 创建虚拟环境

如果项目中已经存在可用的 `.venv`，可以跳过本步骤。首次安装或项目被移动到新目录后，建议重新创建虚拟环境：

```bash
python3 -m venv .venv
```

> Python 虚拟环境中的启动脚本可能记录绝对路径。如果移动过项目后出现 `bad interpreter`，删除旧 `.venv` 并在新目录重新创建即可。

### 7.3 安装依赖

macOS / Linux：

```bash
.venv/bin/python -m pip install -r requirements.txt
```

Windows PowerShell：

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 7.4 配置 MySQL

先复制环境变量模板：

```bash
cp .env.example .env
```

编辑 `.env`，填写本机 MySQL 的数据库名、账号和密码。`.env` 已被 Git 忽略，不要把真实密码提交到代码仓库。

首次安装时创建数据库：

```bash
mysql --host=127.0.0.1 --port=3306 --user=root --password \
  --execute="CREATE DATABASE IF NOT EXISTS django_quantity CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
```

命令会交互询问 MySQL 密码，不会把密码写入终端历史。macOS 官方安装包如果没有把 MySQL 加入 `PATH`，可将上面的 `mysql` 换成 `/usr/local/mysql/bin/mysql`。

### 7.5 初始化数据库

```bash
.venv/bin/python manage.py migrate
```

`migrate` 会根据 Django 迁移文件创建或升级数据库表。重复执行是安全的，只会应用尚未执行的迁移。

### 7.6 同步已存在角色的权限

```bash
.venv/bin/python manage.py sync_role_permissions
```

该命令会同步系统中已经存在的标准角色，不会自动创建所有角色。

### 7.7 可选：创建本地演示数据

```bash
.venv/bin/python manage.py seed_demo
```

该命令会创建演示机构、角色、账号、申请和公告。命令可重复执行，但会确保演示账号使用 README 中列出的演示密码。

> 严禁在正式生产环境执行 `seed_demo`，否则会产生使用公开密码的演示账号。

### 7.8 启动开发服务器

```bash
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

浏览器打开：<http://127.0.0.1:8000/>

停止服务：在运行服务的终端按 `Control + C`。

## 八、演示账号

执行 `seed_demo` 后可以使用以下账号：

| 角色 | 账号 | 密码 |
|---|---|---|
| 系统管理员 | `demo_admin` | `Admin123!` |
| 班主任/审核员 | `demo_reviewer` | `Review123!` |
| 学生 | `demo_student` | `Student123!` |

这些账号只用于本机功能验收。部署前应删除或停用演示账号，并修改所有管理员密码。

## 九、主要页面地址

### 9.1 用户页面

| 页面 | 地址 |
|---|---|
| 登录 | `/accounts/login/` |
| 工作台 | `/` |
| 我的申请 | `/assessments/mine/` |
| 班级量化 | `/assessments/class/` |
| 量化审核 | `/assessments/review/` |
| 统计分析 | `/assessments/reports/` |
| 通知公告 | `/notices/` |
| 个人中心 | `/accounts/profile/` |
| 修改密码 | `/accounts/password/` |

### 9.2 内嵌后台管理

| 页面 | 地址 |
|---|---|
| 管理概览 | `/management/` |
| 用户管理 | `/management/users/` |
| 用户批量导入 | `/management/users/import/` |
| 用户数据导出 | `/management/users/export/` |
| 组织机构 | `/management/departments/` |
| 角色权限 | `/management/roles/` |
| 公告管理 | `/management/notices/` |
| 操作日志 | `/management/logs/operations/` |
| 登录日志 | `/management/logs/logins/` |
| 在线用户 | `/management/online/` |
| Django 应急后台 | `/admin/` |

页面是否显示以及用户能否访问，由 Django 权限和数据范围共同决定。直接输入无权限页面地址会返回 `403` 或 `404`。

## 十、日常使用流程

### 10.1 学生提交申请

1. 使用学生账号登录。
2. 左侧进入“我的申请”。
3. 分别填写五个分项的整数分数和理由。
4. 根据需要上传支撑材料。
5. 提交后等待审核。
6. 如果被驳回，根据审核意见修改并重新提交。
7. 已通过的申请会锁定，如需更正，应联系审核人员或管理员处理。

### 10.2 审核人员处理申请

1. 登录后进入“量化审核”。
2. 使用姓名、学号、机构或状态筛选申请。
3. 展开详情，核对分数、理由和支撑材料。
4. 点击“审核”，选择通过或驳回并填写意见。
5. 多条申请处理意见一致时，可以勾选后批量审核。
6. 对重复或异常申请，可以使用“作废”，并填写作废原因。

### 10.3 管理员维护系统

推荐使用左侧“后台管理”下的内嵌管理页面：

1. 先建立组织机构层级。
2. 再创建角色并配置功能权限。
3. 创建或批量导入用户，分配机构、角色和数据范围。
4. 发布通知公告。
5. 定期查看操作日志、登录日志和在线会话。

`/admin/` 只建议在紧急数据修复或开发调试时使用。

## 十一、环境变量与配置

项目会自动加载项目根目录中的 `.env`，操作系统中已设置的同名环境变量优先级更高。首次运行可复制 `.env.example`，再填写本机配置；`.env` 含敏感信息，已被 Git 忽略，禁止提交。

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DJANGO_SECRET_KEY` | 本地开发密钥 | 正式环境必须设置为随机长字符串 |
| `DJANGO_DEBUG` | `1` | `1` 开启调试；正式环境设为 `0` |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | 逗号分隔的允许域名或 IP |
| `DB_NAME` | `django_quantity` | Django 主数据库名称 |
| `DB_USER` | `root` | Django 主数据库用户；生产环境建议改用专用低权限账号 |
| `DB_PASSWORD` | 空 | Django 主数据库密码 |
| `DB_HOST` | `127.0.0.1` | Django 主数据库地址 |
| `DB_PORT` | `3306` | Django 主数据库端口 |
| `LEGACY_MYSQL_HOST` | `127.0.0.1` | 旧版 MySQL 地址 |
| `LEGACY_MYSQL_PORT` | `3306` | 旧版 MySQL 端口 |
| `LEGACY_MYSQL_DATABASE` | `ry` | 旧版数据库名称 |
| `LEGACY_MYSQL_USER` | `root` | 旧版数据库用户 |
| `LEGACY_MYSQL_PASSWORD` | 未设置 | 旧版数据库密码；未设置时命令会安全地交互询问 |

本地 `.env` 示例：

```dotenv
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DB_NAME=django_quantity
DB_USER=root
DB_PASSWORD=请替换为本机MySQL密码
DB_HOST=127.0.0.1
DB_PORT=3306
```

## 十二、数据库说明

### 12.1 MySQL 主数据库

当前项目只使用 MySQL 作为 Django 主数据库，不再包含 SQLite 配置或本地数据库文件。连接参数来自 `.env` 中的 `DB_*` 配置，Django 通过 PyMySQL 连接 MySQL，无需编译或额外安装 `mysqlclient`。

推荐的数据库字符集和排序规则：

```sql
CREATE DATABASE django_quantity
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
```

`utf8mb4` 可以完整保存中文、特殊符号和 Emoji。MySQL 5.7 没有 `utf8mb4_0900_ai_ci`，若必须使用旧版本，可改成 `utf8mb4_unicode_ci`，但本项目建议使用 MySQL 8.0 或更高版本。

### 12.2 初始化与检查

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check
.venv/bin/python manage.py showmigrations
```

如果数据库连接失败，先确认 MySQL 服务已启动，再检查 `.env` 中的 `DB_NAME`、`DB_USER`、`DB_PASSWORD`、`DB_HOST` 和 `DB_PORT`。生产环境不要使用 `root`，应创建仅拥有该业务数据库所需权限的独立账号。

## 十三、迁移旧版 MySQL 数据

项目保留了旧版 RuoYi MySQL 数据迁移命令。它只读取旧数据库，不会修改旧库。

### 13.1 迁移内容

| 旧表 | Django 数据 |
|---|---|
| `sys_dept` | 组织机构 |
| `sys_role`、`sys_user_role` | 角色和用户角色关系 |
| `sys_user` | 用户、机构、状态和旧密码 |
| `sys_role_item` | 量化申请、分数、审核状态和旧材料地址 |
| `sys_notice` | 通知公告 |

### 13.2 执行迁移

```bash
.venv/bin/python manage.py import_legacy_mysql \
  --host 127.0.0.1 \
  --port 3306 \
  --database ry \
  --user root
```

命令会询问旧 MySQL 密码，输入内容不会显示在终端，也不会写入代码。

也可以使用环境变量：

```bash
export LEGACY_MYSQL_HOST=127.0.0.1
export LEGACY_MYSQL_PORT=3306
export LEGACY_MYSQL_DATABASE=ry
export LEGACY_MYSQL_USER=root
export LEGACY_MYSQL_PASSWORD='旧数据库密码'
.venv/bin/python manage.py import_legacy_mysql
```

### 13.3 迁移后的注意事项

- 迁移使用原系统编号或用户名进行更新，适合修正后重新执行。
- 整个迁移过程使用数据库事务；发生未处理错误时，Django 侧本次写入会回滚。
- 旧 bcrypt 密码可以继续验证；用户首次成功登录后会自动升级为 Django 默认密码格式。
- 旧系统材料字段通常只是 URL，不包含文件本体。
- 要恢复材料下载，仍需把旧上传目录中的真实文件复制到 `media/`，并核对数据库路径。
- 迁移完成后应执行角色同步、系统检查和完整测试。

```bash
.venv/bin/python manage.py sync_role_permissions
.venv/bin/python manage.py check
.venv/bin/python manage.py test
```

## 十四、用户批量导入与导出

### 14.1 导入步骤

1. 进入“后台管理 → 用户管理”。
2. 点击“批量导入”。
3. 下载系统提供的 Excel 模板。
4. 严格按模板填写数据。
5. 上传 `.xlsx` 文件。
6. 如需修改已存在账号，勾选“更新已存在账号”。
7. 查看每一行的成功或失败结果。

### 14.2 Excel 表头

模板表头必须保持以下顺序：

```text
账号、姓名、邮箱、手机、所属机构、角色、数据范围、状态、初始密码
```

导入规则：

- 文件必须是 `.xlsx`，最大 5MB。
- 所属机构建议填写完整路径，例如：`学校 / 学院 / 班级`。
- 同名机构必须使用完整路径，否则系统无法确定目标机构。
- 多个角色可以使用中文逗号或英文逗号分隔。
- 新增账号必须填写初始密码。
- 更新已存在账号时，密码留空表示不修改密码。
- 普通管理员不能导入到自己管理范围之外的机构。
- 普通管理员不能分配自己没有的角色权限或更高的数据范围。
- 每行独立校验，一行失败不会回滚其他正确行。

### 14.3 导出

用户导出和量化数据导出都会生成 Excel 文件，并记录操作日志。导出内容受到当前用户的数据范围和页面筛选条件限制。

## 十五、支撑材料

### 15.1 支持格式

```text
ZIP、PDF、DOC、DOCX、JPG、JPEG、PNG
```

单个文件最大 50MB。

### 15.2 保存位置

新上传文件按用户账号保存：

```text
media/assessment_materials/<用户账号>/<原文件名>
```

### 15.3 权限与生命周期

- 学生可以在申请未通过时上传、替换或移除材料。
- 申请通过后材料随申请一起锁定。
- 审核人员只能下载自己数据范围内申请的材料。
- `media/` 不应提交到 Git，但必须纳入业务备份。
- 删除数据库记录不一定会自动删除磁盘文件，清理孤立文件前必须先核对数据库引用。

## 十六、管理命令

| 命令 | 用途 | 使用场景 |
|---|---|---|
| `manage.py migrate` | 创建或升级数据库表 | 首次安装、代码包含新迁移时 |
| `manage.py makemigrations --check --dry-run` | 检查是否遗漏迁移文件 | 提交代码前 |
| `manage.py sync_role_permissions` | 同步标准角色权限和用户数据范围 | 迁移旧数据或修改角色规则后 |
| `manage.py seed_demo` | 创建本地演示机构、账号和业务数据 | 仅本地验收 |
| `manage.py import_legacy_mysql` | 从旧 RuoYi MySQL 导入数据 | 历史系统迁移 |
| `manage.py createsuperuser` | 创建新的 Django 超级管理员 | 首次正式部署 |
| `manage.py check` | 检查配置、模型和路由 | 启动或发布前 |
| `manage.py test` | 运行自动化测试 | 修改代码后、发布前 |
| `manage.py collectstatic` | 汇总静态资源 | 正式部署 |

创建正式超级管理员：

```bash
.venv/bin/python manage.py createsuperuser
```

## 十七、检查与测试

### 17.1 基础检查

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
```

### 17.2 完整测试

```bash
.venv/bin/python manage.py test
```

当前自动化测试覆盖：

- 服务器自动计算总分；
- 分项上限和整数分数校验；
- 申请通过后锁定；
- 材料上传、展示和移除；
- 数据范围隔离；
- 单条审核和批量审核；
- 审核意见必填；
- 申请版本和审核历史；
- 作废留痕；
- 统计范围；
- Excel 导出；
- 用户新增、导入、导出和启停；
- 登录与操作日志；
- 后台管理权限。

修改模型、权限、审核流程或数据范围后，必须重新执行完整测试。

## 十八、生产部署建议

Django 自带的 `runserver` 只适用于本地开发，不适合直接暴露到公网。

正式上线前至少完成以下事项：

### 18.1 安全配置

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY='请使用随机且足够长的密钥'
export DJANGO_ALLOWED_HOSTS='example.com,www.example.com'
```

- 删除或停用所有演示账号。
- 修改全部管理员初始密码。
- 不要把数据库密码、旧库密码和 Django 密钥写入 Git。
- 使用 HTTPS。
- 限制数据库和上传目录的系统权限。

### 18.2 静态资源

```bash
.venv/bin/python manage.py collectstatic --noinput
```

收集结果位于 `staticfiles/`，生产环境应由 Nginx、Apache 或静态文件服务负责提供。

### 18.3 上传文件

`media/` 必须由 Web 服务器提供受控访问或通过 Django 权限下载，不能把包含隐私材料的目录无保护地公开。

### 18.4 生产 Web 服务器

仓库没有固定生产服务器依赖。常见方案是 Gunicorn 或 uWSGI 配合 Nginx。例如使用 Gunicorn 前先安装：

```bash
.venv/bin/python -m pip install gunicorn
```

示例启动命令：

```bash
.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000
```

实际生产部署还应配置进程守护、日志轮转、HTTPS、静态文件、媒体文件和定期备份。

### 18.5 发布前检查清单

- [ ] `DJANGO_DEBUG=0`
- [ ] 已设置新的 `DJANGO_SECRET_KEY`
- [ ] 已正确设置 `DJANGO_ALLOWED_HOSTS`
- [ ] 已删除或停用演示账号
- [ ] 已执行数据库迁移
- [ ] 已同步角色权限
- [ ] 已执行 `collectstatic`
- [ ] 已运行完整测试
- [ ] 已备份数据库和 `media/`
- [ ] 已配置 HTTPS 和生产 Web 服务器

## 十九、备份与恢复

### 19.1 MySQL 备份

使用 `mysqldump` 生成一致性备份。`--password` 会在执行时交互询问密码：

```bash
mkdir -p backups
mysqldump --host=127.0.0.1 --port=3306 --user=root --password \
  --single-transaction --routines --triggers django_quantity \
  > "backups/django_quantity-$(date +%Y%m%d-%H%M%S).sql"
```

恢复前应停止 Django 服务并先备份故障现场，再执行：

```bash
mysql --host=127.0.0.1 --port=3306 --user=root --password \
  django_quantity < backups/要恢复的备份文件.sql
```

生产环境建议使用具有备份权限的专用 MySQL 账号，并把备份加密后保存到另一台设备或受控存储中。

### 19.2 支撑材料备份

```bash
tar -czf "backups/media-$(date +%Y%m%d-%H%M%S).tar.gz" media/
```

### 19.3 恢复原则

1. 停止应用服务。
2. 备份当前故障现场，避免覆盖后无法排查。
3. 恢复 MySQL 备份。
4. 恢复与数据库同一时间点的 `media/`。
5. 执行 `manage.py check` 和必要的迁移。
6. 启动后抽查用户、申请、审核历史和材料下载。

数据库与 `media/` 必须尽量保持同一时间点，否则可能出现数据库有路径但文件不存在，或磁盘有文件但数据库没有引用的情况。

## 二十、常见问题

### 20.1 出现 `bad interpreter` 或虚拟环境路径仍指向旧目录

原因：项目目录移动后，旧 `.venv` 启动脚本仍记录原来的绝对路径。

处理：

```bash
cd /Users/chren/Documents/django_quantity
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

如果 `.venv` 已存在且损坏，应先把旧虚拟环境移出项目或删除后再创建。

### 20.2 出现 `Table ... doesn't exist`

原因：数据库尚未执行迁移，或者启动时使用了错误数据库。

处理：

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py showmigrations
```

同时检查 `.env` 是否存在，以及 `DB_*` 环境变量是否指向正确的 MySQL 数据库。

### 20.3 登录后页面返回 403

原因：账号已登录，但缺少目标页面所需的功能权限。

排查顺序：

1. 确认用户是否启用。
2. 确认用户分配了正确角色。
3. 确认角色拥有目标功能权限。
4. 执行 `sync_role_permissions`。
5. 重新登录，让权限缓存刷新。

### 20.4 看不到其他班级或院系的数据

这通常不是故障，而是数据范围生效。检查用户所属机构和 `data_scope`：

- 班主任通常设置为“本班”；
- 院系管理员设置为“本机构及下级”；
- 学校管理员设置为“全校”。

### 20.5 材料记录存在但无法下载

可能原因：

- 旧系统只迁移了材料 URL，没有迁移真实文件；
- `media/` 中对应文件被移动或删除；
- 文件路径与数据库记录不一致；
- 当前账号没有查看该申请的权限。

应先核对数据库中的材料路径，再检查 `media/` 下是否存在真实文件。

### 20.6 无法连接旧 MySQL

按照以下顺序排查：

1. MySQL 服务是否启动。
2. 主机和端口是否正确。
3. 数据库名称是否为实际旧库名称。
4. 用户名和密码是否正确。
5. MySQL 是否允许当前机器连接。
6. 防火墙是否开放对应端口。

### 20.7 端口 8000 已被占用

macOS / Linux 查看占用进程：

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

也可以临时换端口：

```bash
.venv/bin/python manage.py runserver 127.0.0.1:8001
```

## 二十一、已知限制

当前版本暂未实现：

- 学年；
- 学期；
- 测评批次。

这是当前确认暂缓的业务范围。现有模型是一名用户对应一份量化申请；未来增加学年、学期或批次时，需要把唯一关系调整为“用户 + 测评批次”唯一，并为历史数据设计迁移方案。

其他注意事项：

- 当前是服务端模板应用，不提供独立 SPA 前端。
- 当前没有对外公开的 REST API。
- `runserver` 仅用于开发。
- 旧系统材料 URL 不等于真实文件。
- 作废记录保留在数据库中，但当前普通列表默认不展示作废数据。
- 当前项目以 MySQL 为唯一主数据库，本地开发和生产部署都必须先准备可访问的 MySQL 服务。

## 许可证

许可证信息见 [LICENSE](LICENSE)。

## 维护建议

每次修改后建议按以下顺序验收：

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

涉及数据库、权限、申请状态或支撑材料的修改，应在测试环境完成完整业务流程验收后再发布到正式环境。
