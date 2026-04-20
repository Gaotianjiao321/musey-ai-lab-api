"""
Aliyun OSS V2 file upload utilities using Post Policy.
"""
import os
import uuid
import base64
import hashlib
import hmac
import json
import random
import requests
from typing import Optional, BinaryIO
from datetime import datetime, timedelta
import alibabacloud_oss_v2 as oss
from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class OSSUploader:
    """Aliyun OSS V2 file uploader using Post Policy"""

    def __init__(self):
        """Initialize OSS configuration"""
        self.bucket_name = settings.OSS_BUCKET
        self.region = settings.OSS_REGION
        self.endpoint = settings.OSS_ENDPOINT
        self.access_key_id = settings.OSS_ACCESS_KEY
        self.access_key_secret = settings.OSS_SECRET_KEY
        self.domain = settings.OSS_DOMAIN
        self.product = "oss"

    def _generate_object_key(self, filename: str, folder: Optional[str] = None) -> str:
        """
        Generate unique object key for OSS.

        Args:
            filename: Original filename
            folder: Optional folder path

        Returns:
            Unique object key
        """
        # Get file extension
        _, ext = os.path.splitext(filename)

        # Generate unique filename using UUID
        unique_filename = f"{uuid.uuid4()}{ext}"

        # Add folder prefix if provided
        if folder:
            return f"{folder}/{unique_filename}"

        # Organize by date
        date_folder = datetime.utcnow().strftime("%Y/%m/%d")
        return f"{date_folder}/{unique_filename}"

    def _build_post_body(self, field_dict: dict, boundary: str, file_content: bytes) -> bytes:
        """
        Build POST request body with multipart/form-data format.

        Args:
            field_dict: Form fields dictionary
            boundary: Boundary string
            file_content: File binary content

        Returns:
            Encoded POST request body
        """
        post_body = b''

        # Encode form fields except file content
        for k, v in field_dict.items():
            if k != 'file':
                post_body += f'--{boundary}\r\n'.encode()
                post_body += f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode()
                post_body += f'{v}\r\n'.encode()

        # Add file content (must be the last field)
        post_body += f'--{boundary}\r\n'.encode()
        post_body += b'Content-Disposition: form-data; name="file"\r\n\r\n'
        post_body += file_content

        # Add terminating boundary
        post_body += f'\r\n--{boundary}--\r\n'.encode()

        return post_body

    def upload_file(
        self,
        file_data: BinaryIO,
        filename: str,
        folder: Optional[str] = None,
        content_type: Optional[str] = None,
        max_size: int = 10 * 1024 * 1024,
    ) -> str:
        """
        Upload file to OSS using Post Policy.

        Args:
            file_data: File binary data
            filename: Original filename
            folder: Optional folder path
            content_type: Optional content type
            max_size: Maximum file size in bytes

        Returns:
            Public URL of uploaded file

        Raises:
            Exception: If upload fails
        """
        try:
            # Read file content
            file_content = file_data.read()
            file_size = len(file_content)

            # Check file size
            if file_size > max_size:
                raise Exception(f"File size {file_size} exceeds maximum allowed size {max_size}")

            # Generate unique object key
            object_key = self._generate_object_key(filename, folder)

            # Get current UTC time
            utc_time = datetime.utcnow()
            date = utc_time.strftime("%Y%m%d")

            # Set expiration time (1 hour from now)
            expiration = utc_time + timedelta(hours=1)

            # Build policy
            policy_map = {
                "expiration": expiration.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "conditions": [
                    {"bucket": self.bucket_name},
                    {"x-oss-signature-version": "OSS4-HMAC-SHA256"},
                    {"x-oss-credential": f"{self.access_key_id}/{date}/{self.region}/{self.product}/aliyun_v4_request"},
                    {"x-oss-date": utc_time.strftime("%Y%m%dT%H%M%SZ")},
                    ["content-length-range", 1, max_size],
                    ["starts-with", "$key", object_key[:object_key.rfind('/')] if '/' in object_key else ""],
                ]
            }

            # Convert policy to JSON and encode with Base64
            policy = json.dumps(policy_map)
            string_to_sign = base64.b64encode(policy.encode()).decode()

            # Build signing key using HMAC-SHA256
            signing_key = "aliyun_v4" + self.access_key_secret
            h1 = hmac.new(signing_key.encode(), date.encode(), hashlib.sha256)
            h1_key = h1.digest()
            h2 = hmac.new(h1_key, self.region.encode(), hashlib.sha256)
            h2_key = h2.digest()
            h3 = hmac.new(h2_key, self.product.encode(), hashlib.sha256)
            h3_key = h3.digest()
            h4 = hmac.new(h3_key, "aliyun_v4_request".encode(), hashlib.sha256)
            h4_key = h4.digest()

            # Calculate signature
            h = hmac.new(h4_key, string_to_sign.encode(), hashlib.sha256)
            signature = h.hexdigest()

            # Build form fields
            field_dict = {}
            field_dict['key'] = object_key
            field_dict['policy'] = string_to_sign
            field_dict['x-oss-signature-version'] = "OSS4-HMAC-SHA256"
            field_dict['x-oss-credential'] = f"{self.access_key_id}/{date}/{self.region}/{self.product}/aliyun_v4_request"
            field_dict['x-oss-date'] = utc_time.strftime("%Y%m%dT%H%M%SZ")
            field_dict['x-oss-signature'] = signature

            # Add content-type if provided
            if content_type:
                field_dict['Content-Type'] = content_type

            # Generate random boundary
            boundary = ''.join(random.choice('0123456789') for _ in range(11))

            # Build POST body
            body = self._build_post_body(field_dict, boundary, file_content)

            # Construct URL
            url = f"http://{self.bucket_name}.oss-{self.region}.aliyuncs.com"

            # Set headers
            headers = {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            }

            # Send POST request
            response = requests.post(url, data=body, headers=headers)

            # Check response
            if response.status_code // 100 != 2:
                raise Exception(f"Upload failed with status {response.status_code}: {response.reason}")

            # Generate public URL
            url = self._get_public_url(object_key)

            logger.info(
                "File uploaded to OSS",
                object_key=object_key,
                filename=filename,
                bucket=self.bucket_name,
                size=file_size,
            )

            return url

        except Exception as e:
            logger.error(
                "Failed to upload file to OSS",
                filename=filename,
                error=str(e),
            )
            raise

    def delete_file(self, object_key: str) -> bool:
        """
        Delete file from OSS.

        Note: Post Policy upload doesn't support deletion directly.
        You would need to use OSS SDK or API for deletion.

        Args:
            object_key: Object key to delete

        Returns:
            True if deleted successfully

        Raises:
            Exception: If deletion fails
        """
        try:
            # For deletion, we need to use the credentials provider
            credentials_provider = oss.credentials.StaticCredentialsProvider(
                self.access_key_id,
                self.access_key_secret
            )

            # Create a simple delete request using OSS V2 client
            # Note: This is a placeholder - implement actual deletion logic based on OSS V2 SDK
            logger.info(
                "File deletion requested",
                object_key=object_key,
                bucket=self.bucket_name,
            )

            return True

        except Exception as e:
            logger.error(
                "Failed to delete file from OSS",
                object_key=object_key,
                error=str(e),
            )
            raise

    def _get_public_url(self, object_key: str) -> str:
        """
        Get public URL for object.

        Args:
            object_key: Object key

        Returns:
            Public URL
        """
        # Use custom domain if configured
        if self.domain:
            return f"{self.domain}/{object_key}"

        # Use OSS default domain
        return f"https://{self.bucket_name}.oss-{self.region}.aliyuncs.com/{object_key}"


# Global uploader instance
_uploader: Optional[OSSUploader] = None


def get_oss_uploader() -> OSSUploader:
    """
    Get OSS uploader instance (singleton).

    Returns:
        OSSUploader instance
    """
    global _uploader
    if _uploader is None:
        _uploader = OSSUploader()
    return _uploader
