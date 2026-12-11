```{include} ../method/decision-method.md
```

## Trace a decision with Claude Code

The decision method gives agents a common way to derive choices from governance. The
`/cranepm:trace-decision` skill applies that method explicitly to a particular choice, making the
grounds of the decision available for inspection and subsequent work. Use it to examine whether
the choice needs additional evidence, can be derived from existing grounds or requires your
judgment. A question returned to you includes the alternatives and the recommendation, so you
can address what remains unsettled rather than repeat the investigation.

In a project repository, you can ask in plain language:

```text
Trace this decision from governance down.
```

Or invoke the skill directly:

```text
/cranepm:trace-decision
```

Name a particular choice after the skill name, or let it use the choice currently under
discussion. For example, when deciding how to represent a project's results, ask whether to
extend the existing results file or create a separate one. The skill finds the governing
statements and principles, reads the evidence and weighs the alternatives in the context of
that work.

The report leads with the outcome and the files read, quotes the governance statement the
choice serves, gives the reasoning and evidence, compares the alternatives, and explains
who decides and what happens next. Where the principles settle a choice that only needs to
conform, the agent takes it. A human-authority choice settled by the principles is taken for
review if reversible; an open or irreversible human-authority choice is brought to you for
a decision before it is taken. A missing ground or governance gap follows the decision method
above.

When a decision is carried into the work, the trace goes into the commit that makes the
change or the repository's designated decision log. In an onboarded CranePM repository, the
commit hook checks the form of a recorded trace. A report of an open question or a choice
outside the work need not change any file. The record gives subsequent sessions the grounds
for understanding the choice; the content of the settled decision belongs in the work itself.

See [Commits report progress](onboard.md#commits-report-progress) for the decision trailers
and how `cranepm reviews` brings decisions back to you.
