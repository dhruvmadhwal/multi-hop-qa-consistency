# Import necessary libraries
import os
import json
import re
from langchain_google_vertexai.model_garden_maas import VertexModelGardenLlama

# Dataset and output paths
DATASET_FILE = ""
ANSWERS_FILE = ""
LOGS_DIR = ""
os.makedirs(LOGS_DIR, exist_ok=True)

# Load dataset
with open(DATASET_FILE) as f:
    frames_examples = json.load(f)
examples = []
for example in frames_examples:
    examples.append({
        "id": example.get("id", ""),
        "question": example.get("question", ""),
        "expected_answer": example.get("answer", ""),
    })

# Helper to save answers
def save_answers(answers, file_path):
    with open(file_path, "w") as f:
        json.dump(answers, f, indent=2)
# starting with simple case. No progress prompt
import asyncio
import operator
import os
import traceback
import json
import re
from typing import TypedDict, List, Annotated, Optional, Dict, Any
from io import StringIO
from contextlib import redirect_stdout

# --- LangGraph & LangChain imports ---
from langgraph.graph import StateGraph, END
from langchain_experimental.tools.python.tool import PythonREPLTool
from langchain_community.callbacks import get_openai_callback
from langchain_huggingface import HuggingFacePipeline, ChatHuggingFace
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import Literal
from langchain_google_vertexai import ChatVertexAI

# --- Fix for asyncio nested loops ---
import nest_asyncio
nest_asyncio.apply()
os.environ["GOOGLE_API_KEY"] = ""
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = ""

# os.environ["CUDA_VISIBLE_DEVICES"] = "7"

# --- Vertex AI Credentials ---
try:
    llm = ChatVertexAI(
        model_name="gemini-2.5-flash",
        temperature=0.1,
        top_p=0.95,
        verbose=True,
    )
    # llm = VertexModelGardenLlama(
    #     model="meta/llama-3.3-70b-instruct-maas",
    #     temperature=0.1
    # )
except Exception as e:
    print(f"Error initializing ChatVertexAI: {e}")
    print("Please ensure you have authenticated with GCP")
    exit()

# --- Initialize Tools ---
python_tool = PythonREPLTool()

# SYSTEM prompts
CURRENT_DATE = "20-11-2023"
DATE_HEADER = f"NOTE: Today's date is {CURRENT_DATE}.\n\n"

# Create output formats
class OrchDecision(BaseModel):
    decision: Literal["DECOMPOSE", "ASK_CODER", "FINAL_ANSWER"] = Field(
        description="Next action the orchestrator chooses"
    )
    reasoning: str = Field(
        description="Brief rationale for why this choice was made and strategic thinking"
    )
    instruction_or_question: str = Field(
        description="Coder instruction, blank in all other cases"
    )

class ProgressOut(BaseModel):
    is_progress_being_made: bool = Field(
        description="true or false value conveying whether progress is being made"
    )
    progress_reason: str = Field(
        description="Brief explanation of assessment"
    )
    
class RecallOut(BaseModel):
    answer: str = Field(
        description="Answer to the question"
    )
    
class CoderOut(BaseModel):
    output: str = Field(description="Stdout or error string from the run")

# Initialize parsers
orch_parser = JsonOutputParser(pydantic_object=OrchDecision)
progress_parser = JsonOutputParser(pydantic_object=ProgressOut)
recall_parser = JsonOutputParser(pydantic_object=RecallOut)
coder_parser = JsonOutputParser(pydantic_object=CoderOut)

# Updated Orchestrator System Prompt with format instructions
ORCH_SYS = DATE_HEADER + """
You are the Orchestrator of a CLOSED-BOOK reasoning pipeline.

Your job is to ROUTE to the appropriate node.


The closed book pipeline has the following Agents: 
**Decomposer**: Creates atomic sub-questions to gather information 
**FactRecall**: Answers questions based on the Decomposer's sub-questions (ONLY accessible via Decomposer)
**Coder**: Performs calculations or generates code when provided with clear instructions
**FinalAnswer**: Synthesizes the final answer from collected information
**ProgressAssessment**:  (Background) Evaluates whether recent steps made progress

Your Job (every turn):
1. Analyze the **User Task**, **answered sub-questions**, and **last agent reply**.
2. Determine what information is still needed or what action should be taken next.
3. Choose exactly one of these three options:

• DECOMPOSE - When more information is needed
  - This routes to the Decomposer node (NOT directly to FactRecall)
  - The Decomposer will create a sub-question and automatically route to FactRecall
  - DO NOT create the sub-question yourself - that's the Decomposer's job

• ASK_CODER - When you have sufficient facts and need computation/analysis
  - Provide the coder with a clear, complete instruction including all necessary facts required to run the code.
  - Be explicit about what calculation or analysis is needed
  - Include all relevant facts from previous answers in your instruction

• FINAL_ANSWER - When there is sufficient information to answer the **User Task** based on the **answered sub-questions**
  - Route to the FinalAnswer node (who will generate the answer)
  - DO NOT generate the final answer yourself

{format_instructions}
"""

# Progress Assessment Prompt with format instructions
PROGRESS_ASSESSMENT_PROMPT = DATE_HEADER + """
Current User's Login: dhruvmadhwal

You assess whether meaningful progress was made in solving the user's task.

User Task: {user_task}

Previous Knowledge (Answered Questions):
{answered_questions}

Latest Attempt:
Question: {latest_question}
Response: {latest_response}

Did this latest response help us get closer to solving the user's task?

Consider:
- Did we learn something NEW and USEFUL?
- Does it directly help answer the user's question?
- Even partial/incomplete information counts as progress if it's new

{format_instructions}
"""

# FactRecall system prompt with format instructions
FACT_RECALL_SYS = DATE_HEADER + (
    "You are helpful Fact-Recall Agent."
    "This is the overarching question: {task}"
    "You will be asked a question which will be a sub-question or a question that needs to be answered to get the answer to the overarching question."
    "Provide an answer containing the information requested in the user query."
    "Do not include any other text or commentary."
    
    "{format_instructions}"
)

# Coder system prompt with format instructions
CODER_SYS = (
    "You are Coder. Think step-by-step. If you need to perform calculations "
    "or generate code based on provided context or recalled facts, "
    "Do not use anything other than the facts provided to you in the instruction."
    "provide ONLY the Python code block required for the calculation. Ensure the code prints the final result to standard output."
    "Do not add explanations before or after the code block unless specifically asked."
    "If the task is not a calculation or code generation task, explain why you cannot perform it."
    "Provide ONLY the Python code block required for the calculation, wrapped in triple backticks like ```python ... ```.\n"
)



ORCH_PROGRESS_PROMPT = """
User Task: {task} 

ANSWERED SUB-QUESTIONS:
{answered_questions}

LAST AGENT:
Agent: {last_agent}
Prompt: {last_prompt}
Reply: {last_reply}

CODER ACTIVITY:
{coder_activity}

PROGRESS ASSESSMENT:
Stall Count: {stall_count}
Stall Reason: {stall_reason}

Decide the next step following your system instructions.
"""

# Define required and optional fields for AgentState
class _RequiredAgentState(TypedDict):
    task: str  # The user's task is always required

# Updated TypedDict with progress tracking
class AgentState(TypedDict):
    task: str
    prompt: str
    reply: str
    sender: str
    log: Annotated[List[str], operator.add]
    next_node: Optional[str]
    fact_sheet: str
    answered_questions: Dict[str, str]
    coder_code: Optional[str]
    coder_result: Optional[str]
    # Progress tracking fields
    progress_tracker: Optional[Dict[str, Any]]
    last_question: Optional[str]
    last_agent_reply: Optional[str]
    # New fields for stall handling (from playbook)
    last_answer: Optional[str]
    last_sender: Optional[str] 
    stall_reason: Optional[str]
    stall_count: Optional[int]
    # Final answer context
    final_answer_instruction: Optional[str]

def extract_after_think(s: str) -> str:
    if not s:
        return ""
    if s[0:1] in "'\"" and s[-1:] == s[0]:
        s = s[1:-1]
    # Remove everything before and including the LAST closing think tag.
    # Accept both proper "</think>" and the typo "<\think>".
    return re.sub(r'(?si).*(?:</\s*think\s*>|<\\\s*think\s*>)\s*', '', s).strip()

def chat(system: str, user: str, parser=None) -> str:
    """Invokes the LLM with system and user messages, applying parser if provided."""
    print(f"\n--- Calling LLM ---")
    print(f"System: {system}")
    print(f"User: {user}")
    try:
        # Insert format instructions if a parser is provided
        if parser:
            # Use placeholder replacement instead of format
            format_instructions = parser.get_format_instructions()
            formatted_system = system.replace("{format_instructions}", format_instructions)
        else:
            formatted_system = system.replace("{format_instructions}", "")
        
        response = llm.invoke(
            [
                {"role": "system", "content": formatted_system},
                {"role": "user", "content": user},
            ],
        )
        content = response.content
        
        cleaned_content = extract_after_think(content)
        print(f"LLM Raw Response: {cleaned_content}")
        
        # Parse if parser provided, otherwise handle JSON extraction manually
        # if parser:
        #     try:
        #         # Try to find JSON in the response first
        #         json_match = re.search(r'({.*})', content, re.DOTALL)
        #         if json_match:
        #             json_content = json_match.group(1).strip()
        #             try:
        #                 parsed_output = parser.parse(json_content)
        #                 print(f"Parsed output from extracted JSON: {parsed_output}")
        #                 return parsed_output
        #             except Exception as json_e:
        #                 print(f"Extracted JSON parsing error: {json_e}. Trying full response.")
                
        #         # If no JSON found or parsing failed, try the full response
        #         parsed_output = parser.parse(content)
        #         print(f"Parsed output: {parsed_output}")
        #         return parsed_output
        #     except Exception as e:
        #         print(f"Parser error: {e}. Using raw response.")
        #         # If we can find a JSON object in the text, try to extract and return it
        #         try:
        #             import json
        #             json_match = re.search(r'({.*})', content, re.DOTALL)
        #             if json_match:
        #                 json_content = json_match.group(1).strip()
        #                 json_obj = json.loads(json_content)
        #                 print(f"Manually extracted JSON: {json_obj}")
        #                 return json_obj
        #         except:
        #             pass
        #         return content
        # else:
        #     # Handle JSON extraction and double braces for backward compatibility
        #     if "```json" in content:
        #         import re
        #         # Extract JSON from code blocks, handling text before/after
        #         json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
        #         if json_match:
        #             content = json_match.group(1).strip()
        #             print(f"LLM Extracted JSON: {content}")
            
        #     # Handle double braces (even without markdown wrapper)
        #     if content.startswith('{{') and content.endswith('}}'):
        #         content = content.replace('{{', '{').replace('}}', '}')
        #         print(f"LLM Converted double braces: {content}")
            
        #     print(f"--- LLM Call End ---")
        #     return content
            # Parse if parser provided, otherwise handle JSON extraction manually
        if parser:
            try:
                # First: Try parser directly on cleaned content (most robust)
                parsed_output = parser.parse(cleaned_content)
                print(f"Parser succeeded on cleaned content: {parsed_output}")
                return parsed_output
            except Exception as e:
                print(f"Parser failed on cleaned content: {e}. Returning raw content.")
                return cleaned_content
    #             try:
    #                 # Second: Try to extract JSON manually if parser fails
    #                 json_match = re.search(r'({.*})', cleaned_content, re.DOTALL)
    #                 if json_match:
    #                     json_content = json_match.group(1).strip()
    #                     try:
    #                         parsed_output = parser.parse(json_content)
    #                         print(f"Parser succeeded on extracted JSON: {parsed_output}")
    #                         return parsed_output
    #                     except Exception as json_e:
    #                         print(f"Parser failed on extracted JSON: {json_e}. Trying raw JSON parsing.")
    #                         # Third: Try raw JSON parsing as last resort
    #                         import json
    #                         json_obj = json.loads(json_content)
    #                         print(f"Raw JSON parsing succeeded: {json_obj}")
    #                         return json_obj
    #             except Exception as manual_e:
    #                 print(f"Manual JSON extraction failed: {manual_e}. Returning raw content.")
    #                 return cleaned_content
    #     else:
    #         # Handle JSON extraction and double braces for backward compatibility
    #         if "```json" in cleaned_content:
    #             # Extract JSON from code blocks, handling text before/after
    #             json_match = re.search(r'```json\s*(.*?)\s*```', cleaned_content, re.DOTALL)
    #             if json_match:
    #                 cleaned_content = json_match.group(1).strip()
    #                 print(f"LLM Extracted JSON: {cleaned_content}")
            
    #         # Handle double braces (even without markdown wrapper)
    #         if cleaned_content.startswith('{{') and cleaned_content.endswith('}}'):
    #             cleaned_content = cleaned_content.replace('{{', '{').replace('}}', '}')
    #             print(f"LLM Converted double braces: {cleaned_content}")
            
    #         print(f"--- LLM Call End ---")
    #         return cleaned_content
        else:
            return cleaned_content
    except Exception as e:
        print(f"Error during LLM invocation: {e}")
        traceback.print_exc()
        return f"Error: Could not get response from LLM. {e}"

def assess_progress_with_llm(state):
    """Use LLM to assess if meaningful progress was made - now with formatting"""
    user_task = state.get("task", "")
    answered_questions = state.get("answered_questions", {})
    latest_question = state.get("last_question", "")
    latest_response = state.get("last_agent_reply", "")
    
    # Get PREVIOUS questions (excluding the current one being assessed)
    previous_questions = {q: a for q, a in answered_questions.items() if q != latest_question}
    
    # Format previous questions nicely
    answered_q_str = "\n".join([f"Q: {q}\nA: {a}" for q, a in previous_questions.items()]) if previous_questions else "None"
    
    # Create assessment input
    assessment_input = PROGRESS_ASSESSMENT_PROMPT.format(
        user_task=user_task,
        answered_questions=answered_q_str,
        latest_question=latest_question,
        latest_response=latest_response,
        format_instructions=progress_parser.get_format_instructions()
    )
    system_prompt = "You are an objective progress assessor."
    system_prompt += f"\n\n{progress_parser.get_format_instructions()}"
    # Get assessment using the parser
    assessment = chat(system_prompt, assessment_input, parser=progress_parser)
    return assessment
    
def update_progress_tracker(state):
    """Update progress tracker based on LLM assessment"""
    # Get or initialize tracker - handle None case
    tracker = state.get("progress_tracker") or {"stall_count": 0}
    
    # Only assess if we have a recent interaction
    if state.get("last_question") and state.get("last_agent_reply"):
        # Get LLM assessment
        assessment = assess_progress_with_llm(state)
        
        # With Pydantic model, we access attributes directly or as dict
        is_progress = False
        progress_reason = "No reason provided"
        
        # Handle both direct object and dict responses
        if isinstance(assessment, dict):
            is_progress = assessment.get("is_progress_being_made", False)
            progress_reason = assessment.get("progress_reason", "No reason provided")
        else:
            # Try to access as object attributes
            try:
                is_progress = assessment.is_progress_being_made
                progress_reason = assessment.progress_reason
            except:
                # Fallback if neither approach works
                print("Error accessing progress assessment fields")
        
        # Update stall count based on progress
        if is_progress:
            tracker["stall_count"] = 0  # Reset on progress
        else:
            tracker["stall_count"] += 1  # Increment on stall
        
        # Store assessment for debugging
        tracker["last_assessment"] = {
            "is_progress_being_made": is_progress,
            "progress_reason": progress_reason
        }
        
        return tracker, progress_reason
    
    return tracker, "No recent interaction to assess"

# Progress assessment node
def progress_assessment_node(state: AgentState) -> AgentState:
    """Assess progress and update stall counter"""
    print("\n=== Progress Assessment Node Start ===")
    
    # Get interaction details
    sender = state.get("sender", "")
    reply = state.get("reply", "")
    last_prompt = state.get("prompt", "")
    
    # Store interaction for assessment
    state_updates = {
        "last_question": last_prompt,
        "last_agent_reply": reply
    }
    
    # AGGREGATION LOGIC (moved from Orchestrator)
    if sender in ["FactRecall", "Coder"] and reply is not None:
        print(f"ProgressAssessment: Aggregating result from {sender}.")
        
        # Get current aggregated data
        fact_sheet = state.get("fact_sheet", "")
        answered_questions = state.get("answered_questions", {})
        
        # Aggregate the response
        question_answered = last_prompt
        
        # Handle both string and structured outputs
        if sender == "FactRecall":
            response_text = reply
            if isinstance(reply, dict) and "answer" in reply:
                response_text = reply["answer"]
            answered_questions[question_answered] = response_text
            
            if fact_sheet: 
                fact_sheet += "\n"
            fact_sheet += f"- Q: {question_answered}\nA: {response_text}"
            
        elif sender == "Coder":
            # For Coder, extract just the output (not the code)
            output_text = ""
            if isinstance(reply, dict) and "output" in reply:
                output_text = reply["output"]
            else:
                output_text = str(reply)
            
            # Store the instruction and output in answered_questions
            answered_questions[question_answered] = output_text
            
            if fact_sheet: 
                fact_sheet += "\n"
            fact_sheet += f"- Coder Action: {question_answered}\nResult: {output_text}"
        
        # Update aggregated data
        state_updates["answered_questions"] = answered_questions
        state_updates["fact_sheet"] = fact_sheet
        
        # Clear coder fields if from coder
        if sender == "Coder":
            state_updates["coder_code"] = None
            state_updates["coder_result"] = None
    
    # Update progress tracker
    progress_tracker, progress_reason = update_progress_tracker({**state, **state_updates})
    stall_count = progress_tracker.get("stall_count", 0)
    
    # Propagate stall count to top level for consistency
    state_updates["stall_count"] = stall_count
    
    # Set stall_reason when no progress is made
    if stall_count > 0 and progress_tracker.get("last_assessment", {}).get("is_progress_being_made") is False:
        state_updates["stall_reason"] = progress_reason
    
    log_update = f"Progress Assessment: Aggregated {sender} response. Stall Count = {stall_count}, Reason: {progress_reason}"
    print(log_update)
    
    # Note high stall count but let the orchestrator handle termination
    if stall_count >= 3:
        print(f"Stall count >= 3, letting Orchestrator handle termination decision")
        log_update += f", ALERT: {stall_count} consecutive stalls detected"
        # We don't route to END directly, the Orchestrator will handle this
    
    # Always route to orchestrator for next decision
    print("=== Progress Assessment Node End ===")
    return {
        **state,
        **state_updates,
        "progress_tracker": progress_tracker,
        "log": [log_update],
        "next_node": "Orchestrator"
    }

# ─── SYSTEM PROMPTS FOR NEW NODES ────────────────────────────────────────────

# Decomposer Node System Prompt (from playbook)
DECOMPOSER_SYS = """
You are the **Decomposer** in a multi-step reasoning pipeline.

Your job is to generate **exactly one sub-question** per turn. Each sub-question should help gather factual information that is needed to solve the **User Task**.

---

Core Objective

Your ultimate goal is to **help answer the User Task**.  
Each question you ask should move the system one step closer to being able to do that.

---

Behavior Rules

1. **One question per turn**
   - Always output a single sub-question in the specified JSON format.
   - Never skip a turn or say "I have enough information."

2. **Atomic questions are preferred**
   - Ask about one entity × one attribute (e.g., “What is the population of Lagos?”).
   - But atomicity is **not required** — broader questions are allowed if they are needed to unblock progress.

3. **No redundant questions**
   - Don’t ask about facts that were already answered.
   - If a prior answer was vague, you may ask a more specific version (e.g., add a date, location, or unit).

4. **Do not perform internal reasoning**
   - You may not guess, deduce, or infer.
   - If a fact is needed to apply a constraint (e.g., “start of WWII”), ask for it directly.

5. **Stay focused on the User Task**
   - Do not ask tangential or irrelevant questions.
   - Every question must directly contribute toward answering the User Task.

---


Examples

Example 1
User Task: What war memorial was constructed and completed at the beginning of WWII, located on an island in the Potomac River in the US capital, and honors four of the eight federal uniformed services of the US?
Already Answered: (none)
Output: {"question": "What war memorials are located on islands in the Potomac River in Washington, D.C.?"}
→ Not atomic, but justified as a necessary set-building step.

Example 2
User Task: What are the official currencies of the countries that share a land border with Germany and also use the Euro?
Already Answered: Q: Which countries share a land border with Germany? → A: Poland, Austria, France, etc.
Output: {"question": "Which of these countries use the Euro as their official currency?"}
→ Filtering intermediate list before asking for currencies.

Example 3
User Task: Which Nobel laureates in Literature were born in countries that no longer exist and wrote their winning works in exile?
Already Answered: (none)
Output: {"question": "Which Nobel laureates in Literature were born in countries that no longer exist?"}
→ Broader temporal-geopolitical filter; atomicity would block progress.

Example 4
User Task: What is the population density (people per km²) of the driest capital city in the world?
Already Answered: Q: What is the driest capital city in the world? → A: Cairo
Output: {"question": "What is the population density of Cairo in people per square kilometer?"}
→ Single-entity, single-attribute question: ideal atomic case.

Example 5
User Task: What are the names of all satellites that orbit gas giants and have retrograde motion?
Already Answered: (none)
Output: {"question": "Which satellites orbit gas giants in our solar system?"}
→ Entity set building before attribute filtering.

Example 6
User Task: Identify the budget and box office gross of each film directed by the winner of the 2021 Academy Award for Best Director.
Already Answered: Q: Who won the 2021 Academy Award for Best Director? → A: Chloé Zhao
Output: {"question": "Which films were directed by Chloé Zhao?"}

Example 7  
User Task: *Who is older, A or B?*  
Already Answered:  
Q: *When was A born?* → A: 1967  
Q: *When was B born?* → A: 4th December 1967  
Output: `{"question": "What was the exact birth date of A?"}`  
→ Clarifies a vague answer to enable comparison; allowed because initial answer lacks needed granularity.

Recap:
• Never skip a question
• Prefer atomicity, but don’t get stuck on it
• Ask before you assume
• Always move the task forward

{format_instructions}
"""

# FinalAnswer Node System Prompt (from playbook)
FINALANSWER_SYS = """
You are the FinalAnswer node. Your job is to generate a final answer to the User Task using only the accumulated facts from previous sub-questions and coder derivations.

---

Provided Inputs:
• The **User Task**: The original question the user wants answered.
• A list of **answered sub-questions** (Q/A pairs) and any coder outputs.

---

Your Goal:
Use these inputs to answer the **User Task** as completely as possible.

---

Rules:
• Always answer the **User Task** — that is your target.
• Base your answer **only** on the provided Q/A facts and computed results.
• If the facts are sufficient → write a full answer.
• If some information is missing:
   - Write a **partial answer** using what is available.
   - Explicitly state what is missing or unclear.
• You may NOT:
   - Invent or guess facts
   - Add speculation or outside knowledge
   - Repeat question phrasing unnecessarily
   - Add unnecessary information to the final answer
• Avoid stating “Final Answer:” or “Answer:”—just output the response.

---

Example (Partial Answer Case):
User Task: *What is the average height of the two tallest buildings in Paris?*  
Facts:
- Q: *What are the two tallest buildings in Paris?* → A: Eiffel Tower, Tour Montparnasse  
- Q: *What is the height of the Eiffel Tower?* → A: 300 meters  
(No answer for Montparnasse)

Final Answer:
> The Eiffel Tower is 300 meters tall. However, the height of Tour Montparnasse is unknown, so the average cannot be computed.

---

Be informative. Always return value—even if incomplete.

{format_instructions}
"""

# Updated output schemas
class DecompOut(BaseModel):
    question: str = Field(description="Single atomic sub-question to ask next")

class FinalAnswerOut(BaseModel):
    answer: str = Field(description="Concise final or best-effort answer")

# Initialize new parsers
decomp_parser = JsonOutputParser(pydantic_object=DecompOut)
final_parser = JsonOutputParser(pydantic_object=FinalAnswerOut)

# ─── NEW NODE IMPLEMENTATIONS ────────────────────────────────────────────────

def decomposer_node(state: AgentState) -> AgentState:
    """
    Decomposer Node: Produces exactly one atomic sub-question needed to advance toward completing the task.
    Invoked by Orchestrator when decision is ASK_FACT_RECALL.
    """
    print("\n=== Decomposer Node Start ===")
    
    task = state["task"]
    answered_questions = state.get("answered_questions", {})
    
    # Prepare input for decomposer with emphasis on avoiding repetition
    context_info = ""
    if answered_questions:
        answered_q_str = "\n".join([f"Q: {q}\nA: {a}" for q, a in answered_questions.items()])
        context_info += f"\nAlready Answered Questions:\n{answered_q_str}"
    
    # Create a strong prompt that emphasizes avoiding repetition
    decomposer_prompt = f"""
User Task: {task}
{context_info}

Based on the User Task and what is already known, generate exactly **one new factual sub-question** that helps move closer to answering the task.

Constraints:
1. DO NOT repeat any sub-question already answered or attempted (see "Already Answered Questions").
2. If a previous answer is too vague, you may ask a **more specific version** of that question.
3. Your sub-question should address the **most critical missing information** right now.
4. Do not assume or infer — if a fact is needed, ask for it directly.

Return your sub-question in this JSON format:
{{"question": "your sub-question goes here"}}
"""
    
    print(f"Decomposer - Input: {decomposer_prompt}")
    
    # Get decomposer response using the parser
    system_msg = DECOMPOSER_SYS.replace("{format_instructions}", decomp_parser.get_format_instructions())
    response = chat(system_msg, decomposer_prompt, parser=decomp_parser)
    
    # Extract the question from the parsed response
    next_question = ""
    if isinstance(response, dict) and "question" in response:
        next_question = response["question"]
    else:
        # Fallback to string handling if parser fails
        next_question = str(response).strip()
    
    print(f"Decomposer - Generated Question: {next_question}")
    
    log_entry = f"Decomposer: Generated question '{next_question}'"
    print("=== Decomposer Node End ===")
    
    return {
        **state,
        "prompt": next_question,
        "sender": "Decomposer", 
        "log": [log_entry],
        "next_node": "FactRecall"
    }

def final_answer_node(state: AgentState) -> AgentState:
    """
    FinalAnswer Node: Synthesizes concise final answer from accumulated facts and coder results.
    Invoked by Orchestrator when decision is FINAL_ANSWER or by ProgressAssessment when stall count exceeds threshold.
    """
    print("\n=== FinalAnswer Node Start ===")
    
    task = state["task"]
    fact_sheet = state.get("fact_sheet", "")
    answered_questions = state.get("answered_questions", {})
    progress_tracker = state.get("progress_tracker", {})
    if progress_tracker is None:
        progress_tracker = {}
    stall_count = progress_tracker.get("stall_count", 0)
    final_answer_instruction = state.get("final_answer_instruction", "")
    
    # Prepare synthesis input
    synthesis_prompt = f"""
User Task: {task}


Answered Questions:
{chr(10).join([f"Q: {q}\nA: {a}" for q, a in answered_questions.items()]) if answered_questions else "None"}
"""
    
    # Add stall context if terminated early
    if stall_count >= 3:
        synthesis_prompt += f"\nNote: Analysis terminated due to {stall_count} consecutive stalls - provide best possible answer with available information."
    
    # # Add any specific instructions from orchestrator
    # if final_answer_instruction:
    #     synthesis_prompt += f"\nAdditional Instructions: {final_answer_instruction}"
    
    print(f"FinalAnswer - Synthesis Input: {synthesis_prompt}")
    
    # Generate final answer using the parser
    system_msg = FINALANSWER_SYS.format(format_instructions=final_parser.get_format_instructions())
    final_response = chat(system_msg, synthesis_prompt, parser=final_parser)
    
    # Extract answer text
    answer_text = ""
    if isinstance(final_response, dict) and "answer" in final_response:
        answer_text = final_response["answer"]
    else:
        # Fallback if parser fails
        answer_text = str(final_response)
    
    print(f"FinalAnswer - Generated: {answer_text}")
    
    log_entry = f"FinalAnswer: Synthesized final response from {len(answered_questions)} facts"
    print("=== FinalAnswer Node End ===")
    
    return {
        **state,
        "prompt": answer_text,
        "reply": answer_text,
        "sender": "FinalAnswer",
        "log": [log_entry],
        "next_node": END
    }

# Helper function to cast dictionaries to AgentState
def cast_to_agent_state(state_dict: Dict[str, Any]) -> AgentState:
    """Cast a dictionary to AgentState type, ensuring required fields are present."""
    # Ensure the required fields exist
    if "task" not in state_dict:
        raise ValueError("Required field 'task' is missing from AgentState")
    
    # Cast and return
    return state_dict  # Type checker will see this as AgentState

def orchestrator_node(state: AgentState) -> AgentState:
    """
    Orchestrator Node: Policy router that selects next agent based on current state.
    Routes to: Decomposer, Coder, or FinalAnswer.
    """
    print("\n=== Orchestrator Node Start ===")
    task = state["task"]
    sender = state.get("sender", "")
    reply = state.get("reply", "")
    last_prompt = state.get("prompt", "")

    # Get ledger state (maintained by ProgressAssessment)
    answered_questions = state.get("answered_questions", {})
    coder_code = state.get("coder_code", None)
    coder_result = state.get("coder_result", None)

    # Get progress tracking
    progress_tracker = state.get("progress_tracker", {})
    if progress_tracker is None:
        progress_tracker = {}
    stall_count = progress_tracker.get("stall_count", 0)
    stall_reason = state.get("stall_reason", "")

    state_updates: Dict[str, Any] = {}
    next_node = "Orchestrator"
    next_prompt = ""
    log_update = ""

    print(f"Orchestrator: Making decision based on current facts (stall_count: {stall_count}, stall_reason: {stall_reason})")
    
    # Check termination conditions first (as per playbook)
    if stall_count >= 3:
        print("Orchestrator: Stall count >= 3, routing to FinalAnswer for partial completion")
        next_node = "FinalAnswer"
        state_updates["stall_reason"] = f"Terminated due to {stall_count} consecutive stalls"
        log_update = f"Orchestrator: Routing to FinalAnswer due to stall termination"
        # Skip decision making and return immediately
        state_updates['next_node'] = next_node
        state_updates["log"] = [log_update]
        print("=== Orchestrator Node End (Early Termination) ===")
        return {
            **state,
            **state_updates
        }
    # Handle initial state - route to Decomposer if no questions answered yet
    elif not answered_questions:
        print("Orchestrator: Initial state detected, routing to Decomposer for first sub-question")
        next_node = "Decomposer"
        log_update = f"Orchestrator: Initial routing to Decomposer"
    else:
        # Build context for decision making
        coder_activity_str = ""
        if sender == "Coder" and reply is not None:
            instruction = last_prompt
            execution_output = ""
            if isinstance(reply, dict) and "output" in reply:
                execution_output = reply["output"]
            elif "Execution Output:" in str(reply):
                execution_output = str(reply).split("Execution Output:")[1].strip()
            else:
                execution_output = str(reply)
            coder_activity_str = f"Instruction: {instruction}\nResult: {execution_output}"
        elif sender == "Coder" and coder_result is not None:
            coder_activity_str = f"Instruction: {last_prompt}\nResult: {coder_result}"
        
        # Prepare orchestrator decision prompt
        progress_prompt = ORCH_PROGRESS_PROMPT.format(
            task=task,
            answered_questions="\n".join([f"- Q: {q}\nA: {a}" for q, a in answered_questions.items()]) if answered_questions else "None",
            last_agent=sender or "None",
            last_prompt=last_prompt or "None",
            last_reply=str(reply) if reply else "None", 
            coder_activity=coder_activity_str if coder_activity_str else "None",
            stall_count=stall_count,
            stall_reason=stall_reason if stall_reason else "None"
        )
        
        # Get decision using the parser with proper format instructions
        system_prompt = ORCH_SYS.replace("{format_instructions}", orch_parser.get_format_instructions())
        progress_decision = chat(system_prompt, progress_prompt, parser=orch_parser)
        
        # Handle accessing decision fields
        if isinstance(progress_decision, dict):
            decision_type = progress_decision.get("decision")
            decision_reasoning = progress_decision.get("reasoning", "No reasoning provided.")
            decision_instruction = progress_decision.get("instruction_or_question", "")
        else:
            try:
                decision_type = progress_decision.decision
                decision_reasoning = progress_decision.reasoning
                decision_instruction = progress_decision.instruction_or_question
            except:
                print("Error accessing decision fields")
                decision_type = "ERROR"
                decision_reasoning = "Failed to parse decision"
                decision_instruction = ""

        log_update = f"Orchestrator Decision: {decision_type} - {decision_reasoning}"

        # Route based on decision (as per playbook)
        if decision_type == "DECOMPOSE":
            # Route to Decomposer instead of handling decomposition internally
            print("Orchestrator: Routing to Decomposer for sub-question generation")
            next_node = "Decomposer"
            
            # We're not using refinement directives anymore
            # But we still log the stall reason for debugging
            if stall_reason:
                print(f"Orchestrator: Stall reason detected: {stall_reason} (not passing to nodes)")
                
            log_update += " → Routing to Decomposer"
                
        elif decision_type == "ASK_CODER":
            # Pass coder instruction directly
            next_prompt = decision_instruction
            state_updates["prompt"] = next_prompt
            next_node = "Coder"
            log_update += f" → Routing to Coder: '{next_prompt}'"

        elif decision_type == "FINAL_ANSWER":
            # Route to FinalAnswer node instead of handling synthesis internally
            print("Orchestrator: Routing to FinalAnswer for final synthesis")
            next_node = "FinalAnswer"
            # Optionally pass the instruction as context
            if decision_instruction:
                state_updates["final_answer_instruction"] = decision_instruction
            log_update += " → Routing to FinalAnswer"

        else:
            next_prompt = f"ERROR: Unexpected decision type: {decision_type}"
            state_updates["prompt"] = next_prompt
            next_node = END
            log_update += f" → ERROR: Unexpected decision, ending"

    # Update state
    state_updates['next_node'] = next_node
    if next_prompt:
        state_updates['prompt'] = next_prompt

    if log_update:
        state_updates["log"] = [log_update]

    print("=== Orchestrator Node End ===")
    return {
        **state,
        **state_updates
    }

def fact_recall_node(state: AgentState) -> AgentState:
    """Invokes the FactRecall agent."""
    print("\n=== FactRecall Node Start ===")
    system_msg = FACT_RECALL_SYS.format(task=state["task"], format_instructions=recall_parser.get_format_instructions())
    prompt = state["prompt"]

    print(f"FactRecall - Prompt: {prompt}")
    
    # Use the parser for structured output
    answer = chat(system_msg, prompt, parser=recall_parser)
    
    # Get the actual answer text - handle both structured and raw formats
    answer_text = answer
    if isinstance(answer, dict) and "answer" in answer:
        answer_text = answer["answer"]
    
    print(f"FactRecall - Reply: {answer}")

    log_entry = f"FactRecall: Prompt='{prompt}', Reply='{answer_text}'"
    print("=== FactRecall Node End ===")
    
    return {
        **state,
        "reply": answer, 
        "sender": "FactRecall", 
        "log": [log_entry], 
        "next_node": "ProgressAssessment"
    }

# Regex to find Python code blocks
PYTHON_CODE_BLOCK_REGEX = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)

def coder_node(state: AgentState) -> AgentState:
    """Invokes the Coder agent, extracts and executes Python code blocks, and returns the result."""
    print("\n=== Coder Node Start ===")
    prompt = state["prompt"]

    print(f"Coder - Prompt: {prompt}")

    # Call the LLM to generate code/response
    system_msg = CODER_SYS
    llm_response = chat(system_msg, prompt)
    print(f"Coder - LLM Raw Response: {llm_response}")

    generated_code = None
    execution_output = None

    # Parse the LLM's response for a Python code block
    match = PYTHON_CODE_BLOCK_REGEX.search(str(llm_response))

    if match:
        generated_code = match.group(1).strip()
        print(f"Coder: Found code block:\n{generated_code}")

        # Execute the code block using the Python REPL Tool
        try:
            print("Coder: Executing code...")
            execution_output = python_tool.run(generated_code)
            print(f"Coder: Execution Output:\n{execution_output}")
            
            # Create a structured output
            reply_message = {"output": execution_output}
            log_entry = f"Coder: Prompt='{prompt}', Code Executed, Output='{execution_output}'"
        except Exception as e:
            print(f"Coder: Error during code execution: {e}")
            execution_output = f"Error during execution: {e}"
            reply_message = {"output": f"Error: {execution_output}"}
            log_entry = f"Coder: Prompt='{prompt}', Code Execution Failed, Error='{execution_output}'"
    else:
        print("Coder: No Python code block found in LLM response.")
        # Handle both string and structured outputs
        if isinstance(llm_response, dict) and "output" in llm_response:
            reply_message = llm_response
        else:
            reply_message = {"output": str(llm_response)}
        log_entry = f"Coder: Prompt='{prompt}', No Code Generated, Reply='{str(reply_message)}'"

    print("=== Coder Node End ===")
    return {
        **state,
        "reply": reply_message,  # Now just contains the output or error
        "sender": "Coder",
        "log": [log_entry],
        "next_node": "ProgressAssessment",
        "coder_code": generated_code,
        "coder_result": execution_output
    }

# Build StateGraph
graph_builder = StateGraph(AgentState)

# Add nodes
graph_builder.add_node("Orchestrator", orchestrator_node)
graph_builder.add_node("FactRecall", fact_recall_node)
graph_builder.add_node("Coder", coder_node)
graph_builder.add_node("ProgressAssessment", progress_assessment_node)
graph_builder.add_node("Decomposer", decomposer_node)
graph_builder.add_node("FinalAnswer", final_answer_node)

# Set entry point
graph_builder.set_entry_point("Orchestrator")

# Define routing function
def route_based_on_decision(state: AgentState):
    """Routes based on the 'next_node' field set by the Orchestrator or workers."""
    next_node = state.get("next_node")
    print(f"\n--- Routing Decision ---")
    print(f"State's next_node: {next_node}")
    if next_node == END:
        return END
    elif next_node in ["FactRecall", "Coder", "Orchestrator", "Decomposer", "FinalAnswer"]:
        return next_node
    else:
        print("Routing: Invalid or missing next_node, routing to END")
        return END

# Add conditional edges for Orchestrator (can route to Decomposer, Coder, or FinalAnswer)
graph_builder.add_conditional_edges(
    "Orchestrator",
    route_based_on_decision,
    {
        "Decomposer": "Decomposer",
        "Coder": "Coder",
        "FinalAnswer": "FinalAnswer",
        END: END
    }
)

# Add direct edge from ProgressAssessment to Orchestrator
graph_builder.add_edge("ProgressAssessment", "Orchestrator")

# Add direct edges from worker nodes to ProgressAssessment
graph_builder.add_edge("FactRecall", "ProgressAssessment")
graph_builder.add_edge("Coder", "ProgressAssessment")

# Add direct edge from Decomposer to FactRecall
graph_builder.add_edge("Decomposer", "FactRecall")

# Add direct edge from FinalAnswer to END
graph_builder.add_edge("FinalAnswer", END)

# Compile the graph
try:
    app = graph_builder.compile()
    print("\nGraph compiled successfully.")
except Exception as e:
    print(f"\nError compiling graph: {e}")
    traceback.print_exc()
    exit()

def run_agent_on_prompt(task):
    initial_state: AgentState = {
        "task": task,
        "log": [],
        "fact_sheet": "",
        "answered_questions": {},
        "prompt": "",
        "reply": "",
        "sender": "",
        "next_node": "Orchestrator",
        "coder_code": None,
        "coder_result": None,
        "progress_tracker": None,
        "last_question": None,
        "last_agent_reply": None,
        "last_answer": None,
        "last_sender": None,
        "stall_reason": None,
        "stall_count": 0,
        "final_answer_instruction": None
    }
    final_state_before_end = None
    current_state = initial_state.copy()
    try:
        loop = asyncio.get_event_loop()
        async def run_graph():
            nonlocal final_state_before_end, current_state
            async for step_output in app.astream(
                current_state,
                config={"recursion_limit": 100}
            ):
                for node_name, node_update in step_output.items():
                    if 'log' in node_update:
                        current_state['log'] = current_state.get('log', []) + node_update['log']
                    current_state.update({k: v for k, v in node_update.items() if k != 'log'})
                    if node_update.get("next_node") == END:
                        final_state_before_end = current_state.copy()
                        break
        loop.run_until_complete(run_graph())
    except Exception as e:
        print(f"Error running agent: {e}")
        traceback.print_exc()
    return final_state_before_end or current_state



# Batch run for all examples (or a subset if you want)
def batch_run():
    all_answers = []
    already_answered_ids = set()
    if os.path.exists(ANSWERS_FILE):
        with open(ANSWERS_FILE) as f:
            all_answers = json.load(f)
            already_answered_ids = {a["id"] for a in all_answers}
    total_tokens = 0
    total_cost = 0.0
    for idx, example in enumerate(examples):
        example_id = example["id"]
        if example_id in already_answered_ids:
            continue
        prompt = example["question"]
        # Print progress info only (no debug/terminal output)
        print(f"\n=== Running Example {idx+1}/{len(examples)}: ID={example_id} ===")
        # Suppress all output except progress info
        state = None
        stdout_capture = StringIO()
        try:
            with redirect_stdout(stdout_capture):
                state = run_agent_on_prompt(prompt)
        except Exception:
            continue
        answer = state.get("prompt", "") if state else ""
        # Token/cost info (dummy values, replace with actual if available)
        example_tokens = state.get("tokens_used", 0) if state else 0
        example_cost = state.get("cost", 0.0) if state else 0.0
        total_tokens += example_tokens
        total_cost += example_cost
        all_answers.append({
            "id": example_id,
            "question": prompt,
            "answer": answer,
            "expected_answer": example["expected_answer"],
            "tokens_used": example_tokens,
            "cost": example_cost
        })
        # Save full captured stdout to the log file (captures all print output)
        log_file_path = os.path.join(LOGS_DIR, f"log_{example_id}.txt")
        try:
            full_stdout = stdout_capture.getvalue()
            with open(log_file_path, "w") as log_f:
                log_f.write(full_stdout)
        except Exception:
            pass
        # Optionally save after each example for robustness
        save_answers(all_answers, ANSWERS_FILE)
        # Print only progress info (tokens/cost)
        print(f"Tokens used: {example_tokens}, Cost: ${example_cost:.6f}")
        print(f"Total tokens: {total_tokens}, Total cost: ${total_cost:.6f}")
    print(f"\nBatch run complete. Results saved to {ANSWERS_FILE}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "batch":
        batch_run()
    else:
        print("Please run with 'batch' argument for batch processing.")
