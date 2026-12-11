# Brief: coherence, harmony, and the principles that build them

## Context
Interaction Surface Engineering (ISE) deliberately designs the shared surfaces through which humans
and AI work together — code, documents and instructions — so each contributes where it is strongest.
CranePM operationalizes these principles and develops them through evidence from their application.
When a decision reveals a limitation or conflict in the governing principles, bring the evidence
and proposed refinement to the human who holds authority over them, as step 3 of the decision
method specifies.

The interaction surface evolves with the capabilities of those working through it. As models
develop, responsibilities can move between the model and the surrounding system. Evidence from
their operation guides which mechanisms are retained, simplified, relocated or retired.

The same principles apply when knowledge and work pass between people.

## The structure, top down

The chart is the structure; each section below states what its part holds.

```mermaid
flowchart TD
    H(["The human who holds the work"]) -->|crafts| GOV["Governance: GOVERNANCE.md<br/>purpose, intent, objectives"]
    M(["The model: no authority of its own"]) -.->|derives from| GOV
    GOV -->|authority flows down| PR
    subgraph PR["Principles: judgment over how to compose"]
        direction TB
        subgraph SM["Seams: a guard holds who decides and when it is done"]
            direction TB
            WHY["human-holds-the-why<br/>guard: asked where the principles leave it open,<br/>marked for review where they settle it,<br/>asked first where it cannot be undone"]
            FITS["done-when-it-fits<br/>guard: acceptance criteria where they exist"]
        end
        subgraph G["Held by a guard"]
            direction TB
            HOME["one-home-per-idea<br/>guard: search for an existing home"]
            NAMES["names-predict-their-content<br/>guard: check it against its siblings and its readers"]
            PREDICT["each-layer-predicts-the-next<br/>guard: predict first, then record"]
            EXPOSE["expose-what-the-layer-above-needs<br/>guard: hold what it is for; the layer below adds the detail"]
            MIRROR["mirror-an-existing-form<br/>guard: name the form mirrored"]
            CHECK["claims-carry-their-check<br/>guard: the named check"]
            HOLDS["state-what-holds<br/>guard, tentative: name the positive"]
            HOME ~~~ NAMES ~~~ PREDICT ~~~ EXPOSE ~~~ MIRROR ~~~ CHECK ~~~ HOLDS
        end
        subgraph J["Judgment only"]
            DENSITY["density-not-line-count"]
        end
    end
    PR -->|authority flows down| DS["The design and the work"]
    DS --> COH["Coherence: checkable relations<br/>one home, layer transparency, fitting names, narrow layers"]
    COH --> HAR["Harmony: the parts fit<br/>the human's judgment, never a rule"]
```

### 1. The source: governance
Every surface is built for something. Its governance states what: the purpose it
serves, the intent behind it, and the objectives that show it working. Governance
is the top of the structure. Nothing derives it: the human who holds the work crafts it,
with their agent. A project's governance lives in `GOVERNANCE.md` at its repository root.

Authority flows from governance, through the principles, to the design. A design
is right when it follows from the governance by way of the principles. The human's
authority comes from crafting the governance and from human-holds-the-why, which brings the
decisions it names to the human. The model holds no authority of its own: its work
carries weight only as far as it derives from the governance and the principles.

### 2. The aim: harmony
Harmony is the quality of a design whose parts work together so naturally that the person using
it can direct their attention toward what they wish to accomplish. Coherence provides the
structural foundation for harmony; the human judges whether the whole achieves it. This judgment
belongs to the human rather than to a guard.

### 3. The property harmony rests on: coherence
Coherence names a family of checkable relations:
- Agreement across copies: each fact has one home, so no two copies can drift apart.
- Transparency across layers ("layer transparency"): what you learn at one layer correctly
  predicts what you find at the next one down.
- Names that predict their content to every reader and fit their siblings.
- Layers that expose only what the layer above needs.

### 4. The means: the principles, each with its guard
Principles are judgment and govern how to compose. Guards are binary rules that hold the seams:
who decides, and when the work is done. A principle with no natural seam says so rather than
getting an invented rule.

Each principle has a slug, the name it is cited by.

- one-home-per-idea. One home per idea. Every concept, claim, and convention lives in one place;
  all else points to it. Guard: search for an existing home before adding anything.
- names-predict-their-content. A name predicts its content to anyone or any model reading it,
  among its siblings. Judge a name among the names at its layer, as each of its readers takes it.
  A name only some of its readers take at its word is opaque to the rest, and a name pointing at
  the wrong thing is worse than an opaque one, because nothing flags it. Guard: check each new
  name against its siblings and against each reader; renames of user-facing names reach the
  human as human-holds-the-why's guard states.
- each-layer-predicts-the-next. Each layer predicts the next one down. Guard: write the
  prediction before looking, then record what was found.
- expose-what-the-layer-above-needs. Each layer exposes only what the layer above needs. Guard:
  each layer holds what it is for, and the layer below adds the detail; what a layer exposes is
  the seam.
- mirror-an-existing-form. Mirror an existing form before inventing one; repeat forms, never
  facts. Guard: name the form mirrored, or say why none fits.
- density-not-line-count. Density, not line count. A change counts only if it raises concepts
  per line. No guard: judgment (no defined measure yet).
- done-when-it-fits. Done when it fits. Stop once the work fits; more polish adds nothing and can
  break what was right. No guard: judgment, except where explicit acceptance criteria exist.
- human-holds-the-why. The human holds the why. The human decides the choices that express what
  the work means, and any action that cannot be undone; the agent decides the choices that only
  have to conform, where a principle's guard can check them. A decision of the human's names its
  kind by a token: what the work means (kind `meaning`), how it speaks (kind `voice`), its scope
  (kind `scope`), the status of what it claims (kind `claim`), the names (kind `name`) and formats
  (kind `format`) through which readers take its meaning, what its results say (kind `results`),
  and an action that cannot be undone (kind `irreversible`), because it leaves the machine or
  version control cannot restore it. Guard: each reaches the human, asked where the
  governing principles leave it open, and taken and marked for the human's review where they
  settle it. An action that cannot be undone is asked before it is taken, since review can
  revise only what can be restored.
- claims-carry-their-check. A claim carries its check. Every statement about state names the
  command that re-derives it; every "found none" carries a positive control proving the check
  could have found something, and every find a negative control proving the check stays quiet
  where there is nothing to find. A check's result states what it covered, as well as what it
  found. Guard: the named check itself.
- state-what-holds. Positive form: state what holds, rather than what to avoid. Guard
  (tentative; may be judgment with no natural seam): a statement in prohibition form names the
  positive it protects.
