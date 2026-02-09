"""Routes package for SABIA API"""

from .auth import router as auth_router, setup_auth_routes
from .users import router as users_router, setup_user_routes
from .validator import router as validator_router, setup_validator_routes
from .documents import router as documents_router, setup_document_routes
from .notifications import router as notifications_router, setup_notification_routes, create_notification, send_email_notification
from .iterations import router as iterations_router, setup_iteration_routes
from .exports import router as exports_router, setup_export_routes
from .metrics import router as metrics_router, setup_metrics_routes
