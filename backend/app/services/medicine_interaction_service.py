"""
Medicine Interaction Detection Service
Checks for drug interactions using structured data
Never tells users to stop medications independently
"""
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class MedicineInteractionService:
    """Service for detecting medicine interactions"""
    
    def __init__(self):
        """Initialize interaction service with known interactions database"""
        # Structured interaction database
        # In production, this should be loaded from a reliable medical database
        # such as DrugBank, FDA, or similar authoritative sources
        self.interactions_db = self._load_interactions_database()
        
        self.disclaimer = """
⚠️ INTERACTION CHECK DISCLAIMER:
- This check is for informational purposes only
- Always consult your doctor or pharmacist about medicine interactions
- NEVER stop or change medications without professional medical advice
- This system may not detect all possible interactions
- New interactions may be discovered after this data was compiled
- Individual factors (age, conditions, allergies) affect interaction risk
"""
    
    def _load_interactions_database(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Load structured interactions database
        
        In production, this should:
        1. Load from authoritative medical database
        2. Be regularly updated
        3. Include comprehensive interaction data
        
        Returns:
            Dictionary mapping medicine names to list of interactions
        """
        # Example structured interactions data
        # Format: medicine_name -> [list of interactions]
        # Each interaction has: interacts_with, severity, description, effects, recommendation
        
        interactions = {
            # Common blood thinners
            "warfarin": [
                {
                    "interacts_with": ["aspirin", "ibuprofen", "naproxen"],
                    "severity": "severe",
                    "description": "Warfarin combined with NSAIDs significantly increases bleeding risk.",
                    "possible_effects": ["Increased bleeding risk", "Gastrointestinal bleeding", "Prolonged bleeding time"],
                    "recommendation": "Consult your doctor immediately. Alternative pain relievers may be recommended."
                },
                {
                    "interacts_with": ["vitamin k", "vitamin k supplements"],
                    "severity": "moderate",
                    "description": "Vitamin K can reduce the effectiveness of warfarin.",
                    "possible_effects": ["Reduced anticoagulant effect", "Increased clotting risk"],
                    "recommendation": "Maintain consistent vitamin K intake. Discuss dietary changes with your doctor."
                }
            ],
            
            # Antibiotics
            "metronidazole": [
                {
                    "interacts_with": ["alcohol"],
                    "severity": "severe",
                    "description": "Metronidazole and alcohol can cause severe reactions.",
                    "possible_effects": ["Severe nausea", "Vomiting", "Flushing", "Rapid heartbeat"],
                    "recommendation": "Avoid alcohol completely during treatment and for 3 days after completion."
                }
            ],
            
            # Statins
            "simvastatin": [
                {
                    "interacts_with": ["amlodipine"],
                    "severity": "moderate",
                    "description": "Amlodipine can increase simvastatin levels, raising risk of muscle problems.",
                    "possible_effects": ["Muscle pain", "Muscle weakness", "Risk of rhabdomyolysis"],
                    "recommendation": "Your doctor may adjust your statin dose. Report any unexplained muscle pain immediately."
                }
            ],
            
            # Blood pressure medications
            "lisinopril": [
                {
                    "interacts_with": ["potassium supplements", "potassium chloride"],
                    "severity": "moderate",
                    "description": "ACE inhibitors with potassium supplements can cause high potassium levels.",
                    "possible_effects": ["Hyperkalemia", "Irregular heartbeat", "Muscle weakness"],
                    "recommendation": "Consult your doctor before taking potassium supplements. Regular blood tests may be needed."
                }
            ],
            
            # Diabetes medications
            "metformin": [
                {
                    "interacts_with": ["alcohol"],
                    "severity": "moderate",
                    "description": "Alcohol with metformin increases risk of lactic acidosis.",
                    "possible_effects": ["Lactic acidosis", "Low blood sugar", "Nausea"],
                    "recommendation": "Limit alcohol consumption. Discuss safe alcohol limits with your doctor."
                }
            ],
            
            # Antidepressants
            "fluoxetine": [
                {
                    "interacts_with": ["tramadol", "tryptophan"],
                    "severity": "severe",
                    "description": "SSRIs with certain medications can cause serotonin syndrome.",
                    "possible_effects": ["Serotonin syndrome", "Confusion", "Rapid heartbeat", "High blood pressure"],
                    "recommendation": "Inform your doctor of all medications you're taking. Seek immediate medical attention if you experience symptoms."
                }
            ],
            
            # NSAIDs
            "ibuprofen": [
                {
                    "interacts_with": ["aspirin"],
                    "severity": "moderate",
                    "description": "Ibuprofen can reduce the cardioprotective effect of aspirin.",
                    "possible_effects": ["Reduced aspirin effectiveness", "Increased cardiovascular risk"],
                    "recommendation": "If taking aspirin for heart protection, consult your doctor before using ibuprofen."
                },
                {
                    "interacts_with": ["warfarin"],
                    "severity": "severe",
                    "description": "NSAIDs with warfarin significantly increase bleeding risk.",
                    "possible_effects": ["Increased bleeding risk", "Gastrointestinal bleeding"],
                    "recommendation": "Consult your doctor immediately. Alternative pain relievers may be recommended."
                }
            ],
            
            "aspirin": [
                {
                    "interacts_with": ["ibuprofen", "naproxen"],
                    "severity": "moderate",
                    "description": "Combining aspirin with other NSAIDs increases side effect risk.",
                    "possible_effects": ["Increased bleeding risk", "Stomach irritation", "Ulcer risk"],
                    "recommendation": "Avoid taking multiple NSAIDs together unless specifically directed by your doctor."
                }
            ],
        }
        
        return interactions
    
    def check_interactions(
        self,
        medicine_names: List[str]
    ) -> Dict[str, Any]:
        """
        Check for interactions between medicines
        
        Args:
            medicine_names: List of medicine names to check
            
        Returns:
            Dictionary with interaction results
        """
        if not medicine_names or len(medicine_names) < 2:
            return {
                "has_interactions": False,
                "interactions": [],
                "checked_medicines": medicine_names,
                "message": "Need at least 2 medicines to check for interactions",
                "disclaimer": self.disclaimer
            }
        
        try:
            # Normalize medicine names (lowercase, strip whitespace)
            normalized_names = [name.lower().strip() for name in medicine_names]
            
            # Find interactions
            found_interactions = []
            
            for i, medicine_a in enumerate(normalized_names):
                # Check if this medicine has known interactions
                if medicine_a in self.interactions_db:
                    interactions_list = self.interactions_db[medicine_a]
                    
                    # Check against all other medicines
                    for j, medicine_b in enumerate(normalized_names):
                        if i != j:  # Don't compare with itself
                            # Check if medicine_b interacts with medicine_a
                            for interaction in interactions_list:
                                interacting_medicines = [m.lower() for m in interaction["interacts_with"]]
                                
                                if medicine_b in interacting_medicines:
                                    # Found an interaction
                                    found_interactions.append({
                                        "medicine_a": medicine_names[i],  # Original case
                                        "medicine_b": medicine_names[j],  # Original case
                                        "severity": interaction["severity"],
                                        "description": interaction["description"],
                                        "possible_effects": interaction["possible_effects"],
                                        "recommendation": interaction["recommendation"]
                                    })
            
            # Remove duplicate interactions (A-B and B-A)
            unique_interactions = self._remove_duplicate_interactions(found_interactions)
            
            return {
                "has_interactions": len(unique_interactions) > 0,
                "interactions": unique_interactions,
                "checked_medicines": medicine_names,
                "disclaimer": self.disclaimer
            }
            
        except Exception as e:
            logger.error(f"Error checking interactions: {str(e)}")
            return {
                "has_interactions": None,
                "interactions": [],
                "checked_medicines": medicine_names,
                "error": "Interaction check could not be completed. Please consult your pharmacist or doctor.",
                "disclaimer": self.disclaimer
            }
    
    def _remove_duplicate_interactions(
        self,
        interactions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate interactions (e.g., A-B and B-A are the same)
        
        Args:
            interactions: List of interaction dictionaries
            
        Returns:
            List with duplicates removed
        """
        seen = set()
        unique = []
        
        for interaction in interactions:
            # Create a sorted tuple of the two medicines as a unique key
            key = tuple(sorted([
                interaction["medicine_a"].lower(),
                interaction["medicine_b"].lower()
            ]))
            
            if key not in seen:
                seen.add(key)
                unique.append(interaction)
        
        return unique
    
    def get_severity_info(self, severity: str) -> Dict[str, str]:
        """
        Get information about interaction severity levels
        
        Args:
            severity: Severity level (mild, moderate, severe)
            
        Returns:
            Dictionary with severity information
        """
        severity_info = {
            "severe": {
                "label": "Severe",
                "color": "red",
                "icon": "⚠️",
                "description": "This interaction may cause serious or life-threatening effects. Immediate medical attention may be required.",
                "action": "Contact your doctor or pharmacist immediately."
            },
            "moderate": {
                "label": "Moderate",
                "color": "orange",
                "icon": "⚡",
                "description": "This interaction may require monitoring or dosage adjustment.",
                "action": "Discuss with your doctor or pharmacist."
            },
            "mild": {
                "label": "Mild",
                "color": "yellow",
                "icon": "ℹ️",
                "description": "This interaction is generally minor but should be noted.",
                "action": "Inform your healthcare provider at your next visit."
            }
        }
        
        return severity_info.get(severity.lower(), {
            "label": "Unknown",
            "color": "gray",
            "icon": "❓",
            "description": "Severity not classified.",
            "action": "Consult your healthcare provider."
        })
    
    def check_new_medicine(
        self,
        new_medicine: str,
        existing_medicines: List[str]
    ) -> Dict[str, Any]:
        """
        Check if a new medicine interacts with existing medicines
        
        Args:
            new_medicine: Name of medicine being added
            existing_medicines: List of medicines already being taken
            
        Returns:
            Interaction check results
        """
        if not existing_medicines:
            return {
                "has_interactions": False,
                "interactions": [],
                "message": "No existing medicines to check against",
                "disclaimer": self.disclaimer
            }
        
        # Check interactions between new medicine and existing medicines
        all_medicines = [new_medicine] + existing_medicines
        return self.check_interactions(all_medicines)


# Singleton instance
medicine_interaction_service = MedicineInteractionService()
