# Barcode Cloud API — ER Diagram

Entity-relationship model of the core domain tables. Rendered with
[Mermaid](https://mermaid.js.org/) (GitHub renders it natively).

```mermaid
erDiagram
    USER ||--o{ API_KEY : owns
    USER ||--o{ BARCODE_HISTORY : generates
    USER ||--o{ API_LOG : "is actor of"
    USER ||--o{ ACTIVITY_LOG : "performs"
    API_KEY ||--o{ BARCODE_HISTORY : "used for"
    API_KEY ||--o{ API_LOG : "authenticates"

    USER {
        bigint   id PK
        string   username UK
        string   email
        string   password
        string   role "admin|developer|viewer"
        string   full_name
        string   company
        bool     is_active
        datetime date_joined
    }

    API_KEY {
        bigint   id PK
        string   name
        bigint   owner_id FK
        string   prefix UK
        string   hashed_key UK
        bool     is_active
        int      rate_limit_per_min
        bigint   request_count
        datetime last_used_at
        datetime created_at
        datetime revoked_at
    }

    BARCODE_HISTORY {
        bigint   id PK
        string   value
        string   barcode_type
        string   image_url
        json     options
        bigint   user_id FK
        bigint   api_key_id FK
        string   client_ip
        bool     success
        int      response_time_ms
        datetime created_at
    }

    API_LOG {
        bigint   id PK
        string   method
        string   path
        smallint status_code
        int      response_time_ms
        string   client_ip
        bigint   user_id FK
        bigint   api_key_id FK
        string   barcode_type
        bool     success
        datetime created_at
    }

    ACTIVITY_LOG {
        bigint   id PK
        bigint   actor_id FK
        string   action
        string   target
        string   detail
        string   client_ip
        datetime created_at
    }
```

## Relationships

| From | To | Type | On delete |
|------|----|----|-----------|
| `API_KEY.owner_id` | `USER.id` | many-to-one | CASCADE |
| `BARCODE_HISTORY.user_id` | `USER.id` | many-to-one | SET NULL |
| `BARCODE_HISTORY.api_key_id` | `API_KEY.id` | many-to-one | SET NULL |
| `API_LOG.user_id` | `USER.id` | many-to-one | SET NULL |
| `API_LOG.api_key_id` | `API_KEY.id` | many-to-one | SET NULL |
| `ACTIVITY_LOG.actor_id` | `USER.id` | many-to-one | SET NULL |

Django's built-in tables (`auth_*`, `django_*`, `token_blacklist_*`) are created
by `manage.py migrate` and are omitted here for clarity.
