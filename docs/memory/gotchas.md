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

### Previewed-only stacks are invisible to describe_stacks
2026-11-30. A CREATE change set that is never executed leaves a stack in REVIEW_IN_PROGRESS.
`describe_stacks` without a name does not list it and it has no tags yet, so teardown.py
also finds these through `list_stacks` with that status filter and the `napkin-` prefix.

### A bucket with files blocks stack deletion
2026-11-30. CloudFormation leaves the stack in DELETE_FAILED when one of its S3 buckets holds
objects. teardown.py empties each stack's buckets (objects and versions) before deleting.
The agent's `delete_stack` tool does not empty buckets; it reports the failure instead.

### Phone photos must be shrunk before Bedrock
2026-11-30. Bedrock rejects images over about 3.75 MB. `prepare_image` in napkin.py turns every
upload into an upright JPEG no larger than 1568px, for both the command line and the web app.

### Streaming a Strands agent into a page
2026-11-30. `Agent(callback_handler=fn)`: `fn(**kw)` gets text in `kw["data"]` and tool starts in
`kw["current_tool_use"]` (repeated while the input streams, so dedupe on `toolUseId`). app.py
runs the agent in a thread and the page polls `/api/events`.
