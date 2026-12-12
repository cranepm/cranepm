# Why CranePM

The value of work lies in what it accomplishes. As more work is entrusted to AI, the challenge is to carry your intent into the finished work without requiring your attention at every step.

CranePM makes the grounds of human judgment available to agents in a persistent framework. Governance expresses what the work is for; the decision method puts those grounds to work in choices; planning and execution carry the choices into action. The architecture is designed to let you delegate the exercise of judgment while retaining authority over the work.

## Purpose governs the work

Each project establishes what it exists to accomplish: its purpose, intent and objectives. Each task names an objective of its project; CranePM checks those references when it reads or changes the plan. Projects form a tree, and each project's governance is written so that its more specific purpose serves the work above it. [Write your governance](governance.md) explains how this structure gives decisions their grounds.

## Authority is distinct from capability

You hold authority over what the work means. An agent may have the capability to make a choice while lacking the authority to settle it. Conversely, a choice may require more evidence, which the agent can obtain without your attention. CranePM's decision method distinguishes these questions: it directs agents to derive choices from governance, principles and evidence, investigate what is not yet known and determine whose judgment the choice requires. Where a choice only needs to conform to established principles, the method directs the agent to take it. Where a choice belongs to you, it directs the agent to take it for your review if the principles settle it, or ask you if they leave it open. An irreversible action is asked about before it is taken. A conflict between your answer and the governance returns for resolution, rather than making either the answer or the governance disappear.

```mermaid
---
config: {"flowchart": {"nodeSpacing": 15, "padding": 8}}
---
flowchart TD
    Q["1 choice-arises<br/>Choice arises in the work"] --> G["2 serves-governance<br/>Trace to governance, principles and evidence"]
    G --> B{"4 grounded<br/>Grounds and principles settle the choice?"}
    B -->|No grounds| O["4 grounded<br/>Record open question"]
    B -->|Governance or principle gap| H["3 governing-principles<br/>Human settles the gap"]
    B -->|Alternatives can be weighed| A{"7 who-decides<br/>Whose decision?"}
    A -->|Only has to conform| T["7 who-decides<br/>Agent takes the choice"]
    A -->|Yours, settled by the principles and reversible| R["7 who-decides<br/>Take for human review"]
    A -->|Yours, left open or irreversible| U["7 who-decides<br/>Ask the human"]
    H --> G
    U --> X["7 who-decides<br/>Re-trace the answer"]
    X -->|Conflict| U
    X -->|Agrees| T
    R --> T
    R -.->|Revision at review| X
    T --> V["8 carried<br/>Carry into work, check, record decision"]
    V -.->|Later choice draws on settled content| G
    click Q href "decision-method.html#choice-arises" "1 choice-arises: Choice arises in the work"
    click G href "decision-method.html#serves-governance" "2 serves-governance: Trace to governance, principles and evidence"
    click B href "decision-method.html#grounded" "4 grounded: Grounds and principles settle the choice?"
    click O href "decision-method.html#grounded" "4 grounded: Record open question"
    click H href "decision-method.html#governing-principles" "3 governing-principles: Human settles the gap"
    click A href "decision-method.html#who-decides" "7 who-decides: Whose decision?"
    click T href "decision-method.html#who-decides" "7 who-decides: Agent takes the choice"
    click R href "decision-method.html#who-decides" "7 who-decides: Take for human review"
    click U href "decision-method.html#who-decides" "7 who-decides: Ask the human"
    click X href "decision-method.html#who-decides" "7 who-decides: Re-trace the answer"
    click V href "decision-method.html#carried" "8 carried: Carry into work, check, record decision"
```

The diagram follows the reasoning method agents are instructed to apply; click a step to read the section of the method that explains it. The [decision method](decision-method.md) gives the complete flow, including the criteria for finishing work. The grounds, weighed alternatives and recommendation accompany a question to you, so you can focus on the judgment the agent cannot settle. Decision records preserve the reasoning for review; [Evaluating CranePM](claims.md) explains how those records and their checks support evaluation.

## Execution fits real resources

Governed work still has to fit the time and resources available. CranePM schedules tasks against human availability, agent capacity, dependencies and deadlines. Working hours, recurring commitments and availability exceptions let you represent work and life on one timeline. Budget tracking complements the time-based schedule by reporting expenditure and overruns.

The schedule establishes which tasks can start and when. It is distinct from the reasoning that establishes what those tasks mean and from the checks that govern how their work is carried out. [Configure](configure.md) describes the inputs currently supported; [Try the example](example.md) shows how to interpret the schedule.

```mermaid
flowchart TD
    P["Governance and task plan"] --> S["Schedule: time, capacity, dependencies, deadlines"]
    S --> B["Task brief and claimed run"]
    B --> W["Lead or configured session dispatches worker"]
    W --> D["Worker carries task in its worktree"]
    D --> C["Decisions and work recorded in commits"]
    D --> F{"Additional work found?"}
    F -->|In scope| P
    F -->|Outside its task's scope or hours cap| H["Wait for human acceptance"]
    H -->|Accepted| P
    C --> M{"Branch integration check"}
    M -->|Pass| L["Land on main and record completion"]
    M -->|Fail| D
    L --> P
    click P href "plan.html#projects-groups-and-tasks" "Governance and task plan"
    click S href "example.html#what-the-schedule-promises" "Schedule: time, capacity, dependencies, deadlines"
    click B href "onboard.html#sessions-start-from-the-project" "Task brief and claimed run"
    click W href "onboard.html#sessions-start-from-the-project" "Lead or configured session dispatches worker"
    click D href "onboard.html#sessions-start-from-the-project" "Worker carries task in its worktree"
    click C href "onboard.html#commits-report-progress" "Decisions and work recorded in commits"
    click F href "found-work.html#in-scope" "Additional work found?"
    click H href "found-work.html#the-run-s-record" "Wait for human acceptance"
    click M href "onboard.html#sessions-start-from-the-project" "Branch integration check"
    click L href "onboard.html#sessions-start-from-the-project" "Land on main and record completion"
```

The diagram shows the current Claude Code execution architecture; click a step to read the section that explains it. Dispatch and the shell write boundary require their respective configuration; worker tests before handoff are instructed, while the integration check can refuse a merge. The [execution guide](onboard.md#sessions-start-from-the-project) describes the controls, including stop and halt, and their limits.

## Continuity resides in the work

The plan and the files of each project carry the state of the work. A session in an onboarded place can obtain its project's context and a task's work order. Task commits record progress; decision records, governance and project files preserve what has been settled. A later session can read this state instead of relying on the previous conversation. This makes the work itself the handoff between sessions, with the objective that a fresh session can take up the next step without re-deriving what was settled.

## Decisions are traceable through the work

CranePM connects decisions to the work they produce through structured Git commits. The
decision record names the objective served, the governing principles, the evidence, the
alternatives weighed and the reason for the choice. It identifies the version of the
governance statement from which the choice derives. Linked records show how a decision
was revised, accepted by the human or confirmed by an independent re-trace. Task references
connect those decisions to the plan.

This makes the history of the work a record of how it was directed and developed. You
can examine what changed, why it changed and which judgments shaped it, without needing
the conversation that produced each recorded decision. The [decision tracing guide](decision-method.md#trace-a-decision-with-claude-code)
explains how a trace is made, and [Commits report progress](onboard.md#commits-report-progress)
explains the structure of the records and how to review them.

## Settled decisions inform subsequent decisions

Under the decision method, a settled choice becomes part of the work; its recorded reasoning helps later sessions find and understand what was decided. A review that reveals a gap in governance or a principle can lead you to refine that framework, benefiting a class of future decisions rather than just the current one. This is how oversight can become cumulative: each contribution of human judgment can establish grounds for subsequent work. CranePM is designed to extend what can be delegated as those grounds accumulate, while preserving your authority over their meaning.

## Attention returns to the purpose

CranePM is built so that what you intend carries through to the finished work and working with AI costs you less of your attention over time. The contribution is the connection between governance, reasoning, planning, execution and persistent knowledge: you direct the work by establishing what matters and the grounds for choices, not by supplying every step of its execution. [Evaluating CranePM](claims.md) sets out the questions this architecture makes possible to investigate; [Validation](validation.md) reports the scheduling evidence.
