#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

ensure_account_id
resolve_bucket_name

if aws_cli s3api head-bucket --bucket "$BUCKET_NAME" >/dev/null 2>&1; then
  log "bucket $BUCKET_NAME already exists in $AWS_REGION"
else
  if [ "$AWS_REGION" = "us-east-1" ]; then
    aws_cli s3api create-bucket --bucket "$BUCKET_NAME" >/dev/null || die "bucket $BUCKET_NAME could not be created, the name may be taken, set S3_BUCKET to a free name"
  else
    aws_cli s3api create-bucket --bucket "$BUCKET_NAME" --create-bucket-configuration "LocationConstraint=$AWS_REGION" >/dev/null || die "bucket $BUCKET_NAME could not be created, the name may be taken, set S3_BUCKET to a free name"
  fi
  log "created bucket $BUCKET_NAME in $AWS_REGION"
fi

aws_cli s3api put-public-access-block --bucket "$BUCKET_NAME" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true >/dev/null
aws_cli s3api put-bucket-encryption --bucket "$BUCKET_NAME" --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}' >/dev/null

record_bucket_name "$BUCKET_NAME"

log "public access is blocked on $BUCKET_NAME"
log "server side encryption with AES256 is on for $BUCKET_NAME"
log "bucket name recorded in $STATE_FILE"
log "account $ACCOUNT_ID, region $AWS_REGION"
