from typing import TypedDict, List, Optional, Dict, Any
from langgraph.graph import StateGraph, END
from enum import Enum
import sys
import os
import random
import json
from datetime import datetime

# Ajout pour éviter le ModuleNotFoundError
sys.path.append(os.path.dirname(__file__))

# Import des modules (à adapter selon votre structure)
try:
    from agent.gmail_reader import get_last_gmail
    from agent.document_validator import validate_document
    from agent.dropbox_manager import archive_to_dropbox
    from agent.content_extractor import extract_content
except ImportError:
    print("Modules agents non trouvés, utilisation de mocks")

# ------- Énumérations pour les statuts --------
class ValidationStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CRITICAL = "critical"

class DocumentType(Enum):
    INVOICE = "facture"
    CONTRACT = "contrat"
    POLICE_REPORT = "pv_police"
    LEGAL_DOC = "document_juridique"
    OTHER = "autre"

# ------- État partagé étendu --------
class ExtendedAgentState(TypedDict):
    # Données d'entrée
    email_content: str
    attachments: List[str]
    
    # Traitement
    processed_content: Dict[str, Any]
    document_type: str
    extracted_data: Dict[str, Any]
    
    # Validations
    document_validation: Dict[str, Any]
    list_validation: Dict[str, Any]
    critical_activity_config: Dict[str, Any]
    
    # Archivage et harmonisation
    archived_references: List[str]
    harmonized_list: List[Dict[str, Any]]
    
    # Documents spécialisés
    police_report: Optional[Dict[str, Any]]
    legal_preparation: Dict[str, Any]
    
    # Validation finale
    content_validation: Dict[str, Any]
    
    # Suivi
    follow_up_actions: List[str]
    final_status: str
    error_log: List[str]

# ------- Fonctions utilitaires --------
def log_error(state: ExtendedAgentState, error: str) -> None:
    """Ajoute une erreur au log"""
    if "error_log" not in state:
        state["error_log"] = []
    state["error_log"].append(f"{datetime.now()}: {error}")

def mock_gmail_reader():
    """Mock pour la lecture Gmail"""
    return {
        "subject": "Facture client urgent",
        "content": "Veuillez traiter cette facture de 1250€",
        "attachments": ["facture_001.pdf", "contrat_base.docx"],
        "sender": "client@example.com"
    }

# ------- Étapes du workflow --------

def lecture_dernier_mail_gmail(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 1: Lecture du dernier email Gmail"""
    try:
        # Utilisation du vrai module ou mock
        try:
            content = get_last_gmail()
        except:
            content = mock_gmail_reader()
        
        return {
            **state,
            "email_content": content.get("content", ""),
            "attachments": content.get("attachments", [])
        }
    except Exception as e:
        log_error(state, f"Erreur lecture Gmail: {str(e)}")
        return state

def traitement(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 2: Traitement initial du contenu"""
    try:
        email_content = state.get("email_content", "")
        
        # Analyse du contenu pour déterminer le type de document
        document_types = {
            "facture": ["facture", "invoice", "montant", "€", "paiement"],
            "contrat": ["contrat", "accord", "signature", "engagement"],
            "pv_police": ["police", "infraction", "pv", "amende"],
            "juridique": ["juridique", "tribunal", "avocat", "procès"]
        }
        
        detected_type = "autre"
        for doc_type, keywords in document_types.items():
            if any(keyword.lower() in email_content.lower() for keyword in keywords):
                detected_type = doc_type
                break
        
        processed_content = {
            "type": detected_type,
            "priority": "high" if "urgent" in email_content.lower() else "normal",
            "extracted_amounts": [random.randint(100, 2000) for _ in range(random.randint(1, 3))],
            "key_entities": ["Client XYZ", "Facture 001", "Contrat Base"]
        }
        
        return {
            **state,
            "processed_content": processed_content,
            "document_type": detected_type
        }
    except Exception as e:
        log_error(state, f"Erreur traitement: {str(e)}")
        return state

def validation_documents(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 3: Validation des documents"""
    try:
        attachments = state.get("attachments", [])
        
        validation_results = []
        for attachment in attachments:
            # Simulation de validation
            is_valid = random.choice([True, True, False])  # 66% de chance d'être valide
            result = {
                "filename": attachment,
                "valid": is_valid,
                "format_ok": attachment.endswith(('.pdf', '.docx', '.jpg')),
                "size_ok": True,
                "readable": is_valid
            }
            validation_results.append(result)
        
        overall_valid = all(result["valid"] for result in validation_results)
        
        return {
            **state,
            "document_validation": {
                "status": "approved" if overall_valid else "rejected",
                "results": validation_results,
                "timestamp": datetime.now().isoformat()
            }
        }
    except Exception as e:
        log_error(state, f"Erreur validation documents: {str(e)}")
        return state

def validation_liste(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 4: Validation de la liste"""
    try:
        processed_content = state.get("processed_content", {})
        
        # Validation basée sur des règles métier
        validation_rules = {
            "amounts_valid": all(amount > 0 for amount in processed_content.get("extracted_amounts", [])),
            "type_recognized": processed_content.get("type") != "autre",
            "entities_extracted": len(processed_content.get("key_entities", [])) > 0
        }
        
        is_valid = all(validation_rules.values())
        
        return {
            **state,
            "list_validation": {
                "status": "approved" if is_valid else "pending",
                "rules_check": validation_rules,
                "requires_human_review": not is_valid
            }
        }
    except Exception as e:
        log_error(state, f"Erreur validation liste: {str(e)}")
        return state

def configuration_activite_critique(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 5: Configuration d'activité critique"""
    try:
        document_type = state.get("document_type", "autre")
        processed_content = state.get("processed_content", {})
        
        # Détermination si l'activité est critique
        is_critical = (
            processed_content.get("priority") == "high" or
            document_type in ["pv_police", "juridique"] or
            any(amount > 1000 for amount in processed_content.get("extracted_amounts", []))
        )
        
        critical_config = {
            "is_critical": is_critical,
            "escalation_level": "immediate" if is_critical else "standard",
            "requires_supervisor": is_critical,
            "auto_processing": not is_critical,
            "notification_channels": ["email", "sms"] if is_critical else ["email"]
        }
        
        return {
            **state,
            "critical_activity_config": critical_config
        }
    except Exception as e:
        log_error(state, f"Erreur configuration critique: {str(e)}")
        return state

def archivage_mail_dropbox(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 6: Archivage mail + Dropbox"""
    try:
        email_content = state.get("email_content", "")
        attachments = state.get("attachments", [])
        
        # Simulation d'archivage
        archive_references = []
        
        # Archivage de l'email
        email_ref = f"EMAIL_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        archive_references.append(email_ref)
        
        # Archivage des pièces jointes
        for attachment in attachments:
            file_ref = f"FILE_{attachment}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            archive_references.append(file_ref)
        
        return {
            **state,
            "archived_references": archive_references
        }
    except Exception as e:
        log_error(state, f"Erreur archivage: {str(e)}")
        return state

def liste_harmonisee(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 7: Création de la liste harmonisée"""
    try:
        processed_content = state.get("processed_content", {})
        document_validation = state.get("document_validation", {})
        
        harmonized_items = []
        
        # Harmonisation des données extraites
        for i, amount in enumerate(processed_content.get("extracted_amounts", [])):
            item = {
                "id": f"ITEM_{i+1}",
                "amount": amount,
                "currency": "EUR",
                "type": processed_content.get("type", "autre"),
                "status": document_validation.get("status", "pending"),
                "reference": f"REF_{random.randint(1000, 9999)}"
            }
            harmonized_items.append(item)
        
        return {
            **state,
            "harmonized_list": harmonized_items
        }
    except Exception as e:
        log_error(state, f"Erreur harmonisation: {str(e)}")
        return state

def pv_de_police(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 8: Traitement PV de police (si applicable)"""
    try:
        document_type = state.get("document_type", "")
        
        if document_type == "pv_police":
            police_report = {
                "report_number": f"PV_{random.randint(100000, 999999)}",
                "infraction_type": "Excès de vitesse",
                "amount": random.randint(68, 375),
                "due_date": "2024-12-31",
                "payment_options": ["online", "mail", "office"],
                "contest_deadline": "45 jours"
            }
            
            return {
                **state,
                "police_report": police_report
            }
        
        return {
            **state,
            "police_report": None
        }
    except Exception as e:
        log_error(state, f"Erreur PV police: {str(e)}")
        return state

def preparations_archives_validation(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 9: Préparations d'archives & Validation"""
    try:
        archived_references = state.get("archived_references", [])
        harmonized_list = state.get("harmonized_list", [])
        
        preparation_summary = {
            "total_items": len(harmonized_list),
            "total_archived": len(archived_references),
            "preparation_date": datetime.now().isoformat(),
            "ready_for_validation": True,
            "archive_integrity": "verified",
            "metadata_complete": True
        }
        
        return {
            **state,
            "legal_preparation": preparation_summary
        }
    except Exception as e:
        log_error(state, f"Erreur préparation archives: {str(e)}")
        return state

def validation_contentieux(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 10: Validation contentieux"""
    try:
        critical_config = state.get("critical_activity_config", {})
        police_report = state.get("police_report")
        
        contentieux_validation = {
            "requires_legal_review": critical_config.get("is_critical", False),
            "legal_risk_level": "high" if police_report else "low",
            "approval_status": "pending_review" if critical_config.get("requires_supervisor") else "auto_approved",
            "legal_notes": "Révision manuelle requise" if critical_config.get("is_critical") else "Traitement automatique"
        }
        
        return {
            **state,
            "content_validation": contentieux_validation
        }
    except Exception as e:
        log_error(state, f"Erreur validation contentieux: {str(e)}")
        return state

def suivi_appel(state: ExtendedAgentState) -> ExtendedAgentState:
    """Étape 11: Suivi / Appel final"""
    try:
        content_validation = state.get("content_validation", {})
        critical_config = state.get("critical_activity_config", {})
        
        follow_up_actions = []
        
        if content_validation.get("requires_legal_review"):
            follow_up_actions.append("Planifier révision juridique")
        
        if critical_config.get("requires_supervisor"):
            follow_up_actions.append("Notifier superviseur")
        
        if state.get("police_report"):
            follow_up_actions.append("Programmer rappel échéance PV")
        
        follow_up_actions.append("Envoyer confirmation client")
        
        # Détermination du statut final
        if state.get("error_log"):
            final_status = "completed_with_errors"
        elif content_validation.get("approval_status") == "pending_review":
            final_status = "pending_manual_review"
        else:
            final_status = "completed_successfully"
        
        return {
            **state,
            "follow_up_actions": follow_up_actions,
            "final_status": final_status
        }
    except Exception as e:
        log_error(state, f"Erreur suivi: {str(e)}")
        return state

# ------- Fonctions de routage conditionnelles --------

def should_process_police_report(state: ExtendedAgentState) -> str:
    """Détermine si on doit traiter un PV de police"""
    if state.get("document_type") == "pv_police":
        return "pv_de_police"
    return "preparations_archives_validation"

def should_require_manual_validation(state: ExtendedAgentState) -> str:
    """Détermine si une validation manuelle est requise"""
    critical_config = state.get("critical_activity_config", {})
    if critical_config.get("requires_supervisor"):
        return "validation_contentieux"
    return "suivi_appel"

# ------- Construction du graphe LangGraph étendu --------

def create_extended_graph():
    """Crée le graphe LangGraph étendu selon l'architecture"""
    builder = StateGraph(ExtendedAgentState)
    
    # Point d'entrée
    builder.set_entry_point("lecture_dernier_mail_gmail")
    
    # Ajout des nœuds
    builder.add_node("lecture_dernier_mail_gmail", lecture_dernier_mail_gmail)
    builder.add_node("traitement", traitement)
    builder.add_node("validation_documents", validation_documents)
    builder.add_node("validation_liste", validation_liste)
    builder.add_node("configuration_activite_critique", configuration_activite_critique)
    builder.add_node("archivage_mail_dropbox", archivage_mail_dropbox)
    builder.add_node("liste_harmonisee", liste_harmonisee)
    builder.add_node("pv_de_police", pv_de_police)
    builder.add_node("preparations_archives_validation", preparations_archives_validation)
    builder.add_node("validation_contentieux", validation_contentieux)
    builder.add_node("suivi_appel", suivi_appel)
    
    # Ajout des connexions (edges)
    builder.add_edge("lecture_dernier_mail_gmail", "traitement")
    builder.add_edge("traitement", "validation_documents")
    builder.add_edge("validation_documents", "validation_liste")
    builder.add_edge("validation_liste", "configuration_activite_critique")
    builder.add_edge("configuration_activite_critique", "archivage_mail_dropbox")
    builder.add_edge("archivage_mail_dropbox", "liste_harmonisee")
    
    # Routage conditionnel pour le PV de police
    builder.add_conditional_edges(
        "liste_harmonisee",
        should_process_police_report,
        {
            "pv_de_police": "pv_de_police",
            "preparations_archives_validation": "preparations_archives_validation"
        }
    )
    
    builder.add_edge("pv_de_police", "preparations_archives_validation")
    
    # Routage conditionnel pour la validation
    builder.add_conditional_edges(
        "preparations_archives_validation",
        should_require_manual_validation,
        {
            "validation_contentieux": "validation_contentieux",
            "suivi_appel": "suivi_appel"
        }
    )
    
    builder.add_edge("validation_contentieux", "suivi_appel")
    builder.add_edge("suivi_appel", END)
    
    return builder.compile()

# ------- Fonctions utilitaires pour l'exécution --------

def run_workflow(initial_state: Optional[ExtendedAgentState] = None):
    """Exécute le workflow complet"""
    graph = create_extended_graph()
    
    if initial_state is None:
        initial_state = ExtendedAgentState(
            email_content="",
            attachments=[],
            processed_content={},
            document_type="",
            extracted_data={},
            document_validation={},
            list_validation={},
            critical_activity_config={},
            archived_references=[],
            harmonized_list=[],
            police_report=None,
            legal_preparation={},
            content_validation={},
            follow_up_actions=[],
            final_status="",
            error_log=[]
        )
    
    try:
        # Exécution du graphe
        result = graph.invoke(initial_state)
        return result
    except Exception as e:
        print(f"Erreur lors de l'exécution du workflow: {str(e)}")
        return None

def print_workflow_summary(result: ExtendedAgentState):
    """Affiche un résumé du workflow exécuté"""
    if not result:
        print("❌ Aucun résultat à afficher")
        return
    
    print("=" * 50)
    print("📋 RÉSUMÉ DU WORKFLOW")
    print("=" * 50)
    
    print(f"📧 Type de document: {result.get('document_type', 'Non défini')}")
    print(f"📊 Statut final: {result.get('final_status', 'Non défini')}")
    
    if result.get('critical_activity_config', {}).get('is_critical'):
        print("🚨 Activité critique détectée")
    
    if result.get('police_report'):
        print("🚓 PV de police traité")
    
    print(f"📁 Références archivées: {len(result.get('archived_references', []))}")
    print(f"📋 Éléments harmonisés: {len(result.get('harmonized_list', []))}")
    print(f"✅ Actions de suivi: {len(result.get('follow_up_actions', []))}")
    
    if result.get('error_log'):
        print(f"⚠️  Erreurs détectées: {len(result.get('error_log', []))}")
        for error in result.get('error_log', []):
            print(f"   - {error}")
    
    print("=" * 50)

# Export du graphe principal
extended_graph = create_extended_graph()

# Exemple d'utilisation
if __name__ == "__main__":
    print("🚀 Démarrage du workflow étendu...")
    result = run_workflow()
    else:
        print("❌ Échec de l'exécution du workflow")

graph = extended_graph

# Exemple d'utilisation
if __name__ == "__main__":
    print("🚀 Démarrage du workflow étendu...")
    result = run_workflow()
    if result:
        print_workflow_summary(result)
    else:
        print("❌ Échec de l'exécution du workflow")

graph = extended_graph
