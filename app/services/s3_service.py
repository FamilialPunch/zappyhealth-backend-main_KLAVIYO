import os
import re
import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

S3_BUCKET = os.getenv("S3_BUCKET")
S3_REGION = os.getenv("S3_REGION")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY")

s3_client = boto3.client(
    "s3",
    region_name=S3_REGION,
    aws_access_key_id=S3_ACCESS_KEY,
    aws_secret_access_key=S3_SECRET_KEY
)

def upload_file_to_s3(file, resource, file_name):
    """
    Upload a file to S3 and return the public URL.

    :param file: File object from Flask request
    :param resource: The resource type (e.g., "Order", "Customer")
    :param resource_id: The ID of the resource
    :param file_name: The secure file name
    :return: The public URL of the uploaded file
    """
    try:
        resource_name = resource.__class__.__name__
        resource_name_snake = re.sub(r'(?<!^)(?=[A-Z])', '_', resource_name).lower()
        resource_id = str(resource.id)
        s3_key = f"{resource_name_snake}/{resource_id}/{file_name}"
        s3_client.upload_fileobj(
            file,
            S3_BUCKET,
            s3_key,
            ExtraArgs={'ACL': 'public-read'}
        )
        file_url = f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{s3_key}"
        return file_url

    except (BotoCoreError, ClientError) as e:
        raise Exception(f"Failed to upload file to S3: {str(e)}")

def generate_presigned_url(bucket_name, s3_key, expiration=3600):
    """
    Generates a presigned URL for downloading a file from S3.

    :param bucket_name: Name of the S3 bucket
    :param s3_key: Key (path) of the file in the bucket
    :param expiration: Expiration time for the URL in seconds (default: 3600 seconds)
    :return: Presigned URL
    """
    try:
        url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket_name, 'Key': s3_key},
            ExpiresIn=expiration
        )
        print(f"Presigned URL generated: {url}")
        return url
    except ClientError as e:
        print(f"Error generating presigned URL: {e}")
        return None