# CranePM design principles

These principles derive from CranePM's governance (`GOVERNANCE.md` and `governance/*/GOVERNANCE.md`) and govern the spec (`SPEC.md`). Each is judgment; where a principle meets a natural seam, a guard holds it mechanically.

## Principles

| Slug | Principle | Guard |
| --- | --- | --- |
| engine-is-a-pure-function | **The engine is a pure function of state.** The same state and data date give the same schedule. The engine reads no files, network or clock; "now" arrives as the data date. | import-linter forbids the engine from importing I/O, `store` or `export`; a property test checks determinism. |
| dependencies-point-inward | **Dependencies point inward.** `domain` is used by every other layer; `engine` and `store` are used by `export` and `cli`; `export` is used by `cli`; nothing points back. | import-linter layers contract in CI. |
| behavior-extends-through-plug-in-points | **Behavior extends through plug-in points.** `Scheduler` and `Repository` are typed interfaces, and the scheduler's objective is where scheduling rules are added; a new behavior is a new implementation or objective term beside the existing ones. | Each change that adds a behavior names its plug-in point, a new implementation or an objective term beside the existing ones, in its commit's decision record; review checks the change against it. |
| frontend-contract-has-one-home | **The frontend contract has one home.** The schema in `contract/` is the contract: the export layer writes it and the frontend reads it, and the frontend's types derive from it. | Contract tests validate every written data file against the schema. |
| only-inputs-are-stored | **Each fact has one home.** Inputs are stored; derived values (successors, rollups, dates, float, critical flags) are computed every time. | A test checks that the persisted schema holds only input fields. |
| independent-oracles-show-correctness | **Correctness is shown by oracles independent of the implementation.** Invariants, metamorphic relations, hand-checked fixtures and benchmark instances. | Mutation testing on `engine`: a test counts once it has killed a mutant. |
| names-fit-the-reserved-vocabulary | **Names predict their content to anyone or any model reading them, and fit their siblings and the reserved vocabulary.** "Availability" is when a resource can work; "calendar view" is the combined output. | A lint check flags the bare identifier `calendar`. |

That each layer exposes only what the layer above needs is the working principle expose-what-the-layer-above-needs (`method/working-principles.md`); here its layers are the ones dependencies-point-inward names.

## Decisions the maintainer holds

A closed list, beside the kinds of the working principle human-holds-the-why. Which choices of these kinds are the maintainer's, and how each reaches him, are that principle's line and guard (`method/working-principles.md`); a decision's record names its kind by the token beside it.

- A change to the frontend contract once frozen (kind `contract`), to the frontend's look (kind `look`), or a view beyond those the spec lists (kind `view`).
- A change to the brand (kind `brand`): display name, descriptor, tagline, CLI shorthand or technical name (`brand/README.md`).
- A change to the meanings in the spec (kind `spec`): its domain model, resources and availability, scheduling behavior and architecture's layers. A default the spec names is not one: it may change in a commit that records why.
- A runtime dependency beyond the defaults (kind `dependency`).
- Anything that would require reading the previous backend's code (kind `backend`).
- Setting work aside or changing scope (kind `scope`): a new objective, or cancelling or deferring work. A task that serves an existing objective is an agent's to add or correct, with `cranepm add` and `cranepm edit`, placed under the goal it serves and traced; a task the found-work flow holds (`method/found-work.md`) waits for the maintainer's acceptance.

How a choice is traced is the decision method, `method/decision-method.md`, which traces it against the working principles, `method/working-principles.md`.
