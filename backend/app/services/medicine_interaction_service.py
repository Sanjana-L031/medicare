"""
Medicine Interaction Detection Service
Checks for drug interactions using structured data
Never tells users to stop medications independently
"""
import logging
import re
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Tokens that carry no identity (strengths, pack forms, filler words)
NOISE_TOKENS = {
    'mg', 'mcg', 'ml', 'g', 'gr', 'tab', 'tabs', 'tablet', 'tablets',
    'cap', 'caps', 'capsule', 'capsules', 'sr', 'er', 'mr', 'xr', 'ds',
    'forte', 'plus', 'od', 'bd', 'tds', 'qid', 'usp', 'ip', 'usp',
    'supplements', 'supplement', 'tablet(s)', 'and', 'the'
}

# Brand -> known-ingredient aliases (normalized keys). Add freely; the
# matcher also does direct contains/token matching, so this list only needs
# the brands whose names share nothing with the generic name.
BRAND_ALIASES = {
    # paracetamol / acetaminophen
    'paracetamol': 'paracetamol',
    'acetaminophen': 'paracetamol',
    'crocin': 'paracetamol',
    'dolo': 'paracetamol',
    'calpol': 'paracetamol',
    'pcm': 'paracetamol',
    'metacin': 'paracetamol',
    'pyrigesic': 'paracetamol',
    # nsaids
    'ibuprofen': 'ibuprofen',
    'brufen': 'ibuprofen',
    'advil': 'ibuprofen',
    'motrin': 'ibuprofen',
    'nurofen': 'ibuprofen',
    'ibugesic': 'ibuprofen',
    'naproxen': 'naproxen',
    'naprosyn': 'naproxen',
    'aspirin': 'aspirin',
    'acetylsalicylic acid': 'aspirin',
    'disprin': 'aspirin',
    'ecosprin': 'aspirin',
    'aspirin bp': 'aspirin',
    # anticoagulants
    'warfarin': 'warfarin',
    'warf': 'warfarin',
    'coumadin': 'warfarin',
    'acitrom': 'warfarin',
    # antibiotics
    'metronidazole': 'metronidazole',
    'flagyl': 'metronidazole',
    'metrogyi': 'metronidazole',
    'metrogyl': 'metronidazole',
    # statins / cv
    'simvastatin': 'simvastatin',
    'simvotin': 'simvastatin',
    'zocor': 'simvastatin',
    'amlodipine': 'amlodipine',
    'amlopres': 'amlodipine',
    'amlop': 'amlodipine',
    'lisinopril': 'lisinopril',
    'zestril': 'lisinopril',
    'lisinop': 'lisinopril',
    # diabetes
    'metformin': 'metformin',
    'glucophage': 'metformin',
    'glycomet': 'metformin',
    'metamin': 'metformin',
    # antidepressants
    'fluoxetine': 'fluoxetine',
    'prozac': 'fluoxetine',
    'fludac': 'fluoxetine',
    'tramadol': 'tramadol',
    'ultracet': 'tramadol',
    'tryptophan': 'tryptophan',
    # supplements
    'potassium': 'potassium',
    'potassium chloride': 'potassium',
    'kcl': 'potassium',
    'vitamin k': 'vitamin k',
    'alcohol': 'alcohol',
}


class MedicineInteractionService:
    """Service for detecting medicine interactions"""
    
    def __init__(self):
        """Initialize interaction service with known interactions database"""
        self.interactions_db = self._load_interactions_database()
        self._alias_map = {
            normalized_alias: canonical
            for normalized_alias, canonical in BRAND_ALIASES.items()
        }
        # Canonical generic names that have interaction entries
        self._db_keys = list(self.interactions_db.keys())
        
        self.disclaimer = """
⚠️ INTERACTION CHECK DISCLAIMER:
- This check is for informational purposes only
- Always consult your doctor or pharmacist about medicine interactions
- NEVER stop or change medications without professional medical advice
- This system may not detect all possible interactions
- New interactions may be discovered after this data was compiled
- Individual factors (age, conditions, allergies) affect interaction risk
- 'No interactions found' means none are listed in this app's reference
  table - it is NOT a guarantee that medicines are safe together
"""
    
    # ------------------------------------------------------------------
    # Flexible name matching
    # ------------------------------------------------------------------
    
    @staticmethod
    def _clean(name: str) -> str:
        """Lowercase, strip strengths/forms/filler words from a medicine name."""
        if not isinstance(name, str):
            return ""
        lowered = name.lower()
        lowered = re.sub(r"[^a-z0-9\s]", " ", lowered)
        tokens = [
            tok for tok in lowered.split()
            if tok and not tok.isdigit() and tok not in NOISE_TOKENS
        ]
        return " ".join(tokens)
    
    def _resolve(self, name: str) -> List[str]:
        """
        Map a user-entered name (generic, brand, or 'Ibuprofen 400mg tab')
        to the canonical interaction-database keys it may refer to.
        Returns 0..n keys; unknown names return [].
        """
        cleaned = self._clean(name)
        if not cleaned:
            return []
        
        hits = set()
        
        # Direct containment against known generic keys
        for key in self._db_keys:
            key_cleaned = self._clean(key)
            if key_cleaned and (key_cleaned in cleaned or cleaned in key_cleaned):
                hits.add(key)
        
        # Alias table (brands etc.)
        for alias, canonical in self._alias_map.items():
            if (alias in cleaned or cleaned in alias) and canonical in self.interactions_db:
                hits.add(canonical)
        
        return sorted(hits)
    
    @staticmethod
    def _phrase_matches(candidate_names: List[str], phrase: str) -> bool:
        """
        True when any cleaned candidate string matches the interacting-with
        phrase, by containment or by sharing a significant token (>=3 chars,
        not a filler word). Letting 'potassium chloride' match the phrase
        'potassium supplements' is intentional recall for supplements.
        """
        phrase_tokens = {t for t in phrase.split() if len(t) >= 3 and t not in NOISE_TOKENS}
        if not phrase_tokens:
            return False
        for candidate in candidate_names:
            cand_tokens = set(candidate.split())
            if phrase in candidate or candidate in phrase:
                return True
            if phrase_tokens & (cand_tokens | {t for t in cand_tokens if len(t) >= 3}):
                shared = phrase_tokens & cand_tokens
                if shared:
                    return True
        return False
    
    # ------------------------------------------------------------------
    # Interaction data
    # ------------------------------------------------------------------
    
    def _load_interactions_database(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Structured interaction entries.

        In production this should be loaded from an authoritative medical
        database (DrugBank, FDA, etc.) and refreshed regularly.
        """
        interactions = {
            "warfarin": [
                {
                    "interacts_with": ["aspirin", "ibuprofen", "naproxen"],
                    "severity": "severe",
                    "description": "Warfarin combined with NSAIDs significantly increases bleeding risk.",
                    "possible_effects": ["Increased bleeding risk", "Gastrointestinal bleeding", "Prolonged bleeding time"],
                    "recommendation": "Consult your doctor immediately. Alternative pain relievers may be recommended."
                },
                {
                    "interacts_with": ["paracetamol"],
                    "severity": "moderate",
                    "description": "Regular paracetamol use can increase warfarin's effect and bleeding risk.",
                    "possible_effects": ["Increased INR", "Bleeding risk with prolonged use"],
                    "recommendation": "Occasional use is usually fine. Consult your doctor if you need paracetamol regularly."
                },
                {
                    "interacts_with": ["vitamin k"],
                    "severity": "moderate",
                    "description": "Vitamin K can reduce the effectiveness of warfarin.",
                    "possible_effects": ["Reduced anticoagulant effect", "Increased clotting risk"],
                    "recommendation": "Maintain consistent vitamin K intake. Discuss dietary changes with your doctor."
                }
            ],
            
            "metronidazole": [
                {
                    "interacts_with": ["alcohol"],
                    "severity": "severe",
                    "description": "Metronidazole and alcohol can cause severe reactions.",
                    "possible_effects": ["Severe nausea", "Vomiting", "Flushing", "Rapid heartbeat"],
                    "recommendation": "Avoid alcohol completely during treatment and for 3 days after completion."
                }
            ],
            
            "simvastatin": [
                {
                    "interacts_with": ["amlodipine"],
                    "severity": "moderate",
                    "description": "Amlodipine can increase simvastatin levels, raising risk of muscle problems.",
                    "possible_effects": ["Muscle pain", "Muscle weakness", "Risk of rhabdomyolysis"],
                    "recommendation": "Your doctor may adjust your statin dose. Report any unexplained muscle pain immediately."
                }
            ],
            
            "lisinopril": [
                {
                    "interacts_with": ["potassium"],
                    "severity": "moderate",
                    "description": "ACE inhibitors with potassium supplements can cause high potassium levels.",
                    "possible_effects": ["Hyperkalemia", "Irregular heartbeat", "Muscle weakness"],
                    "recommendation": "Consult your doctor before taking potassium supplements. Regular blood tests may be needed."
                }
            ],
            
            "metformin": [
                {
                    "interacts_with": ["alcohol"],
                    "severity": "moderate",
                    "description": "Alcohol with metformin increases risk of lactic acidosis.",
                    "possible_effects": ["Lactic acidosis", "Low blood sugar", "Nausea"],
                    "recommendation": "Limit alcohol consumption. Discuss safe alcohol limits with your doctor."
                }
            ],
            
            "fluoxetine": [
                {
                    "interacts_with": ["tramadol", "tryptophan"],
                    "severity": "severe",
                    "description": "SSRIs with certain medications can cause serotonin syndrome.",
                    "possible_effects": ["Serotonin syndrome", "Confusion", "Rapid heartbeat", "High blood pressure"],
                    "recommendation": "Inform your doctor of all medications you're taking. Seek immediate medical attention if you experience symptoms."
                }
            ],
            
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
            
            "paracetamol": [
                {
                    "interacts_with": ["warfarin"],
                    "severity": "moderate",
                    "description": "Regular paracetamol use can increase warfarin's anticoagulant effect.",
                    "possible_effects": ["Increased INR", "Higher bleeding risk with prolonged use"],
                    "recommendation": "Occasional doses are usually acceptable; discuss regular use with your doctor."
                },
                {
                    "interacts_with": ["alcohol"],
                    "severity": "moderate",
                    "description": "Heavy alcohol use with paracetamol increases liver toxicity risk.",
                    "possible_effects": ["Liver stress", "Raised liver enzymes"],
                    "recommendation": "Limit alcohol while taking paracetamol, especially with regular dosing."
                }
            ],
        }
        
        return interactions
    
    # ------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------
    
    def check_interactions(
        self,
        medicine_names: List[str]
    ) -> Dict[str, Any]:
        """
        Check for interactions between medicines.

        Matching is flexible: names are normalized, brand aliases resolve to
        their generic key, strengths/forms are ignored, and containment or a
        shared significant token counts as a match. Pairs are deduplicated by
        resolved generic keys, so one drug entered twice reports once.
        """
        medicine_names = [n for n in (medicine_names or []) if isinstance(n, str) and n.strip()]
        
        if len(medicine_names) < 2:
            return {
                "has_interactions": False,
                "interactions": [],
                "checked_medicines": medicine_names,
                "message": "Need at least 2 medicines to check for interactions",
                "disclaimer": self.disclaimer
            }
        
        try:
            # Participant model: every entered name is a participant carrying
            # its display label, cleaned string, and resolved canonical keys
            # (0..n). Substances that only ever appear as the 'interacts_with'
            # side (potassium, alcohol, vitamin K) legitimately resolve to no
            # key, so partners are matched against names, not just keys.
            participants = []
            seen_labels = set()
            
            for name in medicine_names:
                cleaned = self._clean(name)
                if not cleaned or cleaned in seen_labels:
                    continue
                seen_labels.add(cleaned)
                participants.append({
                    'label': name,
                    'clean': cleaned,
                    'keys': set(self._resolve(name))
                })
            
            found_interactions = []
            seen_pairs = set()
            
            def partner_identity(participant):
                return sorted(participant['keys'])[0] if participant['keys'] else participant['clean']
            
            for key_a, entries in self.interactions_db.items():
                medicine_a_sides = [p for p in participants if key_a in p['keys']]
                if not medicine_a_sides:
                    continue
                
                for entry in entries:
                    for phrase in entry["interacts_with"]:
                        phrase_cleaned = self._clean(phrase)
                        
                        for side_a in medicine_a_sides:
                            for partner in participants:
                                if partner is side_a:
                                    continue
                                # Same drug entered under two labels: not a pair
                                if key_a in partner['keys']:
                                    continue
                                
                                partner_names = [partner['clean']] + [
                                    self._clean(k) for k in partner['keys']
                                ]
                                if not self._phrase_matches(partner_names, phrase_cleaned):
                                    continue
                                
                                pair = tuple(sorted([key_a, partner_identity(partner)]))
                                if pair in seen_pairs:
                                    continue
                                seen_pairs.add(pair)
                                
                                found_interactions.append({
                                    "medicine_a": side_a['label'],
                                    "medicine_b": partner['label'],
                                    "severity": entry["severity"],
                                    "description": entry["description"],
                                    "possible_effects": entry["possible_effects"],
                                    "recommendation": entry["recommendation"]
                                })
            
            return {
                "has_interactions": len(found_interactions) > 0,
                "interactions": found_interactions,
                "checked_medicines": medicine_names,
                "disclaimer": self.disclaimer
            }
        
        except Exception as e:
            logger.error(f"Error checking interactions: {str(e)}")
            return {
                "has_interactions": False,
                "interactions": [],
                "checked_medicines": medicine_names,
                "error": "Interaction check could not be completed. Please consult your pharmacist or doctor.",
                "disclaimer": self.disclaimer
            }
    
    def check_new_medicine(
        self,
        new_medicine: str,
        existing_medicines: List[str]
    ) -> Dict[str, Any]:
        """Check a new medicine against existing ones"""
        if not existing_medicines:
            return {
                "has_interactions": False,
                "interactions": [],
                "message": "No existing medicines to check against",
                "disclaimer": self.disclaimer
            }
        return self.check_interactions([new_medicine] + existing_medicines)


# Singleton instance
medicine_interaction_service = MedicineInteractionService()
