# 综合素质测评管理系统

基于 Django 的综合素质测评单体应用，面向学生、班委、班主任、院系管理员和学校管理员，提供量化申请、支撑材料、审核、统计导出、组织权限和系统审计等功能。

当前版本已经从原 Spring Boot + Vue（RuoYi）架构重构为 Django。页面使用 Django Templates 服务端渲染，数据库统一使用 MySQL，不需要 Java、Node.js、Vue、Redis 或独立前端服务。

- GitHub：https://github.com/chren-sudo/django_quantity
- 本地默认地址：http://127.0.0.1:8000/
- Django 应急后台：http://127.0.0.1:8000/admin/

> 重要说明：当前审核是“按角色权限和机构数据范围审核”，不是班级初审、院系复审、学校终审组成的多阶段审批流。

## 目录

- [一、主要功能](#一主要功能)
- [二、核心业务规则](#二核心业务规则)
- [三、角色、权限与数据范围](#三角色权限与数据范围)
- [四、技术架构](#四技术架构)
- [五、项目目录](#五项目目录)
- [六、环境要求](#六环境要求)
- [七、快速启动](#七快速启动)
- [八、演示账号与页面地址](#八演示账号与页面地址)
- [九、环境变量](#九环境变量)
- [十、日常使用流程](#十日常使用流程)
- [十一、迁移旧版 RuoYi 数据](#十一迁移旧版-ruoyi-数据)
- [十二、Excel 与支撑材料](#十二excel-与支撑材料)
- [十三、管理命令与测试](#十三管理命令与测试)
- [十四、生产部署](#十四生产部署)
- [十五、备份与恢复](#十五备份与恢复)
- [十六、常见问题](#十六常见问题)
- [十七、已知限制](#十七已知限制)
- [十八、许可证与维护建议](#十八许可证与维护建议)

## 一、主要功能

| 模块 | 当前功能 |
|---|---|
| 工作台 | 展示权限范围内的申请数量、审核状态、最近申请和通知公告 |
| 我的申请 | 填写五类分数及理由，上传或替换材料，查看提交版本和审核历史 |
| 班级量化 | 按数据范围查看学生分项得分、总分、状态和完整申请依据 |
| 量化审核 | 单条审核、批量审核、审核意见、审核留痕和异常申请作废 |
| 统计分析 | 统计申请数量、审核状态、平均分、最高分、最低分及机构汇总 |
| 量化导出 | 根据当前筛选条件导出 Excel |
| 用户管理 | 新增、编辑、启停、重置密码、角色分配、数据范围和 Excel 导入导出 |
| 组织机构 | 维护学校、学院、专业、班级等上下级机构 |
| 角色权限 | 在当前管理员可分配的权限范围内组合角色权限 |
| 公告管理 | 发布、编辑、停用和删除通知公告 |
| 操作审计 | 记录用户、机构、公告、审核、导入导出等关键操作 |
| 登录审计 | 记录登录成功、登录失败和退出登录 |
| 在线用户 | 查看有效会话，并在权限范围内强制下线 |
| 应急后台 | 保留 Django 原生管理站，供开发调试或紧急数据处理使用 |

## 二、核心业务规则

### 2.1 分数组成

| 分项 | 最高分 |
|---|---:|
| 思想道德素质 | 10 |
| 科学文化 | 70 |
| 身心素质健康 | 10 |
| 实践能力与创新素质 | 10 |
| 其他加分项 | 15 |
| 总分 | 115 |

业务输入规则：

1. 学生申请页面只接受整数分数，不接受小数。
2. 每项分数不能小于 0，也不能超过对应上限。
3. 总分由服务器根据五个分项自动计算，前端总分不能直接写入数据库。
4. 每个分项都必须填写理由。
5. 当前每个用户只能拥有一份量化申请。

模型为了兼容旧系统数据仍使用两位小数的 Decimal 字段。学生页面已经执行整数校验，但通过 Django 后台、旧库迁移或自定义脚本写入数据时，也必须遵守整数规则。

### 2.2 申请状态

| 状态 | 含义 | 学生能否修改 |
|---|---|---|
| 待审核 | 已提交，等待有权限的审核人员处理 | 可以修改并重新提交 |
| 已通过 | 审核完成且认可申请内容 | 不可以，内容和材料被锁定 |
| 已驳回 | 审核未通过 | 可以修改后重新提交 |

重新提交时，系统会：

- 将当前状态恢复为待审核；
- 清空当前审核人、审核时间和审核意见；
- 保存新的申请版本快照；
- 保留以前的提交版本和审核记录。

### 2.3 审核与作废

- 审核结果只能选择通过或驳回。
- 通过和驳回都必须填写审核意见。
- 批量审核为选中的申请写入相同结果和意见。
- 每次审核都会生成独立的审核记录。
- 作废是逻辑作废，不会物理删除申请。
- 作废人、时间和原因会永久保留。
- 作废申请不会出现在普通班级量化、审核和统计列表中。

当前系统没有多阶段审批状态。一名拥有审核权限且数据范围覆盖申请人的用户，可以直接完成通过或驳回。

## 三、角色、权限与数据范围

系统同时使用两层控制：

1. **功能权限**：决定用户能打开哪些页面、执行哪些操作。
2. **数据范围**：决定用户在这些页面中能看到哪些机构和用户的数据。

### 3.1 常用角色

| 角色 | 典型能力 | 典型数据范围 |
|---|---|---|
| 超级管理员 | 拥有全部 Django 权限和全部数据 | 全校 |
| 学校管理员 | 用户、机构、角色、公告、审核、统计、日志和在线用户管理 | 全校 |
| 院系管理员 | 管理当前机构及下级机构的用户、组织和量化业务 | 本机构及下级 |
| 班主任 | 查看和审核当前班级申请，导出当前班级数据 | 本班 |
| 班委 | 查看当前班级申请；是否可以审核取决于实际权限 | 本人/本班或本班 |
| 学生 | 填写自己的申请；能否查看班级数据取决于实际角色权限 | 本人/本班 |

这些名称是常见配置，不是写死的审批流程。管理员可以在“角色权限”页面创建角色，但普通管理员只能分配自己已经拥有的权限。

### 3.2 数据范围

| 内部值 | 页面显示 | 用户管理范围 | 量化数据范围 |
|---|---|---|---|
| <code>self</code> | 本人/本班 | 通常只管理本人 | 拥有班级查看权限时查看当前所属机构 |
| <code>class</code> | 本班 | 当前所属机构 | 当前所属机构 |
| <code>department</code> | 本机构及下级 | 当前机构及所有下级机构 | 当前机构及所有下级机构 |
| <code>all</code> | 全校 | 全部用户和机构 | 全部申请 |

普通管理员不能：

- 管理自己数据范围之外的用户或机构；
- 给其他用户设置高于自己的数据范围；
- 分配自己没有的功能权限；
- 修改权限高于自己的超级管理员；
- 停用当前正在登录的自己。

## 四、技术架构

### 4.1 技术栈

| 类型 | 技术 |
|---|---|
| Web 框架 | Django 5.2 LTS 系列 |
| 开发语言 | Python 3，当前在 Python 3.13 验证 |
| 页面渲染 | Django Templates + HTML/CSS/JavaScript |
| 主数据库 | MySQL 8.0 或更高版本，当前在 MySQL 9.5 验证 |
| MySQL 驱动 | PyMySQL |
| 环境变量 | python-dotenv |
| Excel | openpyxl |
| 旧密码兼容 | bcrypt |
| 用户认证 | Django Session + Permission + Group |

### 4.2 请求流程

~~~text
浏览器
  ↓ HTTP 请求
Django URL 路由
  ↓
登录认证、功能权限、数据范围校验
  ↓
业务 View / Form / Service
  ↓
Django ORM
  ↓
MySQL
  ↓
Django Template 渲染 HTML
~~~

这是一个 Django 单体应用。页面、业务逻辑、权限和数据访问都在同一个项目中，当前不包含独立 SPA 前端或对外 REST API。

### 4.3 数据库说明

项目只使用 MySQL 作为 Django 主数据库：

- 不包含 SQLite 配置；
- 不生成 <code>db.sqlite3</code>；
- 连接参数来自项目根目录的 <code>.env</code>；
- 使用 PyMySQL 提供 Django 所需的 MySQLdb 兼容接口；
- 推荐字符集为 <code>utf8mb4</code>；
- 推荐排序规则为 <code>utf8mb4_0900_ai_ci</code>。

## 五、项目目录

~~~text
django_quantity/
├── accounts/                   用户模型、登录、个人中心、角色规则和数据范围
│   └── management/commands/    演示数据和角色同步命令
├── assessments/                量化申请、审核、历史、统计、导出和旧数据迁移
│   └── management/commands/    import_legacy_mysql
├── config/                     Django 设置、总路由、WSGI 和 ASGI 入口
├── notices/                    通知公告
├── organizations/              学校、学院、专业、班级等组织机构
├── static/                     CSS、JavaScript 和站点图标
├── system_management/          内嵌后台、操作日志、登录日志和在线用户
├── templates/                  Django HTML 模板
├── media/                      运行后产生的支撑材料，不提交 Git
├── staticfiles/                collectstatic 生成，不提交 Git
├── .env.example                环境变量模板
├── .gitignore                  Git 忽略规则
├── LICENSE                     项目许可证
├── manage.py                   Django 命令入口
├── README.md                   项目说明
└── requirements.txt            Python 依赖
~~~

<code>.venv/</code>、<code>.env</code>、<code>media/</code> 和 <code>staticfiles/</code> 都是本地或部署环境文件，不应上传到 GitHub。

## 六、环境要求

推荐环境：

- Git；
- Python 3.11～3.13；
- pip；
- MySQL 8.0 或更高版本；
- macOS、Linux 或 Windows；
- 旧数据迁移时，需要能够访问旧 RuoYi MySQL 数据库。

Python 依赖：

~~~text
Django >= 5.2.16, < 5.3
PyMySQL >= 1.1, < 2
python-dotenv >= 1.0, < 2
openpyxl >= 3.1, < 4
bcrypt >= 4, < 5
~~~

## 七、快速启动

### 7.1 下载项目

macOS、Linux 和 Windows PowerShell 均可执行：

~~~bash
git clone https://github.com/chren-sudo/django_quantity.git
cd django_quantity
~~~

### 7.2 创建虚拟环境

macOS / Linux：

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
~~~

Windows PowerShell：

~~~powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
~~~

如果项目被移动后出现 <code>bad interpreter</code>，说明旧虚拟环境记录了原目录的绝对路径，应重新创建 <code>.venv</code>。

### 7.3 安装依赖

macOS / Linux：

~~~bash
.venv/bin/python -m pip install -r requirements.txt
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

### 7.4 准备 MySQL

确认 MySQL 服务已经启动：

~~~bash
mysql --version
~~~

macOS 官方安装包如果没有把 MySQL 加入 PATH，可以使用：

~~~bash
/usr/local/mysql/bin/mysql --version
~~~

复制环境变量模板。

macOS / Linux：

~~~bash
cp .env.example .env
~~~

Windows PowerShell：

~~~powershell
Copy-Item .env.example .env
~~~

打开 <code>.env</code>，填写本机 MySQL 连接信息。不要把真实密码上传到 GitHub。

创建数据库。

macOS / Linux：

~~~bash
mysql --host=127.0.0.1 --port=3306 --user=root --password \
  --execute="CREATE DATABASE IF NOT EXISTS django_quantity CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
~~~

Windows PowerShell：

~~~powershell
mysql --host=127.0.0.1 --port=3306 --user=root --password --execute="CREATE DATABASE IF NOT EXISTS django_quantity CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
~~~

命令会交互询问 MySQL 密码，不需要把密码写在命令中。

MySQL 5.7 不支持 <code>utf8mb4_0900_ai_ci</code>。本项目建议使用 MySQL 8.0 或更高版本；如果必须兼容旧版本，可以改用 <code>utf8mb4_unicode_ci</code>。

### 7.5 初始化数据表

macOS / Linux：

~~~bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py check
~~~

<code>migrate</code> 会创建或升级数据表。重复执行是安全的，只会应用尚未执行的迁移。

### 7.6 创建管理员

正式使用建议创建自己的超级管理员。

macOS / Linux：

~~~bash
.venv/bin/python manage.py createsuperuser
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py createsuperuser
~~~

### 7.7 同步标准角色

如果数据库中已经存在标准角色，可以同步其权限和典型数据范围：

macOS / Linux：

~~~bash
.venv/bin/python manage.py sync_role_permissions
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py sync_role_permissions
~~~

该命令不会自动创建所有标准角色，只会同步已经存在且能够识别的角色。

### 7.8 可选：创建演示数据

仅在本地开发或功能验收环境执行：

macOS / Linux：

~~~bash
.venv/bin/python manage.py seed_demo
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py seed_demo
~~~

严禁在正式生产环境执行 <code>seed_demo</code>，因为它会创建使用公开密码的演示账号。

### 7.9 启动开发服务器

macOS / Linux：

~~~bash
.venv/bin/python manage.py runserver 127.0.0.1:8000
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
~~~

浏览器打开：http://127.0.0.1:8000/

开发服务器可以用 <code>Control + C</code> 停止。Django 的 <code>runserver</code> 只能用于开发，不要直接暴露到公网。

## 八、演示账号与页面地址

### 8.1 演示账号

执行 <code>seed_demo</code> 后可以使用：

| 角色 | 账号 | 密码 |
|---|---|---|
| 系统管理员 | <code>demo_admin</code> | <code>Admin123!</code> |
| 班主任/审核员 | <code>demo_reviewer</code> | <code>Review123!</code> |
| 学生 | <code>demo_student</code> | <code>Student123!</code> |

这些账号只用于本地功能验收。正式部署前必须删除或停用，并修改所有管理员密码。

### 8.2 用户页面

| 页面 | 地址 |
|---|---|
| 登录 | <code>/accounts/login/</code> |
| 工作台 | <code>/</code> |
| 我的申请 | <code>/assessments/mine/</code> |
| 班级量化 | <code>/assessments/class/</code> |
| 量化审核 | <code>/assessments/review/</code> |
| 统计分析 | <code>/assessments/reports/</code> |
| 通知公告 | <code>/notices/</code> |
| 个人中心 | <code>/accounts/profile/</code> |
| 修改密码 | <code>/accounts/password/</code> |

### 8.3 内嵌后台

| 页面 | 地址 |
|---|---|
| 管理概览 | <code>/management/</code> |
| 用户管理 | <code>/management/users/</code> |
| 用户批量导入 | <code>/management/users/import/</code> |
| 用户数据导出 | <code>/management/users/export/</code> |
| 组织机构 | <code>/management/departments/</code> |
| 角色权限 | <code>/management/roles/</code> |
| 公告管理 | <code>/management/notices/</code> |
| 操作日志 | <code>/management/logs/operations/</code> |
| 登录日志 | <code>/management/logs/logins/</code> |
| 在线用户 | <code>/management/online/</code> |
| Django 应急后台 | <code>/admin/</code> |

页面是否显示以及能否访问，由功能权限和数据范围共同决定。直接访问无权限地址通常返回 403 或 404。

## 九、环境变量

项目会自动加载根目录中的 <code>.env</code>。操作系统中已经设置的同名环境变量优先级更高。

### 9.1 Django 与主数据库

| 变量 | 默认值 | 说明 |
|---|---|---|
| <code>DJANGO_SECRET_KEY</code> | 本地开发密钥 | 生产环境必须换成随机长字符串 |
| <code>DJANGO_DEBUG</code> | <code>1</code> | 开发为 1，生产为 0 |
| <code>DJANGO_ALLOWED_HOSTS</code> | <code>127.0.0.1,localhost</code> | 逗号分隔的域名或 IP |
| <code>DB_NAME</code> | <code>django_quantity</code> | Django 主数据库 |
| <code>DB_USER</code> | <code>root</code> | 本地账号；生产环境应使用专用账号 |
| <code>DB_PASSWORD</code> | 空 | MySQL 密码 |
| <code>DB_HOST</code> | <code>127.0.0.1</code> | MySQL 地址 |
| <code>DB_PORT</code> | <code>3306</code> | MySQL 端口 |

本地 <code>.env</code> 示例：

~~~dotenv
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=django_quantity
DB_USER=root
DB_PASSWORD=replace-with-your-local-mysql-password
DB_HOST=127.0.0.1
DB_PORT=3306
~~~

<code>.env</code> 已被 Git 忽略，但仍应限制文件系统权限，不要通过截图、聊天记录或日志泄露。

### 9.2 旧数据库迁移

| 变量 | 默认值 | 说明 |
|---|---|---|
| <code>LEGACY_MYSQL_HOST</code> | <code>127.0.0.1</code> | 旧 MySQL 地址 |
| <code>LEGACY_MYSQL_PORT</code> | <code>3306</code> | 旧 MySQL 端口 |
| <code>LEGACY_MYSQL_DATABASE</code> | <code>ry</code> | 旧数据库名称 |
| <code>LEGACY_MYSQL_USER</code> | <code>root</code> | 旧数据库用户 |
| <code>LEGACY_MYSQL_PASSWORD</code> | 未设置 | 未设置时命令交互询问 |

优先使用交互式密码输入，避免把旧数据库密码保存在 shell 历史中。

## 十、日常使用流程

### 10.1 学生提交申请

1. 登录系统。
2. 进入“我的申请”。
3. 填写五个分项的整数分数和理由。
4. 根据需要上传支撑材料。
5. 提交并等待审核。
6. 被驳回后，根据审核意见修改并重新提交。
7. 已通过申请会锁定，如需更正应联系审核人员或管理员。

### 10.2 审核人员处理申请

1. 登录后进入“量化审核”。
2. 使用姓名、学号、机构或状态筛选。
3. 展开详情，核对分数、理由和材料。
4. 单条审核时选择通过或驳回，并填写意见。
5. 多条申请意见一致时可以批量审核。
6. 对重复或异常申请使用“作废”，并填写原因。

### 10.3 管理员维护系统

推荐顺序：

1. 建立学校、学院、专业、班级等机构层级。
2. 创建角色，并在自己可分配的范围内配置权限。
3. 创建或批量导入用户。
4. 为用户分配机构、角色和数据范围。
5. 发布通知公告。
6. 定期检查操作日志、登录日志和在线会话。

<code>/admin/</code> 建议只用于开发调试或紧急数据处理，日常管理优先使用内嵌后台。

## 十一、迁移旧版 RuoYi 数据

项目保留 <code>import_legacy_mysql</code> 命令，用于从旧 RuoYi MySQL 数据库导入数据。

### 11.1 迁移内容

| 旧表 | Django 数据 |
|---|---|
| <code>sys_dept</code> | 组织机构 |
| <code>sys_role</code>、<code>sys_user_role</code> | 角色及用户角色关系 |
| <code>sys_user</code> | 用户、机构、状态和旧密码 |
| <code>sys_role_item</code> | 申请、分数、审核状态和旧材料地址 |
| <code>sys_notice</code> | 通知公告 |

迁移命令只对旧数据库执行查询，不修改旧库；导入结果会写入当前 Django 主数据库。

### 11.2 迁移前准备

1. 先备份旧数据库、当前 MySQL 数据库和材料目录。
2. 确认当前 Django 数据库已经执行 <code>migrate</code>。
3. 确认旧表结构与迁移命令预期一致。
4. 检查旧分数是否超过上限。
5. 如果业务要求整数，提前检查旧数据中的小数。
6. 确认旧材料真实文件的位置。

迁移命令会保留旧分数精度，不会自动把小数四舍五入为整数。

### 11.3 执行迁移

macOS / Linux：

~~~bash
.venv/bin/python manage.py import_legacy_mysql \
  --host 127.0.0.1 \
  --port 3306 \
  --database ry \
  --user root
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py import_legacy_mysql --host 127.0.0.1 --port 3306 --database ry --user root
~~~

命令会交互询问旧 MySQL 密码，输入内容不会显示。

### 11.4 迁移行为

- 组织机构使用旧机构编号更新或创建。
- 用户使用用户名更新或创建。
- 申请按照用户更新或创建。
- 公告使用旧公告编号更新或创建。
- 命令可以在修正数据后重新执行。
- Django 侧写入使用数据库事务；发生未处理异常时会回滚本次写入。
- 旧 bcrypt 密码可以继续验证，首次成功登录后会升级为 Django 默认格式。
- 旧材料字段通常只有 URL，不包含实际文件。

迁移完成后执行：

macOS / Linux：

~~~bash
.venv/bin/python manage.py sync_role_permissions
.venv/bin/python manage.py check
.venv/bin/python manage.py test
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py sync_role_permissions
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test
~~~

最后人工抽查机构层级、用户角色、分数、状态、审核意见和材料下载。

## 十二、Excel 与支撑材料

### 12.1 用户 Excel 导入

操作步骤：

1. 进入“后台管理 → 用户管理”。
2. 点击“批量导入”。
3. 下载系统生成的 Excel 模板。
4. 严格按照模板填写。
5. 上传 <code>.xlsx</code> 文件。
6. 如需修改现有账号，勾选“更新已存在账号”。
7. 查看逐行成功或失败结果。

模板表头顺序：

~~~text
账号、姓名、邮箱、手机、所属机构、角色、数据范围、状态、初始密码
~~~

导入规则：

- 文件必须为 <code>.xlsx</code>，最大 5MB。
- 机构建议填写完整路径，例如“学校 / 学院 / 班级”。
- 同名机构必须使用完整路径。
- 多个角色可以使用中文逗号或英文逗号分隔。
- 新账号必须填写初始密码。
- 更新账号时，密码留空表示不修改密码。
- 普通管理员不能导入到自己范围之外的机构。
- 普通管理员不能分配自己没有的角色权限或更高的数据范围。
- 每一行独立校验，一行失败不会回滚其他正确行。

### 12.2 Excel 导出

- 用户导出和量化导出都会生成 <code>.xlsx</code> 文件。
- 导出内容受当前用户数据范围限制。
- 量化导出会保留当前页面的搜索、状态和机构筛选条件。
- 导出操作会记录操作日志。

### 12.3 支撑材料

允许的文件扩展名：

~~~text
.zip、.pdf、.doc、.docx、.jpg、.jpeg、.png
~~~

单个文件最大 50MB。

逻辑保存目录：

~~~text
media/assessment_materials/<用户账号>/<文件名>
~~~

如果目标目录已有同名文件，Django 存储系统可能自动修改新文件名，因此磁盘文件名不一定始终等于上传时的原文件名。

权限和生命周期：

- 申请未通过时，学生可以上传、替换或移除材料。
- 申请通过后，材料和申请内容一起锁定。
- 审核人员只能下载自己数据范围内申请的材料。
- <code>media/</code> 不提交 Git，但必须单独备份。
- 删除数据库记录不一定自动删除磁盘文件。

安全边界：

当前代码只校验扩展名和文件大小，没有执行文件内容签名、病毒或恶意文档扫描。正式对外部署前，建议增加 MIME/文件签名校验、恶意文件扫描、下载响应头保护和独立隔离存储。

不要用 Nginx 或 Apache 直接公开整个 <code>media/</code> 目录，否则会绕过 Django 的下载权限。

## 十三、管理命令与测试

### 13.1 常用命令

| 命令 | 用途 |
|---|---|
| <code>manage.py migrate</code> | 创建或升级数据表 |
| <code>manage.py showmigrations</code> | 查看迁移状态 |
| <code>manage.py makemigrations --check --dry-run</code> | 检查是否遗漏迁移文件 |
| <code>manage.py check</code> | 检查设置、模型和路由 |
| <code>manage.py test</code> | 运行自动化测试 |
| <code>manage.py createsuperuser</code> | 创建超级管理员 |
| <code>manage.py sync_role_permissions</code> | 同步标准角色权限和数据范围 |
| <code>manage.py seed_demo</code> | 创建本地演示数据 |
| <code>manage.py import_legacy_mysql</code> | 导入旧 RuoYi MySQL 数据 |
| <code>manage.py collectstatic</code> | 收集生产静态资源 |

### 13.2 提交代码前检查

macOS / Linux：

~~~bash
.venv/bin/python -m pip check
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test
~~~

Django 测试会创建临时的 <code>test_django_quantity</code> 数据库。执行测试的 MySQL 用户需要拥有创建和删除测试数据库的权限。

自动化测试主要覆盖：

- 总分自动计算；
- 分数上限和学生表单整数校验；
- 已通过申请锁定；
- 材料展示和移除；
- 数据范围隔离；
- 单条和批量审核；
- 审核意见必填；
- 提交版本和审核历史；
- 作废留痕；
- 统计和 Excel 导出；
- 用户新增、导入、导出和启停；
- 登录日志、操作日志和后台权限。

## 十四、生产部署

Django 自带的 <code>runserver</code> 只适用于开发环境。

### 14.1 安全配置

生产环境至少设置：

~~~dotenv
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=replace-with-a-strong-random-secret
DJANGO_ALLOWED_HOSTS=example.com,www.example.com

DB_NAME=django_quantity
DB_USER=django_quantity_app
DB_PASSWORD=replace-with-a-strong-database-password
DB_HOST=127.0.0.1
DB_PORT=3306
~~~

建议：

- 为应用创建专用的低权限 MySQL 用户，不要使用 <code>root</code>。
- 使用 HTTPS。
- 删除或停用演示账号。
- 修改所有初始管理员密码。
- 保护 <code>.env</code>、数据库和材料目录的系统权限。
- 定期备份数据库和材料。
- 配置日志轮转和监控告警。
- 在反向代理后正确处理客户端 IP 和 HTTPS 头。

当 <code>DJANGO_DEBUG=0</code> 时，项目会启用安全 Cookie、内容类型嗅探保护和同源 Referrer Policy；仍需由反向代理正确配置 HTTPS。

### 14.2 静态资源

macOS / Linux：

~~~bash
.venv/bin/python manage.py collectstatic --noinput
~~~

Windows PowerShell：

~~~powershell
.venv\Scripts\python.exe manage.py collectstatic --noinput
~~~

生成内容位于 <code>staticfiles/</code>，生产环境应由 Nginx、Apache 或静态文件服务提供。

### 14.3 WSGI 服务

仓库没有固定生产服务器依赖。Linux 服务器可以使用 Gunicorn 配合 Nginx：

~~~bash
.venv/bin/python -m pip install gunicorn
.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000
~~~

Gunicorn 当前不在 <code>requirements.txt</code> 中，部署时应根据实际平台选择并固定生产服务器版本。

### 14.4 发布检查清单

- [ ] <code>DJANGO_DEBUG=0</code>
- [ ] 已设置新的 <code>DJANGO_SECRET_KEY</code>
- [ ] 已设置正确的 <code>DJANGO_ALLOWED_HOSTS</code>
- [ ] 使用专用数据库账号
- [ ] 已删除或停用演示账号
- [ ] 已执行数据库迁移
- [ ] 已同步角色权限
- [ ] 已执行 <code>collectstatic</code>
- [ ] 已运行完整测试
- [ ] 已备份 MySQL 和 <code>media/</code>
- [ ] 已配置 HTTPS、反向代理和进程守护
- [ ] 已验证材料下载不会绕过权限

## 十五、备份与恢复

数据库备份可能包含用户名、密码哈希和业务数据。不要把备份保存到项目目录中，也不要上传到 GitHub。

下面示例把备份放在项目同级的 <code>django_quantity_backups</code> 目录。

### 15.1 macOS / Linux 备份

~~~bash
BACKUP_DIR="../django_quantity_backups"
mkdir -p "$BACKUP_DIR"

mysqldump --host=127.0.0.1 --port=3306 --user=root --password \
  --single-transaction --routines --triggers django_quantity \
  > "$BACKUP_DIR/django_quantity-$(date +%Y%m%d-%H%M%S).sql"

tar -czf "$BACKUP_DIR/media-$(date +%Y%m%d-%H%M%S).tar.gz" media/
~~~

<code>--password</code> 会交互询问密码，不需要把密码写在命令中。

### 15.2 Windows PowerShell 备份

~~~powershell
$BackupDir = "..\django_quantity_backups"
New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

mysqldump --host=127.0.0.1 --port=3306 --user=root --password --single-transaction --routines --triggers --result-file="$BackupDir\django_quantity.sql" django_quantity
Compress-Archive -Path media -DestinationPath "$BackupDir\media.zip" -Force
~~~

### 15.3 恢复数据库

恢复前：

1. 停止 Django 服务。
2. 备份当前故障现场。
3. 确认 MySQL 版本与备份兼容。
4. 创建目标数据库。
5. 导入 SQL。
6. 恢复同一时间点的材料目录。
7. 执行系统检查并抽查业务数据。

创建数据库：

~~~bash
mysql --host=127.0.0.1 --port=3306 --user=root --password \
  --execute="CREATE DATABASE IF NOT EXISTS django_quantity CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
~~~

macOS / Linux 导入：

~~~bash
mysql --host=127.0.0.1 --port=3306 --user=root --password \
  django_quantity < ../django_quantity_backups/要恢复的备份.sql
~~~

Windows 可以进入 MySQL 客户端后使用 <code>SOURCE</code>，避免 PowerShell 输入重定向差异：

~~~sql
CREATE DATABASE IF NOT EXISTS django_quantity
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE django_quantity;
SOURCE C:/完整路径/django_quantity.sql;
~~~

恢复后检查：

~~~bash
.venv/bin/python manage.py check
.venv/bin/python manage.py showmigrations
~~~

数据库和 <code>media/</code> 应尽量保持同一备份时间点，否则可能出现数据库有材料路径但文件不存在，或磁盘有文件但数据库没有引用。

## 十六、常见问题

### 16.1 找不到 mysql 命令

确认 MySQL 客户端已经安装并加入 PATH。

macOS 官方安装包常见位置：

~~~bash
/usr/local/mysql/bin/mysql --version
~~~

Windows 可以检查 MySQL 安装目录下的 <code>bin</code> 是否已加入系统 PATH。

### 16.2 无法连接 MySQL

检查顺序：

1. MySQL 服务是否启动。
2. <code>.env</code> 是否存在。
3. 数据库名称是否正确。
4. 用户名和密码是否正确。
5. 主机和端口是否正确。
6. MySQL 用户是否允许从当前主机连接。

### 16.3 出现 Access denied

这通常表示 MySQL 用户名、密码或授权范围不正确。先用同一组参数运行 MySQL 客户端验证：

~~~bash
mysql --host=127.0.0.1 --port=3306 --user=root --password
~~~

不要为了省事把真实密码写进 README、代码或 Git。

### 16.4 出现 Unknown collation

<code>utf8mb4_0900_ai_ci</code> 需要 MySQL 8.0 或更高版本。升级 MySQL，或者将数据库排序规则改为 <code>utf8mb4_unicode_ci</code>。

### 16.5 出现 Table ... doesn't exist

确认连接的是正确数据库，再执行：

~~~bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py showmigrations
~~~

### 16.6 出现 bad interpreter

项目目录移动后，旧虚拟环境可能仍记录以前的绝对路径。重新创建虚拟环境：

macOS / Linux：

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
~~~

Windows PowerShell：

~~~powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

### 16.7 登录后返回 403

账号已经登录，但缺少目标功能权限。检查：

1. 用户是否启用。
2. 用户是否属于正确角色。
3. 角色是否拥有目标权限。
4. 用户所属机构和数据范围是否正确。
5. 是否执行过 <code>sync_role_permissions</code>。
6. 修改权限后是否重新登录。

### 16.8 看不到其他班级或院系

通常是数据范围正在生效：

- 班主任通常使用本班；
- 院系管理员通常使用本机构及下级；
- 学校管理员通常使用全校。

同时检查账号是否拥有班级量化或审核功能权限。

### 16.9 材料记录存在但无法下载

可能原因：

- 旧系统只迁移了材料 URL；
- 真实文件没有复制到 <code>media/</code>；
- 文件被移动或删除；
- 文件路径与数据库不一致；
- 当前账号没有查看该申请的权限。

### 16.10 测试数据库创建失败

<code>manage.py test</code> 默认创建 <code>test_django_quantity</code>。当前 MySQL 用户必须具有创建和删除测试数据库的权限。

### 16.11 端口 8000 被占用

macOS / Linux：

~~~bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
~~~

也可以临时换端口：

~~~bash
.venv/bin/python manage.py runserver 127.0.0.1:8001
~~~

Windows PowerShell：

~~~powershell
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
~~~

## 十七、已知限制

当前版本尚未实现：

- 学年；
- 学期；
- 测评批次；
- 班级初审、院系复审、学校终审组成的多阶段审批流；
- 对外 REST API；
- 独立 SPA 前端；
- 文件内容签名和恶意文件扫描；
- 内置生产部署配置和 CI/CD。

当前模型是一名用户对应一份申请。未来增加学年、学期或测评批次时，应调整为“用户 + 测评批次”唯一，并为现有数据编写迁移方案。

其他边界：

- 旧材料 URL 不等于真实文件。
- 作废记录保留在数据库中，但普通业务列表默认不展示。
- MySQL 是唯一主数据库，本地开发和生产环境都必须准备可访问的 MySQL 服务。
- 当前审核记录用于留痕，不代表多阶段审批。
- 支撑材料目前只校验扩展名和大小。

## 十八、许可证与维护建议

许可证信息见 [LICENSE](LICENSE)。

每次修改后建议按以下顺序验收：

~~~bash
.venv/bin/python -m pip check
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test
.venv/bin/python manage.py runserver 127.0.0.1:8000
~~~

涉及数据库、权限、申请状态、审核流程或支撑材料的修改，应先在测试环境完成完整业务流程验收，再发布到正式环境。
