import os
from langchain_google_genai import ChatGoogleGenerativeAI
from models import EmailFeatures, EmailCategory
from prompts import EXTRACTOR_PROMPT, CATEGORIZER_PROMPT

# 1. Быстрая модель для первого узла (Извлечение фактов)
fast_llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite-preview",
    temperature=0,
    api_key=os.getenv("GEMINI_API_KEY")
)

# 2. Умная модель для второго узла (Аналитика и вердикт)
smart_llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite-preview", 
    temperature=0,
    api_key=os.getenv("GEMINI_API_KEY")
)

def extract_features_with_llm(sender: str, subject: str, body: str) -> EmailFeatures:
    """Invokes fast LLM to extract structural and behavioral features."""
    extractor_llm = fast_llm.with_structured_output(EmailFeatures)
    
    # Передаем отправителя, тему и тело письма
    prompt_text = EXTRACTOR_PROMPT.format(sender=sender, subject=subject, body=body)
    
    return extractor_llm.invoke(prompt_text) # type: ignore

def determine_category_with_llm(sender: str, subject: str, body: str, features: EmailFeatures) -> EmailCategory:
    """Invokes smart LLM to classify the email into a specific folder."""
    category_llm = smart_llm.with_structured_output(EmailCategory)
    
    # Связываем обновленные признаки из EmailFeatures с переменными в промпте
    prompt_text = CATEGORIZER_PROMPT.format(
        sender=sender,
        subject=subject,
        body=body,
        security=features.contains_security_codes,
        transactional=features.is_transactional,
        marketing=features.has_marketing_elements,
        personal=features.is_personal_tone
    )
    
    return category_llm.invoke(prompt_text) # type: ignore