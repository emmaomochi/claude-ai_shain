#!/bin/bash
# AI が実行しようとするシェルコマンドのうち、認証情報のファイル・場所に触れるものを止める。
# 権限ルールの Read 拒否はツールからの読取りにしか効かないため、cat 等のシェル経由の読取りをここで補う。
# DS-930 2.3.2節③のフック例を、本番環境を持たないこのリポジトリ向けに調整したもの。
# 文字列の一致による補助的な対策であり、すべての回避を防げるわけではない。
COMMAND=$(jq -r '.tool_input.command // ""')
if echo "$COMMAND" | grep -Eq '(^|[^[:alnum:]_.-])\.env([^[:alnum:]_-]|$)|(^|[/[:space:]])secrets/|~/\.(aws|ssh|gnupg|azure|kube)|\.config/gcloud'; then
  echo "認証情報を含むファイル・場所に触れるコマンドは実行できません（.claude/hooks/block-secrets.sh）" >&2
  exit 2
fi
exit 0
