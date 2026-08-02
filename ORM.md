# ORM / Entity Relationship Diagram

Schema from `app/models.py` (Lesson 1b): `User`, `Event`, and `Ticket`.

```mermaid
erDiagram
    users ||--o{ tickets : "buys"
    events ||--o{ tickets : "has"

    users {
        int id PK
        string email
        timestamptz created_at
    }

    events {
        int id PK
        string name
        int total_tickets
        int remaining_tickets "race-prone counter"
        timestamptz created_at
    }

    tickets {
        int id PK
        int event_id FK
        int user_id FK
        timestamptz purchased_at
    }
```

## Relationships

- `users` → `tickets`: one user, many tickets (`user_id`)
- `events` → `tickets`: one event, many tickets (`event_id`)

## Note

`remaining_tickets` is a denormalized counter on `events`, not derived from counting `tickets` rows — intentional race surface for Lesson 1b.
