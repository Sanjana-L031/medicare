"""
Metrics Service - Track performance, accuracy, and system metrics
Provides measurable KPIs for the healthcare assistant
"""
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict
import asyncio

logger = logging.getLogger(__name__)


class MetricsService:
    """
    Track and calculate performance metrics for the healthcare system
    """
    
    def __init__(self):
        # In-memory metrics (in production, use Redis or TimescaleDB)
        self.metrics = {
            'api_calls': defaultdict(int),
            'response_times': defaultdict(list),
            'ocr_accuracy': [],
            'ai_responses': defaultdict(int),
            'translation_success': defaultdict(int),
            'errors': defaultdict(int),
            'user_actions': defaultdict(int),
        }
        
    # ==================== API Performance Metrics ====================
    
    def track_api_call(self, endpoint: str, method: str, status_code: int, response_time: float):
        """Track API call metrics"""
        key = f"{method}_{endpoint}"
        self.metrics['api_calls'][key] += 1
        self.metrics['response_times'][key].append(response_time)
        
        if status_code >= 400:
            self.metrics['errors'][key] += 1
    
    def get_api_metrics(self) -> Dict:
        """Get API performance metrics"""
        metrics = {}
        
        for endpoint, times in self.metrics['response_times'].items():
            if times:
                metrics[endpoint] = {
                    'total_calls': self.metrics['api_calls'][endpoint],
                    'avg_response_time_ms': sum(times) / len(times) * 1000,
                    'min_response_time_ms': min(times) * 1000,
                    'max_response_time_ms': max(times) * 1000,
                    'error_count': self.metrics['errors'][endpoint],
                    'error_rate': (self.metrics['errors'][endpoint] / self.metrics['api_calls'][endpoint]) * 100
                }
        
        return metrics
    
    # ==================== OCR Accuracy Metrics ====================
    
    def track_ocr_result(self, success: bool, confidence: float, text_length: int, processing_time: float):
        """Track OCR processing metrics"""
        self.metrics['ocr_accuracy'].append({
            'success': success,
            'confidence': confidence,
            'text_length': text_length,
            'processing_time': processing_time,
            'timestamp': datetime.utcnow()
        })
    
    def get_ocr_metrics(self) -> Dict:
        """Calculate OCR accuracy metrics"""
        if not self.metrics['ocr_accuracy']:
            return {
                'total_processed': 0,
                'success_rate': 0,
                'avg_confidence': 0,
                'avg_processing_time_seconds': 0
            }
        
        total = len(self.metrics['ocr_accuracy'])
        successful = sum(1 for r in self.metrics['ocr_accuracy'] if r['success'])
        avg_confidence = sum(r['confidence'] for r in self.metrics['ocr_accuracy']) / total
        avg_time = sum(r['processing_time'] for r in self.metrics['ocr_accuracy']) / total
        
        return {
            'total_processed': total,
            'success_rate': (successful / total) * 100,
            'avg_confidence': round(avg_confidence * 100, 2),
            'avg_processing_time_seconds': round(avg_time, 2),
            'avg_text_length': sum(r['text_length'] for r in self.metrics['ocr_accuracy']) / total
        }
    
    # ==================== AI Response Metrics ====================
    
    def track_ai_response(self, language: str, response_time: float, success: bool, 
                          tokens_used: Optional[int] = None, had_rag: bool = False):
        """Track AI chat response metrics"""
        key = f"ai_{language}"
        self.metrics['ai_responses'][f"{key}_total"] += 1
        
        if success:
            self.metrics['ai_responses'][f"{key}_success"] += 1
            self.metrics['response_times'][key].append(response_time)
            
            if had_rag:
                self.metrics['ai_responses']['rag_used'] += 1
        else:
            self.metrics['ai_responses'][f"{key}_failed"] += 1
    
    def get_ai_metrics(self) -> Dict:
        """Calculate AI response metrics"""
        total_ai = sum(v for k, v in self.metrics['ai_responses'].items() if k.endswith('_total'))
        total_success = sum(v for k, v in self.metrics['ai_responses'].items() if k.endswith('_success'))
        
        if total_ai == 0:
            return {
                'total_requests': 0,
                'success_rate': 0,
                'avg_response_time_seconds': 0,
                'rag_usage_rate': 0
            }
        
        # Calculate average response time across all languages
        all_times = []
        for key, times in self.metrics['response_times'].items():
            if key.startswith('ai_'):
                all_times.extend(times)
        
        avg_time = sum(all_times) / len(all_times) if all_times else 0
        rag_usage = (self.metrics['ai_responses'].get('rag_used', 0) / total_ai) * 100
        
        return {
            'total_requests': total_ai,
            'successful_responses': total_success,
            'success_rate': (total_success / total_ai) * 100,
            'avg_response_time_seconds': round(avg_time, 2),
            'rag_usage_rate': round(rag_usage, 2),
            'languages_used': len([k for k in self.metrics['ai_responses'].keys() if k.endswith('_total')])
        }
    
    # ==================== Translation Metrics ====================
    
    def track_translation(self, source_lang: str, target_lang: str, success: bool, 
                         fallback_used: bool = False, retry_count: int = 0):
        """Track translation metrics"""
        key = f"{source_lang}_to_{target_lang}"
        self.metrics['translation_success'][f"{key}_total"] += 1
        
        if success:
            self.metrics['translation_success'][f"{key}_success"] += 1
            if fallback_used:
                self.metrics['translation_success']['fallback_used'] += 1
            if retry_count > 0:
                self.metrics['translation_success']['retries'] += retry_count
        else:
            self.metrics['translation_success'][f"{key}_failed"] += 1
    
    def get_translation_metrics(self) -> Dict:
        """Calculate translation accuracy metrics"""
        total = sum(v for k, v in self.metrics['translation_success'].items() if k.endswith('_total'))
        success = sum(v for k, v in self.metrics['translation_success'].items() if k.endswith('_success'))
        
        if total == 0:
            return {
                'total_translations': 0,
                'success_rate': 0,
                'fallback_rate': 0,
                'avg_retries': 0
            }
        
        fallback_rate = (self.metrics['translation_success'].get('fallback_used', 0) / total) * 100
        avg_retries = self.metrics['translation_success'].get('retries', 0) / total
        
        return {
            'total_translations': total,
            'successful_translations': success,
            'success_rate': round((success / total) * 100, 2),
            'fallback_rate': round(fallback_rate, 2),
            'avg_retries': round(avg_retries, 2)
        }
    
    # ==================== User Action Metrics ====================
    
    def track_user_action(self, action: str):
        """Track user actions (report upload, medicine added, etc.)"""
        self.metrics['user_actions'][action] += 1
    
    def get_user_activity_metrics(self) -> Dict:
        """Get user activity metrics"""
        return dict(self.metrics['user_actions'])
    
    # ==================== System Health Metrics ====================
    
    async def get_system_health(self) -> Dict:
        """Get overall system health metrics"""
        from app.core.database import get_database
        
        # Database health
        db_healthy = False
        db_response_time = None
        try:
            db = get_database()
            start = time.time()
            await db.command('ping')
            db_response_time = time.time() - start
            db_healthy = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
        
        # Ollama health
        ollama_healthy = False
        ollama_response_time = None
        try:
            import httpx
            start = time.time()
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get('http://localhost:11434/api/tags')
                ollama_response_time = time.time() - start
                ollama_healthy = response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
        
        return {
            'database': {
                'healthy': db_healthy,
                'response_time_ms': round(db_response_time * 1000, 2) if db_response_time else None
            },
            'ollama': {
                'healthy': ollama_healthy,
                'response_time_ms': round(ollama_response_time * 1000, 2) if ollama_response_time else None
            },
            'timestamp': datetime.utcnow().isoformat()
        }
    
    # ==================== Comprehensive Metrics Report ====================
    
    async def get_comprehensive_report(self) -> Dict:
        """Generate comprehensive metrics report"""
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'api_performance': self.get_api_metrics(),
            'ocr_accuracy': self.get_ocr_metrics(),
            'ai_performance': self.get_ai_metrics(),
            'translation_accuracy': self.get_translation_metrics(),
            'user_activity': self.get_user_activity_metrics(),
            'system_health': await self.get_system_health()
        }
    
    # ==================== Accuracy Calculations ====================
    
    def calculate_overall_accuracy(self) -> Dict:
        """Calculate overall system accuracy scores"""
        ocr_metrics = self.get_ocr_metrics()
        ai_metrics = self.get_ai_metrics()
        trans_metrics = self.get_translation_metrics()
        
        # Weighted accuracy score
        weights = {
            'ocr': 0.3,
            'ai': 0.4,
            'translation': 0.3
        }
        
        ocr_score = ocr_metrics.get('success_rate', 0)
        ai_score = ai_metrics.get('success_rate', 0)
        trans_score = trans_metrics.get('success_rate', 0)
        
        overall_accuracy = (
            ocr_score * weights['ocr'] +
            ai_score * weights['ai'] +
            trans_score * weights['translation']
        )
        
        return {
            'overall_accuracy': round(overall_accuracy, 2),
            'component_scores': {
                'ocr_accuracy': round(ocr_score, 2),
                'ai_response_accuracy': round(ai_score, 2),
                'translation_accuracy': round(trans_score, 2)
            },
            'confidence_level': 'HIGH' if overall_accuracy >= 90 else 'MEDIUM' if overall_accuracy >= 75 else 'LOW'
        }
    
    # ==================== Performance Benchmarks ====================
    
    def get_performance_benchmarks(self) -> Dict:
        """Get performance against target benchmarks"""
        api_metrics = self.get_api_metrics()
        ai_metrics = self.get_ai_metrics()
        ocr_metrics = self.get_ocr_metrics()
        
        benchmarks = {
            'api_response_time': {
                'target_ms': 200,
                'current_ms': 0,
                'status': 'unknown'
            },
            'ai_response_time': {
                'target_seconds': 15,
                'current_seconds': ai_metrics.get('avg_response_time_seconds', 0),
                'status': 'PASS' if ai_metrics.get('avg_response_time_seconds', 999) <= 15 else 'FAIL'
            },
            'ocr_processing_time': {
                'target_seconds': 10,
                'current_seconds': ocr_metrics.get('avg_processing_time_seconds', 0),
                'status': 'PASS' if ocr_metrics.get('avg_processing_time_seconds', 999) <= 10 else 'FAIL'
            },
            'ocr_accuracy': {
                'target_percent': 85,
                'current_percent': ocr_metrics.get('success_rate', 0),
                'status': 'PASS' if ocr_metrics.get('success_rate', 0) >= 85 else 'FAIL'
            }
        }
        
        # Calculate average API response time
        all_api_times = []
        for endpoint, times in self.metrics['response_times'].items():
            if not endpoint.startswith('ai_'):
                all_api_times.extend(times)
        
        if all_api_times:
            avg_api_time = (sum(all_api_times) / len(all_api_times)) * 1000
            benchmarks['api_response_time']['current_ms'] = round(avg_api_time, 2)
            benchmarks['api_response_time']['status'] = 'PASS' if avg_api_time <= 200 else 'FAIL'
        
        return benchmarks


# Singleton instance
metrics_service = MetricsService()
