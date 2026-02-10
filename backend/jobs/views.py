from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from clients.models import CorporateClient
from .services import JobService
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from config.logging_config import get_structured_logger, log_with_context, PerformanceTimer
import logging
import os

logger = get_structured_logger(__name__)


@method_decorator(ratelimit(key='user', rate='10/h', method='POST'), name='dispatch')
class UploadView(APIView):
    """
    File upload endpoint with rate limiting to prevent abuse.
    Rate limit: 10 uploads per hour per user.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        file = request.FILES.get('file')
        client_id = request.data.get('client_id')
        data_type = request.data.get('type') # 'job' or 'concierge'
        
        if not file or not data_type:
            log_with_context(
                logger, logging.WARNING, "Upload request missing file or type",
                user_id=request.user.id,
                has_file=bool(file),
                has_type=bool(data_type)
            )
            return Response({"error": "Missing file or type"}, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate file type using robust method
        import mimetypes
        allowed_extensions = {'.csv', '.xlsx', '.xls'}
        allowed_mimetypes = {
            'text/csv',
            'application/csv',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        }
        
        # Get file extension safely
        filename = file.name if hasattr(file, 'name') else ''
        _, file_ext = os.path.splitext(filename.lower())
        
        # Check extension (note: MIME type check below prevents double extension bypass)
        if file_ext not in allowed_extensions:
            log_with_context(
                logger, logging.WARNING, "Invalid file extension",
                user_id=request.user.id,
                upload_filename=filename,
                extension=file_ext
            )
            return Response(
                {"error": f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check MIME type - this prevents bypasses via double extensions like .php.xlsx
        # Django's UploadedFile.content_type is derived from the HTTP Content-Type header
        content_type = file.content_type if hasattr(file, 'content_type') else None
        if content_type and content_type not in allowed_mimetypes:
            log_with_context(
                logger, logging.WARNING, "Invalid file content type",
                user_id=request.user.id,
                upload_filename=filename,
                content_type=content_type
            )
            return Response(
                {"error": "Invalid file content type"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file size (e.g., max 50MB)
        max_size = 50 * 1024 * 1024  # 50MB in bytes
        if file.size > max_size:
            log_with_context(
                logger, logging.WARNING, "File too large",
                user_id=request.user.id,
                upload_filename=filename,
                file_size_bytes=file.size,
                max_size_bytes=max_size
            )
            return Response(
                {"error": f"File too large. Maximum size is 50MB"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            client = None
            if client_id and client_id != 'auto':
                try:
                    client = CorporateClient.objects.get(id=client_id)
                    # Check permission
                    if not request.user.is_staff and client not in request.user.corporate_clients.all():
                        log_with_context(
                            logger, logging.WARNING, "Upload permission denied",
                            user_id=request.user.id,
                            client_id=client_id
                        )
                        return Response({"error": "Permission denied"}, status=status.HTTP_403_FORBIDDEN)
                except CorporateClient.DoesNotExist:
                    log_with_context(
                        logger, logging.ERROR, "Client not found for upload",
                        user_id=request.user.id,
                        client_id=client_id
                    )
                    return Response({"error": "Client not found"}, status=status.HTTP_404_NOT_FOUND)
            
            log_with_context(
                logger, logging.INFO, "Starting data upload",
                user_id=request.user.id,
                client_id=client.id if client else None,
                data_type=data_type,
                upload_filename=filename,
                file_size_bytes=file.size
            )
            
            service = JobService()
            with PerformanceTimer(logger, "data_import", 
                                 user_id=request.user.id,
                                 client_id=client.id if client else None,
                                 data_type=data_type):
                count, errors, affected_clients, imported_items_by_client = service.import_data(file, client, data_type)
            
            # Trigger scheduled cleanses for affected clients
            scheduled_runs = []
            if affected_clients and count > 0:
                try:
                    from rules.domain.scheduled_cleanse_service import scheduled_cleanse_service
                    for affected_client in affected_clients:
                        # Get the item IDs for this specific client
                        client_item_ids = imported_items_by_client.get(affected_client.id, [])
                        
                        run = scheduled_cleanse_service.trigger_scheduled_cleanse(
                            client=affected_client,
                            dataset_type=data_type,
                            trigger_type='manual_upload',
                            trigger_details={
                                'filename': filename,
                                'records_imported': len(client_item_ids),
                                'user_id': request.user.id
                            },
                            item_ids=client_item_ids  # Pass the specific item IDs
                        )
                        if run:
                            scheduled_runs.append({
                                'client': affected_client.name,
                                'scheduled_run_id': run.id
                            })
                            logger.info(f"Triggered scheduled cleanse for client {affected_client.name}")
                except Exception as e:
                    logger.warning(f"Failed to trigger scheduled cleanse: {e}")
            
            message = f"Successfully imported {count} records."
            if errors:
                message += f" {len(errors)} records failed."
            
            response_data = {"message": message}
            if errors:
                response_data["errors"] = errors
            if scheduled_runs:
                response_data["scheduled_cleanses"] = scheduled_runs
                
            return Response(response_data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error in UploadView: {str(e)}", exc_info=True)
            return Response({"error": "An error occurred processing the file"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

