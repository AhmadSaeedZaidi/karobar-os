#!/usr/bin/env bash
set -euo pipefail

LIB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_DIR="$LIB_DIR/.state"
STATE_FILE="$STATE_DIR/bucket-name.txt"

: "${AWS_REGION:=eu-north-1}"
: "${AWS_PYTHON:=python}"
: "${S3_BUCKET:=}"

AWS_CLI_MODE=""
ACCOUNT_ID=""
BUCKET_NAME=""

log() {
  printf '[karobar] %s\n' "$*"
}

die() {
  printf '[karobar] error: %s\n' "$*" >&2
  exit 1
}

cli_probe() {
  local out
  out="$("$@" help 2>&1 || true)"
  case "$out" in
    *"AWS Command Line Interface"*) return 0 ;;
  esac
  return 1
}

detect_aws_cli() {
  if command -v aws >/dev/null 2>&1 && cli_probe aws; then
    AWS_CLI_MODE="aws"
    return 0
  fi
  if "$AWS_PYTHON" -m awscli --version >/dev/null 2>&1 && cli_probe "$AWS_PYTHON" -m awscli; then
    AWS_CLI_MODE="python"
    return 0
  fi
  return 1
}

require_aws_cli() {
  detect_aws_cli || die "no usable AWS CLI was found, install the aws command or run $AWS_PYTHON -m pip install awscli"
  if [ "$AWS_CLI_MODE" = "aws" ]; then
    log "using the aws command"
  else
    log "using $AWS_PYTHON -m awscli"
  fi
}

aws_cli() {
  case "$AWS_CLI_MODE" in
    aws)
      aws --region "$AWS_REGION" "$@"
      ;;
    python)
      "$AWS_PYTHON" -m awscli --region "$AWS_REGION" "$@"
      ;;
    *)
      die "no usable AWS CLI was found"
      ;;
  esac
}

ensure_account_id() {
  if [ -n "$ACCOUNT_ID" ]; then
    return 0
  fi
  local id
  id="$(aws_cli sts get-caller-identity --query Account --output text 2>/dev/null || true)"
  case "$id" in
    ""|None|null)
      die "the AWS account id could not be read, check the credentials and try again"
      ;;
  esac
  ACCOUNT_ID="$id"
}

resolve_bucket_name() {
  if [ -n "$S3_BUCKET" ]; then
    BUCKET_NAME="$S3_BUCKET"
    return 0
  fi
  if [ -f "$STATE_FILE" ]; then
    local stored
    stored="$(cat "$STATE_FILE")"
    if [ -n "$stored" ]; then
      BUCKET_NAME="$stored"
      return 0
    fi
  fi
  ensure_account_id
  BUCKET_NAME="karobar-os-media-$ACCOUNT_ID"
}

record_bucket_name() {
  mkdir -p "$STATE_DIR"
  printf '%s\n' "$1" > "$STATE_FILE"
}

require_aws_cli
