#!/bin/sh
# 通过 CNB OpenAPI 发布 ufi-console 全量包：建 tag → 建 Release → 上传 zip/sha256 资产。
# 环境变量：
#   CNB_TOKEN   流水线临时令牌（必填）
#   PUBLISH_VER 覆盖版本号；未设置时读取工作目录下的 ufi-console-version.txt
#   PUBLISH_API / PUBLISH_REPO  覆盖 API 地址与仓库（默认 CNB 官方，便于本地联调）
set -eu
VER=${PUBLISH_VER:-$(cat ufi-console-version.txt)}
ZIP="ufi-console/build/atour-ufi-console-$VER-arm.zip"
SHA="$ZIP.sha256"
test -s "$ZIP" && test -s "$SHA"
API=${PUBLISH_API:-https://api.cnb.cool}
REPO=${PUBLISH_REPO:-yanzhiming/atour-ufi/atour-ufi}
: "${CNB_TOKEN:?流水线临时令牌缺失}"
AUTH="Authorization: Bearer $CNB_TOKEN"
JSON='Content-Type: application/json'
# CNB API 要求显式 Accept（curl 默认 */* 会 406）
ACCEPT='Accept: application/json'
# 响应体一律经 stdout 捕获不落盘（个别构建机写文件异常会触发 curl (23)），
# 逐次打印调用与状态码，失败可从日志直接定位
echo "==> publish host=$(hostname) ver=$VER"
HTTP_CODE=
BODY=
apijson() { # method url [json-body] -> 设置 HTTP_CODE / BODY
  m=$1; u=$2; b=${3:-}
  printf 'API %s %s -> ' "$m" "$u"
  if [ -n "$b" ]; then
    out=$(curl -sS -w '\n__CODE__%{http_code}' -X "$m" -H "$AUTH" -H "$JSON" -H "$ACCEPT" -d "$b" "$u")
  else
    out=$(curl -sS -w '\n__CODE__%{http_code}' -X "$m" -H "$AUTH" -H "$ACCEPT" "$u")
  fi
  HTTP_CODE=${out##*__CODE__}
  BODY=${out%__CODE__*}
  echo "$HTTP_CODE"
}
failbody() { # 非预期响应：打印响应体并终止
  echo "API $1 -> HTTP $2, body:"; printf '%s\n' "$3"; exit 1
}
jget() { # 候选字段名... -> $BODY 中第一个非空字符串值
  for k in "$@"; do
    v=$(printf '%s' "$BODY" | python3 -c 'import json,sys;print(json.load(sys.stdin).get(sys.argv[1]) or "")' "$k" 2>/dev/null || true)
    if [ -n "$v" ]; then printf '%s' "$v"; return 0; fi
  done
  printf ''
}
# 幂等：同 Tag 的旧 Release 先删后建（404=尚无，跳过）
apijson GET "$API/$REPO/-/releases/tags/console-$VER"
if [ "$HTTP_CODE" = "200" ]; then
  old=$(printf '%s' "$BODY" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("id") or d.get("release_id",""))')
  if [ -n "$old" ]; then
    apijson DELETE "$API/$REPO/-/releases/$old"
    [ "$HTTP_CODE" = "200" ] || failbody "delete old release" "$HTTP_CODE" "$BODY"
  fi
fi
# 先建 tag 再建 Release（Release 不负责建 tag；tag 已存在时容忍建 tag 失败）
apijson POST "$API/$REPO/-/git/tags" "{\"name\":\"console-$VER\",\"target\":\"main\",\"message\":\"UFI Console $VER\"}"
if [ "$HTTP_CODE" != "200" ] && [ "$HTTP_CODE" != "201" ]; then
  apijson GET "$API/$REPO/-/git/tags/console-$VER"
fi
[ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || failbody "create tag console-$VER" "$HTTP_CODE" "$BODY"
POST_DATA=$(python3 -c 'import json,sys;print(json.dumps({"tag_name":"console-"+sys.argv[1],"name":"UFI Console "+sys.argv[1],"body":sys.argv[2],"make_latest":"true"}))' "$VER" "UFI Console 全量更新包 $VER（云构建自动发布）。下载 zip 后在设备管理页「本地更新」上传安装；.sha256 用于校验完整性。")
apijson POST "$API/$REPO/-/releases" "$POST_DATA"
[ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || failbody "create release" "$HTTP_CODE" "$BODY"
RID=$(printf '%s' "$BODY" | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("id") or d.get("release_id"))')
[ -n "$RID" ] || { echo "no release id in:"; printf '%s\n' "$BODY"; exit 1; }
upload() {
  f=$1; name=$2
  apijson POST "$API/$REPO/-/releases/$RID/asset-upload-url" "{\"asset_name\":\"$name\",\"size\":$(stat -c%s "$f"),\"overwrite\":true}"
  [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "201" ] || failbody "asset upload-url $name" "$HTTP_CODE" "$BODY"
  URL=$(jget upload_url url uploadUrl)
  VERIFY=$(jget verify_url verifyUrl)
  TOKEN=$(jget upload_token token uploadToken)
  [ -n "$URL" ] || { echo "asset upload-url missing upload_url:"; printf '%s\n' "$BODY"; exit 1; }
  # 现行接口直接返回完整的 verify_url（token 已拼进路径）；旧式接口用 token 拼接
  if [ -z "$VERIFY" ]; then
    VERIFY="$API/$REPO/-/releases/$RID/asset-upload-confirmation/$TOKEN/$name"
  fi
  upcode=$(curl -sS -L -o /dev/null -w '%{http_code}' -X PUT --upload-file "$f" "$URL")
  echo "upload $name PUT -> $upcode"
  case "$upcode" in
    2??) ;;
    *)
      upcode=$(curl -sS -L -o /dev/null -w '%{http_code}' -X POST --data-binary "@$f" "$URL")
      echo "upload $name POST -> $upcode"
      ;;
  esac
  case "$upcode" in
    2??) ;;
    *) echo "asset upload $name failed -> $upcode"; exit 1 ;;
  esac
  apijson POST "$VERIFY"
  case "$HTTP_CODE" in
    2??) ;;
    *) apijson GET "$VERIFY" ;;
  esac
  case "$HTTP_CODE" in
    2??) echo "uploaded: $name" ;;
    *) failbody "asset confirm $name" "$HTTP_CODE" "$BODY" ;;
  esac
}
upload "$ZIP" "atour-ufi-console-$VER-arm.zip"
upload "$SHA" "atour-ufi-console-$VER-arm.zip.sha256"
echo "released: https://cnb.cool/$REPO/-/releases/tag/console-$VER"
