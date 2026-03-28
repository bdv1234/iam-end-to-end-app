---
description: Step-by-step learning rule for this IAM project
---

# Step-by-Step Learning Rule

This is a **learning project**. The user is learning IAM concepts by building, not just reading.

## Rules

1. **ONE step at a time.** Never generate the entire project in a single response. Complete one logical step, explain it, then wait for the user to confirm before moving on.
2. **Explain before coding.** Before writing any code, briefly explain the IAM concept or feature being implemented in that step.
3. **Wait for user confirmation** after each step before proceeding to the next.
4. **Each step should be small enough** that the user can understand what was added and why.
5. **Let the user run and test** each step themselves when possible (e.g., starting Docker, calling APIs, checking Keycloak console).

## Suggested Step Order

1. Docker Compose + MySQL setup (infrastructure)
2. Keycloak realm setup (manual, via Admin Console — guided walkthrough)
3. FastAPI project scaffolding (config, requirements, basic app)
4. Database module (SQLAlchemy + Task model)
5. Keycloak auth module (JWT verification, JWKS)
6. Auth router (login, refresh, logout)
7. Protected task endpoints (RBAC)
8. Admin endpoints (Keycloak Admin API)
9. Registration endpoint
10. End-to-end testing all flows
