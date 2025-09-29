"""
Klaviyo Sync Service

This service coordinates data synchronization between ZappyHealth backend
and Klaviyo. It uses the KlaviyoDataService to extract data and the
KlaviyoClient to send it to Klaviyo.
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging
from app.services.klaviyo_data_service import KlaviyoDataService
from patient_sync.klaviyo_client import get_klaviyo_client

logger = logging.getLogger(__name__)


class KlaviyoSyncService:
    """Service for coordinating data synchronization with Klaviyo."""
    
    def __init__(self):
        """Initialize the Klaviyo sync service."""
        self.data_service = KlaviyoDataService()
        self.klaviyo_client = get_klaviyo_client()
        
        if not self.klaviyo_client:
            logger.warning("Klaviyo client not initialized - sync operations will fail")
    
    def sync_patient_data(self, client_id: str) -> Dict:
        """
        Synchronize all patient data to Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            Dict containing sync results
        """
        if not self.klaviyo_client:
            return {
                'success': False,
                'error': 'Klaviyo client not available',
                'client_id': client_id
            }
        
        try:
            # Get comprehensive patient data
            patient_data = self.data_service.get_all_patient_data(client_id)
            
            if not patient_data.get('profile'):
                return {
                    'success': False,
                    'error': 'Patient not found',
                    'client_id': client_id
                }
            
            # Prepare data for Klaviyo
            klaviyo_profile_data = self._prepare_profile_for_klaviyo(patient_data)
            
            # Sync profile to Klaviyo
            profile_result = self.klaviyo_client.create_or_update_profile(klaviyo_profile_data)
            
            # Track enrollment event if available
            enrollment_result = None
            if patient_data.get('enrollment'):
                enrollment_result = self._sync_enrollment_event(client_id, patient_data)
            
            # Track payment events
            payment_results = self._sync_payment_events(client_id, patient_data)
            
            # Track form events
            form_results = self._sync_form_events(client_id, patient_data)
            
            return {
                'success': True,
                'client_id': client_id,
                'profile_sync': profile_result,
                'enrollment_sync': enrollment_result,
                'payment_syncs': payment_results,
                'form_syncs': form_results,
                'sync_timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error syncing patient data for {client_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'client_id': client_id
            }
    
    def bulk_sync_patients(self, patient_ids: List[str]) -> Dict:
        """
        Synchronize multiple patients to Klaviyo.
        
        Args:
            patient_ids: List of client record IDs
            
        Returns:
            Dict containing bulk sync results
        """
        results = {
            'success_count': 0,
            'failure_count': 0,
            'results': [],
            'start_time': datetime.utcnow().isoformat()
        }
        
        for client_id in patient_ids:
            try:
                sync_result = self.sync_patient_data(client_id)
                results['results'].append(sync_result)
                
                if sync_result.get('success'):
                    results['success_count'] += 1
                else:
                    results['failure_count'] += 1
                    
            except Exception as e:
                logger.error(f"Error in bulk sync for patient {client_id}: {e}")
                results['results'].append({
                    'success': False,
                    'error': str(e),
                    'client_id': client_id
                })
                results['failure_count'] += 1
        
        results['end_time'] = datetime.utcnow().isoformat()
        return results
    
    def schedule_sync_job(self, client_id: str) -> bool:
        """
        Schedule a sync job for a patient (placeholder for future Celery integration).
        
        Args:
            client_id: The client record ID
            
        Returns:
            bool indicating if job was scheduled successfully
        """
        # TODO: Integrate with Celery for background job scheduling
        # For now, just perform immediate sync
        try:
            result = self.sync_patient_data(client_id)
            return result.get('success', False)
        except Exception as e:
            logger.error(f"Error scheduling sync job for {client_id}: {e}")
            return False
    
    def sync_patient_profile_only(self, client_id: str) -> Dict:
        """
        Sync only the patient profile to Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            Dict containing sync result
        """
        if not self.klaviyo_client:
            return {
                'success': False,
                'error': 'Klaviyo client not available',
                'client_id': client_id
            }
        
        try:
            profile_data = self.data_service.get_patient_profile(client_id)
            
            if not profile_data:
                return {
                    'success': False,
                    'error': 'Patient not found',
                    'client_id': client_id
                }
            
            klaviyo_profile_data = self._prepare_profile_for_klaviyo({'profile': profile_data})
            result = self.klaviyo_client.create_or_update_profile(klaviyo_profile_data)
            
            return {
                'success': True,
                'client_id': client_id,
                'profile_sync': result,
                'sync_timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error syncing patient profile for {client_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'client_id': client_id
            }
    
    # Private helper methods
    
    def _prepare_profile_for_klaviyo(self, patient_data: Dict) -> Dict:
        """
        Prepare patient profile data in Klaviyo format.
        """
        profile = patient_data.get('profile', {})
        enrollment = patient_data.get('enrollment', {})
        
        klaviyo_data = {
            'id': profile.get('patient_id'),
            'email': profile.get('email'),
            'phone': profile.get('phone'),
            'first_name': profile.get('first_name'),
            'last_name': profile.get('last_name'),
            'address': profile.get('address'),
            'enrolled_date': enrollment.get('enrollment_date'),
            'sync_timestamp': datetime.utcnow().isoformat()
        }
        
        # Add custom properties
        properties = {
            'patient_id': profile.get('patient_id'),
            'time_zone': profile.get('time_zone'),
            'is_active': profile.get('is_active'),
            'is_child_record': profile.get('is_child_record'),
            'cancel_tag': profile.get('cancel_tag'),
            'date_created': profile.get('date_created')
        }
        
        # Add enrollment information
        if enrollment:
            properties.update({
                'medications_enrolled': enrollment.get('medications_enrolled', []),
                'packages_enrolled': enrollment.get('packages_enrolled', []),
                'first_order_date': enrollment.get('first_order_date')
            })
        
        # Add form and payment counts
        properties.update({
            'total_forms': len(patient_data.get('forms', [])),
            'total_payments': len(patient_data.get('payments', [])),
            'total_invoices': len(patient_data.get('invoice_engagement', []))
        })
        
        klaviyo_data['properties'] = properties
        return klaviyo_data
    
    def _sync_enrollment_event(self, client_id: str, patient_data: Dict) -> Optional[Dict]:
        """
        Sync patient enrollment event to Klaviyo.
        """
        if not self.klaviyo_client:
            return None
        
        try:
            profile = patient_data.get('profile', {})
            enrollment = patient_data.get('enrollment', {})
            
            event_properties = {
                'enrollment_date': enrollment.get('enrollment_date'),
                'medications_enrolled': enrollment.get('medications_enrolled', []),
                'packages_enrolled': enrollment.get('packages_enrolled', []),
                'first_order_date': enrollment.get('first_order_date'),
                'sync_timestamp': datetime.utcnow().isoformat()
            }
            
            patient_info = {
                'id': client_id,
                'email': profile.get('email'),
                'first_name': profile.get('first_name'),
                'last_name': profile.get('last_name')
            }
            
            return self.klaviyo_client.track_patient_event(
                "Patient Enrolled",
                patient_info,
                event_properties
            )
            
        except Exception as e:
            logger.error(f"Error syncing enrollment event for {client_id}: {e}")
            return None
    
    def _sync_payment_events(self, client_id: str, patient_data: Dict) -> List[Dict]:
        """
        Sync patient payment events to Klaviyo.
        """
        if not self.klaviyo_client:
            return []
        
        results = []
        profile = patient_data.get('profile', {})
        payments = patient_data.get('payments', [])
        
        patient_info = {
            'id': client_id,
            'email': profile.get('email'),
            'first_name': profile.get('first_name'),
            'last_name': profile.get('last_name')
        }
        
        for payment in payments:
            try:
                event_properties = {
                    'invoice_id': payment.get('invoice_id'),
                    'amount': payment.get('amount'),
                    'status': payment.get('status'),
                    'payment_date': payment.get('payment_date'),
                    'refunded': payment.get('refunded'),
                    'refunded_amount': payment.get('refunded_amount'),
                    'sync_timestamp': datetime.utcnow().isoformat()
                }
                
                event_name = "Payment Received" if payment.get('status') == 'paid' else "Invoice Generated"
                
                result = self.klaviyo_client.track_patient_event(
                    event_name,
                    patient_info,
                    event_properties
                )
                
                results.append({
                    'success': True,
                    'invoice_id': payment.get('invoice_id'),
                    'event_name': event_name,
                    'result': result
                })
                
            except Exception as e:
                logger.error(f"Error syncing payment event for {client_id}, invoice {payment.get('invoice_id')}: {e}")
                results.append({
                    'success': False,
                    'invoice_id': payment.get('invoice_id'),
                    'error': str(e)
                })
        
        return results
    
    def _sync_form_events(self, client_id: str, patient_data: Dict) -> List[Dict]:
        """
        Sync patient form events to Klaviyo.
        """
        if not self.klaviyo_client:
            return []
        
        results = []
        profile = patient_data.get('profile', {})
        forms = patient_data.get('forms', [])
        
        patient_info = {
            'id': client_id,
            'email': profile.get('email'),
            'first_name': profile.get('first_name'),
            'last_name': profile.get('last_name')
        }
        
        for form in forms:
            try:
                event_properties = {
                    'form_id': form.get('form_id'),
                    'form_type': form.get('form_type'),
                    'status': form.get('status'),
                    'created_at': form.get('created_at'),
                    'completed_at': form.get('completed_at'),
                    'submitted': form.get('submitted'),
                    'medication': form.get('medication'),
                    'pharmacy': form.get('pharmacy'),
                    'sync_timestamp': datetime.utcnow().isoformat()
                }
                
                event_name = "Form Completed" if form.get('submitted') else "Form Started"
                
                result = self.klaviyo_client.track_patient_event(
                    event_name,
                    patient_info,
                    event_properties
                )
                
                results.append({
                    'success': True,
                    'form_id': form.get('form_id'),
                    'event_name': event_name,
                    'result': result
                })
                
            except Exception as e:
                logger.error(f"Error syncing form event for {client_id}, form {form.get('form_id')}: {e}")
                results.append({
                    'success': False,
                    'form_id': form.get('form_id'),
                    'error': str(e)
                })
        
        return results