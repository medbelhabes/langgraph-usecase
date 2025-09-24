from __future__ import print_function
import os.path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Portée d'accès Gmail : lecture seule
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_last_gmail() -> dict:  # Changé le type de retour
    """Lit le dernier mail dans la boîte de réception Gmail."""
    creds = None
    
    # Vérifie si on a déjà un token valide
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)  # Corrigé ici
    else:
        # Authentification manuelle si aucun token
        flow = InstalledAppFlow.from_client_secrets_file(
            'client_secret.json', SCOPES
        )
        creds = flow.run_local_server(port=0)
        # Sauvegarde le token pour la prochaine fois
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    try:
        # Connexion à l'API Gmail
        service = build('gmail', 'v1', credentials=creds)
        results = service.users().messages().list(
            userId='me', labelIds=['INBOX'], maxResults=1
        ).execute()
        messages = results.get('messages', [])
        
        if not messages:
            return {"content": "Aucun message trouvé.", "attachments": []}
        
        # Récupère le contenu du message
        msg = service.users().messages().get(
            userId='me', id=messages[0]['id'], format='full'
        ).execute()
        
        snippet = msg.get('snippet', 'Pas de contenu.')
        subject = ""
        
        # Extraire le sujet
        headers = msg.get('payload', {}).get('headers', [])
        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
                break
        
        return {
            "content": snippet,
            "attachments": [],  # À implémenter si vous voulez gérer les pièces jointes
            "subject": subject,
            "sender": "Gmail"
        }
        
    except Exception as e:
        return {"content": f"Erreur lors de la lecture de Gmail : {str(e)}", "attachments": []}