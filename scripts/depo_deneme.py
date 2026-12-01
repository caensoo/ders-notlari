import os

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["AWS_ENDPOINT_URL_S3"],
    region_name=os.environ["AWS_REGION"],
    aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
)
BUCKET = os.environ["S3_BUCKET"]

s3.put_object(Bucket=BUCKET, Key="deneme/merhaba.txt", Body="Merhaba Neon!".encode("utf-8"))
print("Yüklendi")

liste = s3.list_objects_v2(Bucket=BUCKET)
for nesne in liste.get("Contents", []):
    print(nesne["Key"], nesne["Size"], "bayt")
    