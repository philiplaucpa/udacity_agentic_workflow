# Agentic Workflow for Project Management

This project builds a library of reusable AI agents (Phase 1) and combines them into an agentic workflow (Phase 2). The workflow turns a product specification, an **Email Router** system, into a complete project plan: user stories, product features and engineering tasks.

All agents use OpenAI's `gpt-4.1-mini` for chat and `text-embedding-3-large` for routing.

## Project structure

```
starter/
├── phase_1/
│   ├── workflow_agents/
│   │   └── base_agents.py              # All agent classes
│   ├── direct_prompt_agent.py          # One test script per agent
│   ├── augmented_prompt_agent.py
│   ├── knowledge_augmented_prompt_agent.py
│   ├── rag_knowledge_prompt_agent.py
│   ├── evaluation_agent.py
│   ├── routing_agent.py
│   └── action_planning_agent.py
└── phase_2/
    ├── workflow_agents/
    │   └── base_agents.py              # Copy of the Phase 1 file
    ├── agentic_workflow.py             # The project management workflow
    └── Product-Spec-Email-Router.txt   # Input product specification
```

The Phase 2 `base_agents.py` is a copy of the Phase 1 file, not a move, so the Phase 1 test scripts still run. After changing the Phase 1 file, copy it again.

## Phase 1: the agent library

| Agent | What it does |
|---|---|
| `DirectPromptAgent` | Sends the prompt straight to the model, with no system prompt. |
| `AugmentedPromptAgent` | Answers in a given persona. |
| `KnowledgeAugmentedPromptAgent` | Answers in a persona, using only the knowledge it is given and not the model's own. |
| `RAGKnowledgePromptAgent` | Splits a document into chunks, embeds them and answers from the most relevant chunk (provided by the course). |
| `EvaluationAgent` | Checks a worker agent's answer against criteria and sends back corrections until the answer passes or a maximum number of rounds is reached. Returns `final_response`, `evaluation` and `iterations`. |
| `RoutingAgent` | Embeds the prompt and each agent's description, then sends the prompt to the agent with the highest similarity score. |
| `ActionPlanningAgent` | Turns a request into a clean list of steps, using its knowledge. |

Each agent receives the OpenAI API key when it is created and passes it to its OpenAI client.

## Phase 2: the workflow

`agentic_workflow.py` runs these stages:

1. **Plan:** the action planning agent breaks the workflow prompt into steps.
2. **Route:** the routing agent sends each step to one of three roles:
   - **Product Manager** writes user stories.
   - **Program Manager** groups the stories into product features.
   - **Development Engineer** defines engineering tasks.
3. **Check:** each role's answer is checked by its own evaluation agent, which loops with corrections until the answer follows the required format.
4. **Assemble:** the results are combined into one project plan with a section for user stories, product features and engineering tasks.
5. **Export:** the steps are saved to an Excel file.

## Additions beyond the starter code

### Structured prompts
Every agent's knowledge and every evaluator's persona follow the same five-part structure:

- **[Role]:** the persona the model adopts.
- **[Task]:** the specific instruction.
- **[Output Format]:** the exact shape of the answer, matching the evaluator's criteria.
- **[Examples]:** a sample question and answer, using a different product so the model copies the format, not the content.
- **[Context]:** the information needed for the task, such as the product spec.

The evaluation criteria strings are kept exactly as the project requires. The structure goes into the evaluator's persona instead, which also makes sure every verdict starts with "Yes" or "No".

### Product spec for every role
In the starter code, only the Product Manager saw the product spec, so the Program Manager and Development Engineer produced generic features and tasks, such as login screens. All three roles now receive the spec as context, so every section of the plan is about the Email Router.

### Routing descriptions in docstrings
Each role's routing description is the docstring of its support function. The routes are built after the functions and read each description with `inspect.getdoc()`, so the text lives in one place. Keep each docstring to just the description, because the router embeds that text.

### Steps run in parallel
The workflow steps run in a thread pool (`MAX_WORKERS = 3`, to stay under OpenAI rate limits), so the plan is produced faster than one step at a time.

- Each step's printed log is collected separately and shown as one block when the step finishes, so logs from different steps never mix.
- Each route returns its plan section together with its result, instead of using a shared variable that threads could overwrite.
- Results are put back in step order before the plan is assembled.

### Readable output
Separator lines frame each step, each step's result and each section of the combined plan. Each entry in the plan names the step it came from.

### Excel export
Each run saves `project_plan_<date>_<time>.xlsx` next to the script. Its **Steps** sheet has one row per step, with the columns Step #, Step, Section and Result. Columns are sized for reading, text wraps and the header row stays visible. The time in the file name means a new run never overwrites an earlier file. Git ignores these files.

## How to run

1. Create a virtual environment and install the requirements, from the project folder:
   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   Use Python 3.11: `pandas==2.2.3` has no prebuilt package for newer versions on Windows.

2. Set your OpenAI API key, either as the `OPENAI_API_KEY` environment variable or in a `.env` file in the project folder. Git ignores `.env`.

3. Run the Phase 1 tests from inside `starter/phase_1`, for example:
   ```powershell
   python direct_prompt_agent.py
   ```

4. Run the workflow from inside `starter/phase_2`:
   ```powershell
   python agentic_workflow.py
   ```

**Windows note:** if a run fails with "An Application Control policy has blocked this file" while loading `jiter`, install an older release with `pip install jiter==0.9.0`. Windows Smart App Control can block newer releases of this library.
