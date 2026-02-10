"""
Security utility functions for the application.
"""
import os
import re
from pathlib import Path
from django.conf import settings


def sanitize_filename(filename):
    """
    Sanitize a filename to prevent path traversal attacks.
    Removes any directory separators and other dangerous characters.
    Only allows ASCII alphanumeric characters, dash, underscore, and dot.
    
    Args:
        filename: The filename to sanitize
        
    Returns:
        A safe filename string
    """
    # Remove path separators and null bytes
    filename = os.path.basename(filename)
    filename = filename.replace('\0', '')
    
    # Remove or replace dangerous characters
    # Only allow ASCII alphanumeric, dash, underscore, and dot
    filename = re.sub(r'[^a-zA-Z0-9\-_.]', '_', filename)
    
    # Prevent multiple consecutive dots (potential path traversal)
    filename = re.sub(r'\.{2,}', '_', filename)
    
    # Prevent hidden files
    if filename.startswith('.'):
        filename = '_' + filename
    
    # Ensure filename is not empty
    if not filename or filename == '_':
        filename = 'unnamed_file'
    
    # Limit filename length
    max_length = 255
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        name = name[:max_length - len(ext) - 1]
        filename = name + ext
    
    return filename


def validate_file_path(file_path, allowed_base_dir=None):
    """
    Validate that a file path is within allowed directories.
    Prevents path traversal attacks.
    
    Args:
        file_path: The file path to validate
        allowed_base_dir: The base directory that file_path must be within
        
    Returns:
        The resolved absolute path if valid
        
    Raises:
        ValueError: If the path is invalid or outside allowed directory
    """
    if allowed_base_dir is None:
        allowed_base_dir = settings.BASE_DIR
    
    # Resolve to absolute paths
    allowed_base = Path(allowed_base_dir).resolve()
    target_path = Path(file_path).resolve()
    
    # Check if target is within allowed base
    try:
        target_path.relative_to(allowed_base)
    except ValueError:
        raise ValueError(f"Path {file_path} is outside allowed directory")
    
    return str(target_path)


def sanitize_client_id(client_id):
    """
    Sanitize client ID to prevent injection attacks.
    
    Args:
        client_id: The client ID to sanitize
        
    Returns:
        A safe client ID (integer as string)
        
    Raises:
        ValueError: If client_id is not a valid integer
    """
    try:
        # Ensure it's a valid integer
        return str(int(client_id))
    except (ValueError, TypeError):
        raise ValueError("Invalid client ID")


def validate_date_string(date_str):
    """
    Validate that a string matches YYYY-MM-DD format.
    
    Args:
        date_str: The date string to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not date_str:
        return False
    
    # Check format: YYYY-MM-DD
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    return bool(re.match(pattern, date_str))
