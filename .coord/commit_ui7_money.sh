set -e
A=/d/TrueNest/TrueNestAssistant
HEAD0=$(git -C $A rev-parse HEAD)
cd /d/TrueNest/TrueNestUI7
git checkout -q --detach $HEAD0
git add tests/test_detailfix.py tests/test_listing_detail_layout.py tests/test_uipolish7.py webapp/static/v2/app2.css webapp/static/v2/pages-listings.js webapp/static/v2/pages-lists.js webapp/static/v2/pages-more.js webapp/static/v2/pages-tools.js webapp/static/v2/ui2.js 2>/dev/null
git commit -q -F $A/.coord/uipolish7/commit_msg.txt 2>/dev/null
U=$(git rev-parse HEAD)
git -C $A merge -q --ff-only $U 2>/dev/null
cd /d/TrueNest/TrueNestMNY
git checkout -q --detach $U
git add webapp/static/v2/forms.js webapp/static/v2/pages-forms.js tests/acceptance/money/test_money.py 2>/dev/null
git commit -q -F $A/.coord/money/commit_msg.txt 2>/dev/null
M=$(git rev-parse HEAD)
git -C $A merge -q --ff-only $M 2>/dev/null
git -C $A log -3 --format='%h %s' | cut -c1-90
git -C $A status --short | grep -v '^??' | head -5
git -C $A show --stat --format= HEAD~1 | tail -11
git -C $A show --stat --format= HEAD | tail -4
