#!/usr/bin/env bash
# Triển khai tính năng tích hợp Jira (PROJ-0063) lên VPS.
#
# Chạy TRÊN VPS, đứng ở bench root:
#   cd /home/miyano/frappe-bench
#   bash apps/erpnext/scripts/deploy_jira.sh            # site miyano, nhánh đang checkout
#   bash apps/erpnext/scripts/deploy_jira.sh miyano     # chỉ định site
#
# Trước đó code phải đã được commit + push lên GitHub (nhánh mà VPS đang dùng).
# Script KHÔNG tự đổi nhánh, KHÔNG commit, KHÔNG push. Gặp bất thường là dừng.
#
# Các bước: kiểm tra → backup → kéo code (fast-forward) → bảo trì → migrate → build
#           → restart → kiểm tra sau triển khai.

set -euo pipefail

SITE="${1:-miyano}"
APP="apps/erpnext"

step() { printf '\n==== %s\n' "$*"; }
die() { printf '\n[DỪNG] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- 0. kiểm tra
step "0. Kiểm tra môi trường"
[ -f sites/apps.txt ] || die "Không thấy sites/apps.txt — hãy cd vào bench root (vd /home/miyano/frappe-bench)."
[ -d "sites/$SITE" ] || die "Không có site '$SITE' trong sites/."
command -v bench >/dev/null || die "Không tìm thấy lệnh bench."

BRANCH="$(git -C "$APP" branch --show-current)"
[ -n "$BRANCH" ] || die "$APP đang ở trạng thái detached HEAD — tự checkout nhánh trước."
REMOTE="$(git -C "$APP" config "branch.$BRANCH.remote" || echo origin)"
if [ -n "$(git -C "$APP" status --porcelain --untracked-files=no)" ]; then
	git -C "$APP" status --short --untracked-files=no
	die "$APP có thay đổi chưa commit trên VPS — xử lý tay trước (không ghi đè)."
fi
OLD_HEAD="$(git -C "$APP" rev-parse HEAD)"
echo "site=$SITE  nhánh=$BRANCH  remote=$REMOTE  commit hiện tại=${OLD_HEAD:0:9}"

# ---------------------------------------------------------------- 1. backup
step "1. Sao lưu site (kèm file)"
bench --site "$SITE" backup --with-files

# ---------------------------------------------------------------- 2. kéo code
step "2. Kéo code mới ($REMOTE/$BRANCH, chỉ fast-forward)"
git -C "$APP" fetch "$REMOTE" "$BRANCH"
git -C "$APP" merge --ff-only FETCH_HEAD || die "Không fast-forward được (lịch sử lệch) — xử lý tay."
NEW_HEAD="$(git -C "$APP" rev-parse HEAD)"
git -C "$APP" log --oneline "$OLD_HEAD..$NEW_HEAD" | head -30

for f in erpnext/erpnext_integrations/jira_issue.py \
	erpnext/erpnext_integrations/jira_sync.py \
	erpnext/erpnext_integrations/doctype/jira_settings/jira_settings.json \
	erpnext/erpnext_integrations/workspace/jira/jira.json; do
	[ -f "$APP/$f" ] || die "Code vừa kéo không có $f — nhánh $BRANCH chưa chứa tính năng Jira (đã push chưa?)."
done

# ---------------------------------------------------------------- 3-4. migrate
step "3. Bật chế độ bảo trì"
bench --site "$SITE" set-maintenance-mode on
trap 'bench --site "$SITE" set-maintenance-mode off >/dev/null 2>&1 || true' EXIT

step "4. Migrate (tạo Jira Settings, Jira Issue, field Jira trên Task/HD Ticket, trang Jira)"
bench --site "$SITE" migrate

# ---------------------------------------------------------------- 5-6. build + restart
step "5. Build giao diện erpnext"
bench build --app erpnext
bench --site "$SITE" clear-cache

step "6. Tắt bảo trì + restart"
bench --site "$SITE" set-maintenance-mode off
trap - EXIT
bench restart

# ---------------------------------------------------------------- 7. kiểm tra
step "7. Kiểm tra sau triển khai"
CHECK='
import frappe
def check():
	out = {}
	for dt in ("Jira Settings", "Jira Issue"):
		out[dt] = bool(frappe.db.exists("DocType", dt))
	out["Workspace Jira"] = bool(frappe.db.exists("Workspace", "Jira"))
	out["Task.jira_issue_key"] = frappe.db.has_column("Task", "jira_issue_key")
	if frappe.db.exists("DocType", "HD Ticket"):
		out["HD Ticket.jira_issue_key"] = frappe.db.has_column("HD Ticket", "jira_issue_key")
		out["HD Form Script"] = bool(frappe.db.exists("HD Form Script", "Miyano Jira Actions"))
	out["Jira enabled"] = bool(frappe.db.get_single_value("Jira Settings", "enabled"))
	print(out)
'
TMP="$APP/erpnext/erpnext_integrations/_deploy_check_tmp.py"
printf '%s\n' "$CHECK" > "$TMP"
bench --site "$SITE" execute erpnext.erpnext_integrations._deploy_check_tmp.check || true
rm -f "$TMP"
bench --site "$SITE" scheduler status || true

cat <<EOF

==== XONG. commit ${OLD_HEAD:0:9} → ${NEW_HEAD:0:9}

Việc còn lại (làm trên giao diện ERP):
  1. Vào /app/jira-settings: tick Enabled, nhập Site URL, email + API token của TÀI KHOẢN BOT,
     Token Expiry, Default Project Key → Save → bấm Test Connection.
  2. Nếu "scheduler status" ở trên báo disabled: bench --site $SITE enable-scheduler
     (cần cho đồng bộ trạng thái + kéo issue 15 phút/lần).
  3. Vào mục Jira trên thanh bên trái → Issue từ Jira → "Đồng bộ từ Jira" để kéo lần đầu.

Nếu cần quay lại bản cũ:
  git -C $APP reset --hard ${OLD_HEAD:0:9} && bench --site $SITE migrate && bench build --app erpnext && bench restart
  (dữ liệu: bench --site $SITE restore <file backup ở bước 1> --with-files)
EOF
