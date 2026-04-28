from langgraph.graph import StateGraph, START, END
from models import EmailState, LABEL_MAPPING
from llm_functions import extract_features_with_llm, determine_category_with_llm

def preprocess_node(state: EmailState):
    """Node 1: Cleans text data."""
    return {
        "sender": state["sender"].strip(),
        "subject": state["subject"].strip(),
        "body": state["body"].strip()
    }

def extract_node(state: EmailState):
    """Node 2: Extracts features using fast LLM (Flash-Lite)."""
    features = extract_features_with_llm(
        sender=state["sender"], 
        subject=state["subject"], 
        body=state["body"]
    )
    return {"features": features}

def categorize_node(state: EmailState):
    """Node 3: Formulates final category using smart LLM (Pro)."""
    category_verdict = determine_category_with_llm(
        sender=state["sender"],
        subject=state["subject"],
        body=state["body"],
        features=state["features"] # type: ignore
    )
    return {"category_verdict": category_verdict}

def action_node(state: EmailState):
    """Node 4: Agentic Action. Maps AI category to Gmail Label ID."""
    verdict = state["category_verdict"]
    label_id = LABEL_MAPPING.get(verdict.category) # type: ignore

    return {"label_to_apply": label_id}

# --- Building the StateGraph ---
workflow = StateGraph(EmailState)

workflow.add_node("preprocess", preprocess_node)
workflow.add_node("extract_features", extract_node)
workflow.add_node("categorize", categorize_node) # Переименовали узел
workflow.add_node("action", action_node)

workflow.add_edge(START, "preprocess")
workflow.add_edge("preprocess", "extract_features")
workflow.add_edge("extract_features", "categorize")
workflow.add_edge("categorize", "action")
workflow.add_edge("action", END)

app = workflow.compile()