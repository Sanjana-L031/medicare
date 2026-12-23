"""
Report Analysis Service
Provides AI-powered explanations and analysis for medical reports
Uses local LLM with RAG for patient-friendly interpretations
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class ReportAnalysisService:
    """Service for analyzing medical reports with AI assistance"""
    
    def __init__(self):
        """Initialize report analysis service"""
        self.ai_service = None
        
        # Medical disclaimer
        self.medical_disclaimer = """
⚠️ IMPORTANT MEDICAL DISCLAIMER:
This analysis is for informational purposes only and is NOT a substitute for professional medical advice.
- Always consult with qualified healthcare providers for medical decisions
- Do not use this analysis to diagnose, treat, or manage medical conditions
- Seek immediate medical attention for emergencies
- This AI-generated content may contain errors or omissions
"""
    
    def _initialize_ai_service(self):
        """Lazy initialization of AI service"""
        if self.ai_service is None:
            try:
                from app.services.ai_service import ai_service
                self.ai_service = ai_service
                logger.info("AI service initialized for report analysis")
            except Exception as e:
                logger.error(f"Failed to initialize AI service: {str(e)}")
    
    def analyze_parameter(self, parameter: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze a single test parameter
        
        Args:
            parameter: Dictionary with test_name, value, unit, reference_range, status
            
        Returns:
            Enhanced parameter with explanation and significance
        """
        test_name = parameter.get('test_name', 'Unknown')
        value = parameter.get('value', 'N/A')
        unit = parameter.get('unit', '')
        reference_range = parameter.get('reference_range', '')
        status = parameter.get('status', 'unknown')
        
        # Determine status category
        status_category = self._determine_status_category(status, value, reference_range)
        
        # Generate simple explanation
        explanation = self._generate_simple_explanation(
            test_name, value, unit, reference_range, status_category
        )
        
        # Determine significance
        significance = self._determine_significance(status_category)
        
        # Recommend consultation if needed
        needs_consultation = self._needs_professional_consultation(status_category, test_name)
        
        return {
            **parameter,
            'status_category': status_category,
            'simple_explanation': explanation,
            'possible_significance': significance,
            'consultation_recommended': needs_consultation
        }
    
    def _determine_status_category(
        self, 
        status: str, 
        value: str, 
        reference_range: str
    ) -> str:
        """
        Determine the status category of a test value
        
        Returns:
            'within_range', 'above_range', 'below_range', or 'unable_to_determine'
        """
        status_lower = status.lower()
        
        if status_lower == 'normal':
            return 'within_range'
        elif status_lower == 'high':
            return 'above_range'
        elif status_lower == 'low':
            return 'below_range'
        elif status_lower in ['unknown', 'uncertain']:
            return 'unable_to_determine'
        else:
            return 'unable_to_determine'
    
    def _generate_simple_explanation(
        self,
        test_name: str,
        value: str,
        unit: str,
        reference_range: str,
        status_category: str
    ) -> str:
        """Generate a simple, patient-friendly explanation"""
        
        unit_str = f" {unit}" if unit else ""
        range_str = f" (normal range: {reference_range})" if reference_range else ""
        
        if status_category == 'within_range':
            return f"Your {test_name} level is {value}{unit_str}, which is within the normal range{range_str}."
        
        elif status_category == 'above_range':
            return f"Your {test_name} level is {value}{unit_str}, which is above the normal range{range_str}."
        
        elif status_category == 'below_range':
            return f"Your {test_name} level is {value}{unit_str}, which is below the normal range{range_str}."
        
        else:
            return f"Your {test_name} level is {value}{unit_str}. Unable to determine if this is within normal range."
    
    def _determine_significance(self, status_category: str) -> str:
        """Determine the possible significance of the result"""
        
        if status_category == 'within_range':
            return "This value is within the expected normal range. This typically indicates normal function for this parameter."
        
        elif status_category == 'above_range':
            return "This value is above the normal range. Values outside the normal range may indicate a need for further evaluation or monitoring."
        
        elif status_category == 'below_range':
            return "This value is below the normal range. Values outside the normal range may indicate a need for further evaluation or monitoring."
        
        else:
            return "Unable to determine the significance without a clear reference range."
    
    def _needs_professional_consultation(self, status_category: str, test_name: str) -> bool:
        """
        Determine if professional consultation is recommended
        
        Returns True for any value outside normal range
        """
        # Always recommend consultation for values outside normal range
        if status_category in ['above_range', 'below_range']:
            return True
        
        # Recommend consultation if unable to determine status
        if status_category == 'unable_to_determine':
            return True
        
        return False
    
    async def generate_ai_explanation(
        self,
        report_data: Dict[str, Any],
        parameters: List[Dict[str, Any]]
    ) -> str:
        """
        Generate AI-powered explanation of the report using local LLM
        
        Args:
            report_data: Report metadata
            parameters: List of test parameters
            
        Returns:
            AI-generated explanation in patient-friendly language
        """
        self._initialize_ai_service()
        
        if not self.ai_service:
            return "AI explanation service is not available at this time."
        
        # Build detailed context for AI
        report_summary = self._build_detailed_report_summary(report_data, parameters)
        
        # Create comprehensive prompt for AI
        prompt = f"""You are a medical AI assistant helping patients understand their Complete Blood Count (CBC) test results. Analyze ALL parameters comprehensively.

{report_summary}

Provide a detailed analysis covering:

1. **Overall Assessment**: Brief summary of the report's overall status

2. **Detailed Parameter Analysis**: For EACH parameter, explain:
   - What it measures and why it's important
   - Whether the value is normal, high, or low
   - What the abnormal value might indicate (without diagnosing)
   
3. **Key Findings**: Highlight the most important abnormal values that need attention

4. **General Recommendations**: 
   - Dietary suggestions for abnormal values
   - Lifestyle modifications that may help
   - When to consult a doctor
   
Use simple, patient-friendly language. Be thorough but clear. Always remind that this is for information only and they should consult their healthcare provider for proper medical advice.

Format your response in clear sections with bullet points where appropriate."""

        try:
            # Get AI explanation with higher token limit for comprehensive analysis
            result = await self.ai_service.generate_response(
                message=prompt,
                conversation_history=[],
                language="en",
                use_rag=False,  # Disabled RAG for faster response
                max_tokens=800  # Increased for comprehensive analysis
            )
            
            explanation = result.get('response', 'Unable to generate explanation.')
            
            # Add medical disclaimer
            full_explanation = f"{explanation}\n\n{self.medical_disclaimer}"
            
            return full_explanation
            
        except Exception as e:
            logger.error(f"Error generating AI explanation: {str(e)}")
            return f"Unable to generate AI explanation at this time.\n\n{self.medical_disclaimer}"
    
    def _build_report_summary(
        self,
        report_data: Dict[str, Any],
        parameters: List[Dict[str, Any]]
    ) -> str:
        """Build a text summary of the report for AI context"""
        
        summary_parts = []
        
        # Report type
        report_type = report_data.get('report_type', 'general').replace('_', ' ').title()
        summary_parts.append(f"Report Type: {report_type}")
        
        # Date
        if report_data.get('report_date'):
            summary_parts.append(f"Report Date: {report_data.get('report_date')}")
        
        # Metadata
        metadata = report_data.get('metadata', {})
        if metadata:
            if metadata.get('laboratory_name'):
                summary_parts.append(f"Laboratory: {metadata.get('laboratory_name')}")
        
        # Parameters
        summary_parts.append(f"\nTest Results ({len(parameters)} parameters):")
        
        for i, param in enumerate(parameters, 1):
            test_name = param.get('test_name', 'Unknown')
            value = param.get('value', 'N/A')
            unit = param.get('unit', '')
            reference_range = param.get('reference_range', 'Not specified')
            status = param.get('status', 'unknown')
            
            unit_str = f" {unit}" if unit else ""
            param_line = f"{i}. {test_name}: {value}{unit_str} (Reference: {reference_range}) - Status: {status}"
            summary_parts.append(param_line)
        
        return "\n".join(summary_parts)
    
    def _build_detailed_report_summary(
        self,
        report_data: Dict[str, Any],
        parameters: List[Dict[str, Any]]
    ) -> str:
        """Build a detailed text summary of the report for comprehensive AI analysis"""
        
        summary_parts = []
        
        # Report header
        report_type = report_data.get('report_type', 'general').replace('_', ' ').title()
        summary_parts.append(f"=== {report_type} Report Analysis ===\n")
        
        # Patient info (if available)
        metadata = report_data.get('metadata', {})
        if metadata.get('patient_name'):
            summary_parts.append(f"Patient: {metadata.get('patient_name')}")
        
        # Date
        if report_data.get('report_date'):
            summary_parts.append(f"Report Date: {report_data.get('report_date')}")
        
        if metadata.get('laboratory_name'):
            summary_parts.append(f"Laboratory: {metadata.get('laboratory_name')}\n")
        
        # Categorize parameters
        normal_params = []
        abnormal_params = []
        uncertain_params = []
        
        for param in parameters:
            status_cat = param.get('status_category', 'unable_to_determine')
            if status_cat == 'within_range':
                normal_params.append(param)
            elif status_cat in ['above_range', 'below_range']:
                abnormal_params.append(param)
            else:
                uncertain_params.append(param)
        
        # Summary statistics
        total = len(parameters)
        abnormal_count = len(abnormal_params)
        summary_parts.append(f"Total Parameters: {total}")
        summary_parts.append(f"Abnormal Values: {abnormal_count}")
        summary_parts.append(f"Normal Values: {len(normal_params)}\n")
        
        # List ALL parameters with full details
        summary_parts.append("=== ALL TEST PARAMETERS ===\n")
        
        # Abnormal parameters first (high priority)
        if abnormal_params:
            summary_parts.append("** ABNORMAL VALUES (Require Attention) **")
            for param in abnormal_params:
                summary_parts.append(self._format_parameter_detail(param))
            summary_parts.append("")
        
        # Normal parameters
        if normal_params:
            summary_parts.append("** NORMAL VALUES **")
            for param in normal_params:
                summary_parts.append(self._format_parameter_detail(param))
            summary_parts.append("")
        
        # Uncertain parameters
        if uncertain_params:
            summary_parts.append("** VALUES REQUIRING REVIEW **")
            for param in uncertain_params:
                summary_parts.append(self._format_parameter_detail(param))
        
        return "\n".join(summary_parts)
    
    def _format_parameter_detail(self, param: Dict[str, Any]) -> str:
        """Format a single parameter with full details for AI context"""
        test_name = param.get('test_name', 'Unknown')
        value = param.get('value', 'N/A')
        unit = param.get('unit', '')
        reference_range = param.get('reference_range', 'Not specified')
        status_category = param.get('status_category', 'unknown')
        
        unit_str = f" {unit}" if unit else ""
        
        # Status indicator
        if status_category == 'above_range':
            status_indicator = "HIGH ⚠️"
        elif status_category == 'below_range':
            status_indicator = "LOW ⚠️"
        elif status_category == 'within_range':
            status_indicator = "NORMAL ✓"
        else:
            status_indicator = "UNCERTAIN"
        
        return f"• {test_name}: {value}{unit_str} [{status_indicator}] (Normal range: {reference_range})"
    
    def compare_reports(
        self,
        current_report: Dict[str, Any],
        previous_reports: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Compare current report with previous reports
        
        Args:
            current_report: Current report with parameters
            previous_reports: List of previous reports (sorted by date, newest first)
            
        Returns:
            Comparison data with changes and trends
        """
        if not previous_reports:
            return {
                'has_previous': False,
                'message': 'No previous reports available for comparison'
            }
        
        # Get most recent previous report
        previous_report = previous_reports[0]
        
        current_params = current_report.get('parameters', [])
        previous_params = previous_report.get('parameters', [])
        
        # Build parameter maps for easy lookup
        current_map = {p['test_name'].lower(): p for p in current_params}
        previous_map = {p['test_name'].lower(): p for p in previous_params}
        
        # Find matching parameters and calculate changes
        comparisons = []
        
        for test_name_key, current_param in current_map.items():
            if test_name_key in previous_map:
                previous_param = previous_map[test_name_key]
                comparison = self._compare_parameters(current_param, previous_param)
                if comparison:
                    comparisons.append(comparison)
        
        return {
            'has_previous': True,
            'previous_report_id': previous_report.get('id'),
            'previous_report_date': previous_report.get('report_date') or previous_report.get('uploaded_at'),
            'current_report_date': current_report.get('report_date') or current_report.get('uploaded_at'),
            'comparisons': comparisons,
            'matched_parameters': len(comparisons),
            'new_parameters': len([k for k in current_map.keys() if k not in previous_map]),
            'removed_parameters': len([k for k in previous_map.keys() if k not in current_map])
        }
    
    def _compare_parameters(
        self,
        current: Dict[str, Any],
        previous: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Compare two parameter values
        
        Returns:
            Comparison dict with changes, or None if values cannot be compared
        """
        test_name = current.get('test_name')
        
        # Try to parse numeric values
        try:
            current_value = float(current.get('value', '0'))
            previous_value = float(previous.get('value', '0'))
        except (ValueError, TypeError):
            # Non-numeric values, cannot calculate change
            return {
                'test_name': test_name,
                'current_value': current.get('value'),
                'previous_value': previous.get('value'),
                'unit': current.get('unit'),
                'current_status': current.get('status'),
                'previous_status': previous.get('status'),
                'is_numeric': False,
                'change_description': 'Values changed (non-numeric comparison)'
            }
        
        # Calculate changes
        absolute_change = current_value - previous_value
        
        # Calculate percentage change (avoid division by zero)
        if previous_value != 0:
            percentage_change = (absolute_change / abs(previous_value)) * 100
        else:
            percentage_change = None
        
        # Determine direction
        if absolute_change > 0:
            direction = 'increased'
            direction_symbol = '↑'
        elif absolute_change < 0:
            direction = 'decreased'
            direction_symbol = '↓'
        else:
            direction = 'unchanged'
            direction_symbol = '→'
        
        # Generate change description
        unit = current.get('unit', '')
        unit_str = f" {unit}" if unit else ""
        
        if absolute_change == 0:
            change_desc = f"Unchanged at {current_value}{unit_str}"
        else:
            change_desc = f"{direction.capitalize()} from {previous_value}{unit_str} to {current_value}{unit_str} ({direction_symbol} {abs(absolute_change):.2f}{unit_str}"
            if percentage_change is not None:
                change_desc += f", {abs(percentage_change):.1f}%"
            change_desc += ")"
        
        return {
            'test_name': test_name,
            'current_value': current_value,
            'previous_value': previous_value,
            'unit': unit,
            'current_status': current.get('status'),
            'previous_status': previous.get('status'),
            'reference_range': current.get('reference_range'),
            'absolute_change': absolute_change,
            'percentage_change': percentage_change,
            'direction': direction,
            'direction_symbol': direction_symbol,
            'is_numeric': True,
            'change_description': change_desc,
            'status_changed': current.get('status') != previous.get('status')
        }
    
    def get_important_findings(
        self,
        analyzed_parameters: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Extract important findings from analyzed parameters
        
        Returns:
            Dictionary with categorized findings
        """
        outside_range = []
        within_range = []
        uncertain = []
        needs_attention = []
        
        for param in analyzed_parameters:
            status_cat = param.get('status_category')
            
            if status_cat == 'within_range':
                within_range.append(param)
            elif status_cat in ['above_range', 'below_range']:
                outside_range.append(param)
                if param.get('consultation_recommended'):
                    needs_attention.append(param)
            else:
                uncertain.append(param)
        
        return {
            'total_parameters': len(analyzed_parameters),
            'outside_range_count': len(outside_range),
            'within_range_count': len(within_range),
            'uncertain_count': len(uncertain),
            'needs_attention_count': len(needs_attention),
            'outside_range': outside_range,
            'within_range': within_range,
            'uncertain': uncertain,
            'needs_attention': needs_attention
        }
    
    async def generate_comparison_insight(
        self,
        comparison_data: Dict[str, Any]
    ) -> str:
        """
        Generate AI insight about parameter changes over time
        
        Args:
            comparison_data: Comparison results from compare_reports
            
        Returns:
            AI-generated insight about trends
        """
        self._initialize_ai_service()
        
        if not self.ai_service or not comparison_data.get('has_previous'):
            return "Comparison analysis not available."
        
        comparisons = comparison_data.get('comparisons', [])
        if not comparisons:
            return "No matching parameters found for comparison."
        
        # Build summary of changes
        summary_parts = []
        summary_parts.append(f"Comparing {len(comparisons)} parameters between reports:")
        
        for comp in comparisons[:10]:  # Limit to first 10 for context size
            if comp.get('is_numeric'):
                summary_parts.append(
                    f"- {comp['test_name']}: {comp['change_description']}"
                )
        
        summary = "\n".join(summary_parts)
        
        prompt = f"""You are explaining changes in medical test results over time to a patient.

{summary}

Provide a brief, patient-friendly summary that:
1. Describes the overall trend (improving, declining, stable)
2. Highlights any significant changes in simple terms
3. Does NOT diagnose or make clinical judgments
4. Reminds the patient to discuss trends with their healthcare provider

Keep it to 2-3 sentences. Use simple language."""

        try:
            result = await self.ai_service.generate_response(
                message=prompt,
                conversation_history=[],
                language="en",
                use_rag=False  # Don't need RAG for trend summary
            )
            
            return result.get('response', 'Unable to generate comparison insight.')
            
        except Exception as e:
            logger.error(f"Error generating comparison insight: {str(e)}")
            return "Unable to generate comparison insight at this time."


# Singleton instance
report_analysis_service = ReportAnalysisService()
