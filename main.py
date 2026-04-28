import os
import base64
from dotenv import load_dotenv

# 1. СНАЧАЛА загружаем ключи из .env
load_dotenv()

# 2. ПОТОМ импортируем всё остальное
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from graph import app

# Scopes allowing the agent to read and modify email labels
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def authenticate_gmail():
    """Handles Gmail API authentication using the local token."""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
            
    return build('gmail', 'v1', credentials=creds)

def get_email_body(payload):
    """Recursively extracts the plain text body from the Gmail API payload."""
    body = ""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data')
                if data:
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                    break
            elif 'parts' in part:
                body = get_email_body(part)
    else:
        data = payload['body'].get('data')
        if data:
            body = base64.urlsafe_b64decode(data).decode('utf-8')
    return body

def main():
    print("🔗 Authenticating with Gmail API...")
    service = authenticate_gmail()

    print("📥 Fetching up to 5 unread emails from Inbox...")
    results = service.users().messages().list(userId='me', q="in:inbox", maxResults=5).execute()
    messages = results.get('messages', [])

    if not messages:
        print("✅ No new emails to organize.")
        return

    for msg in messages:
        msg_id = msg['id']
        msg_data = service.users().messages().get(userId='me', id=msg_id).execute()
        payload = msg_data['payload']
        headers = payload.get('headers', [])
        
        # --- НОВОЕ: ИЗВЛЕЧЕНИЕ ОТПРАВИТЕЛЯ ---
        subject = next((header['value'] for header in headers if header['name'] == 'Subject'), "No Subject")
        sender = next((header['value'] for header in headers if header['name'] == 'From'), "Unknown Sender")
        body = get_email_body(payload)

        # Красивый логгинг для презентации проекта
        print(f"\n🔄 Analyzing: {subject}")
        print(f"   👤 From: {sender}")
        
        # 1. Prepare State for LangGraph
        initial_state = {
            "email_id": msg_id,
            "sender": sender,
            "subject": subject,
            "body": body
        }

        # 2. Execute the LangGraph Pipeline
        final_state = app.invoke(initial_state) # type: ignore
        verdict = final_state['category_verdict']
        label_to_apply = final_state['label_to_apply']

        # Вывод результатов "интеллектуальной" работы
        print(f"   📂 Category: [{verdict.category}] (Priority: {verdict.priority_level}/5)")
        print(f"   📝 Summary: {verdict.summary}")

        # 3. Agentic Action: Настоящий Inbox Zero
        if label_to_apply:
            # Если это одна из 4 категорий: Вешаем ярлык, снимаем UNREAD и УБИРАЕМ из INBOX
            body_request = {
                "addLabelIds": [label_to_apply],
                "removeLabelIds": ["UNREAD", "INBOX"]
            }
            service.users().messages().modify(userId='me', id=msg_id, body=body_request).execute()
            print(f"   ✅ Action: Moved to '{verdict.category}' folder and marked as Read.")
        else:
            # Если это Other: Просто помечаем прочитанным, но ОСТАВЛЯЕМ на главном экране (в INBOX)
            body_request = {
                "removeLabelIds": ["UNREAD"]
            }
            service.users().messages().modify(userId='me', id=msg_id, body=body_request).execute()
            print("   ⚠️ Action: Category 'Other'. Left in Inbox main screen, marked as Read.")

    print("\n🎉 Inbox Zero target updated! All tasks completed.")

if __name__ == "__main__":
    main()