# Karobar OS on AWS

AWS hosts one thing for this project: the S3 bucket that stores inbound WhatsApp media, the
receipt photos and the product photos. The application itself runs on an Oracle VPS behind Caddy,
the database is PostgreSQL on that same VPS, and there is no managed container service and no
managed database in the AWS account.

## Files

| File | Purpose |
| --- | --- |
| `lib.sh` | shared helpers, the AWS CLI lookup and the bucket name resolution |
| `01-bucket.sh` | creates the private media bucket and locks it down |
| `02-teardown.sh` | deletes the bucket and every object in it |

## The AWS CLI on the build machine

The build machine has AWS CLI version 1 installed, and the `aws` command on PATH is a shim that
does not run. `lib.sh` tries `aws` first and falls back to `python -m awscli`, so the scripts
work with either installation and the shim is never called when it is broken.

`lib.sh` picks the first of these that answers `--version` without an error:

1. `aws` on PATH
2. `python -m awscli`, where `python` is the interpreter named by `AWS_PYTHON`

Install the fallback with `python -m pip install awscli` and point `AWS_PYTHON` at the
interpreter that owns it when it is not the default one.

## The account id

No account id is written in these files. The bucket name is derived from the account that the
current credentials belong to, read with `sts get-caller-identity`. The name that was used is
recorded in `infra/aws/.state/bucket-name.txt` so the teardown finds the same bucket later.

## Environment variables

| Variable | Meaning | Default |
| --- | --- | --- |
| `AWS_REGION` | region of the bucket | `eu-north-1` |
| `S3_BUCKET` | name of the media bucket | `karobar-os-media-<account id>` |
| `AWS_PYTHON` | interpreter used for `python -m awscli` | `python` |

Bucket names are unique across every AWS account, so the default name can be taken by somebody
else. Set `S3_BUCKET` to a free name when the creation fails.

## Create the bucket

```bash
cd infra/aws
bash 01-bucket.sh
```

The script is idempotent. It creates the bucket when it is missing, blocks every kind of public
access on it, turns on server side encryption with AES256 for every object and records the bucket
name. Running it again on an existing bucket only re-applies the two settings.

## Remove the bucket

```bash
cd infra/aws
bash 02-teardown.sh
```

The script deletes every object and then the bucket. It never touches anything else in the
account.

## Credentials for the application

The bucket is private on purpose. The backend reads and writes it with its own AWS credentials,
never with a public URL, so the account needs a user that may only touch this one bucket.

```bash
aws iam create-user --user-name karobar-os-media
aws iam create-policy --policy-name karobar-os-media-access --policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["s3:GetObject","s3:PutObject","s3:DeleteObject"],"Resource":"arn:aws:s3:::BUCKET_NAME/*"}]}'
aws iam attach-user-policy --user-name karobar-os-media --policy-name karobar-os-media-access
```

Put the keys of that user into `/etc/karobar/karobar.env` on the VPS as `AWS_ACCESS_KEY_ID` and
`AWS_SECRET_ACCESS_KEY`, or into `~/.aws/credentials` for the service account. The application
reads `S3_BUCKET`, `AWS_REGION` and those two standard variables, and never a secret of its own.
