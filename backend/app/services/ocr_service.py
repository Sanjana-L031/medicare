"""
OCR Service for Medical Report Processing
Supports PDF and image formats (JPG, JPEG, PNG)
Uses Tesseract OCR for text extraction
Includes PII masking for privacy protection
"""
import os
import logging
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from PIL import Image
import cv2
import numpy as np
import pytesseract
from pdf2image import convert_from_path
from datetime import datetime

logger = logging.getLogger(__name__)


class OCRService:
    """Service for extracting text from medical reports using OCR"""
    
    def __init__(self):
        """Initialize OCR service"""
        self.supported_image_formats = {'.jpg', '.jpeg', '.png'}
        self.supported_pdf_format = '.pdf'
        
        # Configure pytesseract path for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
        self.tesseract_available = self._check_tesseract()
        
        # Initialize PII masking service
        self.pii_masking = None
        self._init_pii_masking()
    
    def _check_tesseract(self) -> bool:
        """Check if Tesseract is available"""
        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception as e:
            logger.warning(f"Tesseract OCR not available: {str(e)}")
            logger.warning("Install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki")
            return False
    
    def _init_pii_masking(self):
        """Initialize PII masking service"""
        try:
            from app.services.pii_masking_service import pii_masking_service
            self.pii_masking = pii_masking_service
            logger.info("PII masking service initialized")
        except Exception as e:
            logger.warning(f"PII masking service not available: {str(e)}")
    
    def process_report(self, file_path: str, mime_type: str, mask_pii: bool = True) -> Dict[str, Any]:
        """
        Process medical report with OCR and optional PII masking
        
        Args:
            file_path: Path to uploaded file
            mime_type: MIME type of file
            mask_pii: Whether to mask personally identifiable information (default: True)
            
        Returns:
            Dictionary with extracted data:
            {
                'success': bool,
                'extracted_text': str,
                'confidence': float,
                'parameters': List[Dict],
                'metadata': Dict,
                'masked_text': Optional[str],  # If PII masking enabled
                'masked_metadata': Optional[Dict],  # If PII masking enabled
                'masking_report': Optional[Dict],  # If PII masking enabled
                'error': Optional[str]
            }
        """
        try:
            # Check if Tesseract is available
            if not self.tesseract_available:
                logger.warning("Tesseract not available - marking report as completed without OCR")
                return {
                    'success': True,
                    'extracted_text': '[OCR not available - Tesseract not installed]\n\nTo enable automatic text extraction, install Tesseract OCR from:\nhttps://github.com/UB-Mannheim/tesseract/wiki',
                    'confidence': 0.0,
                    'parameters': [],
                    'metadata': {},
                    'pii_masked': False
                }
            
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                return {
                    'success': False,
                    'error': 'File not found'
                }
            
            # Extract text based on file type
            if mime_type == 'application/pdf':
                result = self._process_pdf(file_path)
            else:
                result = self._process_image(file_path)
            
            if not result['success']:
                return result
            
            extracted_text = result['extracted_text']
            confidence = result['confidence']
            
            # ═══════════════════════════════════════════════════════════════
            # IMMEDIATE MASKING: Mask PII right after OCR, before any reads
            # ═══════════════════════════════════════════════════════════════
            text_to_process = extracted_text
            original_text = extracted_text
            masking_info = {
                'pii_masked': False,
                'masked_text': None,
                'masked_metadata': None,
                'masking_report': None,
                'masking_summary': None
            }
            
            if mask_pii and self.pii_masking:
                try:
                    # First pass: Extract metadata from original text (needed for masking)
                    temp_metadata = self._extract_metadata(extracted_text)
                    
                    # MASK IMMEDIATELY - before any other processing
                    masked_text, masking_report = self.pii_masking.mask_document(
                        extracted_text, 
                        temp_metadata
                    )
                    masked_metadata = self.pii_masking.mask_metadata(temp_metadata)
                    masking_summary = self.pii_masking.create_masking_summary(masking_report)
                    
                    # Use masked text for ALL subsequent processing
                    text_to_process = masked_text
                    
                    masking_info = {
                        'pii_masked': True,
                        'masked_text': masked_text,
                        'masked_metadata': masked_metadata,
                        'masking_report': masking_report,
                        'masking_summary': masking_summary
                    }
                    
                    logger.info(f"✓ PII masked immediately after OCR: {masking_report}")
                    
                except Exception as e:
                    logger.error(f"PII masking failed: {str(e)}")
                    masking_info['pii_masking_error'] = str(e)
            
            # Extract structured information from MASKED text
            # This ensures no personal details are read during parameter extraction
            parameters = self._extract_parameters(text_to_process)
            metadata = self._extract_metadata(text_to_process)
            
            # Prepare response with masked data
            response = {
                'success': True,
                'extracted_text': text_to_process,  # Return masked text if masking enabled
                'confidence': confidence,
                'parameters': parameters,
                'metadata': metadata,
            }
            
            # Add masking information
            response.update(masking_info)
            
            return response
            
        except Exception as e:
            logger.error(f"OCR processing error: {str(e)}")
            return {
                'success': False,
                'error': f"OCR processing failed: {str(e)}"
            }
    
    def _process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with extracted text and confidence
        """
        try:
            # Convert PDF pages to images
            logger.info(f"Converting PDF to images: {file_path}")
            images = convert_from_path(file_path, dpi=300)
            
            all_text = []
            confidences = []
            
            for i, image in enumerate(images):
                logger.info(f"Processing page {i+1}/{len(images)}")
                
                # Preprocess image
                processed_image = self._preprocess_image(np.array(image))
                
                # Extract text with confidence
                data = pytesseract.image_to_data(
                    processed_image,
                    output_type=pytesseract.Output.DICT
                )
                
                # Filter out low confidence text
                page_text = []
                page_confidences = []
                
                for j, conf in enumerate(data['conf']):
                    if conf > 0:  # Valid confidence
                        text = data['text'][j].strip()
                        if text:
                            page_text.append(text)
                            page_confidences.append(conf)
                
                all_text.extend(page_text)
                confidences.extend(page_confidences)
            
            # Combine all text
            extracted_text = ' '.join(all_text)
            
            # Calculate average confidence
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            return {
                'success': True,
                'extracted_text': extracted_text,
                'confidence': avg_confidence
            }
            
        except Exception as e:
            logger.error(f"PDF processing error: {str(e)}")
            return {
                'success': False,
                'error': f"PDF processing failed: {str(e)}"
            }
    
    def _process_image(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from image file
        
        Args:
            file_path: Path to image file
            
        Returns:
            Dictionary with extracted text and confidence
        """
        try:
            # Load image
            logger.info(f"Processing image: {file_path}")
            image = cv2.imread(file_path)
            
            if image is None:
                return {
                    'success': False,
                    'error': 'Failed to load image'
                }
            
            # Preprocess image
            processed_image = self._preprocess_image(image)
            
            # Extract text with confidence
            data = pytesseract.image_to_data(
                processed_image,
                output_type=pytesseract.Output.DICT
            )
            
            # Filter out low confidence text
            text_parts = []
            confidences = []
            
            for i, conf in enumerate(data['conf']):
                if conf > 0:  # Valid confidence
                    text = data['text'][i].strip()
                    if text:
                        text_parts.append(text)
                        confidences.append(conf)
            
            # Combine all text
            extracted_text = ' '.join(text_parts)
            
            # Calculate average confidence
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            return {
                'success': True,
                'extracted_text': extracted_text,
                'confidence': avg_confidence
            }
            
        except Exception as e:
            logger.error(f"Image processing error: {str(e)}")
            return {
                'success': False,
                'error': f"Image processing failed: {str(e)}"
            }
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for better OCR results
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Preprocessed image
        """
        # Convert to grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )
        
        # Dilation and erosion to remove noise
        kernel = np.ones((1, 1), np.uint8)
        processed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return processed
    
    def _extract_parameters(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract medical parameters from OCR text.
        Handles both multi-line and single-line (flat) OCR output.
        """
        parameters = []
        seen_tests = set()

        # ── Known medical test names for targeted extraction ──
        # Ordered longest-first so "RBC Count" matches before "RBC"
        KNOWN_TESTS = [
            ("Platelet Count", "platelets?\\s*count?"),
            ("Platelet", "platelets?(?!\\s*count)"),
            ("Hemoglobin", "h[ae]m?o?globin\\s*\\(?hb\\)?"),
            ("Hematocrit", "hematocrit\\s*\\(?hct\\)?"),
            ("RBC Count", "rbc\\s*count"),
            ("WBC Count", "wbc\\s*count|total\\s*wbc\\s*count|total\\s*leuc[ou]cyte"),
            ("MCV", "\\bmcv\\b"),
            ("MCH", "\\bmch\\b(?!c)"),
            ("MCHC", "\\bmchc\\b"),
            ("RDW", "\\brdw\\b"),
            ("Neutrophils", "neutrophils?"),
            ("Lymphocytes", "lymphocytes?"),
            ("Eosinophils", "eosinophils?"),
            ("Monocytes", "monocytes?"),
            ("Basophils", "basophils?"),
            ("ESR", "\\besr\\b"),
            ("Serum Iron", "serum\\s*iron"),
            ("Ferritin", "ferritin"),
            ("Vitamin B12", "vitamin\\s*b12"),
            ("Folate", "\\bfolate\\b"),
            ("Glucose", "\\bglucose\\b"),
            ("BUN", "\\bbun\\b"),
            ("Creatinine", "\\bcreatinine\\b"),
            ("Sodium", "\\bsodium\\b"),
            ("Potassium", "\\bpotassium\\b"),
            ("Calcium", "\\bcalcium\\b"),
            ("Cholesterol", "cholesterol"),
            ("Triglycerides", "triglycerides?"),
            ("HDL", "\\bhdl\\b"),
            ("LDL", "\\bldl\\b"),
            ("TSH", "\\btsh\\b"),
            ("T3", "\\bt3\\b"),
            ("T4", "\\bt4\\b"),
            ("HbA1c", "hba1c|glycated\\s*haemoglobin"),
            ("ALT", "\\balt\\b|alanine\\s*amino"),
            ("AST", "\\bast\\b|aspartate\\s*amino"),
            ("Bilirubin", "bilirubin"),
            ("Albumin", "\\balbumin\\b"),
            ("Protein", "total\\s*protein"),
            ("PCV", "\\bpcv\\b|packed\\s*cell\\s*volume"),
        ]

        # ── Status keywords in text ──
        status_kw = {
            'low': 'low', 'high': 'high', 'normal': 'normal',
            'anemia': 'low', 'microcytic': 'low', 'elevated': 'high',
            'decreased': 'low', 'increased': 'high', 'borderline': 'low',
        }

        # ── Value + unit pattern (after the test name) ──
        # Matches: 9.2 g/dL  or  6,800 /uL  or  28%  or  250,000
        VALUE_UNIT_RE = re.compile(
            r'([\d,]+\.?\d*)\s*([a-zA-Z/%µμ³⁶×x][a-zA-Z0-9/%µμ³⁶×x³./]*)?'
        )

        # ── Reference range pattern ──
        # Matches: 13.5 - 17.5  or  4,000 - 11,000  or  40-52
        REF_RE = re.compile(
            r'([\d,]+\.?\d*)\s*[-–]\s*([\d,]+\.?\d*)'
        )

        flat = ' '.join(text.split())  # collapse all whitespace

        for label, pattern in KNOWN_TESTS:
            test_key = label.lower().replace(' ', '')
            if test_key in seen_tests:
                continue

            m = re.search(pattern, flat, re.IGNORECASE)
            if not m:
                continue

            # Extract a window of text after the matched name (up to 80 chars)
            end = m.end()
            window = flat[end:end + 100]

            vm = VALUE_UNIT_RE.search(window)
            if not vm:
                continue

            raw_value = vm.group(1).replace(',', '')
            try:
                float(raw_value)  # must be a real number
            except ValueError:
                continue

            unit = vm.group(2) if vm.group(2) else None
            # Clean up stray punctuation in unit
            if unit:
                unit = unit.strip('.,;:')

            # Look for reference range in the window after the value
            ref_start = vm.end()
            ref_window = window[ref_start:ref_start + 60]
            rm = REF_RE.search(ref_window)
            reference_range = None
            if rm:
                lo, hi = rm.group(1).replace(',', ''), rm.group(2).replace(',', '')
                # Find unit for range (may be same as value unit)
                range_unit_m = re.search(r'[a-zA-Z/%µμ]+', ref_window[rm.end():rm.end() + 20])
                range_unit = range_unit_m.group(0) if range_unit_m else (unit or '')
                reference_range = f"{lo} - {hi} {range_unit}".strip()

            # Determine status
            status = self._determine_status(raw_value, reference_range)
            if status == 'unknown':
                # Look for keyword near this test in the surrounding text
                context = flat[max(0, m.start() - 10):end + 120].lower()
                for kw, st in status_kw.items():
                    if kw in context:
                        status = st
                        break

            seen_tests.add(test_key)
            parameters.append({
                'test_name': label,
                'value': raw_value,
                'unit': unit,
                'reference_range': reference_range,
                'status': status,
                'is_uncertain': False
            })

        # ── Fallback: generic line-by-line for multi-line text ──
        if not parameters and '\n' in text:
            generic_re = re.compile(
                r'([A-Za-z][A-Za-z0-9 \(\)/\-.]{2,30}?)\s{2,}([\d,]+\.?\d*)\s+([a-zA-Z/%µμ]+[/\w]*)',
                re.IGNORECASE
            )
            for line in text.split('\n'):
                line = line.strip()
                if not line or not any(c.isdigit() for c in line):
                    continue
                m = generic_re.search(line)
                if not m:
                    continue
                test_name = re.sub(r'\s+', ' ', m.group(1)).strip(' :-')
                test_key = re.sub(r'[^a-z0-9]', '', test_name.lower())
                if test_key in seen_tests or len(test_name) < 2:
                    continue
                raw_value = m.group(2).replace(',', '')
                try:
                    float(raw_value)
                except ValueError:
                    continue
                seen_tests.add(test_key)
                rm = REF_RE.search(line[m.end():])
                reference_range = f"{rm.group(1)} - {rm.group(2)}" if rm else None
                status = self._determine_status(raw_value, reference_range)
                parameters.append({
                    'test_name': test_name,
                    'value': raw_value,
                    'unit': m.group(3).strip('.,;:'),
                    'reference_range': reference_range,
                    'status': status,
                    'is_uncertain': False
                })

        return parameters

    
    def _determine_status(self, value: str, reference_range: Optional[str]) -> str:
        """
        Determine if a value is normal, high, or low
        
        Args:
            value: Test value
            reference_range: Reference range string
            
        Returns:
            Status: 'normal', 'high', 'low', or 'unknown'
        """
        if not reference_range:
            return 'unknown'
        
        try:
            # Parse value
            numeric_value = float(value)
            
            # Parse range (e.g., "70-100", "< 100", "> 50")
            if '-' in reference_range:
                parts = reference_range.split('-')
                if len(parts) == 2:
                    low = float(re.findall(r'\d+\.?\d*', parts[0])[0])
                    high = float(re.findall(r'\d+\.?\d*', parts[1])[0])
                    
                    if numeric_value < low:
                        return 'low'
                    elif numeric_value > high:
                        return 'high'
                    else:
                        return 'normal'
            
            return 'unknown'
            
        except (ValueError, IndexError):
            return 'unknown'
    
    def _extract_metadata(self, text: str) -> Dict[str, Optional[str]]:
        """
        Extract metadata from report text
        
        Args:
            text: Extracted text
            
        Returns:
            Dictionary with metadata
        """
        metadata = {
            'patient_name': None,
            'report_date': None,
            'laboratory_name': None,
            'laboratory_address': None,
            'doctor_name': None,
            'report_id': None
        }
        
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            # Patient name patterns
            if re.search(r'patient\s*(?:name)?', line, re.IGNORECASE) and not metadata['patient_name']:
                # Try current line
                name_match = re.search(r':\s*([A-Za-z\s\.]+)(?:\s|$)', line)
                if name_match:
                    name = name_match.group(1).strip()
                    if 3 < len(name) < 50 and not any(c.isdigit() for c in name):
                        metadata['patient_name'] = name
                # Try next line if current doesn't have name
                elif i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line and not any(c.isdigit() for c in next_line) and 3 < len(next_line) < 50:
                        metadata['patient_name'] = next_line
            
            # Date patterns - multiple formats
            if re.search(r'(?:report\s*)?date|collected\s*on|reported\s*on|sample\s*date', line, re.IGNORECASE) and not metadata['report_date']:
                date_patterns = [
                    r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # DD/MM/YYYY or MM-DD-YYYY
                    r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4}',  # DD Month YYYY
                    r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{2,4}',  # Month DD, YYYY
                    r'\d{4}[/-]\d{1,2}[/-]\d{1,2}',  # YYYY-MM-DD
                ]
                for pattern in date_patterns:
                    date_match = re.search(pattern, line, re.IGNORECASE)
                    if date_match:
                        metadata['report_date'] = date_match.group(0)
                        break
            
            # Laboratory name - look in first 10 lines
            if i < 10 and not metadata['laboratory_name']:
                if re.search(r'lab|laboratory|pathology|diagnostic|clinic|hospital', line, re.IGNORECASE):
                    # Clean and validate
                    clean_line = re.sub(r'^\W+|\W+$', '', line)
                    if 5 < len(clean_line) < 100:
                        metadata['laboratory_name'] = clean_line
            
            # Doctor name
            if re.search(r'dr\.|doctor|physician|referred\s*by|consultant', line, re.IGNORECASE) and not metadata['doctor_name']:
                name_match = re.search(r'(?:dr\.?|doctor)\s*([A-Za-z\s\.]+?)(?:\s*,|\s*$|[A-Z]{2,})', line, re.IGNORECASE)
                if name_match:
                    name = name_match.group(1).strip()
                    if 3 < len(name) < 50:
                        metadata['doctor_name'] = name
            
            # Report ID / Registration Number
            if re.search(r'(?:report|ref|reg|registration|sample|specimen|uhid|barcode)\s*(?:id|no|num|number)', line, re.IGNORECASE) and not metadata['report_id']:
                id_match = re.search(r':\s*([A-Z0-9\-/]+)', line)
                if id_match:
                    report_id = id_match.group(1).strip()
                    if 3 < len(report_id) < 30:
                        metadata['report_id'] = report_id
        
        return metadata


# Singleton instance
ocr_service = OCRService()
