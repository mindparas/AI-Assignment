# API vs Complete Application — quick guide

An **API** exposes capabilities to other software through defined contracts (usually HTTP endpoints and JSON). It commonly has no end-user interface of its own. A **complete application** combines the interface, workflows, business rules, data access, authentication, and deployment needed for a user to accomplish a task. An application may consume APIs, expose APIs, or do both.

Choose an **API-first framework** when other services, mobile apps, or a separate frontend need to call your backend. Choose a **complete application framework** when the product needs integrated pages, forms, persistence, user management, or a fast interactive experience. There is no rule that one framework must fit every layer.

| Framework | Best fit | Typical output | Choose it when |
|---|---|---|---|
| FastAPI | API services | REST/JSON + OpenAPI docs | Typed request/response contracts, validation, async I/O, and API documentation matter. |
| Flask | Small web apps and focused services | WSGI app, HTML, JSON | You want a minimal core and prefer to choose extensions and architecture yourself. |
| Django | Complete database-backed applications | Full web application + ORM + admin | You need an integrated ORM, migrations, authentication, admin, and a conventional project structure. |
| Streamlit | Data and operations dashboards | Interactive browser app | Python users need filters, charts, tables, and workflows without building a frontend separately. |
| Gradio | ML/AI demos and model interfaces | Input/output web interface | You need a fast, shareable interface around a Python function, model, or inference pipeline. |

**Decision shortcut:** external system integration → FastAPI; lightweight custom web service → Flask; full business application → Django; internal analytics UI → Streamlit; model demonstration → Gradio. Real systems can combine them, for example Django for the business application and FastAPI for a separate inference service.
