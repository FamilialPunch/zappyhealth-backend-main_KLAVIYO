"""
Klaviyo Controller

This controller provides API endpoints for Klaviyo to retrieve patient data
from the ZappyHealth backend. It implements the data export APIs as specified
in the integration requirements.
"""

import logging
from datetime import datetime
from flask import Blueprint, jsonify, request
from app.helpers.login_helper import api_key_required
from app.services.klaviyo_data_service import KlaviyoDataService
from app.services.klaviyo_sync_service import KlaviyoSyncService

# Optional Pydantic import for validation (graceful fallback if not available)
try:
    from app.schemas.klaviyo_schemas import KlaviyoValidationSchemas
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False

logger = logging.getLogger(__name__)

# Create blueprint for Klaviyo routes
klaviyo_routes = Blueprint('klaviyo_routes', __name__)

# Initialize services
data_service = KlaviyoDataService()
sync_service = KlaviyoSyncService()


@klaviyo_routes.route('/api/klaviyo/patients/<client_id>/profile', methods=['GET'])
@api_key_required
def get_patient_profile(client_id):
    """
    Get patient profile data for Klaviyo.
    
    Returns patient name, address, contact info from ClientRecord.
    """
    try:
        profile_data = data_service.get_patient_profile(client_id)
        
        if not profile_data:
            return jsonify({
                'error': 'Patient not found',
                'client_id': client_id
            }), 404
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'data': profile_data
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving patient profile for {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/patients/<client_id>/enrollment', methods=['GET'])
@api_key_required
def get_patient_enrollment(client_id):
    """
    Get patient enrollment data for Klaviyo.
    
    Returns medication enrolled, package enrolled, date enrolled.
    """
    try:
        enrollment_data = data_service.get_patient_enrollment(client_id)
        
        if not enrollment_data:
            return jsonify({
                'error': 'Patient enrollment data not found',
                'client_id': client_id
            }), 404
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'data': enrollment_data
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving patient enrollment for {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/patients/<client_id>/forms', methods=['GET'])
@api_key_required
def get_patient_forms(client_id):
    """
    Get patient forms data for Klaviyo.
    
    Returns forms registered, submission dates, form status and metadata.
    """
    try:
        forms_data = data_service.get_patient_forms(client_id)
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'data': forms_data,
            'count': len(forms_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving patient forms for {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/patients/<client_id>/payments', methods=['GET'])
@api_key_required
def get_patient_payments(client_id):
    """
    Get patient payment history for Klaviyo.
    
    Returns all-time payment dates, amounts, payment status.
    """
    try:
        payments_data = data_service.get_patient_payments(client_id)
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'data': payments_data,
            'count': len(payments_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving patient payments for {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/patients/<client_id>/invoice-engagement', methods=['GET'])
@api_key_required
def get_invoice_engagement(client_id):
    """
    Get invoice engagement data for Klaviyo.
    
    Returns invoice received dates, deadline dates, engagement status.
    """
    try:
        engagement_data = data_service.get_invoice_engagement(client_id)
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'data': engagement_data,
            'count': len(engagement_data)
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving invoice engagement for {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/sync/patient/<client_id>', methods=['POST'])
@api_key_required
def sync_patient_to_klaviyo(client_id):
    """
    Synchronize a specific patient to Klaviyo.
    
    This will send the patient's data to Klaviyo using the sync service.
    """
    try:
        sync_result = sync_service.sync_patient_data(client_id)
        
        if sync_result.get('success'):
            return jsonify({
                'success': True,
                'message': 'Patient synchronized successfully',
                'sync_result': sync_result
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Patient synchronization failed',
                'sync_result': sync_result
            }), 400
        
    except Exception as e:
        logger.error(f"Error synchronizing patient {client_id}: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@klaviyo_routes.route('/api/klaviyo/health', methods=['GET'])
@api_key_required
def klaviyo_health_check():
    """
    Health check endpoint for Klaviyo integration.
    
    Returns the status of the Klaviyo integration services.
    """
    try:
        health_status = {
            'klaviyo_integration': 'healthy',
            'data_service': 'healthy',
            'sync_service': 'healthy' if sync_service.klaviyo_client else 'degraded',
            'klaviyo_client': 'connected' if sync_service.klaviyo_client else 'disconnected',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Overall health
        overall_health = 'healthy' if sync_service.klaviyo_client else 'degraded'
        
        status_code = 200 if overall_health == 'healthy' else 503
        
        return jsonify({
            'success': True,
            'status': overall_health,
            'health': health_status
        }), status_code
        
    except Exception as e:
        logger.error(f"Error in health check: {e}")
        return jsonify({
            'success': False,
            'status': 'unhealthy',
            'error': str(e)
        }), 500