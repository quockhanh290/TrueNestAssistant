"""deploy.sh: don release cu loi chi canh bao, khong lam deploy that bai (su co 01/12: tep .pyc thuoc root)."""
from pathlib import Path

SRC = (Path(__file__).resolve().parent.parent / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8")


def test_prune_failure_is_warning_not_exit():
    i = SRC.index('step "Giu $KEEP release gan nhat"')
    block = SRC[i:SRC.index("RESULT=ok", i)]
    assert "if rm -rf -- " in block and "CANH BAO" in block
    assert "exit 1" not in block and "fail " not in block
    # khong con rm tran (set -e se thoat) trong buoc don dep
    assert "\n  rm -rf" not in block


def test_ops_unit_restarted_on_staging_deploy():
    # PRODPREP 05/12: bot ops khoi dong lai cung env ma no chay (WorkingDirectory current/<env>); khong doc duoc = staging
    assert '[ "$k" = ops ] && [ "$e" = ops ]; then' in SRC
    assert 'systemctl show -p WorkingDirectory --value "$u"' in SRC
    assert '[ "$(basename "${OPS_WD:-/staging}")" = "$ENVN" ] || continue' in SRC
    assert "web|broker|renter|worker|connector|ops)" in SRC


def test_stale_cwd_report_after_prune_is_warning_only():
    i = SRC.rindex("(deleted)")  # BRIDGEKEEP 06/12: "(deleted)" nay con xuat hien o buoc chon cau / IN_USE
    tail = SRC[i:]
    assert "CANH BAO" in tail and "exit 1" not in tail.split("Xong.")[0]
    assert tail.index("RESULT=ok") > 0
