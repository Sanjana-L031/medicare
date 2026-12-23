"""
PII Masking Service
Masks personally identifiable information in medical documents while preserving medical data
"""
import re
import logging
from typing import Dict, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class PIIMaskingService:
    """
    Service to detect and mask personally identifiable information (PII)
    while preserving medical test results and values
    """
    
    def __init__(self):
        """Initialize PII masking service"""
        
        # Common Indian name patterns (both given names and surnames)
        self.common_indian_names = {
            # Common first names
            'kumar', 'raj', 'rahul', 'amit', 'suresh', 'ramesh', 'vijay', 'anand',
            'priya', 'deepa', 'anita', 'kavita', 'sneha', 'pooja', 'ravi', 'arun',
            'sanjay', 'manoj', 'ashok', 'ganesh', 'krishna', 'lakshmi', 'sarita',
            # Common surnames
            'sharma', 'verma', 'patel', 'singh', 'kumar', 'reddy', 'nair', 'iyer',
            'rao', 'gupta', 'agarwal', 'jain', 'mehta', 'shah', 'desai', 'pillai'
        }
        
        # Patterns for PII detection
        self.phone_pattern = re.compile(
            r'(\+91[-\s]?)?[6-9]\d{9}|'  # Indian mobile
            r'\d{3}[-\.\s]?\d{3}[-\.\s]?\d{4}|'  # US format
            r'\d{5}[-\s]?\d{5}'  # Indian landline
        )
        
        self.email_pattern = re.compile(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        )
        
        # Address patterns (Indian specific)
        self.address_keywords = [
            'street', 'road', 'colony', 'nagar', 'puram', 'ganj', 'bagh',
            'apartment', 'flat', 'floor', 'building', 'house', 'plot',
            'sector', 'phase', 'block', 'ward', 'lane', 'cross',
            'pin', 'pincode', 'zip', 'postal'
        ]
        
        # Date patterns (for DOB)
        self.dob_pattern = re.compile(
            r'(?:dob|d\.o\.b|date\s+of\s+birth|birth\s+date)[\s:]*'
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|'
            r'\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{2,4})',
            re.IGNORECASE
        )
        
        # Age pattern (to preserve age but mask DOB)
        self.age_pattern = re.compile(
            r'\b(?:age|age\s*:)?\s*(\d{1,3})\s*(?:years?|yrs?|y)\b',
            re.IGNORECASE
        )
        
        # ID numbers (Aadhaar, PAN, etc.)
        self.aadhaar_pattern = re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b')
        self.pan_pattern = re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b')
        
        # Medical terms to preserve (never mask these)
        self.medical_terms = {
            'hemoglobin', 'hb', 'rbc', 'wbc', 'platelet', 'glucose', 'cholesterol',
            'triglycerides', 'hdl', 'ldl', 'creatinine', 'urea', 'sodium', 'potassium',
            'calcium', 'tsh', 'bilirubin', 'albumin', 'protein', 'esr', 'hematocrit',
            'mcv', 'mch', 'mchc', 'neutrophils', 'lymphocytes', 'eosinophils',
            'monocytes', 'basophils', 'vitamin', 'iron', 'ferritin', 'folate',
            'ast', 'alt', 'alkaline', 'phosphatase', 'mg/dl', 'g/dl', 'mmol/l',
            'cells/cumm', 'percentage', 'count', 'level', 'value', 'result'
        }
        
        # Medical facilities to preserve (but mask specific addresses)
        self.facility_keywords = {
            'hospital', 'clinic', 'laboratory', 'lab', 'diagnostic', 'pathology',
            'medical', 'health', 'care', 'center', 'centre'
        }
    
    def mask_document(
        self, 
        text: str, 
        metadata: Optional[Dict] = None
    ) -> Tuple[str, Dict]:
        """
        Mask PII in document text while preserving medical data
        
        Args:
            text: Original extracted text from document
            metadata: Optional metadata dictionary with patient info
            
        Returns:
            Tuple of (masked_text, masking_report)
            - masked_text: Text with PII replaced by placeholders
            - masking_report: Dictionary with statistics about what was masked
        """
        masked_text = text
        masking_report = {
            'names_masked': 0,
            'phones_masked': 0,
            'emails_masked': 0,
            'addresses_masked': 0,
            'ids_masked': 0,
            'dobs_masked': 0,
            'medical_data_preserved': True
        }
        
        # 1. Mask patient name from metadata first
        if metadata and metadata.get('patient_name'):
            patient_name = metadata['patient_name']
            masked_text, count = self._mask_name(masked_text, patient_name)
            masking_report['names_masked'] += count
        
        # 2. Mask phone numbers
        masked_text, count = self._mask_phones(masked_text)
        masking_report['phones_masked'] = count
        
        # 3. Mask email addresses
        masked_text, count = self._mask_emails(masked_text)
        masking_report['emails_masked'] = count
        
        # 4. Mask ID numbers (Aadhaar, PAN, etc.)
        masked_text, count = self._mask_ids(masked_text)
        masking_report['ids_masked'] = count
        
        # 5. Mask date of birth
        masked_text, count = self._mask_dob(masked_text)
        masking_report['dobs_masked'] = count
        
        # 6. Mask addresses (more complex, preserve lab names)
        masked_text, count = self._mask_addresses(masked_text)
        masking_report['addresses_masked'] = count
        
        # 7. Detect and mask additional names (heuristic-based)
        masked_text, count = self._mask_potential_names(masked_text)
        masking_report['names_masked'] += count
        
        return masked_text, masking_report
    
    def _mask_name(self, text: str, name: str) -> Tuple[str, int]:
        """
        Mask a specific name throughout the text
        
        Returns:
            (masked_text, count_of_replacements)
        """
        if not name or len(name.strip()) < 3:
            return text, 0
        
        # Create pattern that matches the name (case-insensitive)
        # Handle variations: "John Doe", "Mr. John Doe", "Dr. John Doe"
        name_escaped = re.escape(name.strip())
        pattern = re.compile(
            rf'\b(?:mr\.?|ms\.?|mrs\.?|dr\.?|prof\.?)?\s*{name_escaped}\b',
            re.IGNORECASE
        )
        
        count = len(pattern.findall(text))
        masked_text = pattern.sub('[PATIENT NAME]', text)
        
        return masked_text, count
    
    def _mask_phones(self, text: str) -> Tuple[str, int]:
        """Mask phone numbers"""
        matches = self.phone_pattern.findall(text)
        count = len(matches)
        
        masked_text = self.phone_pattern.sub('[PHONE NUMBER]', text)
        return masked_text, count
    
    def _mask_emails(self, text: str) -> Tuple[str, int]:
        """Mask email addresses"""
        matches = self.email_pattern.findall(text)
        count = len(matches)
        
        masked_text = self.email_pattern.sub('[EMAIL ADDRESS]', text)
        return masked_text, count
    
    def _mask_ids(self, text: str) -> Tuple[str, int]:
        """Mask ID numbers (Aadhaar, PAN, etc.)"""
        count = 0
        
        # Mask Aadhaar numbers
        aadhaar_matches = self.aadhaar_pattern.findall(text)
        count += len(aadhaar_matches)
        text = self.aadhaar_pattern.sub('[AADHAAR NUMBER]', text)
        
        # Mask PAN numbers
        pan_matches = self.pan_pattern.findall(text)
        count += len(pan_matches)
        text = self.pan_pattern.sub('[PAN NUMBER]', text)
        
        return text, count
    
    def _mask_dob(self, text: str) -> Tuple[str, int]:
        """
        Mask date of birth but preserve age if present
        """
        count = 0
        
        # First, extract age if present (to preserve it)
        age_match = self.age_pattern.search(text)
        preserved_age = None
        if age_match:
            preserved_age = age_match.group(1)
        
        # Mask DOB patterns
        dob_matches = self.dob_pattern.findall(text)
        count = len(dob_matches)
        
        if preserved_age:
            # Replace DOB but keep age
            text = self.dob_pattern.sub(f'DOB: [MASKED] (Age: {preserved_age} years)', text)
        else:
            text = self.dob_pattern.sub('DOB: [MASKED]', text)
        
        return text, count
    
    def _mask_addresses(self, text: str) -> Tuple[str, int]:
        """
        Mask address information while preserving lab/hospital names
        """
        count = 0
        lines = text.split('\n')
        masked_lines = []
        
        for line in lines:
            line_lower = line.lower()
            
            # Check if line contains address keywords
            has_address_keyword = any(kw in line_lower for kw in self.address_keywords)
            
            # Check if line has facility name (preserve these)
            has_facility = any(kw in line_lower for kw in self.facility_keywords)
            
            # If has address keywords but not facility name, mask it
            if has_address_keyword and not has_facility:
                # Don't mask if it's a medical result line
                if not self._is_medical_result_line(line):
                    masked_lines.append('[ADDRESS LINE MASKED]')
                    count += 1
                else:
                    masked_lines.append(line)
            else:
                masked_lines.append(line)
        
        return '\n'.join(masked_lines), count
    
    def _mask_potential_names(self, text: str) -> Tuple[str, int]:
        """
        Detect and mask potential names using heuristics
        Looks for capitalized words that appear to be names
        """
        count = 0
        
        # Pattern: Line starting with "Patient:" or "Name:" followed by text
        patient_label_pattern = re.compile(
            r'(?:patient|name|patient\s+name)[\s:]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            re.IGNORECASE
        )
        
        matches = patient_label_pattern.findall(text)
        for match in matches:
            # Check if it's likely a name (not a medical term)
            if self._is_likely_name(match):
                text = text.replace(match, '[PATIENT NAME]')
                count += 1
        
        return text, count
    
    def _is_likely_name(self, text: str) -> bool:
        """
        Heuristic to determine if text is likely a person's name
        """
        if not text or len(text) < 3:
            return False
        
        text_lower = text.lower()
        
        # Check if it's a medical term (don't mask)
        if any(term in text_lower for term in self.medical_terms):
            return False
        
        # Check if it's a common Indian name
        words = text_lower.split()
        if any(word in self.common_indian_names for word in words):
            return True
        
        # Check capitalization pattern (Title Case suggests name)
        if text == text.title() and len(text.split()) <= 4:
            return True
        
        return False
    
    def _is_medical_result_line(self, line: str) -> bool:
        """
        Check if a line contains medical test results (don't mask these)
        """
        line_lower = line.lower()
        
        # Check for medical terms
        if any(term in line_lower for term in self.medical_terms):
            return True
        
        # Check for numeric values with units (e.g., "12.5 g/dL")
        if re.search(r'\d+\.?\d*\s*[a-z/%]+', line_lower):
            return True
        
        # Check for percentage values
        if '%' in line:
            return True
        
        return False
    
    def mask_metadata(self, metadata: Dict) -> Dict:
        """
        Mask PII in metadata dictionary
        
        Args:
            metadata: Original metadata dictionary
            
        Returns:
            Masked metadata dictionary
        """
        if not metadata:
            return {}
        
        masked_metadata = metadata.copy()
        
        # Mask patient name
        if 'patient_name' in masked_metadata:
            masked_metadata['patient_name'] = '[PATIENT NAME]'
        
        # Keep laboratory name (facility info is okay)
        # but mask laboratory address if present
        if 'laboratory_address' in masked_metadata:
            masked_metadata['laboratory_address'] = '[LABORATORY ADDRESS]'
        
        # Mask doctor name
        if 'doctor_name' in masked_metadata:
            masked_metadata['doctor_name'] = '[DOCTOR NAME]'
        
        # Keep report_id (it's not directly identifying without context)
        # Keep report_date (medical timeline is important)
        
        return masked_metadata
    
    def create_masking_summary(self, masking_report: Dict) -> str:
        """
        Create human-readable summary of what was masked
        
        Args:
            masking_report: Dictionary from mask_document
            
        Returns:
            Formatted summary string
        """
        summary_parts = [
            "🔒 Privacy Protection Summary:",
            ""
        ]
        
        total_masked = (
            masking_report.get('names_masked', 0) +
            masking_report.get('phones_masked', 0) +
            masking_report.get('emails_masked', 0) +
            masking_report.get('addresses_masked', 0) +
            masking_report.get('ids_masked', 0) +
            masking_report.get('dobs_masked', 0)
        )
        
        if total_masked == 0:
            summary_parts.append("✓ No personal information detected in document")
        else:
            summary_parts.append(f"✓ Masked {total_masked} instances of personal information:")
            
            if masking_report.get('names_masked', 0) > 0:
                summary_parts.append(f"  • Names: {masking_report['names_masked']}")
            if masking_report.get('phones_masked', 0) > 0:
                summary_parts.append(f"  • Phone numbers: {masking_report['phones_masked']}")
            if masking_report.get('emails_masked', 0) > 0:
                summary_parts.append(f"  • Email addresses: {masking_report['emails_masked']}")
            if masking_report.get('addresses_masked', 0) > 0:
                summary_parts.append(f"  • Address lines: {masking_report['addresses_masked']}")
            if masking_report.get('ids_masked', 0) > 0:
                summary_parts.append(f"  • ID numbers: {masking_report['ids_masked']}")
            if masking_report.get('dobs_masked', 0) > 0:
                summary_parts.append(f"  • Dates of birth: {masking_report['dobs_masked']}")
        
        summary_parts.extend([
            "",
            "✓ Medical test results and values preserved",
            "✓ Laboratory and facility names preserved"
        ])
        
        return "\n".join(summary_parts)


# Singleton instance
pii_masking_service = PIIMaskingService()
