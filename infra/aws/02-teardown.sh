#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

resolve_bucket_name

if aws_cli s3api head-bucket --bucket "$BUCKET_NAME" >/dev/null 2>&1; then
  aws_cli s3 rm "s3://$BUCKET_NAME" --recursive --only-show-errors >/dev/null 2>&1 || true
  aws_cli s3api delete-bucket --bucket "$BUCKET_NAME" >/dev/null
  log "deleted bucket $BUCKET_NAME and every object in it"
else
  log "bucket $BUCKET_NAME does not exist, nothing to delete"
fi

if [ -f "$STATE_FILE" ]; then
  rm -f "$STATE_FILE"
  log "removed the recorded bucket name"
fi

if [ -d "$STATE_DIR" ]; then
  rmdir "$STATE_DIR" 2>/dev/null || true
fi
