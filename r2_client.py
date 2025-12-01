"""Cloudflare R2 Storage client using boto3 S3-compatible API."""
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from typing import Optional, Generator
import os
from pathlib import Path


class R2Client:
    """Client for Cloudflare R2 Storage operations."""
    
    def __init__(self, account_id: str, access_key_id: str, 
                 secret_access_key: str, bucket_name: str,
                 endpoint_url: str = None):
        self.account_id = account_id
        self.bucket_name = bucket_name
        
        if endpoint_url:
            self.endpoint_url = endpoint_url
        else:
            self.endpoint_url = f"https://{account_id}.r2.cloudflarestorage.com"
        
        self.s3 = boto3.client(
            's3',
            endpoint_url=self.endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            config=Config(
                signature_version='s3v4',
                retries={'max_attempts': 3}
            )
        )
    
    def test_connection(self) -> tuple[bool, str]:
        """Test the connection to R2."""
        try:
            self.s3.head_bucket(Bucket=self.bucket_name)
            return True, "Connection successful"
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_msg = e.response.get('Error', {}).get('Message', str(e))
            return False, f"Error ({error_code}): {error_msg}"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def object_exists(self, key: str) -> bool:
        """Check if an object exists in the bucket."""
        try:
            self.s3.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except ClientError:
            return False
    
    def list_objects(self, prefix: str = "", delimiter: str = "/", 
                     continuation_token: str = None, max_keys: int = 1000) -> dict:
        """List objects in the bucket with optional prefix and pagination."""
        try:
            params = {
                'Bucket': self.bucket_name,
                'Prefix': prefix,
                'Delimiter': delimiter,
                'MaxKeys': max_keys
            }
            
            if continuation_token:
                params['ContinuationToken'] = continuation_token
            
            response = self.s3.list_objects_v2(**params)
            
            folders = []
            files = []
            
            # Get common prefixes (folders)
            for prefix_info in response.get('CommonPrefixes', []):
                folder_path = prefix_info['Prefix']
                folder_name = folder_path.rstrip('/').split('/')[-1]
                folders.append({
                    'name': folder_name,
                    'key': folder_path,
                    'type': 'folder'
                })
            
            # Get files
            for obj in response.get('Contents', []):
                key = obj['Key']
                # Skip if it's the prefix itself (folder marker)
                if key == prefix:
                    continue
                name = key.split('/')[-1]
                if name:  # Skip empty names
                    files.append({
                        'name': name,
                        'key': key,
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'type': 'file'
                    })
            
            return {
                'folders': folders, 
                'files': files, 
                'error': None,
                'is_truncated': response.get('IsTruncated', False),
                'next_token': response.get('NextContinuationToken'),
                'key_count': response.get('KeyCount', 0)
            }
        except Exception as e:
            return {'folders': [], 'files': [], 'error': str(e), 
                    'is_truncated': False, 'next_token': None, 'key_count': 0}
    
    def search_objects(self, search_term: str, prefix: str = "") -> dict:
        """Search for objects matching the search term."""
        try:
            results = []
            paginator = self.s3.get_paginator('list_objects_v2')
            
            search_lower = search_term.lower()
            
            for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
                for obj in page.get('Contents', []):
                    key = obj['Key']
                    name = key.split('/')[-1]
                    
                    # Match search term in name
                    if search_lower in name.lower():
                        if name:
                            results.append({
                                'name': name,
                                'key': key,
                                'size': obj['Size'],
                                'last_modified': obj['LastModified'],
                                'type': 'file'
                            })
                
                # Limit results to prevent memory issues
                if len(results) >= 500:
                    break
            
            return {'files': results, 'error': None, 'total': len(results)}
        except Exception as e:
            return {'files': [], 'error': str(e), 'total': 0}
    
    def upload_file(self, local_path: str, remote_key: str, 
                    progress_callback=None) -> tuple[bool, str]:
        """Upload a file to R2."""
        try:
            file_size = os.path.getsize(local_path)
            
            if progress_callback:
                class ProgressPercentage:
                    def __init__(self, size, callback):
                        self._size = size
                        self._seen_so_far = 0
                        self._callback = callback
                    
                    def __call__(self, bytes_amount):
                        self._seen_so_far += bytes_amount
                        percentage = (self._seen_so_far / self._size) * 100
                        self._callback(percentage, self._seen_so_far, self._size)
                
                self.s3.upload_file(
                    local_path, self.bucket_name, remote_key,
                    Callback=ProgressPercentage(file_size, progress_callback)
                )
            else:
                self.s3.upload_file(local_path, self.bucket_name, remote_key)
            
            return True, "Upload successful"
        except Exception as e:
            return False, f"Upload failed: {str(e)}"
    
    def download_file(self, remote_key: str, local_path: str,
                      progress_callback=None) -> tuple[bool, str]:
        """Download a file from R2."""
        try:
            # Get file size first
            response = self.s3.head_object(Bucket=self.bucket_name, Key=remote_key)
            file_size = response['ContentLength']
            
            # Ensure directory exists
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)
            
            if progress_callback:
                class ProgressPercentage:
                    def __init__(self, size, callback):
                        self._size = size
                        self._seen_so_far = 0
                        self._callback = callback
                    
                    def __call__(self, bytes_amount):
                        self._seen_so_far += bytes_amount
                        percentage = (self._seen_so_far / self._size) * 100
                        self._callback(percentage, self._seen_so_far, self._size)
                
                self.s3.download_file(
                    self.bucket_name, remote_key, local_path,
                    Callback=ProgressPercentage(file_size, progress_callback)
                )
            else:
                self.s3.download_file(self.bucket_name, remote_key, local_path)
            
            return True, "Download successful"
        except Exception as e:
            return False, f"Download failed: {str(e)}"
    
    def create_folder(self, folder_path: str) -> tuple[bool, str]:
        """Create a folder (empty object with trailing slash)."""
        try:
            # Ensure folder path ends with /
            if not folder_path.endswith('/'):
                folder_path += '/'
            
            self.s3.put_object(Bucket=self.bucket_name, Key=folder_path, Body=b'')
            return True, "Folder created successfully"
        except Exception as e:
            return False, f"Failed to create folder: {str(e)}"
    
    def delete_object(self, key: str) -> tuple[bool, str]:
        """Delete an object from R2."""
        try:
            self.s3.delete_object(Bucket=self.bucket_name, Key=key)
            return True, "Deleted successfully"
        except Exception as e:
            return False, f"Delete failed: {str(e)}"
    
    def delete_folder(self, prefix: str) -> tuple[bool, str]:
        """Delete a folder and all its contents."""
        try:
            # List all objects with this prefix
            paginator = self.s3.get_paginator('list_objects_v2')
            
            objects_to_delete = []
            for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
                for obj in page.get('Contents', []):
                    objects_to_delete.append({'Key': obj['Key']})
            
            if objects_to_delete:
                # Delete in batches of 1000 (S3 limit)
                for i in range(0, len(objects_to_delete), 1000):
                    batch = objects_to_delete[i:i+1000]
                    self.s3.delete_objects(
                        Bucket=self.bucket_name,
                        Delete={'Objects': batch}
                    )
            
            return True, f"Deleted {len(objects_to_delete)} objects"
        except Exception as e:
            return False, f"Delete failed: {str(e)}"
    
    def count_objects(self, prefix: str = "", delimiter: str = "/") -> int:
        """Count total objects (files + folders) in the given prefix."""
        try:
            count = 0
            paginator = self.s3.get_paginator('list_objects_v2')
            
            for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix, Delimiter=delimiter):
                count += len(page.get('CommonPrefixes', []))
                for obj in page.get('Contents', []):
                    if obj['Key'] != prefix:  # Skip the prefix itself
                        count += 1
            
            return count
        except Exception:
            return 0
    
    def list_all_objects_recursive(self, prefix: str = "") -> Generator[dict, None, None]:
        """List all objects recursively under a prefix."""
        paginator = self.s3.get_paginator('list_objects_v2')
        for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
            for obj in page.get('Contents', []):
                yield {
                    'key': obj['Key'],
                    'size': obj['Size'],
                    'last_modified': obj['LastModified']
                }
