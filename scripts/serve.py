#!/usr/bin/env python3
"""Serve the exported site locally without browser or intermediary caches."""

from argparse import ArgumentParser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import sqlite3
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.db import connect as connect_db  # noqa: E402  ⭐ DB 연결 정본(대기·작성 중 표시)


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # The site is a live view of generated JSON. A stale response can make
        # the UI disagree with db/tactics.db, so local previews never cache.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    # ── 내 구단 원장 쓰기 API (2026-09-18, 사용자 지시 「내 얼티밋 팀을 관리할 수 있어야 해」) ──
    # POST /api/fut/<account|player|player_set|evolve>  body=JSON(fut_club.run의 kw)
    # ⭐ 페이지가 DB를 직접 고치지 않는다 — scripts/fut_club.py와 **같은 함수**로 db/tactics.db에 쓰고
    #    곧바로 scripts/export.py(게이트 강제)를 돌려 site/data와 프리뷰 미러를 재생성한다(불변규칙 1·4·5).
    #    localhost 프리뷰 전용이다 — 정적 배포본에는 이 경로가 없고 화면이 CLI 명령을 대신 보여준다.
    # ⭐ SBC 해법 계산 상태(2026-11-06 사용자 지시 「계산중이면 계산중이라고 나오게」) — 어느 경로가 띄웠든
    #    잠금(sbc_solve.py `lock_status`)을 보고 답한다. 화면이 몇 초마다 묻는다.
    def do_GET(self):
        if self.path.split("?")[0] != "/api/sbc_status":
            return super().do_GET()
        import importlib

        from scripts import sbc_solve
        running, who = importlib.reload(sbc_solve).lock_status()
        data = json.dumps({"running": running, "who": who}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def do_POST(self):
        if not self.path.startswith("/api/fut/"):
            self.send_error(404); return
        cmd = self.path[len("/api/fut/"):].strip("/")
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        # ⛔⛔ **매 요청마다 다시 읽는다**(2026-09-26). 파이썬은 모듈을 한 번만 import하므로,
        #    서버가 뜬 뒤에 `fut_club.py`에 명령을 추가하면 **서버를 재시작할 때까지 없는 명령**이다.
        #    증상이 고약하다 — 화면에 `KeyError`가 `'sbc_submit'` 한 줄로만 떠서 「기능이 안 된다」로 보인다.
        #    2026-09-25 `sbc_exclude`, 2026-09-26 `sbc_submit` — **두 번 같은 일이 났다**.
        #    ⇒ 「고치면 서버를 재시작하자」는 규율로 막지 않는다(불변규칙 13 ①). 로컬 프리뷰 전용이고
        #      한 요청이 수십 초 걸리는 경로라, 리로드 비용은 사실상 0이다.
        import importlib

        from scripts import fut_club
        fut_club = importlib.reload(fut_club)
        from core import DB
        out = io.StringIO()
        try:
            con = connect_db(DB); con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys=ON")
            with redirect_stdout(out):
                fut_club.run(con, cmd, **body)
            con.commit(); con.close()
            # ⭐ 읽기 전용 명령(검색 등 · fut_club.READONLY)은 아무것도 쓰지 않으니 export를 건너뛴다(2026-10-02).
            if cmd in getattr(fut_club, "READONLY", set()):
                ok, msg = True, out.getvalue().strip()
            else:
                exp = subprocess.run([sys.executable, str(ROOT / "scripts" / "export.py")], capture_output=True, text=True, cwd=ROOT)
                ok = exp.returncode == 0
                msg = out.getvalue().strip() + ("" if ok else "\n⛔ export 실패:\n" + exp.stdout[-800:] + exp.stderr[-800:])
        except (SystemExit, Exception) as e:      # noqa: BLE001 — 사용자에게 사유를 그대로 보여준다
            ok, msg = False, out.getvalue().strip() + "\n" + str(e)
        data = json.dumps({"ok": ok, "message": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)


def main():
    parser = ArgumentParser()
    parser.add_argument("--directory", required=True)
    parser.add_argument("--port", type=int, default=8123)
    parser.add_argument("--bind", default="127.0.0.1")
    args = parser.parse_args()

    # ⭐ 미러를 띄울 때는 **시작할 때마다 site/를 복사해 둔다**(2026-10-08 사용자 지시 「자동으로 만들도록」).
    #    프리뷰는 /private/tmp/tactics-preview/site 미러를 서빙하는데, /tmp는 재부팅 등으로 비워져
    #    미러가 사라지면 모든 페이지가 404 「Error response」였다. 손으로 rsync하던 절차를 없앤다.
    site = ROOT / "site"
    target = Path(args.directory).resolve()
    if target != site.resolve():
        import shutil
        try:
            shutil.copytree(site, target, dirs_exist_ok=True)
            if (ROOT / "reports/match-watch/social").is_dir():   # 경기 해설 캐러셀(scripts/export.py와 같은 자리)
                shutil.copytree(ROOT / "reports/match-watch/social", target / "social", dirs_exist_ok=True)
            print(f"미러 갱신: {site} → {target}", flush=True)
        except OSError as e:          # 권한 등 — 서버는 그대로 띄우고 사유를 남긴다
            print(f"⚠️ 미러 갱신 실패({e}) — python3 scripts/export.py로 다시 만들 것", flush=True)

    handler = partial(NoCacheHandler, directory=args.directory)
    server = ThreadingHTTPServer((args.bind, args.port), handler)
    print(
        f"Serving {args.directory} at http://{args.bind}:{args.port} "
        "(cache disabled)",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
