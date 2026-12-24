# TODO: 1 - Import the AugmentedPromptAgent class
from workflow_agents.base_agents import AugmentedPromptAgent
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Retrieve OpenAI API key from environment variables
openai_api_key = os.getenv("OPENAI_API_KEY")

prompt = "What is the capital of France?"
persona = "You are a college professor; your answers always start with: 'Dear students,'"

# TODO: 2 - Instantiate an object of AugmentedPromptAgent with the required parameters
augmented_agent = AugmentedPromptAgent(openai_api_key, persona)

# TODO: 3 - Send the 'prompt' to the agent and store the response in a variable named 'augmented_agent_response'
augmented_agent_response = augmented_agent.respond(prompt)

# Print the agent's response
print(augmented_agent_response)

# TODO: 4 - Add a comment explaining:
# - What knowledge the agent likely used to answer the prompt.
# - How the system prompt specifying the persona affected the agent's response.
#
# Knowledge: the agent was given no extra knowledge, so it answered from the general
# knowledge the gpt-4.1-mini model learned during training (that Paris is the capital of France).
#
# Persona: the system prompt told the model to act as a college professor whose answers
# always start with "Dear students,". So the facts in the answer stay the same, but the
# tone and wording change: the reply opens with "Dear students," and reads like a teacher
# explaining to a class. The system prompt also tells the model to forget previous context,
# so each answer depends only on the persona and the current prompt.
