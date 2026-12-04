# Framework comparison

| Dimension | FastAPI | Flask | Django | Streamlit | Gradio |
|---|---|---|---|---|---|
| Primary purpose | API backend | Minimal web framework | Full-stack web framework | Data apps | ML/AI demos |
| Main interface | HTTP endpoints | Routes and templates | URLs, views, templates | Python script + widgets | Python function + components |
| Built-in data validation | Strong, Pydantic-based | Bring your own | Forms/serializers through ecosystem | Widget-level inputs | Component input validation |
| Database layer | Bring your own ORM | Bring your own ORM | Integrated ORM and migrations | Usually external data layer | Usually external data layer |
| Async support | ASGI-first | WSGI with async views | ASGI supported | Not its main abstraction | Not its main abstraction |
| API documentation | OpenAPI generated | Extension/manual | Usually add a package | Not intended as API docs | Can expose app endpoints |
| UI customization | Usually separate frontend/templates | Flexible templates | Full templates and components | Python-first widgets | Component-based UI |
| Strength | Typed APIs and generated docs | Simplicity and flexibility | Integrated batteries | Fast data dashboards | Fast model interfaces |
| Trade-off | UI and persistence choices remain yours | Architecture and extensions are your responsibility | More conventions and framework surface area | Less control over traditional web UX | Less suited to complex business workflows |
| POC in this repo | `apps/fastapi` | `apps/flask` | `apps/django_poc` | `apps/streamlit` | `apps/gradio` |

## Same POC across all five

Every POC uses the same `analyze_text()` function from `universal_file_engine.text_analysis`. Enter text and receive word, character, line, sentence, and common-word statistics. This keeps the business logic constant so the comparison focuses on framework design and developer experience.
