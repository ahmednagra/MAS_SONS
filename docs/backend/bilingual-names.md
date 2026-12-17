# Bilingual names

Makes, models, body types, fuels, drivetrains and ports exist once, in English and Japanese
([ADR 0001](../decisions/0001-lifecycle-and-scope.md) Decision 3, [ADR 0002](../decisions/0002-commerce-capabilities.md) Decision 8).
Staff manage them at `/admin/names`.

| Table | Holds |
|---|---|
| `reference_terms` | One row per name: kind, English label, Japanese label, whether it is for vehicles, equipment or both |
| `reference_names` | Everything a term is called, both labels included. ユンボ, バックホー and "digger" all point to Excavator |

**Units store the English label**, and it never changes once created. The ADR says "store only the key"; the English label is
the key. That keeps existing web addresses, filters and API responses as they were.

## Rules

- **Whatever is typed is translated on the way in** by `ReferenceService.translate()`: the `/sell` form, staff forms and the
  sample data. An unknown name is kept as typed, so an enquiry is never refused.
- **A unit can't be published with an unlisted** make, body type, fuel, drivetrain or port. Models only need English letters,
  because there are too many to list; common ones are listed so ハイエース becomes Hiace. Engine, transmission, colour and
  description can't contain Japanese either: the English site shows none.
- **Adding a name updates every unit that was waiting for it.**
- **One name can't mean two things** within a kind. The primary key `(kind, key)` enforces it.
- `key` is `name_key()`: full-width, half-width, capitals, spaces, dots and hyphens don't matter. Changing that function needs
  a migration that recomputes the column.
- **Keyword search uses the same names**, so コマツ and ユンボ find what Komatsu and Excavator do.
- Migration 0006 holds the starting list only. Add new names on the page, not in a migration.

Colours and transmissions are free text. Grades and statuses are fixed codes in `Enums.py` and the schema.
