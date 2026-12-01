# Napkin to Stack

Take a photo of a hand-drawn architecture sketch. A Strands agent reads it, writes a
CloudFormation template, checks it, shows you what it would create, and deploys it when
you say yes.

A 35-second demo is in [demo.mp4](demo.mp4). The waits on CloudFormation are sped up and labelled.

## Run the demo

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python app.py
```

Then open http://localhost:8790, pick a sketch and press **Build it**. Prefer a terminal?
`.venv/bin/python napkin.py samples/api-lambda-dynamodb.png --name demo` does the same there.

```bash
.venv/bin/python teardown.py
```

You need AWS credentials (`aws login`) with access to Amazon Bedrock and CloudFormation.
The region, AWS profile and model are constants at the top of `napkin.py`.

The page shows each step as it happens: the checks, the preview with **Deploy** and
**Not now** buttons, each resource as CloudFormation creates it, and the stack outputs.
It runs on your computer only (127.0.0.1).

After the first answer you stay in a chat. Ask for changes, such as "add a queue between
the API and the function", and you get a new change set to approve. Type `quit` to leave.

## How it works

One Strands agent (Claude on Amazon Bedrock, reading the image directly) with five tools:

| Tool | What it does |
|---|---|
| `validate_template` | Checks the template four ways: our resource allowlist, our security and cost rules, CloudFormation's `ValidateTemplate` API, and `cfn-lint`. Errors go back to the agent, which fixes them and tries again (5 attempts at most). |
| `preview_stack` | Saves the template to `out/<stack>.yaml` and creates a change set. Nothing is deployed. |
| `deploy_stack` | Executes the change set and returns the stack outputs. |
| `stack_status` | Status and outputs of a stack. |
| `delete_stack` | Deletes a stack. |

## Guardrails (in code, not only in the prompt)

- **A person approves every deploy.** `deploy_stack` refuses unless you pressed **Deploy** (or typed `y` at the
  `Deploy? [y/N]` prompt) for that exact change set. The model cannot approve itself.
- **Stack names always start with `napkin-`.** `delete_stack` refuses anything else.
- **Resource allowlist.** S3, DynamoDB (on-demand only), Lambda (inline code only), SQS,
  SNS, API Gateway HTTP APIs, and the IAM, permission and log resources they need. A
  template with anything else (VPC, NAT, RDS, EC2) is rejected, and the agent tells you
  what it left out.
- **Security rules.** No public S3 buckets and no IAM `Action: "*"`.
- **Validation cannot be skipped.** `preview_stack` runs the same checks again.
- **Every stack is tagged** `project=napkin-to-stack`, which is how `teardown.py` finds them.

## Files

- `napkin.py`: the agent, tools, guardrails and command line.
- `app.py` and `web/index.html`: the browser version. Python standard library only, no build step.
- `teardown.py`: deletes every stack this tool deployed, including any files in their S3 buckets.
- `samples/`: two test sketches. `make_samples.py` redraws them.
- `out/`: the generated templates.

## AWS services used

Amazon Bedrock (Claude), AWS CloudFormation (ValidateTemplate, change sets, stacks), and
in the stacks it builds: Lambda, API Gateway, DynamoDB, S3, SQS, SNS and IAM.
