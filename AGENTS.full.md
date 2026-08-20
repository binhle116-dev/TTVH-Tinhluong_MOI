# AGENTS.md

## Project
TTVH-Tinhluong là dự án xử lý dữ liệu vận hành và tính lương.

## AI Collaboration Governance
Toàn bộ workflow PO -> CTO -> Claude Code / Antigravity, vai trò executor, chuẩn viết prompt, và cổng nghiệm thu PO UI nằm tại `README_AI.md` và `docs/` (`AI_COLLABORATION_PROTOCOL.md`, `DEVELOPE_PROMT_STANDARD.md`, `PO_UI_ACCEPTANCE_WORKFLOW.md`, `DEVELOPE_DOCUMENTATION_STANDARD.md`, `PROJECT_SNAPSHOT.md`). File này (`AGENTS.full.md`) và `AGENTS.md` vẫn là nguồn thẩm quyền cho phạm vi riêng của Codex và các luật an toàn dữ liệu/thư mục cấm bên dưới.

## Important folders
- src/: mã nguồn chính
- tests/: kiểm thử
- docs/: tài liệu kỹ thuật ngắn

## Ignore
Không đọc hoặc sửa các thư mục:
- data/
- backup/
- exports/
- logs/
- temp/

## Data safety
Không đưa dữ liệu lương, nhân sự, số điện thoại, file Excel thật hoặc báo cáo nội bộ vào commit.

## Commands
Nếu có test Python:
- pytest

Nếu có requirements:
- pip install -r requirements.txt
