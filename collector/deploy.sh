#!/usr/bin/env bash
set -euo pipefail

# Package the collector and update the Lambda function.
# Override with: LAMBDA_FUNCTION=... AWS_REGION=... ./deploy.sh

DEPLOY_DIR="deployment"
ZIP_FILE="deployment.zip"
LAMBDA_FUNCTION="${LAMBDA_FUNCTION:-ngjob-collector}"
AWS_REGION="${AWS_REGION:-us-west-2}"
PYTHON_VERSION="${PYTHON_VERSION:-3.13}"

if [[ ! -f "requirements.txt" || ! -f "lambda_function.py" ]]; then
  echo "Run this script from the collector directory." >&2
  exit 1
fi

PACK_IGNORE=(
  "deployment"
  ".venv"
  "logs"
  ".gitignore"
  ".git"
  "README.md"
  "requirements.txt"
  "deploy.sh"
  "$ZIP_FILE"
  ".DS_Store"
  "__pycache__"
)

echo "Creating deployment directory..."
rm -rf "$DEPLOY_DIR"
mkdir -p "$DEPLOY_DIR"

echo "Installing dependencies..."
python3 -m pip install -r requirements.txt \
  -t "$DEPLOY_DIR" \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version "$PYTHON_VERSION" \
  --only-binary=:all:

echo "Copying source files..."
for file in *; do
  should_ignore=false
  for ignore_item in "${PACK_IGNORE[@]}"; do
    if [[ "$file" == "$ignore_item" ]]; then
      should_ignore=true
      break
    fi
  done

  if [[ "$should_ignore" == false && -e "$file" ]]; then
    if [[ -d "$file" ]]; then
      cp -r "$file" "$DEPLOY_DIR/"
    else
      cp "$file" "$DEPLOY_DIR/"
    fi
  fi
done

echo "Creating zip file..."
(cd "$DEPLOY_DIR" && zip -r "../$ZIP_FILE" . >/dev/null)

echo "Updating Lambda function $LAMBDA_FUNCTION..."
aws lambda update-function-code \
  --function-name "$LAMBDA_FUNCTION" \
  --zip-file "fileb://$ZIP_FILE" \
  --region "$AWS_REGION" >/dev/null

echo "Done."
