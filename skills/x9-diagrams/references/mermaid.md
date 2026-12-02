# Mermaid notation and rendering

Use only the section for the selected diagram type. Mermaid features and renderer support evolve; verify current syntax in the [official documentation](https://mermaid.js.org/intro/) when a load-bearing feature is not covered here or the target rejects it.

## Contents

- [Selection](#selection)
- [Shared source rules](#shared-source-rules)
- [Flowchart](#flowchart)
- [Sequence](#sequence)
- [State](#state)
- [Class](#class)
- [Entity relationship](#entity-relationship)
- [C4](#c4)
- [Gantt and Git graph](#gantt-and-git-graph)
- [Rendering evidence](#rendering-evidence)

## Selection

| Relationship to show | Declaration |
| --- | --- |
| Process, decision, pipeline, journey | `flowchart` |
| Messages ordered over time | `sequenceDiagram` |
| Lifecycle and transitions | `stateDiagram-v2` |
| Classes, interfaces, inheritance, composition | `classDiagram` |
| Tables, attributes, and cardinality | `erDiagram` |
| Project schedule | `gantt` |
| Git branch history | `gitGraph` |
| C4 context, container, component, dynamic, or deployment view | `C4Context`, `C4Container`, `C4Component`, `C4Dynamic`, `C4Deployment` |
| Cloud or infrastructure topology | `architecture-beta` when the target supports it; otherwise `flowchart` |

Prefer established core syntax over an experimental diagram type when the target renderer is unknown.

## Shared source rules

- The first non-frontmatter line declares the diagram type.
- Use `%%` for source comments; avoid `{}` inside `%%` comments, which some parsers treat as directives.
- Keep identifiers short, unique, stable, and separate from display labels.
- Quote labels containing punctuation that could be parsed as syntax. Use the target renderer's supported entity or quoted-label form for characters that remain ambiguous; do not assume HTML labels are enabled.
- Never use a lowercase `end` or another statement keyword (`subgraph`, `style`, `class`, `classDef`, `click`, `linkStyle`) as a node ID (capitalize or prefix it), and avoid IDs starting with `o`/`x` directly after a link (`A---oB` parses as a circle edge). Break label lines with a Markdown string label—or `<br/>` when the target enables HTML labels—never a literal `\n`.
- Use one direction per main flow; `LR` and `TB` cover most cases.
- Split large diagrams before adding styling intended to rescue their readability.
- Use styling sparingly and keep meaning redundant with text or shape. Whenever a `classDef` or `style` sets a custom `fill:`, pair it with an explicit contrasting `color:` (and `stroke:`) so text stays legible when hosts switch between light and dark themes. Unknown directives or parameters can fail silently; verify them in the rendered output.

The renderer controls layout. Node order, direction, subgraphs, and selective invisible links may influence it, but coordinates are not a stable contract. Before abandoning Mermaid over crossings, try ELK layout via frontmatter (`---` / `config:` / `  layout: elk` / `---`) where the host supports ELK; verify in the target renderer, because unsupported hosts ignore it or fail. When exact placement is load-bearing, choose Excalidraw or draw.io instead of fighting automatic layout.

Use the target's existing theme unless the user requests another one. Theme variables and frontmatter configuration vary by host and security policy; verify them against the actual renderer before relying on custom colors, fonts, icons, HTML labels, links, or interaction.

## Flowchart

```mermaid
flowchart LR
    start([Start]) --> validate{Valid?}
    validate -->|Yes| persist[(Store)]
    validate -->|No| revise[Revise input]
    revise --> validate
    persist --> done([Done])
```

Common shapes:

```text
step[Process]
terminal([Start or end])
decision{Decision}
database[(Database)]
subroutine[[Subroutine]]
```

Group a meaningful boundary with `subgraph <id> ["<label>"] ... end` (quote titles containing spaces or punctuation). Put relationship text on the edge with pipe syntax `-->|Label|` rather than `-- Label -->`, which causes incomplete renders in several parsers. Use `-.->` only when the dotted distinction has a stated meaning.

## Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Web
    participant API
    participant DB

    User->>Web: Submit
    Web->>+API: POST /items
    API->>+DB: Insert item
    DB-->>-API: Item
    alt Accepted
        API-->>-Web: 201 Created
    else Rejected
        API-->>Web: 422 Unprocessable Entity
    end
    Web-->>User: Result
```

Declare every `actor` (people or external roles) and `participant` (system components) up front in the intended left-to-right order. `->>` normally represents a call or message; `-->>` a return. Use `alt`/`else`, `opt`, `loop`, and `par` only when they clarify behavior. Activation markers `+` and `-` must remain balanced.

## State

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Review: submit
    Review --> Published: approve
    Review --> Draft: request changes
    Published --> [*]
```

Model valid states and transitions, not a disguised action list. Label transitions with the event or condition. Use composite states only when their internal lifecycle changes the answer.

## Class

```mermaid
classDiagram
    class Order {
        +UUID id
        +submit()
    }
    class LineItem {
        +int quantity
    }
    Order "1" *-- "1..*" LineItem : contains
```

Relationship core:

```text
A -- B      association
A *-- B     composition
A o-- B     aggregation
A <|-- B    inheritance
A <|.. B    realization
A ..> B     dependency
```

Show only attributes and methods relevant to the diagram's question. Preserve multiplicity when it carries a business invariant.

## Entity relationship

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ LINE_ITEM : contains

    CUSTOMER {
        uuid id PK
        string email UK
    }
    ORDER {
        uuid id PK
        uuid customer_id FK
    }
```

Cardinality ends combine zero or one (`o|`), exactly one (`||`), zero or many (`o{`), and one or many (`|{`). Model junction entities explicitly when their attributes or constraints matter. `erDiagram` has no grouping construct; when domain grouping is load-bearing (see [delivery presets](delivery-presets.md)), split per domain or choose draw.io or SVG and state the limitation.

## C4

```mermaid
C4Context
    title Ordering system context
    Person(customer, "Customer")
    System(ordering, "Ordering System")
    System_Ext(payment, "Payment Provider")
    Rel(customer, ordering, "Places orders")
    Rel(ordering, payment, "Charges cards", "HTTPS")
```

Use `C4Context` for people and systems, `C4Container` for deployable applications and data stores, `C4Component` for internals of one container, `C4Dynamic` for numbered request flows, and `C4Deployment` for infrastructure topology. Keep names consistent across levels. Mermaid C4 is experimental and lays shapes out in wide rows; use `UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")` to wrap rows and `UpdateRelStyle(from, to, $offsetX="…", $offsetY="…")` to move colliding relationship labels, verifying both in the target renderer. C4 support varies by renderer; fall back to a labelled flowchart with boundaries when the target does not support it.

## Gantt and Git graph

```mermaid
gantt
    title Delivery plan
    dateFormat YYYY-MM-DD
    section Build
    Implementation :active, build, 2026-07-28, 5d
    Verification   :after build, 2d
```

```mermaid
gitGraph
    commit id: "base"
    branch feature
    commit id: "work"
    checkout main
    merge feature
```

Use these only when schedule or branch history is the actual subject. They are poor substitutes for dependency graphs or general timelines.

## Rendering evidence

The target surface owns compatibility. Prefer, in order:

1. the actual chat, documentation system, or application renderer;
2. the repository's existing Mermaid dependency or validation command;
3. an already available compatible CLI or editor;
4. an already installed `pele` library when the target renders with Pele (such as Obsidian) or only needs a Mermaid-to-SVG export without a browser renderer.

When the target uses Mermaid.js and only `pele` is available locally, use it only for syntax checks and an approximate preview, and report `DEGRADED` for target visual proof: `pele` uses its own layout engine, CSS-variable theming instead of Mermaid themes, and no arbitrary HTML labels.

Inspect the produced image or live rendering, not only the source. A renderer error blocks completion; an output showing Mermaid's syntax-error graphic is a parse failure even when the command exited `0`. For raster exports to hosts that switch light/dark themes, use a solid background rather than `-b transparent`. A syntactically valid diagram with unreadable layout is still unfinished. Before or alongside visual inspection, check exported image dimensions (`sips`, `file`, or SVG `viewBox`): an extreme aspect ratio (longer side > 6–8× shorter side) usually signals a wrong `LR`/`TB` orientation unless the view is naturally elongated.

Distinguish `mmdc`/Puppeteer environment failures from Mermaid syntax errors: `mmdc --version` succeeds even without Chrome installed, and `Could not find Chrome` or container `--no-sandbox` crashes are setup failures—do not rewrite valid `.mmd` source to "fix" them. Note also that CLI `mmdc -t base` is invalid (`base` works in frontmatter/init; CLI `-t` accepts `default`, `dark`, `neutral`, or `forest`), and unresolved CSS variables in SVGs fail PNG rasterization (use concrete hex values when rasterizing).

For an editable handoff, retain the Mermaid source even when also exporting SVG, PNG, or PDF. For hosts that do not render fenced Mermaid reliably (Confluence, Word, PDF), pair the retained `.mmd` source with an exported PNG or SVG. When delivering to a plain-text terminal or when no Mermaid renderer is available (`DEGRADED`), a compact ASCII fallback may accompany the fenced source if the topology is simple enough to stay legible—never treat ASCII as visual proof. Do not send private diagram content to a public rendering service without authority. If no target-compatible parser and renderer are available, report `DEGRADED` and distinguish source review from rendered proof.
