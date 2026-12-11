# Evaluating CranePM

CranePM connects human purpose and judgment to the planning and execution of work. Evaluation asks how the mechanisms of that architecture behave and how effectively the architecture serves its governing purposes.

## Research questions

| Domain | Question |
| --- | --- |
| Planning | How effectively does CranePM allocate finite time and capacity across work? |
| Governance and judgment | How consistently do agents derive decisions from the same governance and state, and carry human intent into the work? |
| Delegation and oversight | How reliably do agents distinguish choices they can settle, choices requiring investigation and choices needing human judgment? |
| Execution | How reliably does ready work proceed within established boundaries and reach the plan as completed work? |
| Continuity | How effectively do fresh sessions resume work using its recorded state and settled decisions? |
| Human attention | How does the attention needed to direct delegated work change as the grounds for decisions accumulate? |

These questions follow from the [governance](governance.md) and the architecture described in [Why CranePM](why.md).

Structured decision records provide a basis for studying how work develops. An evaluator can
relate a recorded choice to the governance as it stood at the time, the alternatives and evidence
considered, the resulting changes and subsequent review. Independent re-traces can test whether
the same grounds lead to the same decision. Linked revisions and acceptances help examine how
human judgment shapes delegated work over time. The history supplies evidence for these
investigations; the evaluation determines what that evidence establishes.

### Relation to AI oversight research

CranePM studies delegation at the system level: how an agent exercises judgment in sustained
work under human authority. Research on [learning to defer](https://arxiv.org/abs/2006.01862)
examines when a predictor should defer to an expert; [scalable oversight](https://www.anthropic.com/research/measuring-progress-on-scalable-oversight-for-large-language-models)
asks how humans can supervise increasingly capable systems; [process supervision](https://openai.com/index/improving-mathematical-reasoning-with-process-supervision/)
uses feedback on intermediate steps to train models. CranePM addresses complementary questions
by making decision authority, evidence, escalation and review explicit in the environment where
agents work.

Its decision records support experiments on unnecessary or missed escalation, independent
re-tracing, recurring corrections and the human attention needed as settled knowledge accumulates.
Evaluating missed escalation also requires independent examination of work that was not traced.
A further research opportunity is to construct independently evaluated examples of decision
routing from the records and human revisions, for comparing models or studying training methods.
The records describe the grounds reported for a decision; evaluating those grounds is distinct
from observing a model's internal reasoning.

## Evidence today

[Validation](validation.md) reports the quality and speed of schedules on standard benchmark problems, generated plans and the maintainer's real plan. These results establish scheduling performance under the stated conditions. The implementation also supplies testable mechanisms for governing execution: task-to-objective references, task-linked commits, integration checks and agent controls.

The decision method instructs agents how to reason from governance. The commit hook checks the form of a decision record when one is present; it does not verify that every choice was traced or that the reasoning is sound. Configured execution controls depend on the integration and settings described in the [execution guide](onboard.md#sessions-start-from-the-project). Evaluating decision reproducibility, preservation of intent and the effect on human attention requires evidence from the work itself, in addition to tests of these mechanisms.

## Interpreting evidence

The level of a statement determines the evidence that supports it.

| Kind of claim | What supports it |
| --- | --- |
| Governing purpose | The outcomes the governance says the system exists to serve. |
| Architectural commitment | A principle or design choice intended to serve that purpose. |
| Implemented capability | Software and its checks, with the conditions under which the capability holds. |
| Observed behavior | A dated observation, with its sample and circumstances. |
| Demonstrated outcome | A measured effect against a comparison, with the bounds of that evidence. |

Implemented capabilities are distinguished as **enforced** when a command or hook refuses a forbidden action, **configured** when enforcement depends on a named setting, platform or integration, and **instructed** when an agent is directed to act in a certain way. These distinctions establish the basis for evaluating the architecture.
