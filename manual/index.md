# CranePM

*Clarity by design. Freedom in motion.*

CranePM plans your work so that every task carries the reason it exists. Each project states its
purpose, intent and objectives in a `GOVERNANCE.md`, and every task names the objective it serves.
CranePM schedules the tasks on the hours you and your AI agents can actually work, and shows the plan in
a dashboard on your own machine.

It is for a person who runs many projects at once, with AI agents doing part of the work. An agent
session started in a project's folder asks `cranepm brief --here` what the folder is part of and which
tasks are open; the agent's commits name their task and report its progress back to CranePM on their own.

Everything runs locally: your plan is two plain files in a folder of your own.

How good CranePM's schedules are, and how fast it gives them, is in [Validation](validation.md): the
results of its benchmarks, with the machine and versions they ran on.

```{toctree}
:maxdepth: 2

install
example
start
governance
configure
plan
onboard
views
commands
validation
working-principles
decision-method
contribute
```

## Cite CranePM

```{include} ../README.md
:start-after: <!-- The manual includes the citation text from here to its end (manual/index.md). -->
:end-before: <!-- The citation text the manual includes ends here. -->
```
