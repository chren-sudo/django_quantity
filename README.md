django_quantity
django_quantity is a comprehensive student development assessment management system for higher education institutions, built with Django and MySQL.

The system covers student assessment applications, class-level viewing, reviews, statistical analysis, supporting documents, announcements, user and organizational structure management, role-based permissions, audit logs, and online session management. Pages are server-rendered using Django Templates, while business logic, permission checks, and data access are centrally handled by Django.
Table of Contents
- 1. Project Overview
- 2. Main Features
- 3. Technology Stack
- 4. System Design
- 5. Project Structure
- 6. Runtime Environment
- 7. Quick Start
- 8. MySQL Configuration
- 9. Initialization and Demo Data
- 10. Accounts, Roles, and Permissions
- 11. Assessment Rules and Workflow
- 12. Administration
- 13. Supporting Documents
- 14. Excel Import and Export
- 15. Logs and Online Users
- 16. Common Pages and Commands
- 17. Testing
- 18. Production Deployment Recommendations
- 19. Backup and Recovery
- 20. Security Notes
- 21. Frequently Asked Questions
- 22. Current Scope and Future Plans
- 23. License
1. Project Overview
The system brings the comprehensive student development assessment process into a single Django project, following the workflow of "student submission → teacher review → result statistics → full process traceability."

The core design objectives are:
1. Assessment scores are calculated centrally on the server to prevent clients from tampering with the total score.
2. Applications, edits, reviews, voiding, and exports are all subject to permission controls.
3. Organizational structure and data scopes restrict the data visible to each user.
4. Application versions, review records, and operation logs are fully traceable.
5. Supporting documents can only be downloaded by the applicant or authorized administrators.
6. MySQL serves as the unified business database, supporting both local development and server deployment.
2. Main Features
2.1 Student Portal
- Log in, log out, and change passwords;
- View personal information and organizational affiliation;
- Enter scores and explanations for the five comprehensive development assessment categories;
- Upload, replace, or remove supporting documents;
- View the application total score, review status, and review comments;
- View application versions and review history;
- Applications that have been approved are automatically locked to prevent further edits;
- View announcements.
2.2 Review Portal
- Filter applications by student ID, name, organization, and status;
- View scores and explanations for all five categories, along with supporting documents;
- Approve or reject individual applications;
- Review multiple applications in batches;
- Require review comments;
- Automatically create a review record for each review;
- Logically void abnormal applications;
- Export assessment data within the current user's permission scope.
2.3 Administration Portal
- User management;
- Organizational hierarchy management;
- Role and feature-permission management;
- Data-scope configuration;
- Announcement management;
- Operation log queries;
- Login log queries;
- View online users and force them to log out;
- Import and export users through Excel;
- Emergency access to the native Django administration site.
2.4 Statistical Analysis
- Total number of applications;
- Numbers of pending, approved, and rejected applications;
- Average, highest, and lowest scores;
- Average score for each assessment category;
- Filter by organizational unit;
- Export statistical results to Excel.
3. Technology Stack
Category	Technology	Purpose
Web framework	Django 5.2	Routing, views, templates, forms, ORM, permissions, and sessions
Programming language	Python 3.13	Business logic development and management commands
Page rendering	Django Templates	Server-side HTML rendering
Database	MySQL	Stores user, application, review, announcement, and log data
Database driver	PyMySQL	Connects Django to MySQL
Configuration management	python-dotenv	Reads .env environment variables
Excel	openpyxl	Imports and exports user and assessment data
Styling and interaction	HTML, CSS, vanilla JavaScript	Page layout and lightweight interactions
Dependency versions are specified in [requirements.txt](requirements.txt).
4. System Design
4.1 Django MVT Architecture
The project follows Django's MVT architecture:
- Model: Defines data structures such as users, organizations, applications, review records, announcements, and logs;
- View: Handles requests, permissions, business rules, and responses;
- Template: Handles page presentation;
- Form: Handles input validation and error messages;
- Service: Encapsulates reusable logic for data scopes, reviews, versioning, and logging.
Request processing flow:
Browser
  ↓
Django URL Routing
  ↓
View / Form / Permission
  ↓
Service / Django ORM
  ↓
MySQL
  ↓
Django Template Response
4.2 Django Application Breakdown
Application	Main Responsibilities
accounts	Custom users, authentication, user profiles, role permissions, and data scopes
organizations	Organizational hierarchy and parent-child relationships
assessments	Assessment applications, reviews, versions, statistics, documents, and Excel
notices	Announcement display
system_management	Embedded administration, user management, organization management, logs, and online users
config	Global configuration, URLs, and WSGI/ASGI entry points
4.3 Permission Model
The final access decision is determined by three factors:
Feature Permissions + Data Scope + Object Status = Whether an Operation Is Allowed
- Feature permissions determine whether a user can access a particular feature;
- Data scope determines which organizations, users, and applications the user can see;
- Object status determines whether an application can be edited, reviewed, or voided.
5. Project Structure
django_quantity/
├── accounts/                  Users, authentication, roles, and data scopes
│   ├── management/commands/   Demo data and role-permission commands
│   ├── migrations/            Django database migrations
│   ├── forms.py
│   ├── models.py
│   ├── roles.py
│   ├── services.py
│   └── views.py
├── assessments/               Assessment applications, reviews, statistics, and documents
│   ├── management/commands/
│   ├── migrations/
│   ├── forms.py
│   ├── models.py
│   ├── services.py
│   └── views.py
├── organizations/             Organizational structure
├── notices/                   Announcements
├── system_management/         Embedded administration, logs, and online sessions
├── config/                    Django project configuration
├── templates/                 Page templates
├── static/                    CSS, JavaScript, and icons
├── media/                     User-uploaded files, generated at runtime
├── staticfiles/               Production static files, generated during collection
├── .env.example               Environment variable example
├── requirements.txt           Python dependencies
├── manage.py                  Django management entry point
├── LICENSE
└── README.md
Do not commit media/, staticfiles/, or .env to a public repository.
6. Runtime Environment
Recommended environment:
- macOS, Linux, or Windows;
- Python 3.13;
- MySQL 8.0;
- Git;
- A modern web browser.
The MySQL account must have permission to:
- Create and modify the project's database tables;
- Query, insert, update, and delete business data;
- Create a test database when running automated tests.
7. Quick Start
Unless otherwise specified, run the following commands from the project root directory.
7.1 Get the Source Code
git clone https://github.com/chren-sudo/django_quantity.git
cd django_quantity
7.2 Create a Virtual Environment
macOS / Linux:
python3 -m venv .venv
source .venv/bin/activate
Windows PowerShell:
py -m venv .venv
.venv\Scripts\Activate.ps1
7.3 Install Dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
7.4 Create the Configuration File
macOS / Linux:
cp .env.example .env
Windows PowerShell:
Copy-Item .env.example .env
Edit .env and enter your local MySQL password and Django secret key.
7.5 Initialize the Database
python manage.py migrate
python manage.py sync_role_permissions
python manage.py createsuperuser
7.6 Start the Development Server
python manage.py runserver
Open the following addresses in your browser:
- System home page: http://127.0.0.1:8000/
- Login page: http://127.0.0.1:8000/accounts/login/
- Embedded administration: http://127.0.0.1:8000/management/
- Django administration site: http://127.0.0.1:8000/admin/
8. MySQL Configuration
8.1 Create the Database
Enter the MySQL shell:
mysql -u root -p
Create the database:
CREATE DATABASE django_quantity
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
8.2 Environment Variables
Example .env file:
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=django_quantity
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_HOST=127.0.0.1
DB_PORT=3306
Variable	Default Value	Description
DJANGO_SECRET_KEY	Local development value	Must be replaced in production
DJANGO_DEBUG	1	Set to 0 in production
DJANGO_ALLOWED_HOSTS	127.0.0.1,localhost	Allowed domain names or hosts
DB_NAME	django_quantity	MySQL database name
DB_USER	root	MySQL username
DB_PASSWORD	Empty	MySQL password
DB_HOST	127.0.0.1	MySQL host
DB_PORT	3306	MySQL port
In production, it is recommended to create a dedicated MySQL account and grant it only the permissions required by the project database.
9. Initialization and Demo Data
9.1 Synchronize Standard Roles
python manage.py sync_role_permissions
This command creates or updates the system's standard roles, feature permissions, and data scopes.
9.2 Create Demo Data
python manage.py seed_demo
Demo accounts:
Account	Password	Role
demo_admin	Admin123!	System Administrator
demo_reviewer	Review123!	Class Reviewer
demo_student	Student123!	Student
Demo accounts are intended for local acceptance testing only. Delete them or change their passwords before production deployment.
10. Accounts, Roles, and Permissions
10.1 Standard Roles
Role	Typical Responsibilities	Recommended Data Scope
Student	Create and view their own applications	self
Class Student Representative	Assist with organizing class materials	self or class
Head Teacher	View and review applications from their class	class
Department Administrator	Manage their organization and subordinate organizations	department
University Administrator	University-wide administration and statistics	all
Super Administrator	System maintenance	all
10.2 Data Scopes
Value	Meaning
self	User management returns only the current user; assessment viewing returns the current user's own data or data for the current organization, depending on permissions
class	The user's current organization
department	The current organization and all its subordinate organizations
all	All organizations and all data
Data scope is not the same as feature permission. A user can access target data only when they have both the relevant feature permission and the appropriate data scope.
10.3 Main Custom Permissions
Permission	Purpose
assessments.view_class_assessments	View class assessment data
assessments.review_assessment	Review applications
assessments.export_assessments	Export assessment data
assessments.view_all_assessments	View university-wide assessment data
assessments.archive_assessment	Void applications
The Django model permissions add, change, delete, and view are used for administration-site features.
11. Assessment Rules and Workflow
11.1 Score Structure
Category	Maximum Score
Ideological and Moral Development	10
Scientific and Cultural Development	70
Physical and Mental Health	10
Practical Ability and Innovation	10
Other Bonus Points	15
Total	115
Only integers are accepted for the five category scores. The lower and upper limits for each category are validated by both model validators and forms. The total score is recalculated on the server.
11.2 Application Statuses
Status	Meaning	Editable
pending	Pending review	Yes
approved	Approved	No
rejected	Rejected	Yes, the student can edit and resubmit
11.3 Application Workflow
Enter scores and explanations
  ↓
Upload supporting documents (optional)
  ↓
Submit the application and generate a version snapshot
  ↓
Reviewer views and reviews the application
  ├─ Approved: application is locked
  └─ Rejected: student edits and resubmits
11.4 Versions and Review Records
- Each submission generates an AssessmentRevision;
- The snapshot stores the five category scores, explanations, total score, and document names;
- Each review generates a ReviewRecord;
- The current status is stored separately from historical records;
- Logical voiding does not directly delete an application.
12. Administration
The system provides two administration entry points:
1. /management/: An embedded administration interface consistent with the business interface, intended for day-to-day management;
2. /admin/: The native Django administration site, intended for system maintenance and emergency operations.
The embedded administration interface includes:
- User lists, creation, editing, deactivation, and password resets;
- Organizational hierarchy creation, editing, and deletion;
- Role permissions and data-scope configuration;
- Announcement creation, editing, publishing, and deletion;
- Operation logs, login logs, and online users.
Menus are displayed dynamically according to the current user's permissions, and permissions are checked again on the server.
13. Supporting Documents
Allowed file extensions:
- zip
- pdf
- doc
- docx
- jpg
- jpeg
- png
The maximum size for a single file is 50 MB.

Documents are stored in:
media/assessment_materials/<user_account>/<file_name>
Download requests must go through Django's permission-controlled views. In production, do not expose the media/ directory directly as a publicly accessible static directory.

The following additional measures are recommended for production:
- File signature validation;
- MIME type detection;
- Virus scanning;
- Randomized storage filenames;
- Isolated file storage;
- Download auditing and retention policies.
14. Excel Import and Export
14.1 User Import
User import supports the following fields:
- Account;
- Name;
- Email;
- Mobile phone number;
- Organization;
- Role;
- Data scope;
- Status;
- Initial password.
Each row is processed in an independent transaction. If one row fails, other valid rows can still be processed. The results page displays the row number and reason for each error.
14.2 User Export
Exported content is restricted to the range of users the current administrator is authorized to manage.
14.3 Assessment Export
The assessment review, class assessment, and statistics pages can export the currently filtered results. Export queries use the same data-scope rules as page queries.
15. Logs and Online Users
15.1 Operation Logs
OperationLog records:
- User who performed the operation;
- Operation type;
- Target object;
- Detailed description;
- IP address;
- Operation time.
Key actions such as user management, organization management, announcements, reviews, voiding, imports, exports, and forced logouts are recorded in the logs.
15.2 Login Logs
LoginLog records successful logins, failed logins, and logout events, including the username, result, IP address, and User-Agent.
15.3 Online Users
Online users are identified through Django database sessions. Administrators can only force users they are authorized to manage to log out.
16. Common Pages and Commands
16.1 Page Routes
Page	URL	Access Requirements
Login	/accounts/login/	Public
Dashboard	/	Logged in
My Applications	/assessments/mine/	Logged in
Class Assessments	/assessments/class/	Class-view permission
Assessment Review	/assessments/review/	Review permission
Statistical Analysis	/assessments/reports/	Class-view permission
Announcements	/notices/	Logged in
Embedded Administration	/management/	At least one administration-view permission
Django Administration Site	/admin/	is_staff and model permissions
16.2 Management Commands
Command	Purpose
python manage.py check	Check project configuration, models, and routes
python manage.py makemigrations --check --dry-run	Check for model changes without generated migrations
python manage.py migrate	Create or upgrade database tables
python manage.py showmigrations	View migration status
python manage.py createsuperuser	Create a super administrator
python manage.py sync_role_permissions	Synchronize standard roles and permissions
python manage.py seed_demo	Create local demo data
python manage.py test	Run automated tests
python manage.py collectstatic	Collect production static assets
17. Testing
Run all tests:
python manage.py test
Run tests for a specific application:
python manage.py test accounts
python manage.py test assessments
python manage.py test system_management
Before committing code, it is recommended to run the following commands in order:
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
Key test coverage includes:
- Integer validation and maximum-score validation;
- Server-side total score calculation;
- Application status locking;
- Version snapshots and review records;
- Individual and batch reviews;
- Logical voiding;
- Data scopes and unauthorized access prevention;
- Document replacement, removal, and download;
- Excel import and export;
- Administration permissions;
- Operation logs and login logs.
Tests use a separate test database and do not modify the production business database.
18. Production Deployment Recommendations
Recommended architecture:
User Browser
  ↓ HTTPS
Nginx
  ↓
Gunicorn / Other WSGI Server
  ↓
Django
  ├─ MySQL
  ├─ staticfiles
  └─ Controlled media
18.1 Pre-deployment Checklist
1. Set DJANGO_DEBUG=0;
2. Set DJANGO_SECRET_KEY to a long, randomly generated string;
3. Add the production domain to DJANGO_ALLOWED_HOSTS;
4. Create a dedicated MySQL account with least-privilege access;
5. Run python manage.py check --deploy;
6. Run python manage.py migrate;
7. Run python manage.py collectstatic;
8. Configure HTTPS;
9. Restrict access to the supporting-document directory;
10. Configure log rotation, database backups, and monitoring alerts.
18.2 Static Files
python manage.py collectstatic --noinput
Nginx can serve staticfiles/ directly, but user-document downloads should be handled through controlled endpoints or signed URLs.
18.3 Web Server
Django's built-in runserver is intended for development only. In production, install and configure Gunicorn or another reliable WSGI server.
19. Backup and Recovery
Business data and supporting documents must be backed up at the same point in time.
19.1 MySQL Backup
mysqldump --single-transaction \
  -u your_user -p django_quantity \
  > django_quantity.sql
19.2 Supporting Document Backup
Back up the entire media/ directory, ensuring that access permissions and file timestamps are preserved.
19.3 Recovery Procedure
1. Stop Django from accepting write operations;
2. Create a MySQL database with the matching character set;
3. Import the SQL backup;
4. Restore media/;
5. Check .env;
6. Run python manage.py check;
7. Run python manage.py showmigrations;
8. Start the service;
9. Spot-check login, applications, review history, and document downloads.
A backup is trustworthy only if it has been tested through regular recovery drills.
20. Security Notes
The project already uses the following Django security features:
- Django password hashing and password validators;
- CSRF middleware;
- Session-based authentication;
- Permission decorators and server-side data-scope filtering;
- Form validation;
- Secure cookie settings;
- X-Content-Type-Options;
- Referrer-Policy;
- Operation logs and login logs;
- Environment variables for sensitive configuration.
The following additional measures are still recommended for production:
- Rate limiting for failed login attempts;
- Multi-factor authentication;
- File content inspection and virus scanning;
- Reverse-proxy and application-log monitoring;
- Regular backups of databases, documents, and keys;
- Security updates and dependency vulnerability checks;
- Approval workflows for permission changes and periodic permission reviews.
Do not commit .env, MySQL passwords, production secret keys, or user documents to Git.
21. Frequently Asked Questions
21.1 MySQL Connection Failed
Check the following in order:
1. Whether the MySQL service is running;
2. Whether the username, password, host, and port in .env are correct;
3. Whether the django_quantity database exists;
4. Whether the MySQL user has permission to access the project database;
5. Whether the local firewall is blocking the connection.
21.2 Permission Denied After Login
Run:
python manage.py sync_role_permissions
Then check whether the user has been assigned the correct role, whether the account is enabled, and whether data_scope meets the requirements.
21.3 File Upload Failed
Check:
- File extension;
- Whether the file exceeds 50 MB;
- Whether media/ is writable;
- Request-body size limits in the reverse proxy;
- Django upload-size settings.
21.4 Styles Have Not Updated
In the development environment, restart the server and force-refresh the browser. In production, run the following command again:
python manage.py collectstatic --noinput
21.5 Test Database Creation Failed
Grant the MySQL test account permission to create and delete test databases, or use a dedicated test database account.
22. Current Scope and Future Plans
The current version covers the main end-to-end workflow of comprehensive student development assessment. It can be further improved in the following areas:
- Add academic years, semesters, and assessment batches;
- Allow each student to have multiple applications across different batches;
- Add class-level preliminary review, department-level secondary review, and university-level final review;
- Add configurable rules and versioning for score formulas;
- Add file content inspection and virus scanning;
- Add login rate limiting and multi-factor authentication;
- Add performance testing for large data volumes;
- Add automated deployment, health checks, and monitoring alerts;
- Add records of backup and recovery drills.
23. License
This project is licensed under the MIT License. See LICENSE for details.
