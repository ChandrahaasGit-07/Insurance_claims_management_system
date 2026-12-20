# 🚀 ClaimFlow – AI-Powered Insurance Claim Management System

ClaimFlow is an intelligent, end-to-end **Insurance Claim Management System** designed to streamline and automate the insurance claim lifecycle. It provides a centralized platform for claimants, claim officers, and claim managers to manage insurance claims, track claim statuses, handle supporting documents, and monitor Service Level Agreements (SLAs).

💡 The system is built using **Python, FastAPI, React, and PostgreSQL**, following a structured backend architecture with Controller, Service, Repository, and Database layers.

## ✨ Key Features

- 🔐 **User Authentication & Authorization:** Secure registration, login, role-based access control, and JWT-based authentication.
- 📋 **Claim Management:** Submit, edit, save drafts, resubmit, and track insurance claims.
- 📂 **Document Management:** Upload and manage supporting documents such as hospital bills, medical reports, and discharge summaries.
- 🤖 **AI-Powered Document Intelligence:** Document classification, OCR-based information extraction, document validation, and consistency checks.
- 👨‍💼 **Claim Officer Dashboard:** Review assigned claims, validate documents, request additional information, and approve or reject claims.
- 📊 **Claim Manager Dashboard:** Monitor claim processing activities, manage escalations, and oversee operational performance.
- ⏱️ **SLA Management:** Automated SLA tracking, deadline monitoring, warning notifications, and escalation workflows.
- 📧 **Email Notifications:** Automated email notifications for important claim lifecycle events and status updates.
- 🔔 **In-App Notifications:** Application notifications for claimants and claim officers.
- 📈 **Dashboard & Analytics:** Centralized dashboards for monitoring claims, processing status, and operational metrics.

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| 🎨 Frontend | React, JavaScript, CSS |
| ⚙️ Backend | Python, FastAPI |
| 🗄️ Database | PostgreSQL |
| 🖥️ Database Management | pgAdmin |
| 🔐 Authentication | JWT, Bcrypt |
| 🤖 AI / Document Processing | OCR, Transformers, NLP |
| 🔗 API Architecture | REST APIs |
| 📧 Email Services | SMTP, Gmail |
| 📁 File Storage | Local Upload Storage |
| 📖 API Documentation | Swagger / OpenAPI |

## 🏗️ Backend Architecture

The backend follows a layered architecture to maintain separation of concerns, modularity, scalability, and maintainability.

```text
          🎨 Frontend (React)
                  |
                  v
          🔗 REST API (FastAPI)
                  |
                  v
          🎯 Controller / Router
                  |
                  v
             ⚙️ Service Layer
                  |
                  v
           📦 Repository Layer
                  |
                  v
          🗄️ PostgreSQL Database
```

## 🎯 Objective

The primary objective of ClaimFlow is to reduce manual effort in insurance claim processing, improve document verification, provide transparent claim tracking, automate SLA monitoring, and enable efficient collaboration between claimants, claim officers, and claim managers.

🌟 **ClaimFlow brings insurance claim processing, document intelligence, workflow automation, and operational monitoring together in one centralized platform.**
