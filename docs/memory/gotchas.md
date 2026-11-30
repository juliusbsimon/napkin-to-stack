# Gotchas

### strands-agents-tools 0.9.0 removed calculator and current_time
2026-11-30. Importing either from `strands_tools` raises ImportError. Write small `@tool`
functions instead; this project does not install `strands-agents-tools` at all.

### `aws login` credentials need botocore[crt] in Python
2026-11-30. boto3 raises MissingDependencyException when the only credentials are an
`aws login` session. `botocore[crt]` is in requirements.txt for that reason.

### Passing an image to a Strands agent (1.68)
2026-11-30. Call the agent with a list of content blocks:
`agent([{"image": {"format": "png", "source": {"bytes": data}}}, {"text": "..."}])`.
Formats: png, jpeg, gif, webp ("jpg" must be sent as "jpeg").

### Lambda log groups outlive the stack
2026-11-30. Lambda creates `/aws/lambda/<function>` on first invoke, outside the stack, so
teardown.py leaves it behind unless the template declares an AWS::Logs::LogGroup.

### Previewed-only stacks are invisible to describe_stacks
2026-11-30. A CREATE change set that is never executed leaves a stack in REVIEW_IN_PROGRESS.
`describe_stacks` without a name does not list it and it has no tags yet, so teardown.py
also finds these through `list_stacks` with that status filter and the `napkin-` prefix.
