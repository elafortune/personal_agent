# tools/calendar_tools.py
import json
from datetime import datetime
from typing import Optional
from langchain_core.tools import tool

from core.config import get_settings


# ─────────────────────────────────────────────
# Helpers OAuth2 Google Calendar
# ─────────────────────────────────────────────

def _get_calendar_service():
    """
    Authentifie et retourne un client Google Calendar API v3.

    Utilise le flow OAuth2 de google-auth-oauthlib :
        1. Charger le token depuis GoogleConfig.token_path s'il existe
        2. Si expiré, rafraîchir avec google.auth.transport.requests.Request()
        3. Sinon, lancer le flow interactif avec InstalledAppFlow.from_client_secrets_file()
           et sauvegarder le nouveau token dans token_path
        4. Construire le service avec googleapiclient.discovery.build("calendar", "v3", credentials=creds)

    Returns:
        Resource Google Calendar API prête à être appelée.
    """
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    config = get_settings().google
    creds = None

    if config.token_path.exists():
        creds = Credentials.from_authorized_user_file(
            str(config.token_path), config.scopes
        )

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(config.credentials_path), config.scopes
            )
            creds = flow.run_local_server(port=0)
        config.token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("calendar", "v3", credentials=creds)


# ─────────────────────────────────────────────
# Outils LangChain (@tool)
# ─────────────────────────────────────────────

@tool
def list_upcoming_events(max_results: int = 10) -> str:
    """
    Liste les prochains événements du calendrier Google.

    Récupère les événements à venir depuis maintenant (datetime.utcnow())
    via service.events().list() avec les paramètres :
        calendarId    = GoogleConfig.default_calendar_id
        timeMin       = datetime.utcnow().isoformat() + "Z"
        maxResults    = max_results
        singleEvents  = True
        orderBy       = "startTime"

    Chaque événement est converti en dict :
        {
            "event_id" : event["id"],
            "title"    : event.get("summary", "Sans titre"),
            "start"    : event["start"].get("dateTime", event["start"].get("date")),
            "end"      : event["end"].get("dateTime", event["end"].get("date")),
            "location" : event.get("location", ""),
        }

    Args:
        max_results: Nombre maximum d'événements à retourner.

    Returns:
        Chaîne JSON représentant la liste des événements.
    """
    service = _get_calendar_service()
    config = get_settings().google
    now = datetime.utcnow().isoformat() + "Z"

    events_result = service.events().list(
        calendarId=config.default_calendar_id,
        timeMin=now,
        maxResults=max_results,
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    events = [
        {
            "event_id": event["id"],
            "title": event.get("summary", "Sans titre"),
            "start": event["start"].get("dateTime", event["start"].get("date")),
            "end": event["end"].get("dateTime", event["end"].get("date")),
            "location": event.get("location", ""),
        }
        for event in events_result.get("items", [])
    ]

    return json.dumps(events, ensure_ascii=False, indent=2)


@tool
def create_event(
    title: str,
    start_datetime: str,
    end_datetime: str,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> str:
    """
    Crée un événement dans Google Calendar.

    Construit le corps de la requête et appelle service.events().insert().
    Les datetimes doivent être au format ISO 8601 :
        "2025-06-15T14:00:00" (sans fuseau) ou
        "2025-06-15T14:00:00+02:00" (avec fuseau).

    Si aucun fuseau n'est fourni, utilise GoogleConfig.default_timezone.

    Corps de la requête Google Calendar :
        {
            "summary"     : title,
            "description" : description,
            "location"    : location,
            "start"       : {"dateTime": start_datetime, "timeZone": timezone},
            "end"         : {"dateTime": end_datetime,   "timeZone": timezone},
        }

    Args:
        title          : Titre de l'événement.
        start_datetime : Début au format ISO 8601.
        end_datetime   : Fin au format ISO 8601.
        description    : Description optionnelle.
        location       : Lieu optionnel.

    Returns:
        Chaîne JSON avec l'event_id et le lien htmlLink de l'événement créé.
    """
    service = _get_calendar_service()
    config = get_settings().google

    body = {
        "summary": title,
        "start": {"dateTime": start_datetime, "timeZone": config.default_timezone},
        "end": {"dateTime": end_datetime, "timeZone": config.default_timezone},
    }
    if description:
        body["description"] = description
    if location:
        body["location"] = location

    event = service.events().insert(
        calendarId=config.default_calendar_id,
        body=body,
    ).execute()

    return json.dumps(
        {"event_id": event["id"], "link": event["htmlLink"]},
        ensure_ascii=False,
    )


@tool
def delete_event(event_id: str) -> str:
    """
    Supprime un événement Google Calendar par son identifiant.

    Appelle service.events().delete(
        calendarId=GoogleConfig.default_calendar_id,
        eventId=event_id
    ).execute()

    Args:
        event_id: Identifiant de l'événement (champ "event_id" retourné
                  par list_upcoming_events ou create_event).

    Returns:
        Message de confirmation : "Événement {event_id} supprimé."

    Raises:
        ValueError: Si l'événement n'existe pas (googleapiclient.errors.HttpError 404).
    """
    from googleapiclient.errors import HttpError

    service = _get_calendar_service()
    config = get_settings().google

    try:
        service.events().delete(
            calendarId=config.default_calendar_id,
            eventId=event_id,
        ).execute()
    except HttpError as e:
        if e.status_code == 404:
            raise ValueError(f"Événement introuvable : {event_id}") from e
        raise

    return f"Événement {event_id} supprimé."


# ─────────────────────────────────────────────
# Liste exportée pour bind_tools()
# ─────────────────────────────────────────────

CALENDAR_TOOLS = [list_upcoming_events, create_event, delete_event]
