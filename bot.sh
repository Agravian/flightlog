#!/data/data/com.termux/files/usr/bin/bash
set -e
cd ~

REPO="Agravian/flightlog"
WORKFLOW="build.yml"
MAX_ATTEMPTS=5

echo "=== Bot: commit & push ==="
git add buildozer.spec .github/workflows/build.yml .gitignore 2>/dev/null || true
git commit -m "Auto build $(date '+%Y-%m-%d %H:%M')" || echo "No changes"
git push || true

for attempt in $(seq 1 $MAX_ATTEMPTS); do
  echo "=== Attempt $attempt ==="

  # Ждём, пока нет активных
  while true; do
    ACTIVE=$(gh run list --repo $REPO --workflow $WORKFLOW --status in_progress --json databaseId --jq 'length')
    if [ "$ACTIVE" -eq 0 ]; then break; fi
    echo "Waiting for active run..."
    RUN_ID=$(gh run list --repo $REPO --workflow $WORKFLOW --status in_progress --json databaseId --jq '.[0].databaseId')
    gh run watch $RUN_ID --repo $REPO --exit-status || true
  done

  echo "Trigger new workflow..."
  gh workflow run $WORKFLOW --repo $REPO || true
  sleep 15

  RUN_ID=$(gh run list --repo $REPO --workflow $WORKFLOW --limit 1 --json databaseId --jq '.[0].databaseId')
  echo "Run ID: $RUN_ID"

  gh run watch $RUN_ID --repo $REPO --exit-status || true
  STATUS=$(gh run view $RUN_ID --repo $REPO --json conclusion --jq '.conclusion')
  echo "Conclusion: $STATUS"

  if [ "$STATUS" = "success" ]; then
    echo "=== Build succeeded! Downloading APK ==="
    mkdir -p ~/bin
    gh run download $RUN_ID --repo $REPO --name flightlog-apk --dir ~/bin || true
    ls -la ~/bin
    exit 0
  fi

  echo "=== Build failed, reading log ==="
  LOG=$(gh run view $RUN_ID --repo $REPO --log 2>/dev/null || true)
  echo "$LOG" | tail -n 100

  PATCHED=0
  for KEY in $(jq -r 'keys[]' ~/patches.json); do
    if echo "$LOG" | grep -q "$KEY"; then
      echo "Found known error: $KEY"
      FILE=$(jq -r ".\"$KEY\".file" ~/patches.json)
      FIND=$(jq -r ".\"$KEY\".find" ~/patches.json)
      REPLACE=$(jq -r ".\"$KEY\".replace" ~/patches.json)
      sed -i "s|$FIND|$REPLACE|g" "$FILE" || true
      PATCHED=1
    fi
  done

  if [ "$PATCHED" = "1" ]; then
    git add buildozer.spec .github/workflows/build.yml .gitignore || true
    git commit -m "Auto-patch for known errors" || true
    git push || true
  else
    echo "No known patch. Stopping."
    exit 1
  fi
done

echo "=== Bot failed after $MAX_ATTEMPTS attempts ==="
exit 1
