# agentic_workflow.py

# TODO: 1 - Import the following agents: ActionPlanningAgent, KnowledgeAugmentedPromptAgent, EvaluationAgent, RoutingAgent from the workflow_agents.base_agents module
from workflow_agents.base_agents import (
    ActionPlanningAgent,
    KnowledgeAugmentedPromptAgent,
    EvaluationAgent,
    RoutingAgent,
)

import os
import sys
import inspect
import io
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import pandas as pd
from openpyxl.styles import Alignment
from dotenv import load_dotenv

# TODO: 2 - Load the OpenAI key into a variable called openai_api_key
load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")

# load the product spec
# TODO: 3 - Load the product spec document Product-Spec-Email-Router.txt into a variable called product_spec
spec_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Product-Spec-Email-Router.txt")
with open(spec_path, "r", encoding="utf-8") as f:
    product_spec = f.read()

# Instantiate all the agents

# Action Planning Agent
knowledge_action_planning = (
    "[Role]: Act as a technical project planner who turns a product request into an ordered "
    "list of workflow steps for a product development team.\n"
    "[Task]: Break the user's request into the steps needed to produce a development plan. "
    "Each step must be a single action that one role can complete on its own: "
    "the Product Manager writes user stories, the Program Manager groups stories into features, "
    "and the Development Engineer defines engineering tasks.\n"
    "[Output Format]: A numbered list in plain text, one short step per line, in the order the "
    "work must be done. No headings, no introduction, no explanations, no blank lines.\n"
    "[Examples]:\n"
    "Q: Produce a development plan for a to-do list app.\n"
    "A:\n"
    "1. Identify the personas who will use the to-do list app.\n"
    "2. Write user stories for each persona describing an action and a desired outcome.\n"
    "3. Group related user stories into product features.\n"
    "4. Define the engineering tasks required to implement each user story.\n"
    "[Context]: Stories are defined from a product spec by identifying a persona, an action, "
    "and a desired outcome for each story. Each story represents a specific functionality of "
    "the product described in the specification. Features are defined by grouping related user "
    "stories. Tasks are defined for each story and represent the engineering work required to "
    "develop the product. A development plan for a product contains all these components."
)
# TODO: 4 - Instantiate an action_planning_agent using the 'knowledge_action_planning'
action_planning_agent = ActionPlanningAgent(openai_api_key, knowledge_action_planning)

# Product Manager - Knowledge Augmented Prompt Agent
persona_product_manager = "You are a Product Manager, you are responsible for defining the user stories for a product."
knowledge_product_manager = (
    "[Role]: Act as a Product Manager who writes user stories from a product specification.\n"
    "[Task]: Write several user stories for the product spec below, where the personas are the "
    "different users of the product. Stories are defined by writing sentences with a persona, "
    "an action, and a desired outcome.\n"
    "[Output Format]: A plain-text list with one user story per line. Every sentence always starts "
    "with \"As a\" and follows exactly this structure: "
    "As a [type of user], I want [an action or feature] so that [benefit/value]. "
    "No headings, no numbering, no introduction, no explanations.\n"
    "[Examples]:\n"
    "Q: Write user stories for a to-do list app.\n"
    "A:\n"
    "As a busy professional, I want to set due dates on tasks so that I never miss a deadline.\n"
    "As a team lead, I want to assign tasks to team members so that everyone knows their responsibilities.\n"
    "[Context]: The product specification:\n"
    # TODO: 5 - Complete this knowledge string by appending the product_spec loaded in TODO 3
    + product_spec
)
# TODO: 6 - Instantiate a product_manager_knowledge_agent using 'persona_product_manager' and the completed 'knowledge_product_manager'
product_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_product_manager, knowledge_product_manager
)

# Product Manager - Evaluation Agent
# TODO: 7 - Define the persona and evaluation criteria for a Product Manager evaluation agent and instantiate it as product_manager_evaluation_agent. This agent will evaluate the product_manager_knowledge_agent.
# The evaluation_criteria must be the full string:
#                      "The answer should be stories that follow the following structure: " \
#                      "As a [type of user], I want [an action or feature] so that [benefit/value]."
# Pass product_manager_knowledge_agent as the agent_to_evaluate parameter.
persona_product_manager_eval = (
    "[Role]: You are an evaluation agent that checks the answers of other worker agents, "
    "specifically user stories written by a Product Manager.\n"
    "[Task]: Judge whether the worker's answer meets the given criteria. When asked for "
    "instructions to fix an answer, give short, specific corrections that keep the content valid.\n"
    "[Output Format]: When judging, start your reply with exactly \"Yes\" or \"No\", followed by a "
    "brief reason. When giving fix instructions, use a short plain-text list.\n"
    "[Examples]:\n"
    "Q: Does \"Users should be able to log in.\" meet the criteria?\n"
    "A: No. It is not written as \"As a [type of user], I want [an action or feature] so that [benefit/value].\"\n"
    "Q: Does \"As a shopper, I want to save items to a wishlist so that I can buy them later.\" meet the criteria?\n"
    "A: Yes. It names the user, the action and the benefit in the required structure.\n"
    "[Context]: Every user story in the answer must follow the required structure; "
    "one non-conforming line means the answer does not meet the criteria."
)
# Kept word for word: TODO 7 requires this exact criteria string.
evaluation_criteria_product_manager = (
    "The answer should be stories that follow the following structure: "
    "As a [type of user], I want [an action or feature] so that [benefit/value]."
)
product_manager_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_product_manager_eval,
    evaluation_criteria_product_manager,
    product_manager_knowledge_agent,
    10,
)

# Program Manager - Knowledge Augmented Prompt Agent
persona_program_manager = "You are a Program Manager, you are responsible for defining the features for a product."
knowledge_program_manager = (
    "[Role]: Act as a Program Manager who defines the features of a product.\n"
    "[Task]: Define the product features for the product spec below. Features of a product are "
    "defined by organizing similar user stories into cohesive groups.\n"
    "[Output Format]: A plain-text list of features. Each feature uses exactly these four labelled "
    "lines, with a blank line between features:\n"
    "Feature Name: A clear, concise title that identifies the capability\n"
    "Description: A brief explanation of what the feature does and its purpose\n"
    "Key Functionality: The specific capabilities or actions the feature provides\n"
    "User Benefit: How this feature creates value for the user\n"
    "No headings, no introduction, no explanations outside the features.\n"
    "[Examples]:\n"
    "Q: Define the features for a to-do list app.\n"
    "A:\n"
    "Feature Name: Task Scheduling\n"
    "Description: Lets users set due dates and reminders on tasks.\n"
    "Key Functionality: Add due dates, set reminders, view tasks by date.\n"
    "User Benefit: Users never miss a deadline.\n"
    "[Context]: The product specification:\n"
    + product_spec
)
# Instantiate a program_manager_knowledge_agent using 'persona_program_manager' and 'knowledge_program_manager'
# (This is a necessary step before TODO 8. Students should add the instantiation code here.)
program_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_program_manager, knowledge_program_manager
)

# Program Manager - Evaluation Agent
persona_program_manager_eval = (
    "[Role]: You are an evaluation agent that checks the answers of other worker agents, "
    "specifically product features written by a Program Manager.\n"
    "[Task]: Judge whether the worker's answer meets the given criteria. When asked for "
    "instructions to fix an answer, give short, specific corrections that keep the content valid.\n"
    "[Output Format]: When judging, start your reply with exactly \"Yes\" or \"No\", followed by a "
    "brief reason. When giving fix instructions, use a short plain-text list.\n"
    "[Examples]:\n"
    "Q: Does \"Feature: Reminders - users get notified about tasks.\" meet the criteria?\n"
    "A: No. It does not use the four labelled lines: Feature Name, Description, Key Functionality, User Benefit.\n"
    "Q: Does \"Feature Name: Task Scheduling\\nDescription: Lets users set due dates.\\n"
    "Key Functionality: Add due dates and reminders.\\nUser Benefit: Users never miss a deadline.\" "
    "meet the criteria?\n"
    "A: Yes. It has all four labelled lines with meaningful content.\n"
    "[Context]: Every feature in the answer must include all four labelled lines; "
    "one incomplete feature means the answer does not meet the criteria."
)

# TODO: 8 - Instantiate a program_manager_evaluation_agent using 'persona_program_manager_eval' and the evaluation criteria below.
#                      "The answer should be product features that follow the following structure: " \
#                      "Feature Name: A clear, concise title that identifies the capability\n" \
#                      "Description: A brief explanation of what the feature does and its purpose\n" \
#                      "Key Functionality: The specific capabilities or actions the feature provides\n" \
#                      "User Benefit: How this feature creates value for the user"
# Pass program_manager_knowledge_agent as the agent_to_evaluate parameter.
# Kept word for word: TODO 8 requires this exact criteria string.
evaluation_criteria_program_manager = (
    "The answer should be product features that follow the following structure: "
    "Feature Name: A clear, concise title that identifies the capability\n"
    "Description: A brief explanation of what the feature does and its purpose\n"
    "Key Functionality: The specific capabilities or actions the feature provides\n"
    "User Benefit: How this feature creates value for the user"
)
program_manager_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_program_manager_eval,
    evaluation_criteria_program_manager,
    program_manager_knowledge_agent,
    10,
)

# Development Engineer - Knowledge Augmented Prompt Agent
persona_dev_engineer = "You are a Development Engineer, you are responsible for defining the development tasks for a product."
knowledge_dev_engineer = (
    "[Role]: Act as a Development Engineer who defines the development tasks for a product.\n"
    "[Task]: Define the engineering tasks needed to build the product in the spec below. "
    "Development tasks are defined by identifying what needs to be built to implement each user story.\n"
    "[Output Format]: A plain-text list of tasks. Each task uses exactly these seven labelled "
    "lines, with a blank line between tasks:\n"
    "Task ID: A unique identifier for tracking purposes\n"
    "Task Title: Brief description of the specific development work\n"
    "Related User Story: Reference to the parent user story\n"
    "Description: Detailed explanation of the technical work required\n"
    "Acceptance Criteria: Specific requirements that must be met for completion\n"
    "Estimated Effort: Time or complexity estimation\n"
    "Dependencies: Any tasks that must be completed first\n"
    "No headings, no introduction, no explanations outside the tasks.\n"
    "[Examples]:\n"
    "Q: Define the development tasks for a to-do list app.\n"
    "A:\n"
    "Task ID: T1\n"
    "Task Title: Build due date picker\n"
    "Related User Story: As a busy professional, I want to set due dates on tasks so that I never miss a deadline.\n"
    "Description: Add a date picker to the task form and store the due date with each task.\n"
    "Acceptance Criteria: Users can pick, change and clear a due date; the date is saved and shown on the task.\n"
    "Estimated Effort: 1 day\n"
    "Dependencies: None\n"
    "[Context]: The product specification:\n"
    + product_spec
)
# Instantiate a development_engineer_knowledge_agent using 'persona_dev_engineer' and 'knowledge_dev_engineer'
# (This is a necessary step before TODO 9. Students should add the instantiation code here.)
development_engineer_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_dev_engineer, knowledge_dev_engineer
)

# Development Engineer - Evaluation Agent
persona_dev_engineer_eval = (
    "[Role]: You are an evaluation agent that checks the answers of other worker agents, "
    "specifically development tasks written by a Development Engineer.\n"
    "[Task]: Judge whether the worker's answer meets the given criteria. When asked for "
    "instructions to fix an answer, give short, specific corrections that keep the content valid.\n"
    "[Output Format]: When judging, start your reply with exactly \"Yes\" or \"No\", followed by a "
    "brief reason. When giving fix instructions, use a short plain-text list.\n"
    "[Examples]:\n"
    "Q: Does \"T1 - Build login page (2 days)\" meet the criteria?\n"
    "A: No. It does not use the seven labelled lines: Task ID, Task Title, Related User Story, "
    "Description, Acceptance Criteria, Estimated Effort, Dependencies.\n"
    "Q: Does a task with all seven labelled lines, each with meaningful content, meet the criteria?\n"
    "A: Yes. It follows the exact structure.\n"
    "[Context]: Every task in the answer must include all seven labelled lines with the exact "
    "label names; one incomplete task means the answer does not meet the criteria."
)
# TODO: 9 - Instantiate a development_engineer_evaluation_agent using 'persona_dev_engineer_eval' and the evaluation criteria below.
#                      "The answer should be tasks following this exact structure: " \
#                      "Task ID: A unique identifier for tracking purposes\n" \
#                      "Task Title: Brief description of the specific development work\n" \
#                      "Related User Story: Reference to the parent user story\n" \
#                      "Description: Detailed explanation of the technical work required\n" \
#                      "Acceptance Criteria: Specific requirements that must be met for completion\n" \
#                      "Estimated Effort: Time or complexity estimation\n" \
#                      "Dependencies: Any tasks that must be completed first"
# Pass development_engineer_knowledge_agent as the agent_to_evaluate parameter.
# Kept word for word: TODO 9 requires this exact criteria string.
evaluation_criteria_dev_engineer = (
    "The answer should be tasks following this exact structure: "
    "Task ID: A unique identifier for tracking purposes\n"
    "Task Title: Brief description of the specific development work\n"
    "Related User Story: Reference to the parent user story\n"
    "Description: Detailed explanation of the technical work required\n"
    "Acceptance Criteria: Specific requirements that must be met for completion\n"
    "Estimated Effort: Time or complexity estimation\n"
    "Dependencies: Any tasks that must be completed first"
)
development_engineer_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_dev_engineer_eval,
    evaluation_criteria_dev_engineer,
    development_engineer_knowledge_agent,
    10,
)


# Job function persona support functions
# TODO: 11 - Define the support functions for the routes of the routing agent (e.g., product_manager_support_function, program_manager_support_function, development_engineer_support_function).
# Each support function should:
#   1. Take the input query (e.g., a step from the action plan).
#   2. Get a response from the respective Knowledge Augmented Prompt Agent.
#   3. Have the response evaluated by the corresponding Evaluation Agent.
#   4. Return the final validated response.

def product_manager_support_function(query):
    """Responsible for defining product personas and user stories only. Does not define features or tasks. Does not group stories."""
    # evaluate() asks the product manager knowledge agent for a response to the query,
    # checks it against the criteria, and loops with corrections until it passes.
    result = product_manager_evaluation_agent.evaluate(query)
    return result["final_response"]


def program_manager_support_function(query):
    """Responsible for defining product features by grouping related user stories. Does not define user stories or development tasks."""
    # evaluate() asks the program manager knowledge agent for a response to the query,
    # checks it against the criteria, and loops with corrections until it passes.
    result = program_manager_evaluation_agent.evaluate(query)
    return result["final_response"]


def development_engineer_support_function(query):
    """Responsible for defining the engineering development tasks needed to build each user story. Does not define user stories or features."""
    # evaluate() asks the development engineer knowledge agent for a response to the query,
    # checks it against the criteria, and loops with corrections until it passes.
    result = development_engineer_evaluation_agent.evaluate(query)
    return result["final_response"]


# Routing Agent
# TODO: 10 - Instantiate a routing_agent. You will need to define a list of agent dictionaries (routes) for Product Manager, Program Manager, and Development Engineer. Each dictionary should contain 'name', 'description', and 'func' (linking to a support function). Assign this list to the routing_agent's 'agents' attribute.
# (Defined after the support functions so each route's description can be read from its docstring.)
routing_agent = RoutingAgent(openai_api_key, {})


def make_route(name, section, support_function):
    """Build a route whose description is the support function's docstring.
    The route's func returns (plan section, validated response)."""
    return {
        "name": name,
        "description": inspect.getdoc(support_function),
        "func": lambda x: (section, support_function(x)),
    }


routes = [
    make_route("Product Manager", "User Stories", product_manager_support_function),
    make_route("Program Manager", "Product Features", program_manager_support_function),
    make_route("Development Engineer", "Engineering Tasks", development_engineer_support_function),
]
routing_agent.agents = routes

# Run the workflow

print("\n*** Workflow execution started ***\n")
# Workflow Prompt
# ****
workflow_prompt = "Produce a complete project plan for the Email Router product, including user stories, product features, and engineering tasks."
# ****
print(f"Task to complete in this workflow, workflow prompt = {workflow_prompt}")

print("\nDefining workflow steps from the workflow prompt")
# TODO: 12 - Implement the workflow.
#   1. Use the 'action_planning_agent' to extract steps from the 'workflow_prompt'.
#   2. Initialize an empty list to store 'completed_steps'.
#   3. Loop through the extracted workflow steps:
#      a. For each step, use the 'routing_agent' to route the step to the appropriate support function.
#      b. Append the result to 'completed_steps'.
#      c. Print information about the step being executed and its result.
#   4. After the loop, assemble the completed steps into a single consolidated project plan with
#      clearly labelled sections for user stories, product features, and engineering tasks, and
#      print that plan. Do not print only the last completed step.
#
# TODO: 13 - Implement the assembly step used by TODO 12 step 4.
#   Group the entries in 'completed_steps' by the role that produced them and print one plan, e.g.:
#
#       print("\n*** Consolidated Project Plan ***\n")
#       for section in ("User Stories", "Product Features", "Engineering Tasks"):
#           print(f"--- {section} ---")
#           # print the completed_steps belonging to this section
#
#   Keep the routing input separate from this assembly: route on the short step text only, and do
#   not feed accumulated context back into 'routing_agent.route()'.

SEPARATOR_WIDTH = 80


def print_separator(char="="):
    print(char * SEPARATOR_WIDTH)


def print_header(title, char="="):
    print()
    print_separator(char)
    print(title)
    print_separator(char)


workflow_steps = action_planning_agent.extract_steps_from_prompt(workflow_prompt)
print_header("Workflow steps")
for step in workflow_steps:
    print(step)

# Each thread's print() output goes to its own buffer, so the logs of steps running
# at the same time don't get mixed together. The main thread still prints normally.
class ThreadLocalStdout(io.TextIOBase):
    def __init__(self, real_stdout):
        self.real_stdout = real_stdout
        self.local = threading.local()

    def write(self, text):
        buffer = getattr(self.local, "buffer", None)
        return (buffer or self.real_stdout).write(text)

    def flush(self):
        self.real_stdout.flush()


real_stdout = sys.stdout
thread_stdout = ThreadLocalStdout(real_stdout)
sys.stdout = thread_stdout

MAX_WORKERS = 3  # keep this small to stay under OpenAI rate limits


def run_step(index, step):
    """Route one step (short step text only, no accumulated context) and capture its log."""
    thread_stdout.local.buffer = io.StringIO()
    try:
        print_header(f"Executing step {index}/{len(workflow_steps)}: {step}")
        routed = routing_agent.route(step)
        if isinstance(routed, tuple):
            section, result = routed
        else:  # e.g. "Sorry, no suitable agent could be selected."
            section, result = "Other", routed
        print_header(f"Step {index} result ({section})", "-")
        print(result)
        return {"index": index, "step": step, "section": section, "result": result,
                "log": thread_stdout.local.buffer.getvalue()}
    finally:
        thread_stdout.local.buffer = None


completed_steps = []
try:
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [pool.submit(run_step, i, step) for i, step in enumerate(workflow_steps, start=1)]
        for future in as_completed(futures):
            completed = future.result()
            completed_steps.append(completed)
            print(completed["log"])  # print each step's full log as soon as it finishes
finally:
    sys.stdout = real_stdout

# Threads finish in any order: put the steps back in their original order for the plan
completed_steps.sort(key=lambda c: c["index"])

# TODO 13 - Assemble the completed steps into one consolidated project plan
print_header("*** Consolidated Project Plan ***")
for section in ("User Stories", "Product Features", "Engineering Tasks", "Other"):
    section_steps = [c for c in completed_steps if c["section"] == section]
    if section == "Other" and not section_steps:
        continue  # only show "Other" when a step could not be routed
    print_header(section.upper(), "#")
    if not section_steps:
        print("(no steps produced this section)")
    for n, c in enumerate(section_steps):
        if n > 0:
            print()
            print_separator("-")
        print(f"[From step {c['index']}: {c['step']}]\n")
        print(c["result"])

# Export every completed step to Excel (one row per step), next to this script
EXCEL_CELL_LIMIT = 32767  # Excel cannot store more characters than this in one cell
excel_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    f"project_plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
)
steps_df = pd.DataFrame(
    [
        {
            "Step #": c["index"],
            "Step": c["step"],
            "Section": c["section"],
            "Result": str(c["result"])[:EXCEL_CELL_LIMIT],
        }
        for c in completed_steps
    ]
)
with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
    steps_df.to_excel(writer, sheet_name="Steps", index=False)
    sheet = writer.sheets["Steps"]
    for column, width in {"A": 8, "B": 50, "C": 20, "D": 120}.items():
        sheet.column_dimensions[column].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    sheet.freeze_panes = "A2"  # keep the header row visible while scrolling

print_header(f"Steps exported to Excel: {excel_path}", "-")
print()
print("*** Workflow execution completed ***")
