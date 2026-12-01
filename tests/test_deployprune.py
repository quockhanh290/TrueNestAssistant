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
